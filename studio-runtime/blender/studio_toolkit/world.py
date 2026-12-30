"""Animals, buildings, plants and places. Library models come first; simple shapes fill gaps."""
import bpy, bmesh, math, random
from mathutils import Matrix, Vector, noise
from .core import ball, box, collection, material, new_mesh, tube
from .library import library_import, library_names

__all__ = ["animal", "building", "prop", "ground", "grass", "rock", "tree", "scatter"]


def _from(name):
    if name not in library_names():
        raise ValueError(f"{name} is not in the library")
    return library_import(name)


animal = building = prop = _from       # e.g. animal("fox"), building("house_1"), prop("well"), animal("chicken")


def ground(size=12, height=.35, seed=0, color=(.05, .11, .03), cells=60):
    bm = bmesh.new()
    P = [[bm.verts.new((x, y, noise.noise(Vector((x * .3, y * .3, seed))) * height)) for x in ((i / cells - .5) * size for i in range(cells + 1))]
         for y in ((j / cells - .5) * size for j in range(cells + 1))]
    for a, b in zip(P, P[1:]):
        for i in range(cells):
            bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
    return new_mesh("Ground", bm, material("Ground", color, .95), "Environment", 3)


def grass(blades=9, height=.25, seed=0):
    r, bm = random.Random(seed), bmesh.new()
    for _ in range(blades):
        a, h = r.uniform(0, math.tau), height * r.uniform(.6, 1.2)
        d, b = Vector((math.cos(a), math.sin(a), 0)), Vector((r.uniform(-.06, .06), r.uniform(-.06, .06), 0))
        s = Vector((-d.y, d.x, 0)) * .012
        q = [bm.verts.new(b + d * h * .5 * t * t + Vector((0, 0, h * t)) + s * k * (1 - t)) for t, k in ((0, -1), (0, 1), (.55, 1), (.55, -1), (1, 0))]
        bm.faces.new(q[:4]); bm.faces.new((q[3], q[2], q[4]))
    return new_mesh("Grass tuft", bm, material("Grass", (.10, .24, .04), .7), "Environment", 3)


def rock(size=.4, seed=0, color=(.16, .16, .17)):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=3, radius=size)
    for v in bm.verts:
        v.co *= 1 + .45 * noise.noise(v.co * 1.6 / size + Vector((seed * 7.1, 0, 0)))
        v.co.z = max(v.co.z * .7, -size * .25)
    return new_mesh("Rock", bm, material("Rock", color, .9), "Environment", .5)


def tree(height=3, seed=0, leaf=(.07, .18, .04)):
    r, bm = random.Random(seed), bmesh.new()
    top = Vector((r.uniform(-.2, .2), r.uniform(-.2, .2), height * .62))
    tube(bm, [(0, 0, 0), top * .5 + Vector((.06, 0, 0)), top], [height * .06, height * .045, height * .025], 10)
    for i in range(6):
        a = i * math.tau / 6 + r.uniform(-.3, .3)
        tip = top + Vector((math.cos(a), math.sin(a), r.uniform(.1, .7))) * height * .17
        tube(bm, [top * .85, tip], [height * .022, height * .01], 6)
        ball(bm, tip + Vector((0, 0, height * .06)), height * r.uniform(.13, .19), mat=1, seg=12)
    ball(bm, top + Vector((0, 0, height * .2)), height * .2, mat=1, seg=12)
    return new_mesh("Tree", bm, [material("Bark", (.10, .06, .035), .9), material("Leaves", leaf, .8)], "Environment", .9)


def scatter(o, on, count=100, seed=0, size=(.7, 1.3), clear=0):
    """Place light-weight copies of o on the surface of another object, leaving a clear circle at the centre."""
    r, dg, out = random.Random(seed), bpy.context.evaluated_depsgraph_get(), []
    lo, hi = [Vector(c) for c in (on.bound_box[0], on.bound_box[6])]
    ev, tries = on.evaluated_get(dg), 0
    while len(out) < count and tries < count * 20:
        tries += 1
        x, y = r.uniform(lo.x, hi.x), r.uniform(lo.y, hi.y)
        ok, p, nor, _ = ev.ray_cast(Vector((x, y, hi.z + 1)), Vector((0, 0, -1)))
        if not ok or math.hypot(x, y) < clear:
            continue
        c = o.copy()                         # shares mesh data
        c.matrix_world = on.matrix_world @ Matrix.Translation(p) @ Matrix.Rotation(r.uniform(0, math.tau), 4, "Z") @ Matrix.Scale(r.uniform(*size), 4)
        collection("Environment").objects.link(c)
        out.append(c)
    return out
