#!/usr/bin/env python3
"""Task board that stops two agents editing the same paths.

The board is studio-tasks.json in the game repository. A file lock serialises
agents on one machine. Across machines, commit and push the claim before
working: if the push is rejected, pull and claim again.
"""
import argparse
import contextlib
import fcntl
import json
import sys
import time
from pathlib import Path

BOARD = "studio-tasks.json"


def prefix(path):
    """Directory or file a claim covers. Globs are cut at the first wildcard."""
    cut = path.split("*")[0].strip("/")
    if "*" in path and not path.split("*")[0].endswith("/"):
        cut = cut.rpartition("/")[0]
    return cut.removeprefix("./")


def overlap(a, b):
    a, b = prefix(a), prefix(b)
    return not a or not b or a == b or a.startswith(b + "/") or b.startswith(a + "/")


@contextlib.contextmanager
def board(root):
    with open(root / (BOARD + ".lock"), "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        path = root / BOARD
        data = json.loads(path.read_text()) if path.exists() else {"tasks": {}}
        yield data
        path.write_text(json.dumps(data, indent=2) + "\n")


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--root", type=Path, default=Path("."))
    sub = p.add_subparsers(dest="cmd", required=True)
    add = sub.add_parser("claim")
    add.add_argument("id")
    add.add_argument("--agent", required=True, help="e.g. claude:gameplay-programmer")
    add.add_argument("--paths", nargs="+", required=True)
    add.add_argument("--accept", required=True, help="how we know it is done")
    for name in ("done", "release", "attempt"):
        cmd = sub.add_parser(name)
        cmd.add_argument("id")
        cmd.add_argument("--agent", required=True)
        cmd.add_argument("--note", required=name != "release", default="")
    sub.add_parser("list")
    a = p.parse_args(argv)
    with board(a.root) as data:
        tasks = data["tasks"]
        if a.cmd == "list":
            for key, t in tasks.items():
                print(f"{t['status']:8} {key}  {t['agent']}  {' '.join(t['paths'])}")
            return 0
        task = tasks.get(a.id)
        if a.cmd == "claim":
            if task and task["status"] == "claimed" and task["agent"] != a.agent:
                print(f"{a.id} is held by {task['agent']}")
                return 1
            for key, other in tasks.items():
                if key != a.id and other["status"] == "claimed" and any(
                        overlap(x, y) for x in a.paths for y in other["paths"]):
                    print(f"paths overlap task {key} held by {other['agent']}")
                    return 1
            tasks[a.id] = {"status": "claimed", "agent": a.agent, "paths": a.paths, "accept": a.accept,
                           "attempts": (task or {}).get("attempts", []), "claimed": int(time.time())}
            return 0
        if not task or task["agent"] != a.agent or task["status"] != "claimed":
            print(f"{a.id} is not claimed by {a.agent}")
            return 1
        if a.cmd == "attempt":
            task["attempts"].append(a.note)
            if len(task["attempts"]) >= 3:
                print("three failed attempts: use a materially different diagnostic strategy "
                      "or hand off to the other assistant")
        else:
            task["status"] = "done" if a.cmd == "done" else "released"
            task["note"] = a.note
        return 0


if __name__ == "__main__":
    sys.exit(main())
