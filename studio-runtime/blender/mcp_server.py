"""MCP server for Studio Live. Python standard library only; talks to Blender on 127.0.0.1.

python mcp_server.py --agent claude|codex
"""
import base64, json, os, secrets, socket, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
SESSION = Path(os.environ.get("STUDIO_ROOT", "C:/GameStudio")) / "Cache" / "blender" / "session.json"
AGENT = ""
OBJ = {"type": "object"}
TOOLS = [
    {"name": "blender_status", "description": "Whether Blender is open, who holds the scene, and the current job.",
     "inputSchema": {**OBJ, "properties": {}}, "annotations": {"readOnlyHint": True}},
    {"name": "blender_open", "description": "Open a visible Blender window with the Studio tab, if none is open.",
     "inputSchema": {**OBJ, "properties": {}}},
    {"name": "blender_run", "description": "Run a recipe file step by step in the visible scene. Claims the scene. Waits for the "
     "end by default; the steps need no further calls. Write new recipes to C:/GameStudio/Assets/Blender/recipes.",
     "inputSchema": {**OBJ, "required": ["recipe"], "properties": {"recipe": {"type": "string"}, "params": OBJ,
                     "wait": {"type": "integer", "description": "Seconds to wait, 0-540. Default 540."}}}},
    {"name": "blender_control", "description": "Pause, resume or stop the job, save, render, inspect, play, export, or release the scene.",
     "inputSchema": {**OBJ, "required": ["action"], "properties": {"action": {"type": "string", "enum": [
         "pause", "resume", "stop", "checkpoint", "preview", "final", "play", "wireframe", "materials", "export", "release"]},
         "value": {"description": "Checkpoint name, or false to stop playback."}}}},
    {"name": "blender_look", "description": "Small picture of the 3D view, or of the last render. Use at milestones only.",
     "inputSchema": {**OBJ, "properties": {"what": {"type": "string", "enum": ["view", "render"]}, "size": {"type": "integer"}}},
     "annotations": {"readOnlyHint": True}},
]


def ask(cmd, args=None):
    try:
        s = json.loads(SESSION.read_text())
        with socket.create_connection(("127.0.0.1", int(s["port"])), timeout=5) as c:
            c.settimeout(130)
            c.sendall(json.dumps({"key": s["key"], "agent": AGENT, "cmd": cmd, "args": args or {}}).encode() + b"\n")
            data = b""
            while not data.endswith(b"\n"):
                part = c.recv(65536)
                if not part:
                    raise ConnectionError
                data += part
    except (OSError, ValueError, KeyError):
        raise RuntimeError("Blender is not connected. Call blender_open first.") from None
    r = json.loads(data)
    if not r["ok"]:
        raise RuntimeError(r["error"])
    return r["result"]


def call(name, a):
    if name == "blender_status":
        return ask("status")
    if name == "blender_open":
        try:
            return ask("status")
        except RuntimeError:
            pass
        subprocess.run(["powershell.exe", "-NoProfile", "-ExecutionPolicy", "RemoteSigned", "-File", str(HERE / "open-blender.ps1")],
                       check=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60)
        for _ in range(60):
            time.sleep(1)
            try:
                return ask("status")
            except RuntimeError:
                pass
        raise RuntimeError("Blender did not connect within a minute.")
    if name == "blender_run":
        r = ask("run", {"recipe": a.get("recipe"), "params": a.get("params")})
        end = time.time() + max(0, min(int(a.get("wait", 540)), 540))
        while time.time() < end and r["job"]["state"] == "running":
            time.sleep(1)
            r = ask("status")
        if r["job"]["state"] == "failed":
            raise RuntimeError(r["job"]["error"])
        return r
    if name == "blender_control":
        if a.get("action") == "release":
            return ask("release")
        return ask("control", {"action": a.get("action"), "value": a.get("value")})
    if name == "blender_look":
        if a.get("what") == "render":
            r = ask("status")["render"]
            if not r or r["state"] != "done":
                raise RuntimeError("No finished render.")
            return Path(r["file"])
        return Path(ask("look", {"size": a.get("size", 640)})["file"])
    raise RuntimeError("Unknown tool.")


def answer(m):
    method, p = m.get("method"), m.get("params") or {}
    if method == "initialize":
        return {"protocolVersion": p.get("protocolVersion", "2025-06-18"), "capabilities": {"tools": {}},
                "serverInfo": {"name": "studio-blender", "version": "1.0.0"},
                "instructions": "Live Blender. Prefer one blender_run of a recipe over many calls. Release the scene when finished."}
    if method == "ping":
        return {}
    if method == "tools/list":
        return {"tools": TOOLS}
    if method == "tools/call":
        try:
            out = call(p.get("name"), p.get("arguments") or {})
            if isinstance(out, Path):
                return {"content": [{"type": "image", "mimeType": "image/png", "data": base64.b64encode(out.read_bytes()).decode()}]}
            return {"content": [{"type": "text", "text": json.dumps(out, separators=(",", ":"))}]}
        except Exception as e:
            return {"content": [{"type": "text", "text": str(e)}], "isError": True}
    return None


def main():
    global AGENT
    who = sys.argv[sys.argv.index("--agent") + 1] if "--agent" in sys.argv[:-1] else ""
    if who not in ("claude", "codex"):
        sys.exit("Use --agent claude or --agent codex")
    AGENT = f"{who}:{secrets.token_hex(4)}"
    try:
        for line in sys.stdin.buffer:
            try:
                m = json.loads(line)
            except ValueError:
                continue
            if not isinstance(m, dict) or "id" not in m or "method" not in m:
                continue
            r = answer(m)
            out = {"jsonrpc": "2.0", "id": m["id"]}
            out.update({"result": r} if r is not None else {"error": {"code": -32601, "message": "Method not found"}})
            sys.stdout.buffer.write(json.dumps(out).encode() + b"\n")
            sys.stdout.buffer.flush()
    finally:
        try:
            ask("release")          # a closed session never keeps the scene locked
        except Exception:
            pass


if __name__ == "__main__":
    main()
