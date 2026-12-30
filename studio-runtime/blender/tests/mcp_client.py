"""Talk to Studio Live exactly as an agent does: python mcp_client.py claude|codex TOOL ['{json}'] ..."""
import base64, json, subprocess, sys
from pathlib import Path
p = subprocess.Popen([sys.executable, str(Path(__file__).parents[1] / "mcp_server.py"), "--agent", sys.argv[1]], stdin=subprocess.PIPE, stdout=subprocess.PIPE)


def rpc(i, method, params=None):
    p.stdin.write(json.dumps({"jsonrpc": "2.0", "id": i, "method": method, "params": params or {}}).encode() + b"\n")
    p.stdin.flush()
    return json.loads(p.stdout.readline())["result"]


print(rpc(0, "initialize", {"protocolVersion": "2025-06-18"})["serverInfo"], [t["name"] for t in rpc(1, "tools/list")["tools"]])
rest, i = sys.argv[2:], 2
while rest:
    tool = rest.pop(0)
    args = json.loads(rest.pop(0)) if rest and rest[0].startswith("{") else {}
    r = rpc(i, "tools/call", {"name": tool, "arguments": args}); i += 1
    c = r["content"][0]
    if c["type"] == "image":
        Path("look.png").write_bytes(base64.b64decode(c["data"])); print(tool, "-> look.png")
    else:
        print(tool, "ERROR" if r.get("isError") else "ok", c["text"])
p.stdin.close(); p.wait(20)
