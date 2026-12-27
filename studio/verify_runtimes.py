#!/usr/bin/env python3
"""Ask the real Claude Code and Codex programs what they load from this repository.

No account or model call is used: a throwaway home has no credentials, so both
stop after start-up. Needs `claude` and `codex` on PATH.
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path


def run(root):
    failures = []
    with tempfile.TemporaryDirectory() as home:
        codex_home = Path(home, "codex")
        codex_home.mkdir()
        (codex_home / "config.toml").write_text(f'[projects."{root}"]\ntrust_level = "trusted"\n')
        env = {"PATH": os.environ["PATH"], "HOME": home, "CODEX_HOME": str(codex_home)}

        def out(*cmd, cwd=root):
            done = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True,
                                  stdin=subprocess.DEVNULL, timeout=180)
            return done.stdout + done.stderr

        skills = sorted(p.parent.name for p in (root / ".claude/skills").glob("*/SKILL.md"))
        agents = sorted(p.stem for p in (root / ".claude/agents").glob("*.md"))

        doctor = out("codex", "doctor", "--all")
        if "agent role definition" in doctor or "Codex Doctor" not in doctor:
            failures.append("codex: an agent file was rejected, or doctor did not run")
        # Canary: a broken agent must be reported, or the check above proves nothing.
        canary = Path(home, "canary")
        (canary / ".codex/agents").mkdir(parents=True)
        (canary / ".codex/agents/broken.toml").write_text('name = "broken"\nbogus = 1\n')
        subprocess.run(["git", "init", "-q", str(canary)], check=True)
        with (codex_home / "config.toml").open("a") as config:
            config.write(f'[projects."{canary}"]\ntrust_level = "trusted"\n')
        if "agent role definition" not in out("codex", "doctor", "--all", cwd=canary):
            failures.append("codex: doctor no longer reports malformed agents")
        prompt = out("codex", "debug", "prompt-input", "hi")
        agents_md = (root / "AGENTS.md").read_text().strip().splitlines()[-1][-60:]
        if json.dumps(agents_md)[1:-1] not in prompt:
            failures.append("codex: the end of AGENTS.md is not in context")
        failures += [f"codex: skill not loaded: {s}" for s in skills if s not in prompt]
        servers = out("codex", "mcp", "list")
        configured = json.loads((root / ".mcp.json").read_text())["mcpServers"]
        failures += [f"codex: MCP server not listed: {m}" for m in configured if m not in servers]

        init = {}
        for line in out("claude", "-p", "hi", "--output-format", "stream-json", "--verbose").splitlines():
            if line.startswith("{") and json.loads(line).get("subtype") == "init":
                init = json.loads(line)
        failures += [f"claude: agent not loaded: {a}" for a in agents if a not in init.get("agents", [])]
        failures += [f"claude: skill not loaded: {s}" for s in skills if s not in init.get("skills", [])]
        listed = {m["name"] for m in init.get("mcp_servers", [])}
        failures += [f"claude: MCP server not listed: {m}" for m in configured if m not in listed]
    print(f"checked {len(agents)} agents, {len(skills)} skills, {len(configured)} MCP servers")
    return failures


if __name__ == "__main__":
    found = run(Path(__file__).resolve().parent.parent)
    print("\n".join(found) or "both runtimes load everything")
    sys.exit(1 if found else 0)
