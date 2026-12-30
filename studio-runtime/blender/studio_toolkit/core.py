"""Objects, meshes, materials, UVs, light and camera."""
import bpy, bmesh, math
from mathutils import Euler, Matrix, Vector

__all__ = ["collection", "new_mesh", "ball", "box", "tube", "smooth", "bevel_edges", "material", "surface_detail", "uv_unwrap",
           "look_at", "three_point_light", "camera", "backdrop", "clear_scene", "bounds", "triangles"]


def collection(name):
    c = bpy.data.collections.get(name)
    if not c:
        c = bpy.data.collections.new(name)
    if c.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(c)
    return c


def clear_scene():
    """Empty the scene. Recipes call this only for a scene of their own."""
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    for group in (bpy.data.collections, bpy.data.meshes, bpy.data.armatures, bpy.data.actions, bpy.data.materials,
                  bpy.data.images, bpy.data.lights, bpy.data.cameras):
        for x in list(group):
            if not x.users or group is bpy.data.collections or group is bpy.data.actions:
                group.remove(x)


def new_mesh(name, bm, mats=(), where="Studio", crease=0.7):
    """Turn a bmesh into an object. Edges sharper than crease (radians) stay crisp."""
    me = bpy.data.meshes.new(name)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    for m in mats if isinstance(mats, (list, tuple)) else [mats]:
        me.materials.append(m)
    smooth(me, crease)
    o = bpy.data.objects.new(name, me)
    collection(where).objects.link(o)
    return o


def smooth(me, crease=0.7):
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.set_sharp_from_angle(angle=crease)


def _tag(bm, before, index):
    bm.faces.ensure_lookup_table()
    for f in bm.faces[before:]:
        f.material_index = index


def ball(bm, at, r, rot=(0, 0, 0), mat=0, seg=16):
    n = len(bm.faces)
    r = r if hasattr(r, "__len__") else (r, r, r)
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=max(4, seg // 2), radius=1,
                              matrix=Matrix.Translation(at) @ Euler(rot).to_matrix().to_4x4() @ Matrix.Diagonal((*r, 1)))
    _tag(bm, n, mat)


def box(bm, at, size, rot=(0, 0, 0), mat=0):
    n = len(bm.faces)
    bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Translation(at) @ Euler(rot).to_matrix().to_4x4() @ Matrix.Diagonal((*size, 1)))
    _tag(bm, n, mat)


def tube(bm, points, radii, sides=12, mat=0, closed=False):
    n, P, rows, h = len(bm.faces), [Vector(p) for p in points], [], None
    c = len(P)
    for i, p in enumerate(P):
        t = (P[(i + 1) % c] - P[i - 1]) if closed else (P[min(i + 1, c - 1)] - P[max(i - 1, 0)])
        t.normalize()
        h = t.orthogonal().normalized() if h is None else (h - t * h.dot(t)).normalized()
        b = t.cross(h)
        r = radii[i] if hasattr(radii, "__len__") else radii
        rows.append([bm.verts.new(p + r * (h * math.cos(a) + b * math.sin(a))) for a in (j * math.tau / sides for j in range(sides))])
    for a, b in list(zip(rows, rows[1:])) + ([(rows[-1], rows[0])] if closed else []):
        for j in range(sides):
            bm.faces.new((a[j], a[(j + 1) % sides], b[(j + 1) % sides], b[j]))
    if not closed:
        bm.faces.new(rows[0]); bm.faces.new(rows[-1])
    _tag(bm, n, mat)


def bevel_edges(o, width=0.012, segments=2, angle=35, edge_material=None, before="ARMATURE"):
    """Round hard edges, optionally giving the new faces their own worn-edge material."""
    m = o.modifiers.new("Studio bevel", "BEVEL")
    m.limit_method, m.angle_limit, m.width, m.segments = "ANGLE", math.radians(angle), width, segments
    m.harden_normals, m.use_clamp_overlap = False, True
    if edge_material:
        if edge_material.name not in o.data.materials:
            o.data.materials.append(edge_material)
        m.material = o.data.materials.find(edge_material.name)
    w = o.modifiers.new("Studio normals", "WEIGHTED_NORMAL")
    w.keep_sharp = True
    first = next((i for i, x in enumerate(o.modifiers) if x.type == before), None)
    if first is not None:
        for k, x in enumerate((m, w)):
            o.modifiers.move(o.modifiers.find(x.name), first + k)
    return m


def bsdf(mat):
    return next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")


def material(name, color=(0.5, 0.5, 0.5), rough=0.5, metal=0.0, glow=0.0, coat=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    if not m.node_tree:
        m.use_nodes = True
    m.diffuse_color = (*color, 1)
    p = bsdf(m)
    for k, v in {"Base Color": (*color, 1), "Roughness": rough, "Metallic": metal, "Coat Weight": coat,
                 "Emission Color": (*color, 1), "Emission Strength": glow}.items():
        p.inputs[k].default_value = v
    return m


def surface_detail(mat, scale=30, bump=0.1, rough=0.15, tint=0.25):
    """Add hammered or woven variation without replacing the material's own colour."""
    nt, p = mat.node_tree, bsdf(mat)
    if nt.nodes.get("Studio detail"):
        return mat
    N, L = nt.nodes, nt.links
    co = N.new("ShaderNodeTexCoord")
    tex = N.new("ShaderNodeTexNoise")
    tex.name = "Studio detail"
    tex.inputs["Scale"].default_value, tex.inputs["Detail"].default_value = scale, 4
    L.new(co.outputs["Object"], tex.inputs["Vector"])
    b = N.new("ShaderNodeBump")
    b.inputs["Strength"].default_value, b.inputs["Distance"].default_value = bump, 0.02
    L.new(tex.outputs[0], b.inputs["Height"]); L.new(b.outputs[0], p.inputs["Normal"])
    r0 = p.inputs["Roughness"].default_value
    r = N.new("ShaderNodeMapRange")
    r.inputs["To Min"].default_value, r.inputs["To Max"].default_value = max(0.05, r0 - rough), min(1, r0 + rough)
    L.new(tex.outputs[0], r.inputs["Value"]); L.new(r.outputs[0], p.inputs["Roughness"])
    if tint and not p.inputs["Base Color"].is_linked:
        c = p.inputs["Base Color"].default_value[:]
        big = N.new("ShaderNodeTexNoise")
        big.inputs["Scale"].default_value = scale / 8
        L.new(co.outputs["Object"], big.inputs["Vector"])
        mix = N.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.inputs[6].default_value = (*[x * (1 - tint) for x in c[:3]], 1)
        mix.inputs[7].default_value = (*[min(1, x * (1 + tint)) for x in c[:3]], 1)
        L.new(big.outputs[0], mix.inputs[0]); L.new(mix.outputs[2], p.inputs["Base Color"])
    return mat


def uv_unwrap(o, margin=0.02, name="UVMap"):
    me = o.data
    uv = me.uv_layers.get(name) or me.uv_layers.new(name=name)
    me.uv_layers.active = uv
    with bpy.context.temp_override(active_object=o, object=o, selected_objects=[o], selected_editable_objects=[o]):
        for x in bpy.context.view_layer.objects:
            x.select_set(x == o)
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=margin)
        bpy.ops.object.mode_set(mode="OBJECT")
    return uv


def look_at(o, target):
    o.rotation_euler = (Vector(target) - o.location).to_track_quat("-Z", "Y").to_euler()


def camera(at=(2.4, -5.2, 2.1), target=(0, 0, 1.1), lens=70, size=(900, 1100)):
    c = bpy.data.objects.get("Studio camera")
    if not c:
        c = bpy.data.objects.new("Studio camera", bpy.data.cameras.new("Studio camera"))
        collection("Studio set").objects.link(c)
    c.location, c.data.lens = at, lens
    look_at(c, target)
    sc = bpy.context.scene
    sc.camera, sc.render.resolution_x, sc.render.resolution_y = c, *size
    return c


def three_point_light(target=(0, 0, 1.1), key=(1, 0.86, 0.68), rim=(0.45, 0.62, 1), power=1.0):
    """Warm key, soft fill and a cool rim: the studio's dark-fantasy default."""
    out = []
    for name, at, watts, color, size in (("Key light", (-2.8, -3.2, 3.8), 330, key, 2.2), ("Fill light", (3.6, -4.2, 1.8), 170, (0.72, 0.82, 1), 4),
                                         ("Rim light", (2.2, 3.0, 3.0), 420, rim, 1.2), ("Rim light left", (-2.8, 2.4, 2.0), 200, rim, 1.2),
                                         ("Blade light", (-1.6, -4.6, .7), 70, (1, .95, .9), 2.5)):
        o = bpy.data.objects.get(name)
        if not o:
            o = bpy.data.objects.new(name, bpy.data.lights.new(name, "AREA"))
            collection("Studio set").objects.link(o)
        o.location, o.data.energy, o.data.color, o.data.shape, o.data.size = at, watts * power, color, "DISK", size
        look_at(o, target)
        out.append(o)
    return out


def backdrop(color=(0.035, 0.04, 0.05), world=(0.05, 0.06, 0.08)):
    bm, n = bmesh.new(), 14
    prof = [(-9, 0), (5, 0)] + [(5 + 2.5 * math.sin(a), 2.5 - 2.5 * math.cos(a)) for a in (i * math.pi / 2 / n for i in range(1, n + 1))] + [(7.5, 12)]
    rows = [[bm.verts.new((x, y, z)) for x in (-16, 16)] for y, z in prof]
    for a, b in zip(rows, rows[1:]):
        bm.faces.new((a[0], a[1], b[1], b[0]))
    o = new_mesh("Backdrop", bm, material("Backdrop", color, 0.65), "Studio set")
    sc = bpy.context.scene
    sc.world = sc.world or bpy.data.worlds.new("Studio world")
    if not sc.world.node_tree:
        sc.world.use_nodes = True
    bg = next((x for x in sc.world.node_tree.nodes if x.type == "BACKGROUND"), None)
    if bg:
        bg.inputs[0].default_value, bg.inputs[1].default_value = (*world, 1), 1
    return o


def bounds(objects):
    pts = [o.matrix_world @ Vector(c) for o in objects for c in o.bound_box]
    return Vector([min(p[i] for p in pts) for i in range(3)]), Vector([max(p[i] for p in pts) for i in range(3)])


def triangles(objects):
    dg = bpy.context.evaluated_depsgraph_get()
    n = 0
    for o in objects:
        if o.type == "MESH":
            e = o.evaluated_get(dg)
            n += sum(len(p.vertices) - 2 for p in e.to_mesh().polygons)
            e.to_mesh_clear()
    return n
