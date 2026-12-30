"""Generate portable studio adapters; no network or external dependencies."""
import argparse
import json
from pathlib import Path

REGISTRY = Path(__file__).with_name("registry.json")
MARKER = "<!-- studio-runtime managed -->"

def render(reg):
    files = {}
    for name, instruction in reg["skills"].items():
        body = f"---\nname: {name}\ndescription: {json.dumps(instruction)}\n---\n{MARKER}\nRead AGENTS.md and CLAUDE.md when present. Follow approved scope.\n\n{instruction}\nRecord evidence and checkpoint. Escalate genuine blockers only.\n"
        for root in (".agents/skills", ".claude/skills"):
            files[f"{root}/{name}/SKILL.md"] = body
    for role in reg["roles"]:
        instruction = f"Act as the {role.replace('-', ' ')} specialist. Read shared standards and approved design. Perform only relevant authorized work, record evidence and hand off findings. Never claim unverified results."
        files[f".claude/agents/{role}.md"] = f"---\nname: {role}\ndescription: {json.dumps(instruction)}\n---\n{MARKER}\n{instruction}\n"
        files[f".codex/agents/{role}.toml"] = f"name = {json.dumps(role)}\ndescription = {json.dumps(instruction)}\ndeveloper_instructions = {json.dumps(instruction)}\n# studio-runtime managed\n"
    return files

def sync(root, files, mode):
    changes = []
    for rel, body in files.items():
        p = root / rel
        if not p.resolve().is_relative_to(root.resolve()):
            raise ValueError(f"Unsafe path: {rel}")
        old = p.read_text() if p.exists() else None
        if old == body:
            continue
        if old is not None and MARKER not in old and "# studio-runtime managed" not in old:
            raise ValueError(f"Refusing unmanaged file: {rel}")
        changes.append((p, body))
    if mode == "apply":
        for p, body in changes:
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(body)
    print(f"{mode}: {len(changes)} changes; {len(files)} expected files")
    return 1 if mode == "check" and changes else 0

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["plan", "apply", "check"])
    parser.add_argument("--target", type=Path, required=True)
    args = parser.parse_args()
    return sync(args.target, render(json.loads(REGISTRY.read_text())), args.mode)

if __name__ == "__main__":
    raise SystemExit(main())
