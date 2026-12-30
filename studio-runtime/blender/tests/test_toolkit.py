"""blender -b --factory-startup --python test_toolkit.py -- people|world|rigging|game|rigged|live
Groups are independent; run them side by side."""
import json, os, sys, tempfile, time
from pathlib import Path
import bpy

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
group = sys.argv[-1]
import studio_toolkit as tk
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)


def people():
    rig = tk.character("dusk_knight")
    vis = lambda: {o.name.split(".")[0] for o in rig.children_recursive if o.type == "MESH" and not o.hide_get()}
    assert vis() == set(tk.presets()["dusk_knight"])
    two = json.loads(tk.library_file("equipment").read_text())["two_handed"][0]
    tk.equip(rig, "main_hand", two)
    assert two in vis() and not vis() & set(tk.slot_parts("off_hand"))
    tk.equip(rig, "off_hand", "Dusk_Round_Shield")
    assert two not in vis()
    tk.equip(rig, "helmet"); tk.equip(rig, "torso", "Mage_Body")
    face = next(o for o in rig.children_recursive if o.name.startswith("Dusk_Head"))
    w = lambda: max(v.co.x for v in face.data.vertices) - min(v.co.x for v in face.data.vertices)
    a = w(); tk.proportions(rig, head=1.2); assert abs(w() / a - 1.2) < .02, w() / a
    assert tk.hair_color(rig, (.7, .7, .75))
    for o in (tk.gem_pendant(rig), tk.belt_pouch(rig)):
        assert o.parent == rig
    try:
        tk.equip(rig, "cape", "Dusk_1H_Sword"); raise SystemExit("wrong part accepted")
    except ValueError:
        pass
    assert not tk.check_rig(rig)["problems"], tk.check_rig(rig)


def world():
    assert any(o.type == "ARMATURE" for o in tk.animal("fox"))
    assert tk.building("house_1") and tk.prop("well")
    g, t = tk.ground(), tk.grass()
    copies = tk.scatter(t, g, 50, clear=1)
    assert len(copies) == 50 and all(c.data is t.data for c in copies)
    assert tk.triangles([tk.rock(), tk.tree()]) > 500
    tk.backdrop(); tk.three_point_light(); tk.camera()
    m = tk.surface_detail(tk.material("Iron", (.1, .1, .12), .4, 1))
    assert m.node_tree.nodes["Studio detail"]


def rigging():
    import bmesh
    from math import radians
    def arm(name, x):
        bm = bmesh.new()
        tk.tube(bm, [(x, 0, i * .2) for i in range(11)], .1, 10)
        o = tk.new_mesh(name, bm, tk.material("Skin"))
        r = tk.simple_rig(name + " rig", {"a": ((x, 0, 0), (x, 0, 1), None), "b": ((x, 0, 1), (x, 0, 2), "a")})
        tk.auto_weights([o], r)
        return r
    A, B = arm("one", 0), arm("two", 3)
    assert not tk.check_rig(A)["problems"]
    act = bpy.data.actions.new("Bend"); A.animation_data_create().action = act
    p = A.pose.bones["b"]; p.rotation_mode = "QUATERNION"
    from mathutils import Quaternion
    for f, d in ((1, 0), (10, 60)):
        p.rotation_quaternion = Quaternion((1, 0, 0), radians(d)); p.keyframe_insert("rotation_quaternion", frame=f)
    new = tk.retarget(A, B, "Bend", {"a": "a", "b": "b"})
    B.animation_data.action = new; B.animation_data.action_slot = new.slots[0]
    bpy.context.scene.frame_set(10)
    got = B.pose.bones["b"].matrix.to_quaternion().rotation_difference(A.pose.bones["b"].matrix.to_quaternion()).angle
    assert got < .02, got
    assert "Bend" in tk.clips(A)


def game():
    import bmesh
    bm = bmesh.new(); tk.ball(bm, (0, 0, 1), .5, mat=0, seg=32); tk.box(bm, (1.2, 0, 1), (.8, .8, .8), mat=1)
    o = tk.new_mesh("Thing", bm, [tk.material("Red", (.8, .02, .02), .3), tk.surface_detail(tk.material("Steel", (.5, .5, .55), .4, 1))])
    tk.bevel_edges(o, .03, edge_material=tk.material("Worn", (.9, .9, .9), .2, 1))
    L = tk.lod([o]); full = tk.triangles([o])
    assert tk.triangles([L[0]]) < full * .7 and tk.triangles([L[1]]) < tk.triangles([L[0]])
    b = tk.bake_atlas([o], "Thing baked", 256, 1)
    im = next(i for i in bpy.data.images if i.name == "Thing baked_color")
    px = im.pixels[:]
    assert max(px[0::4]) > .7 and len(b.data.materials) == 1, max(px[0::4])
    p = Path(tempfile.mkdtemp(), "t.glb")
    r = tk.export_glb([b], p)
    assert r["draw_calls"] == 1 and r["textures"] == 3, r
    g = tk.godot_check(p); print("GODOT", g)
    assert g.get("meshes") == 1 or "skipped" in g


def rigged():
    """A baked, exported character must move exactly like the original, held items included."""
    objs = tk.library_import("duskknight"); rig = tk.rig_of(objs)
    for a in list(bpy.data.actions):
        if a.name not in ("Idle", "Block"):
            bpy.data.actions.remove(a)
    show = [o for o in objs if o.type == "MESH"]
    s = tk.join_part(tk.studs("Studs", tk.surface_points(next(o for o in show if o.name.startswith("Dusk_Knight_Body")), [((0, -2, .8), (0, 1, 0))]), .02, tk.material("Stud")), next(o for o in show if o.name.startswith("Dusk_Knight_Body")))
    show.append(s); assert len(s.vertex_groups)
    b = tk.bake_atlas(show, "Knight baked", 64, 1, normal=False)
    tk.set_clip(rig, "Block"); bpy.context.scene.frame_set(12); dg = bpy.context.evaluated_depsgraph_get()
    def box(os):
        P = [o.matrix_world @ v.co for o in os for e in [o.evaluated_get(dg)] for v in e.data.vertices]
        return [f(p[i] for p in P) for i in range(3) for f in (min, max)]
    far = max(abs(x - y) for x, y in zip(box(show), box([b]))); assert far < .002, far
    rig.hide_set(True)
    p = Path(tempfile.mkdtemp(), "k.glb"); g = tk.export_apart([b, rig], p)
    while True:
        try: time.sleep(next(g))
        except StopIteration as e: r = e.value; break
    assert r["joints"] == 41 and r["clips"] == 2 and r["draw_calls"] == 1, r
    g = tk.godot_check(p); print("GODOT", g); assert "skipped" in g or (g["bones"] == 41 and g["clips"] == 2)


def live():
    """The bridge itself: key, turns, pause, stop, failure and bad input, with Blender's clock driven by hand."""
    t = Path(tempfile.mkdtemp()); os.environ["STUDIO_ROOT"], os.environ["STUDIO_BLENDER_PORT"] = str(t), "0"
    import socket, threading, studio_live as sl
    (sl.WORK / "recipes").mkdir(parents=True)
    (sl.WORK / "recipes" / "slow.py").write_text('PROJECT="slow"\ndef run(live, tk, n=4):\n    for i in range(n):\n        yield f"Step {i}"\n    live.checkpoint("end")\n    return {"n": n}\n')
    (sl.WORK / "recipes" / "broken.py").write_text('def run(live, tk):\n    yield "Go"\n    1/0\n')
    sl.S.speed = 0
    sl.register()
    s = json.loads(sl.SESSION.read_text())
    assert sl.S.listener.getsockname()[0] == "127.0.0.1"

    def ask(cmd, agent="claude:aaaa", key=None, raw=None, **a):
        out = []
        def go():
            with socket.create_connection(("127.0.0.1", s["port"])) as c:
                c.sendall(raw or json.dumps({"key": key or s["key"], "agent": agent, "cmd": cmd, "args": a}).encode() + b"\n")
                d = b""
                while part := c.recv(9999):
                    d += part
                out.append(json.loads(d) if d else None)
        th = threading.Thread(target=go); th.start()
        end = time.time() + 10
        while th.is_alive() and time.time() < end:
            sl.S.gen or None
            hold, sl.S.gen = sl.S.gen, None      # answer without advancing the recipe
            sl.tick()
            if sl.S.gen is None and sl.S.job and sl.S.job["state"] in ("running", "paused"): sl.S.gen = hold
            time.sleep(.002)
        th.join(1)
        return out[0]
    ok = lambda r: r["ok"]
    assert not ok(ask("status", key="0" * 64)) and not ok(ask("status", agent="stranger:aaaa"))
    assert ask("", raw=b"not json\n") is None and ask("", raw=b"x" * 70000) is None
    assert not ok(ask("run", recipe="../../evil")) and not ok(ask("run", recipe=None))
    assert ok(ask("run", recipe="slow"))
    assert not ok(ask("run", agent="codex:bbbb", recipe="slow")), "two agents at once"
    assert not ok(ask("control", agent="codex:bbbb", action="stop")) and not ok(ask("release", agent="codex:bbbb"))
    assert ok(ask("status", agent="codex:bbbb"))
    sl.tick(); assert ok(ask("control", action="pause"))
    n = len(sl.S.job["stages"])
    for _ in range(5): sl.tick()
    assert len(sl.S.job["stages"]) == n and sl.S.job["state"] == "paused"
    sl.S.seen = 0; assert not ok(ask("run", agent="codex:bbbb", recipe="slow")), "a paused job keeps its turn"
    ask("control", action="resume")
    for _ in range(9): sl.tick()
    r = ask("status")["result"]["job"]
    assert r["state"] == "done" and r["result"] == {"n": 4} and r["files"], r
    assert ok(ask("release")) and ok(ask("run", agent="codex:bbbb", recipe="broken"))
    for _ in range(4): sl.tick()
    r = ask("status")["result"]["job"]; assert r["state"] == "failed" and "ZeroDivisionError" in r["error"], r
    bpy.ops.studio.control(action="disconnect")
    assert not ok(ask("run", agent="codex:bbbb", recipe="slow")), "owner disconnected agents"
    bpy.ops.studio.control(action="connect"); sl.S.seen = 0
    assert ok(ask("run", recipe="slow")) and ok(ask("control", action="stop"))
    assert sl.S.job["state"] == "stopped"
    assert ok(ask("run", recipe="slow")) and ok(ask("release")), "leaving mid-job"
    assert not ok(ask("run", agent="codex:bbbb", recipe="slow"))
    for _ in range(9): sl.tick()
    assert sl.S.job["state"] == "done" and sl.S.owner is None
    sl.unregister(); assert not sl.SESSION.exists()


try:
    globals()[group]()
    print("PASS", group)
except BaseException:
    import traceback
    traceback.print_exc()
    print("FAIL", group)
    sys.stdout.flush()
    os._exit(1)
