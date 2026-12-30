"""Getting models ready for Godot: detail levels, baked textures, export and checks."""
import bpy, json, os, shutil, struct, subprocess, tempfile
from pathlib import Path
from .core import bsdf, triangles, uv_unwrap

__all__ = ["game_objects", "lod", "bake_atlas", "export_glb", "export_apart", "read_glb", "godot_check"]
SET = {"Studio set"}


def game_objects():
    """Visible models, leaving out lights, cameras and the studio backdrop."""
    out = [o for o in bpy.context.view_layer.objects if o.type in ("MESH", "ARMATURE") and o.visible_get()
           and not SET & {c.name for c in o.users_collection}]
    for o in list(out):
        while o.parent and o.parent not in out:
            out.append(o.parent)
            o = o.parent
    return out


def lod(objects, ratios=(.5, .2)):
    """Lighter copies for distance, keeping skinning and materials."""
    made = []
    for i, r in enumerate(ratios, 1):
        for o in [o for o in objects if o.type == "MESH"]:
            c = o.copy()
            c.data = o.data.copy()
            c.name = f"{o.name}_LOD{i}"
            o.users_collection[0].objects.link(c)
            m = c.modifiers.new("LOD", "DECIMATE")
            m.ratio = r
            c.modifiers.move(len(c.modifiers) - 1, 0)
            made.append(c)
    return made


def _flat_copy(objects, name):
    """One mesh with modifiers applied (except the rig), so it can carry a single texture."""
    dg, copies, rig = bpy.context.evaluated_depsgraph_get(), [], None
    for o in objects:
        arm = [m for m in o.modifiers if m.type == "ARMATURE"]
        rig = rig or (arm[0].object if arm else None)
        for m in arm:
            m.show_viewport = False
    dg.update()
    for o in objects:
        c = bpy.data.objects.new(o.name, bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg))
        if o.parent_type == "BONE":        # a held item: follow its bone through skinning instead
            rig = rig or o.parent
            b = o.parent.data.bones[o.parent_bone]
            from mathutils import Matrix
            c.data.transform(b.matrix_local @ Matrix.Translation((0, b.length, 0)) @ o.matrix_parent_inverse @ o.matrix_basis)
            c.vertex_groups.clear()
            c.vertex_groups.new(name=o.parent_bone).add(range(len(c.data.vertices)), 1, "REPLACE")
        else:
            c.data.transform(o.matrix_parent_inverse @ o.matrix_basis if o.parent else o.matrix_world)
            for g in o.vertex_groups:
                if g.name not in c.vertex_groups:
                    c.vertex_groups.new(name=g.name)
        o.users_collection[0].objects.link(c)
        copies.append(c)
    for o in objects:
        for m in o.modifiers:
            if m.type == "ARMATURE":
                m.show_viewport = True
    for x in bpy.context.view_layer.objects:
        x.select_set(x in copies)
    bpy.context.view_layer.objects.active = copies[0]
    if len(copies) > 1:
        bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active
    o.name = o.data.name = name
    return o, rig


def bake_atlas(objects, name="Baked", size=1024, samples=8, normal=True):
    """Join visible parts and bake all their materials into one texture set: one draw call on a phone.

    Procedural and tinted materials do not survive GLB export unbaked. Returns a new object; the originals stay.
    """
    o, rig = _flat_copy([x for x in objects if x.type == "MESH"], name)
    src = o.data.uv_layers.active.name if o.data.uv_layers else None
    for m in o.data.materials:             # keep image textures reading their old coordinates
        if m and src:
            for n in [n for n in m.node_tree.nodes if n.type == "TEX_IMAGE" and not n.inputs[0].is_linked]:
                u = m.node_tree.nodes.new("ShaderNodeUVMap")
                u.uv_map = src
                m.node_tree.links.new(u.outputs[0], n.inputs[0])
    uv_unwrap(o, .004, "Atlas")
    sc = bpy.context.scene
    keep = sc.render.engine, sc.cycles.samples
    sc.render.engine, sc.cycles.samples = "CYCLES", samples
    imgs = {}
    mats = [m for m in {m.name: m for m in o.data.materials if m}.values()]
    for x in bpy.context.view_layer.objects:
        x.select_set(x == o)
    bpy.context.view_layer.objects.active = o

    def pass_(kind, source=None):
        im = bpy.data.images.new(f"{name}_{kind}", size, size, alpha=False)
        if kind != "color":
            im.colorspace_settings.name = "Non-Color"
        undo = []
        for m in mats:
            nt = m.node_tree
            t = nt.nodes.new("ShaderNodeTexImage")
            t.image = im
            for n in nt.nodes:
                n.select = False
            t.select, nt.nodes.active = True, t
            if source:
                p, out = bsdf(m), next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
                e, s = nt.nodes.new("ShaderNodeEmission"), p.inputs[source]
                if s.is_linked:
                    nt.links.new(s.links[0].from_socket, e.inputs[0])
                else:
                    v = s.default_value
                    e.inputs[0].default_value = v if hasattr(v, "__len__") else (v, v, v, 1)
                old = out.inputs[0].links[0].from_socket
                nt.links.new(e.outputs[0], out.inputs[0])
                undo.append((nt, out, old, e, t))
            else:
                undo.append((nt, None, None, None, t))
        bpy.ops.object.bake(type="EMIT" if source else "NORMAL", margin=max(2, size // 128))
        for nt, out, old, e, t in undo:
            if out:
                nt.links.new(old, out.inputs[0])
                nt.nodes.remove(e)
            nt.nodes.remove(t)
        im.pack()
        imgs[kind] = im

    try:
        pass_("color", "Base Color"); pass_("rough", "Roughness"); pass_("metal", "Metallic")
        if normal:
            pass_("normal")
    finally:
        sc.render.engine, sc.cycles.samples = keep
    m = bpy.data.materials.new(name)
    if not m.node_tree:
        m.use_nodes = True
    nt, p = m.node_tree, bsdf(m)

    def tex(im):
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = im
        return t.outputs[0]

    import numpy as np                     # glTF wants roughness in green and metal in blue of one image
    n = size * size * 4
    a, b = np.empty(n, "f4"), np.empty(n, "f4")
    imgs["rough"].pixels.foreach_get(a); imgs["metal"].pixels.foreach_get(b)
    orm = np.ones(n, "f4")
    orm[1::4], orm[2::4] = a[0::4], b[0::4]
    im = bpy.data.images.new(f"{name}_orm", size, size, alpha=False)
    im.colorspace_settings.name = "Non-Color"
    im.pixels.foreach_set(orm); im.pack()
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(tex(im), sep.inputs[0])
    nt.links.new(sep.outputs[1], p.inputs["Roughness"]); nt.links.new(sep.outputs[2], p.inputs["Metallic"])
    nt.links.new(tex(imgs["color"]), p.inputs["Base Color"])
    if normal:
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(tex(imgs["normal"]), nm.inputs["Color"]); nt.links.new(nm.outputs[0], p.inputs["Normal"])
    for k in ("rough", "metal"):
        bpy.data.images.remove(imgs[k])
    o.data.materials.clear()
    o.data.materials.append(m)
    o.data.polygons.foreach_set("material_index", [0] * len(o.data.polygons))
    for u in [u.name for u in o.data.uv_layers if u.name != "Atlas"]:
        o.data.uv_layers.remove(o.data.uv_layers[u])
    if rig:
        o.parent = rig
        o.matrix_parent_inverse.identity()
        o.modifiers.new("Armature", "ARMATURE").object = rig
    return o


def export_glb(objects, path, animations=True):
    """Export a GLB, then read it back and report what is really inside."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    hidden = [o for o in objects if o.hide_get()]        # a hidden skeleton would silently be left out
    for o in hidden:
        o.hide_set(False)
    for x in bpy.context.view_layer.objects:
        x.select_set(x in objects)
    bpy.ops.export_scene.gltf(filepath=str(path), use_selection=True, export_animations=animations, export_animation_mode="ACTIONS",
                              export_apply=not any(o.type == "MESH" and o.data.shape_keys for o in objects), export_optimize_animation_size=True)
    for o in hidden:
        o.hide_set(True)
    out = read_glb(path)
    rigs = [o for o in objects if o.type == "ARMATURE"]
    if rigs and (not out["joints"] or (animations and bpy.data.actions and not out["clips"])):
        raise RuntimeError(f"The skeleton or its clips did not reach the file: {out}")
    return {"file": str(path), **out}


HELPER = """
import bpy, json, sys
sys.path.insert(0, sys.argv[-3])
import studio_toolkit as tk
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
job = json.load(open(sys.argv[-1]))
with bpy.data.libraries.load(sys.argv[-2]) as (a, b):
    b.objects, b.actions = list(job["objects"]), a.actions      # not the bone display shapes that come along
picked = list(b.objects)
for o in picked:
    bpy.context.scene.collection.objects.link(o)
    o.hide_viewport = o.hide_render = False
bpy.context.scene.render.fps = job["fps"]
bpy.context.view_layer.update()
json.dump(tk.export_glb(picked, job["path"], job["animations"]), open(sys.argv[-1] + ".done", "w"))
"""


def export_apart(objects, path, animations=True):
    """Generator: export in a second, unseen Blender so the visible one stays usable. `r = yield from export_apart(...)`"""
    from .rigging import clips
    rigs = [o for o in objects if o.type == "ARMATURE"]
    acts = {bpy.data.actions[n] for r in rigs for n in clips(r)} if animations else set()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t:
        blend, job, code, done = (Path(t, n) for n in ("part.blend", "job.json", "helper.py", "job.json.done"))
        bpy.data.libraries.write(str(blend), {*objects, *acts}, fake_user=True)
        job.write_text(json.dumps({"objects": [o.name for o in objects], "path": str(path), "animations": animations, "fps": bpy.context.scene.render.fps}))
        code.write_text(HELPER)
        with open(Path(t, "log.txt"), "w") as log:
            p = subprocess.Popen([bpy.app.binary_path, "-b", "--factory-startup", "--python-exit-code", "1", "--python", str(code), "--",
                                  str(Path(__file__).resolve().parents[1]), str(blend), str(job)], stdout=log, stderr=log, stdin=subprocess.DEVNULL,
                                 creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            try:
                while p.poll() is None:
                    yield 0.3
            finally:
                if p.poll() is None:       # the job was stopped
                    p.kill()
                    p.wait()
        if p.returncode or not done.exists():
            raise RuntimeError("Export failed: " + Path(t, "log.txt").read_text(errors="replace")[-400:])
        return json.loads(done.read_text())


def read_glb(path):
    d = Path(path).read_bytes()
    if d[:4] != b"glTF" or struct.unpack("<I", d[8:12])[0] != len(d):
        raise ValueError("Not a complete GLB")
    j = json.loads(d[20:20 + struct.unpack("<I", d[12:16])[0]])
    prim = [p for m in j.get("meshes", []) for p in m["primitives"]]
    return {"kb": len(d) // 1024, "triangles": sum(j["accessors"][p["indices"]]["count"] for p in prim if "indices" in p) // 3, "draw_calls": len(prim),
            "materials": len(j.get("materials", [])), "textures": len(j.get("images", [])), "joints": max((len(s["joints"]) for s in j.get("skins", [])), default=0),
            "clips": len(j.get("animations", []))}


GODOT = '''extends SceneTree
func _init():
	var s = load("res://model.glb").instantiate()
	var bones := 0
	var clips := 0
	var meshes := 0
	for n in s.find_children("*", "", true, false):
		if n is Skeleton3D: bones = max(bones, n.get_bone_count())
		if n is AnimationPlayer: clips += n.get_animation_list().size()
		if n is MeshInstance3D: meshes += 1
	print("STUDIO ", JSON.stringify({"bones": bones, "clips": clips, "meshes": meshes}))
	s.free()
	quit()
'''


def godot_check(glb, godot=None):
    """Import the GLB in real Godot and count what arrives. Set GODOT to the console program if it is not on PATH."""
    exe = godot or os.environ.get("GODOT") or shutil.which("godot")
    if not exe:
        return {"skipped": "Godot was not found"}
    with tempfile.TemporaryDirectory() as t:
        shutil.copy(glb, Path(t, "model.glb"))
        Path(t, "project.godot").write_text('config_version=5\n[application]\nconfig/name="check"\n')
        Path(t, "check.gd").write_text(GODOT)
        run = lambda *a: subprocess.run([exe, "--headless", "--path", t, *a], capture_output=True, text=True, timeout=240)
        first, r = run("--import"), run("--script", "res://check.gd")
        line = next((l for l in r.stdout.splitlines() if l.startswith("STUDIO ")), None)
        errors = [l for l in (first.stderr + r.stderr).splitlines() if "ERROR" in l][:5]
        if not line:
            raise RuntimeError("Godot could not load it: " + " / ".join(errors))
        return {**json.loads(line[7:]), "errors": errors}
