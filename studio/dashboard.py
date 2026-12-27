#!/usr/bin/env python3
"""Build a studio status page from what can actually be measured. Unknown stays unknown."""
import argparse
import datetime
import html
import json
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOOLS = ["git", "gh", "python3", "node", "java", "gradle", "godot", "blender", "adb", "apksigner",
         "ffmpeg", "maestro", "krita", "audacity", "renderdoccmd"]


def collect(status=None):
    roles = json.loads((ROOT / "studio/roles.json").read_text())["roles"]
    return {
        "generated": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="minutes"),
        "host_tools": {t: bool(shutil.which(t)) for t in TOOLS},
        "agents": {"claude": len(list((ROOT / ".claude/agents").glob("*.md"))),
                   "codex": len(list((ROOT / ".codex/agents").glob("*.toml"))), "generated_roles": len(roles)},
        "skills": sorted(p.parent.name for p in (ROOT / ".claude/skills").glob("*/SKILL.md")),
        "capabilities": json.loads((ROOT / "studio/capabilities.json").read_text()),
        "projects": json.loads(status.read_text()) if status and status.exists() else [],
        "commit": subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--short", "HEAD"],
                                 capture_output=True, text=True).stdout.strip(),
    }


def table(head, rows):
    cell = lambda tag, row: "".join(f"<{tag}>{html.escape(str(v))}</{tag}>" for v in row)
    return f"<table><tr>{cell('th', head)}</tr>" + "".join(f"<tr>{cell('td', r)}</tr>" for r in rows) + "</table>"


def render(d):
    projects = [(p.get("name"), p.get("build", "unknown"), p.get("release", "unknown"),
                 p.get("score", "not scored")) for p in d["projects"]]
    return ('<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width">'
            '<title>Studio dashboard</title><style>body{font:15px system-ui;margin:16px}table{border-collapse:'
            'collapse;width:100%}td,th{border-bottom:1px solid #8886;padding:6px;text-align:left}'
            ':root{color-scheme:light dark}</style>'
            f"<h1>Studio dashboard</h1><p>Snapshot {html.escape(d['generated'])}, commit {html.escape(d['commit'])}</p>"
            f"<p>Agents: {d['agents']['claude']} Claude, {d['agents']['codex']} Codex. "
            f"Skills: {html.escape(', '.join(d['skills']))}</p>"
            "<h2>Capabilities</h2>" + table(("Capability", "State", "Note"), d["capabilities"]) +
            "<h2>Projects and quality</h2>" + (table(("Project", "Latest workflow", "APK release", "Quality score"), projects)
                                               if projects else "<p>No project data in this snapshot.</p>")
            + "<h2>Tools on the machine that built this page</h2>"
            + table(("Tool", "Status"), [(k, "present" if v else "missing") for k, v in d["host_tools"].items()]))


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--status", type=Path, help="status.json from scripts/developer-hub.py")
    p.add_argument("--out", type=Path, default=Path("hub"))
    a = p.parse_args(argv)
    data = collect(a.status)
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "studio.json").write_text(json.dumps(data, indent=2))
    (a.out / "studio.html").write_text(render(data))


if __name__ == "__main__":
    main()
