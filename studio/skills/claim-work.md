---
name: claim-work
description: Claim files before editing so Claude and Codex do not collide. Use before changing a shared game repository.
---
# Claim work

1. `git pull`, then `python3 studio/tasks.py --root <game> list`.
2. `... claim <id> --agent <claude|codex>:<role> --paths <dirs> --accept "<test>"`. Commit and push the board first.
3. Work on a branch named `claude/<id>` or `codex/<id>`, in its own worktree when agents run in parallel.
4. On failure: `attempt <id> --agent ... --note "<what was tried>"`.
5. When the acceptance test passes: `done <id>`; if abandoning: `release <id>`. Update PROJECT_STATE.md.
