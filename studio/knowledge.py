#!/usr/bin/env python3
"""Studio memory: search before building, record what worked and what failed.

  knowledge.py search android save        lessons and modules, best match first
  knowledge.py check godot                preventive checks for a topic
  knowledge.py add entry.json             validate and append one entry
"""
import argparse, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KINDS = {"success", "failure", "lesson", "resource"}
STATUS = {"verified", "observed", "unverified"}
SECRET = re.compile(r"(gh[pousr]_[A-Za-z0-9]{20,}|sk-[A-Za-z0-9_-]{20,}|AKIA[0-9A-Z]{16}|-----BEGIN [A-Z ]*PRIVATE KEY)")


def problems(entry, known_ids=()):
    out = [f"missing {k}" for k in ("id", "kind", "title", "tags", "status", "source", "solution") if not entry.get(k)]
    if entry.get("kind") not in KINDS:
        out.append("kind must be one of " + ", ".join(sorted(KINDS)))
    if entry.get("status") not in STATUS:
        out.append("status must be one of " + ", ".join(sorted(STATUS)))
    if entry.get("kind") == "failure" and not entry.get("symptoms"):
        out.append("a failure needs symptoms")
    if entry.get("status") == "verified" and not entry.get("check"):
        out.append("verified needs the check that proved it")
    if entry.get("id") in known_ids:
        out.append("duplicate id")
    if SECRET.search(json.dumps(entry)):
        out.append("looks like a credential")
    return out


def corpus(root):
    path = root / "game-knowledge/entries.json"
    entries = json.loads(path.read_text()) if path.is_file() else []
    for manifest in sorted(root.glob("game-core/**/module.json")):
        m = json.loads(manifest.read_text())
        entries.append({"id": "module:" + m["name"], "kind": "module", "title": m["name"],
                        "tags": [m["name"], str(manifest.parent.relative_to(root))],
                        "solution": json.dumps(m.get("interface", "")), "status": "see tests",
                        "source": str(manifest.relative_to(root))})
    return entries


def search(entries, words, limit=5):
    words = [w.lower() for w in words]

    def score(e):
        tags, title, body = " ".join(e["tags"]).lower(), e["title"].lower(), json.dumps(e).lower()
        return sum(3 * (w in tags) + 2 * (w in title) + (w in body) for w in words)

    ranked = sorted((e for e in entries if score(e)), key=lambda e: (-score(e), e["id"]))
    return ranked[:limit]


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--root", type=Path, default=ROOT)
    sub = p.add_subparsers(dest="command", required=True)
    for name in ("search", "check"):
        sub.add_parser(name).add_argument("words", nargs="+")
    sub.add_parser("add").add_argument("file", type=Path)
    a = p.parse_args(argv)
    path = a.root / "game-knowledge/entries.json"
    if a.command == "add":
        entry = json.loads(a.file.read_text())
        existing = json.loads(path.read_text()) if path.is_file() else []
        bad = problems(entry, {e["id"] for e in existing})
        if bad:
            print("\n".join(bad))
            return 1
        path.write_text(json.dumps(existing + [entry], indent=1) + "\n")
        return 0
    found = search(corpus(a.root), a.words)
    if a.command == "check":
        found = [e for e in found if e.get("prevent")]
    for e in found:
        print(f"[{e['status']}] {e['id']}: {e['title']}\n  {e.get('prevent') if a.command == 'check' else e['solution']}\n  source: {e['source']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
