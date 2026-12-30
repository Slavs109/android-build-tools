"""Studio Live: lets Claude and Codex work in a visible Blender, one at a time.

Loaded for one Blender session by open-blender.ps1. It listens on 127.0.0.1 only, needs the
random key written to session.json at start, and runs named recipe files, never code sent
over the connection. Sockets live on threads; every bpy call happens on Blender's main thread.
"""
bl_info = {"name": "Studio Live", "blender": (5, 0, 0), "category": "Interface", "version": (1, 0, 0)}
import bpy, hmac, importlib, json, math, os, queue, re, secrets, socket, sys, threading, time, traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path(os.environ.get("STUDIO_ROOT", "C:/GameStudio"))
WORK = ROOT / "Assets" / "Blender"            # scenes, checkpoints, renders, exports, own recipes
SESSION = ROOT / "Cache" / "blender" / "session.json"
LOG = ROOT / "Logs" / "blender-live.log"
RECIPES = (HERE / "recipes", WORK / "recipes")
LEASE = 900                                    # seconds before an idle agent loses its turn
MAX_REQUEST = 65536
NAME = re.compile(r"[a-z0-9_]{1,60}")
READ_ONLY = {"status", "look"}


class Refused(Exception):
    pass


class State:
    def __init__(s):
        s.allow, s.owner, s.seen, s.leaving = True, None, 0.0, False
        s.job = s.gen = None
        s.paused, s.due, s.speed = False, 0.0, 1.0
        s.project, s.checks, s.render = "untitled", 0, None
        s.commands = queue.Queue()
        s.listener, s.key = None, ""


S = State()


def log(text):
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with open(LOG, "a", encoding="utf8") as f:
        f.write(time.strftime("%Y-%m-%d %H:%M:%S ") + text.replace("\n", " | ")[:1500] + "\n")


def folder(kind):
    p = WORK / S.project / kind
    p.mkdir(parents=True, exist_ok=True)
    return p


# ---------------------------------------------------------------- whose turn it is
def claim(agent):
    """Give the scene to one agent. Another agent is refused until it is released or idle."""
    if not S.allow:
        raise Refused("The owner disconnected agents. They can press Connect agent in Blender's Studio tab.")
    busy = S.job and S.job["state"] in ("running", "paused")
    if S.owner and S.owner != agent and (busy or time.time() - S.seen < LEASE):
        raise Refused(f"{S.owner.split(':')[0]} is using this scene. Wait, or work on something else.")
    if S.owner != agent:
        log(f"{agent} connected")
    S.owner, S.seen, S.leaving = agent, time.time(), False


def release(agent=None):
    if agent and S.owner != agent:
        raise Refused("You do not hold this scene.")
    if S.job and S.job["state"] in ("running", "paused"):
        if agent:                  # an agent that leaves lets its job finish; the owner's button stops it
            S.leaving = True
            return
        finish("stopped")
    log(f"{S.owner} disconnected")
    S.owner, S.leaving = None, False


# ---------------------------------------------------------------- view helpers (main thread)
def view():
    for w in bpy.context.window_manager.windows:
        for a in w.screen.areas:
            if a.type == "VIEW_3D":
                return w, a, next(r for r in a.regions if r.type == "WINDOW")
    return None


def in_view(op, **k):
    v = view()
    if v:
        with bpy.context.temp_override(window=v[0], area=v[1], region=v[2]):
            return op(**k)


def shade(kind="MATERIAL", wire=False):
    v = view()
    if v:
        sp = v[1].spaces.active
        sp.shading.type = kind
        sp.overlay.show_wireframes = wire
        v[1].tag_redraw()


def frame(objects=None):
    """Fit the given objects in the viewport and select them."""
    if objects is not None:
        for o in bpy.context.view_layer.objects:
            o.select_set(False)
        for o in objects:
            if o.visible_get():
                o.select_set(True)
                bpy.context.view_layer.objects.active = o
    in_view(bpy.ops.view3d.view_selected, use_all_regions=True)
    v = view()
    if v:
        v[1].spaces.active.region_3d.view_distance *= 1.35


def turn_view(degrees, height=12, target=None, distance=None):
    """Point the viewport: 0 is the front, 90 the character's left side."""
    from mathutils import Euler, Vector
    v = view()
    if v:
        r = v[1].spaces.active.region_3d
        r.view_perspective = "PERSP"
        r.view_rotation = Euler((math.radians(90 - height), 0, math.radians(degrees))).to_quaternion()
        if target is not None:
            r.view_location = Vector(target)
        if distance:
            r.view_distance = distance


def play(on=True):
    sc = bpy.context.screen or bpy.context.window_manager.windows[0].screen
    if sc.is_animation_playing != on:
        in_view(bpy.ops.screen.animation_play)


def checkpoint(label):
    S.checks += 1
    p = folder("checkpoints") / f"{S.checks:02d}-{re.sub(r'[^a-z0-9]+', '-', label.lower()).strip('-')[:40]}.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(p), copy=True, compress=True)
    if S.job:
        S.job["files"].append(p.name)
    return p


def render(final=False, name=None):
    """Open Blender's render window and draw into it without freezing the interface."""
    sc = bpy.context.scene
    if not sc.camera:
        raise Refused("The scene has no camera yet.")
    if final:
        sc.render.engine, sc.cycles.samples, sc.cycles.use_denoising = "CYCLES", 64, True
        sc.render.resolution_percentage = 100
    else:
        sc.render.engine, sc.render.resolution_percentage = "BLENDER_EEVEE", 60
    p = folder("renders") / f"{name or ('final' if final else 'preview')}.png"
    sc.render.filepath, sc.render.image_settings.file_format = str(p), "PNG"
    bpy.context.preferences.view.render_display_type = "WINDOW"
    S.render = {"state": "rendering", "file": str(p), "started": time.time()}
    if bpy.app.background:
        bpy.ops.render.render(write_still=True)
    else:
        w = bpy.context.window_manager.windows[0]
        with bpy.context.temp_override(window=w, screen=w.screen):
            bpy.ops.render.render("INVOKE_DEFAULT", write_still=True)
    return p


def wait_render():
    """Recipes use `yield from live.wait_render()` after render()."""
    while S.render and S.render["state"] == "rendering":
        yield 0.3
    if S.render and S.render["state"] == "cancelled":
        raise Refused("The render was cancelled in Blender.")


def tween(fn, steps=14, delay=0.04):
    """Play a change out over several redraws. fn receives 0..1 with soft ends."""
    for i in range(1, steps + 1):
        t = i / steps
        fn(t * t * (3 - 2 * t))
        yield delay


@bpy.app.handlers.persistent
def _render_done(*_):
    if S.render:
        S.render["state"], S.render["seconds"] = "done", round(time.time() - S.render["started"], 1)


@bpy.app.handlers.persistent
def _render_cancel(*_):
    if S.render:
        S.render["state"] = "cancelled"


# ---------------------------------------------------------------- recipes
def recipes():
    out = {}
    for d in RECIPES:
        for f in sorted(d.glob("*.py")) if d.is_dir() else []:
            if NAME.fullmatch(f.stem):
                out.setdefault(f.stem, f)
    return out


def start(name, params=None, agent="owner"):
    if S.job and S.job["state"] in ("running", "paused"):
        raise Refused(f"{S.job['recipe']} is still {S.job['state']}.")
    path = recipes().get(name) if isinstance(name, str) else None
    if not path:
        raise Refused("No such recipe. Available: " + ", ".join(recipes()))
    if str(HERE) not in sys.path:
        sys.path.insert(0, str(HERE))
    import studio_toolkit
    for m in [m for m in sys.modules if m.startswith("studio_toolkit.")]:
        importlib.reload(sys.modules[m])
    importlib.reload(studio_toolkit)
    space = {"__name__": "studio_recipe", "__file__": str(path)}
    exec(compile(path.read_text(encoding="utf8"), str(path), "exec"), space)
    S.project = space.get("PROJECT", name)
    S.checks = len(list(folder("checkpoints").glob("*.blend")))
    S.job = {"recipe": name, "agent": agent, "state": "running", "stage": "Starting", "stages": [], "files": [],
             "result": None, "error": None, "started": time.time()}
    S.gen = space["run"](sys.modules[__name__], studio_toolkit, **(params or {}))
    S.paused, S.due = False, 0.0
    log(f"{agent} started {name}")


def finish(state, error=None):
    S.job.update(state=state, error=error, seconds=round(time.time() - S.job["started"], 1))
    if S.gen:
        S.gen.close()
    S.gen = None
    log(f"{S.job['recipe']} {state} {error or ''}")
    if S.leaving:
        S.owner, S.leaving = None, False


def advance():
    """Run one recipe step. A recipe yields a stage name, or seconds to wait."""
    if not S.gen or S.paused or time.time() < S.due:
        return
    S.seen = time.time()
    try:
        out = next(S.gen)
        if isinstance(out, str):
            S.job["stage"] = out
            S.job["stages"].append(out)
            S.due = time.time() + 0.8 * S.speed
        else:
            S.due = time.time() + float(out or 0) * S.speed
    except StopIteration as e:
        S.job["result"] = e.value
        finish("done")
    except Exception as e:
        log(traceback.format_exc())
        tb = traceback.extract_tb(e.__traceback__)[-1]
        finish("failed", f"{type(e).__name__}: {e} ({Path(tb.filename).name}:{tb.lineno})")
    for w in bpy.context.window_manager.windows:
        for a in w.screen.areas:
            a.tag_redraw()


# ---------------------------------------------------------------- commands
def status():
    j = S.job
    return {"agent": S.owner, "agents_allowed": S.allow, "project": S.project, "objects": len(bpy.data.objects),
            "job": j and {k: j[k] for k in ("recipe", "state", "stage", "files", "result", "error")},
            "render": S.render and {k: S.render.get(k) for k in ("state", "file", "seconds")}}


def look(size=640):
    """A small picture of the 3D view. Costs an agent tokens, so use it at milestones only."""
    v = view()
    if not v:
        raise Refused("No 3D view is open.")
    p = ROOT / "Cache" / "blender" / "look.png"
    in_view(bpy.ops.screen.screenshot_area, filepath=str(p))
    im = bpy.data.images.load(str(p))
    w, h = im.size
    k = min(1, max(160, min(int(size), 1280)) / max(w, h))
    im.scale(max(1, int(w * k)), max(1, int(h * k)))
    im.filepath_raw, im.file_format = str(p), "PNG"
    im.save()
    bpy.data.images.remove(im)
    return {"file": str(p)}


def control(action, value=None):
    if action == "pause":
        S.paused = True
        if S.job and S.job["state"] == "running":
            S.job["state"] = "paused"
    elif action == "resume":
        S.paused = False
        if S.job and S.job["state"] == "paused":
            S.job["state"] = "running"
    elif action == "stop":
        if S.job and S.job["state"] in ("running", "paused"):
            finish("stopped")
            S.paused = False
    elif action == "checkpoint":
        return {"file": str(checkpoint(str(value or "manual")))}
    elif action in ("preview", "final"):
        return {"file": str(render(action == "final"))}
    elif action == "play":
        play(value is not False)
    elif action == "wireframe":
        shade("SOLID", True)
    elif action == "materials":
        shade("MATERIAL")
    elif action == "export":
        if str(HERE) not in sys.path:
            sys.path.insert(0, str(HERE))
        import studio_toolkit as tk
        objs = tk.game_objects()
        if not objs:
            raise Refused("Nothing to export.")
        p = folder("exports") / f"{S.project}.glb"
        return tk.export_glb(objs, p)
    else:
        raise Refused("Unknown control.")
    return {"ok": True}


def handle(req):
    if not hmac.compare_digest(str(req.get("key", "")), S.key):
        log("Refused a request with a wrong key")
        raise Refused("Wrong key.")
    agent, cmd, a = str(req.get("agent", ""))[:60], req.get("cmd"), req.get("args") or {}
    if not re.fullmatch(r"(claude|codex):[a-z0-9]{4,16}", agent):
        raise Refused("Unknown agent.")
    if cmd == "status":
        return status()
    if cmd == "look":
        return look(a.get("size", 640))
    if cmd == "release":
        release(agent)
        return {"ok": True}
    claim(agent)
    if cmd == "run":
        start(a.get("recipe"), a.get("params"), agent)
        return status()
    if cmd == "control":
        log(f"{agent} control {a.get('action')}")
        return control(a.get("action"), a.get("value"))
    raise Refused("Unknown command.")


def tick():
    """The only place commands touch Blender. Runs on the main thread."""
    try:
        while True:
            try:
                req, reply = S.commands.get_nowait()
            except queue.Empty:
                break
            try:
                reply.put({"ok": True, "result": handle(req)})
            except Refused as e:
                reply.put({"ok": False, "error": str(e)})
            except Exception as e:
                log(traceback.format_exc())
                reply.put({"ok": False, "error": f"{type(e).__name__}: {e}"})
        advance()
    except Exception:
        log(traceback.format_exc())
    return 0.02


def _client(c):
    with c:
        c.settimeout(10)
        buf = b""
        try:
            while not buf.endswith(b"\n"):
                part = c.recv(8192)
                if not part or len(buf) + len(part) > MAX_REQUEST:
                    return
                buf += part
            req = json.loads(buf)
            if not isinstance(req, dict):
                return
            reply = queue.Queue()
            S.commands.put((req, reply))
            c.sendall(json.dumps(reply.get(timeout=120)).encode() + b"\n")
        except (OSError, ValueError, queue.Empty):
            pass


def _serve(sock):
    while S.listener is sock:
        try:
            c, _ = sock.accept()
        except OSError:
            break
        threading.Thread(target=_client, args=(c,), daemon=True).start()


def listen():
    sock = socket.socket()
    if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
    try:
        sock.bind(("127.0.0.1", int(os.environ.get("STUDIO_BLENDER_PORT", 9877))))
    except OSError:
        sock.close()
        S.allow = False
        log("Another Studio Blender is already open; this one takes no agents.")
        return False
    sock.listen(8)
    S.listener, S.key = sock, secrets.token_hex(32)
    SESSION.parent.mkdir(parents=True, exist_ok=True)
    SESSION.write_text(json.dumps({"port": sock.getsockname()[1], "key": S.key, "pid": os.getpid()}))
    threading.Thread(target=_serve, args=(sock,), daemon=True).start()
    log("Listening on 127.0.0.1")
    return True


# ---------------------------------------------------------------- the Studio tab
class STUDIO_OT_control(bpy.types.Operator):
    bl_idname, bl_label = "studio.control", "Studio control"
    bl_description = "Studio Live control"
    action: bpy.props.StringProperty()

    def execute(self, context):
        try:
            if self.action == "connect":
                S.allow = S.listener is not None
                if not S.allow:
                    raise Refused("Another Studio Blender already has the agent connection.")
            elif self.action == "disconnect":
                if S.owner:
                    release()
                S.allow = False
            elif self.action == "start":
                start(context.window_manager.studio_recipe)
            elif self.action == "play":
                play(not context.screen.is_animation_playing)
            else:
                control(self.action)
        except (Refused, RuntimeError) as e:
            self.report({"WARNING"}, str(e))
            return {"CANCELLED"}
        return {"FINISHED"}


class STUDIO_PT_panel(bpy.types.Panel):
    bl_label, bl_idname = "Studio Live", "STUDIO_PT_panel"
    bl_space_type, bl_region_type, bl_category = "VIEW_3D", "UI", "Studio"

    def draw(self, context):
        L, j = self.layout, S.job
        busy = bool(j and j["state"] in ("running", "paused"))

        def b(row, action, text, icon, on=True):
            r = row.row(align=True)
            r.enabled = on
            r.operator("studio.control", text=text, icon=icon).action = action

        box = L.box()
        who = S.owner.split(":")[0].title() + " is working" if S.owner else ("Ready for an agent" if S.allow else "Agents disconnected")
        box.label(text=who, icon="LINKED" if S.allow else "UNLINKED")
        r = box.row(align=True)
        b(r, "connect", "Connect agent", "LINKED", not S.allow)
        b(r, "disconnect", "Disconnect", "UNLINKED", S.allow)
        box = L.box()
        if j:
            box.label(text=j["stage"] if busy else f"{j['recipe']}: {j['state']}", icon="ERROR" if j["error"] else "SCULPTMODE_HLT")
            if j["error"]:
                box.label(text=j["error"][:60])
        box.prop(context.window_manager, "studio_recipe", text="")
        b(box.row(), "start", "Start development", "PLAY", not busy)
        r = box.row(align=True)
        b(r, "pause", "Pause", "PAUSE", busy and not S.paused)
        b(r, "resume", "Resume", "PLAY", S.paused)
        b(box.row(), "checkpoint", "Save checkpoint", "FILE_TICK")
        box = L.box()
        r = box.row(align=True)
        b(r, "preview", "Preview render", "RENDER_STILL")
        b(r, "final", "Final render", "RENDER_RESULT")
        b(box.row(), "play", "Play / stop animation", "ARMATURE_DATA")
        r = box.row(align=True)
        b(r, "wireframe", "Wireframe", "MESH_GRID")
        b(r, "materials", "Materials", "MATERIAL")
        b(L.row(), "export", "Export game-ready GLB", "EXPORT", not busy)


def _items(self, context):
    _items.keep = [(n, n.replace("_", " ").capitalize(), "") for n in recipes()] or [("none", "No recipes", "")]
    return _items.keep


CLASSES = (STUDIO_OT_control, STUDIO_PT_panel)


def register():
    for c in CLASSES:
        bpy.utils.register_class(c)
    bpy.types.WindowManager.studio_recipe = bpy.props.EnumProperty(items=_items)
    bpy.app.handlers.render_complete.append(_render_done)
    bpy.app.handlers.render_cancel.append(_render_cancel)
    listen()
    bpy.app.timers.register(tick, persistent=True)


def unregister():
    if S.listener:
        sock, S.listener = S.listener, None
        sock.close()
        SESSION.unlink(missing_ok=True)
    if bpy.app.timers.is_registered(tick):
        bpy.app.timers.unregister(tick)
    bpy.app.handlers.render_complete.remove(_render_done)
    bpy.app.handlers.render_cancel.remove(_render_cancel)
    del bpy.types.WindowManager.studio_recipe
    for c in reversed(CLASSES):
        bpy.utils.unregister_class(c)
