#!/usr/bin/env python3
"""Create a new Godot game repository wired to the studio."""
import argparse
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

AGENTS = """# {name}

Follow the studio standard in https://github.com/Slavs109/android-build-tools (AGENTS.md there).
- Stages: `game-workflow.json`, driven by the `make-game` skill.
- Claim paths before editing: `python3 studio/tasks.py claim ...`.
- Releases need `studio/score.py` at 90 or more with no open critical defect.
"""


def create(target, name):
    if target.exists() and any(target.iterdir()):
        sys.exit(f"{target} is not empty")
    shutil.copytree(ROOT / "game-templates/godot-starter", target, dirs_exist_ok=True)
    project = target / "project.godot"
    project.write_text(project.read_text().replace("Studio Starter", name.replace('"', "'")))
    for folder in (".claude/agents", ".codex/agents", ".claude/skills", ".agents/skills", ".githooks"):
        shutil.copytree(ROOT / folder, target / folder)
    (target / "studio").mkdir()
    for tool in ("tasks.py", "score.py", "perf_gate.py", "assets.py"):
        shutil.copy(ROOT / "studio" / tool, target / "studio" / tool)
    shutil.copy(ROOT / "templates/claude/.mcp.json", target / ".mcp.json")
    shutil.copy(ROOT / "templates/codex/config.toml", target / ".codex/config.toml")
    shutil.copy(ROOT / ".claude/settings.json", target / ".claude/settings.json")
    shutil.copy(ROOT / "templates/GAME_DESIGN.md", target / "GAME_DESIGN.md")
    shutil.copy(ROOT / "templates/PROJECT_STATE.md", target / "PROJECT_STATE.md")
    (target / "AGENTS.md").write_text(AGENTS.format(name=name))
    (target / "CLAUDE.md").write_text("@AGENTS.md\n")
    (target / ".gitignore").write_text(".godot/\n*.jks\n*.keystore\nstudio-tasks.json.lock\n__pycache__/\n")
    subprocess.run([sys.executable, ROOT / "scripts/game-workflow.py", "--root", target, "init"], check=True)
    subprocess.run(["git", "init", "-q", "-b", "main", str(target)], check=True)
    subprocess.run(["git", "-C", str(target), "config", "core.hooksPath", ".githooks"], check=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("target", type=Path)
    p.add_argument("--name", required=True)
    a = p.parse_args()
    create(a.target, a.name)
    print(f"created {a.target}")
