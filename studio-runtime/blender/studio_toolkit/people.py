"""Characters made from the approved modular knight set, so face, body and rig always match."""
import bpy, bmesh, json, math
from mathutils import Vector
from .core import ball, box, collection, material, new_mesh, tube
from .library import library_file, library_import

__all__ = ["character", "presets", "slot_parts", "equip", "outfit", "proportions", "eye_color", "hair_color", "attach", "gem_pendant", "belt_pouch", "rig_of",
           "surface_points", "studs", "join_part", "pop_in"]
MODULAR = "modularknightv4"


def catalogue():
    return json.loads(library_file("equipment").read_text(encoding="utf8"))


def presets():
    return catalogue()["presets"]


def slot_parts(slot):
    """Interchangeable parts: face (hair and head), helmet, torso, arm_left, main_hand, off_hand, cape..."""
    return catalogue()["slots"][slot]


def rig_of(objects):
    return next(o for o in objects if o.type == "ARMATURE")


def _base(name):
    return name.split(".")[0]


def character(preset="dusk_knight", name=None):
    objs = library_import(MODULAR, name or preset.replace("_", " ").title())
    rig = rig_of(objs)
    rig.name = (name or preset) + " rig"
    outfit(rig, presets()[preset])
    return rig


def _parts(rig):
    return {_base(o.name): o for o in rig.children_recursive if o.type == "MESH"}


def _show(o, on):
    o.hide_render = not on
    o.hide_set(not on)


def outfit(rig, names):
    want = set(names)
    P = _parts(rig)
    missing = want - set(P)
    if missing:
        raise ValueError(f"Not in this set: {sorted(missing)}")
    for n, o in P.items():
        _show(o, n in want)


def equip(rig, slot, part=None):
    """Swap one slot. Two-handed weapons clear the other hand; hats use a fitting hairstyle."""
    cat, P = catalogue(), _parts(rig)
    if part and part not in cat["slots"][slot]:
        raise ValueError(f"{part} does not fit {slot}")
    for n in cat["slots"][slot]:
        if n in P:
            _show(P[n], n == part)
    two = set(cat["two_handed"])
    if slot == "main_hand" and part in two:
        equip(rig, "off_hand")
    if slot == "off_hand" and part:
        for n in two & set(P):
            _show(P[n], False)
    if slot == "helmet" and part and part in cat["helmet_faces"]:
        fit = cat["helmet_faces"][part]
        equip(rig, "face", fit if isinstance(fit, str) else fit[0])


def proportions(rig, **scale):
    """Resize body regions around their own bones: proportions(rig, head=1.1, hand=1.15). The skeleton and clips stay as they are."""
    groups = {b.name: next((s for k, s in scale.items() if b.name.split(".")[0] == k), None) for b in rig.data.bones}
    if not any(groups.values()):
        raise ValueError("Name bones such as head, hand, foot, upperarm")
    for o in [c for c in rig.children_recursive if c.type == "MESH" and c.vertex_groups]:
        local = o.matrix_world.inverted() @ rig.matrix_world
        pivot = {g.index: (groups[g.name], local @ rig.data.bones[g.name].head_local) for g in o.vertex_groups if groups.get(g.name)}
        for v in o.data.vertices:
            p = v.co.copy()
            for g in v.groups:
                if g.group in pivot:
                    s, c = pivot[g.group]
                    v.co += (p - c) * (s - 1) * g.weight
        o.data.update()


def eye_color(rig, color):
    return _recolor(rig, ("iris", "eye"), color)


def hair_color(rig, color):
    return _recolor(rig, ("hair",), color)


def _recolor(rig, words, color):
    """Colour matching materials on this character only."""
    hit = []
    for o in _parts(rig).values():
        for s in o.material_slots:
            if s.material and any(w in s.material.name.lower() for w in words):
                m = s.material if s.material.get("studio_rig") == rig.name else s.material.copy()
                m["studio_rig"] = rig.name
                p = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
                for l in list(p.inputs["Base Color"].links):
                    m.node_tree.links.remove(l)
                p.inputs["Base Color"].default_value = (*color, 1)
                s.material = m
                hit.append(m.name)
    return hit


def attach(o, rig, bone):
    """Fix an accessory, modelled in rest-pose rig space, to one bone. Uses skinning, so it exports cleanly."""
    if bone not in rig.data.bones:
        raise ValueError(f"No bone {bone}")
    o.vertex_groups.clear()
    o.vertex_groups.new(name=bone).add(range(len(o.data.vertices)), 1, "REPLACE")
    o.parent = rig
    o.matrix_parent_inverse.identity()
    for m in [m for m in o.modifiers if m.type == "ARMATURE"]:
        o.modifiers.remove(m)
    o.modifiers.new("Armature", "ARMATURE").object = rig
    for c in list(o.users_collection):
        c.objects.unlink(o)
    rig.users_collection[0].objects.link(o)
    return o


def gem_pendant(rig, bone="chest", at=(0, -0.42, 0.95), color=(0.5, 0.02, 0.05), size=0.05):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=size)
    for v in bm.verts:
        v.co = Vector((v.co.x * .75, v.co.y * .5, v.co.z)) + Vector(at)
    tube(bm, [Vector(at) + Vector((math.cos(a) * size, 0, math.sin(a) * size * 1.25)) for a in (i * math.tau / 16 for i in range(16))], size * .18, 6, 1, True)
    return attach(new_mesh("Pendant", bm, [material("Gem", color, .08, coat=1), material("Pendant gold", (.8, .5, .18), .3, 1)], crease=.3), rig, bone)


def belt_pouch(rig, bone="hips", at=(.33, -.18, .42), size=.09):
    bm = bmesh.new()
    box(bm, at, (size * 1.5, size, size * 1.4)); box(bm, Vector(at) + Vector((0, -size * .1, size * .55)), (size * 1.65, size * 1.25, size * .5), (.1, 0, 0), 1)
    ball(bm, Vector(at) + Vector((0, -size * .75, size * .35)), size * .16, mat=2, seg=8)
    return attach(new_mesh("Belt pouch", bm, [material("Pouch leather", (.16, .07, .035), .6), material("Pouch flap", (.11, .045, .025), .6), material("Pouch stud", (.8, .5, .18), .3, 1)]), rig, bone)


def surface_points(o, rays):
    """Where rays (origin, direction) in the object's own space first touch its rest-pose surface: [(point, normal)]."""
    from mathutils.bvhtree import BVHTree
    t = BVHTree.FromPolygons([v.co for v in o.data.vertices], [p.vertices for p in o.data.polygons])
    hits = [t.ray_cast(Vector(a), Vector(d).normalized()) for a, d in rays]
    return [(p, n if n.dot(Vector(d)) < 0 else -n) for (p, n, _, _), (a, d) in zip(hits, rays) if p]


def studs(name, hits, r, mats, where="Studio", seg=10):
    """Domed rivets sitting on surface points."""
    bm = bmesh.new()
    for p, n in hits:
        ball(bm, p, (r, r, r * .6), n.to_track_quat("Z", "Y").to_euler(), seg=seg)
    o = new_mesh(name, bm, mats, where, 1.2)
    o["centres"] = [x for p, _ in hits for x in p]
    return o


def join_part(o, host):
    """Make o, modelled in host's own space, move exactly as host does."""
    if host.parent_type == "BONE":
        o.parent, o.parent_type, o.parent_bone = host.parent, "BONE", host.parent_bone
        o.matrix_parent_inverse, o.matrix_basis = host.matrix_parent_inverse.copy(), host.matrix_basis.copy()
        for c in list(o.users_collection):
            c.objects.unlink(o)
        host.users_collection[0].objects.link(o)
        return o
    tree = __import__("mathutils.kdtree", fromlist=["KDTree"]).KDTree(len(host.data.vertices))
    for v in host.data.vertices:
        tree.insert(v.co, v.index)
    tree.balance()
    n = o.get("centres")
    pts = [Vector(n[i:i + 3]) for i in range(0, len(n), 3)] if n else None
    size = len(o.data.vertices) // len(pts) if pts else 1
    names = [g.name for g in host.vertex_groups]
    for v in o.data.vertices:            # every stud follows one point, so it never stretches
        at = pts[v.index // size] if pts else v.co
        for g in host.data.vertices[tree.find(at)[1]].groups:
            vg = o.vertex_groups.get(names[g.group]) or o.vertex_groups.new(name=names[g.group])
            vg.add([v.index], g.weight, "REPLACE")
    o.parent = host.parent
    o.matrix_parent_inverse, o.matrix_basis = host.matrix_parent_inverse.copy(), host.matrix_basis.copy()
    o.modifiers.new("Armature", "ARMATURE").object = host.parent
    for c in list(o.users_collection):
        c.objects.unlink(o)
    host.users_collection[0].objects.link(o)
    return o


def pop_in(o, steps=16):
    """Generator: studs appear one after another."""
    import numpy as np
    n = len(o.data.vertices)
    full = np.empty(n * 3, "f4")
    o.data.vertices.foreach_get("co", full)
    c = np.array(o["centres"], "f4").reshape(-1, 3)
    mid = np.repeat(c, n // len(c), 0)
    full, order = full.reshape(-1, 3), np.repeat(np.arange(len(c)) / len(c), n // len(c))[:, None]
    for i in range(1, steps + 1):
        k = np.clip((i / steps * 1.4 - order) / .4, .001, 1)
        o.data.vertices.foreach_set("co", (mid + (full - mid) * k).ravel())
        o.data.update()
        yield .04
