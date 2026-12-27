# Studio guide

How to use the executable parts. Policy stays in AGENTS.md; game stages in [game-workflow.md](game-workflow.md).

| Need | Command |
| --- | --- |
| New game repository | `python3 studio/new_game.py ../my-game --name "My Game"` |
| Claim files before editing | `python3 studio/tasks.py --root GAME claim ID --agent claude:role --paths src/ui --accept "..."` |
| Change or add an agent or skill | edit `studio/roles.json` or `studio/skills/`, then `python3 studio/gen_agents.py` |
| Score a build | `python3 studio/score.py scorecard.json --root GAME` |
| Check budgets and permissions | `python3 studio/perf_gate.py emulator-diagnostics budgets.json` |
| Check and index art | `python3 studio/assets.py ASSETS --out report` |
| Status page | `python3 studio/dashboard.py --status hub/status.json` |

Budgets file: any of `max_launch_ms`, `max_pss_mb`, `max_frame_p95_ms`, `max_janky_percent`, `allowed_permissions`.

## Claude Code and Codex together
Both read AGENTS.md and get the same generated agents and skills. Each works on its own branch (`claude/...`, `codex/...`) with claimed paths, and `main` changes by pull request. The claim board is advisory: it protects only agents that use it. The git hooks need `git config core.hooksPath .githooks` once per clone (Claude Code does this at session start; for Codex run it by hand).

## Shared systems
Built and tested: save/load (`game-templates/godot-starter/save_store.gd`), chess rules and AI, VFX budget. Everything else is built when a game first needs it, after checking the candidates in `resources/`. Art lives in [Sprite-studio](https://github.com/Slavs109/Sprite-studio).

## Outside tools, checked 2026-12-26
| Tool | Status | Licence or terms |
| --- | --- | --- |
| Godot 4.8 | default engine, used by CI | MIT |
| godot-mcp 0.1.1 | configured; started and listed 14 tools | MIT |
| mobile-mcp 1.0.24 | configured; started and listed 37 tools | Apache-2.0 |
| context7 4.9.20 | configured; started and listed 2 tools | MIT |
| blender-mcp 2.0.0 | opt-in (`templates/claude/blender.mcp.json`); started. Runs arbitrary Python in Blender and has telemetry that grants rights to prompts and captures; disabled by setting, not verified by inspecting traffic. Third party, not made by Blender | MIT |
| Poly Haven, Kenney, Quaternius | asset sources | CC0 |
| OpenGameArt | asset source; check every item | varies |
| Mixamo | animations inside a game only; do not put raw files in these public repositories | Adobe terms |
| Krita 5.3, Material Maker 1.6, Audacity | desktop apps for a person's machine, not installed | open source |
| RenderDoc, Blender app | not installed | open source |
| MotionBricks | evaluate only, see [notes](motionbricks-and-claude-game-studios.md) | mixed |
| Maestro, Android SDK, GitHub Actions | used by `android-apk.yml` | |

## Not verified or not built
- No APK has been exported from the Godot starter. `android-apk.yml` builds Gradle projects; a Godot export job is still needed.
- No Codex session has loaded these files. Formats follow the Codex documentation.
- Frame pacing for game engines, long-duration stability, screenshot comparison and physical device tests are not automated.
- Nothing edits code unattended. The daily hub workflow only reports failures.
