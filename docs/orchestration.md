# Orchestration

Task board, dependency order, independent verification and a merge queue. Standard library only.

## Task lifecycle
`planned` -> `claimed` -> `done` (implemented) -> `verified`. Also `released` and `blocked`.

| Rule | Detail |
| --- | --- |
| Dependencies | A claim is refused until every dependency is `verified`; `done` is not enough |
| Attempts | 3 by default (`--max-attempts`); failed `attempt` or failed `verify` counts; at the limit the task is `blocked` |
| Unblock | Needs a note with the new approach; history is kept |
| Verification | The verifier's name must differ from every agent that claimed the task |
| Usage | Record only tokens and seconds the tool actually reported; otherwise the dashboard shows `unknown` |

```sh
T="python3 studio/tasks.py --root GAME"
$T add hud --files src/ui --accept "HUD tests pass" --objective "Show health" --depends save
$T claim hud --agent claude:ui            # --paths/--accept default to the record
$T note hud --agent claude:ui --decision "..." --test "..." --limitation "..." --blocker "..." --next "..."
$T attempt hud --agent claude:ui --note "what failed"
$T done hud --agent claude:ui --note "what changed" --test "command and result"
$T verify hud --agent codex:qa --result pass --note "what was run"
$T usage hud --agent claude:ui --tokens N --seconds S
$T handoff hud --to codex                 # prints a prompt to paste into the other tool
$T graph                                  # Mermaid dependency graph
python3 studio/dashboard.py --tasks GAME
python3 studio/merge_queue.py --repo INTEGRATION_WORKTREE --test "python3 -m unittest discover -s tests" claude/hud codex/audio
```

Agent names are self-declared, so verification separates roles but does not prove who ran. The board is advisory and local; across machines, commit and push claims.

## Merge queue
Run it in a clean worktree on an integration branch. It merges with `--no-ff` one branch at a time and runs the test command after each. On conflict, failure or timeout it restores the previous commit and moves on. It refuses `main`, `master`, the remote's default branch, a detached HEAD and a dirty tree, and never pushes. Exit status: 0 all merged, 1 some rejected, 2 refused.

After each test run it resets tracked files and removes new untracked (not ignored) files, so do not edit that worktree while it runs. The test command is run by the shell with your permissions; only queue branches whose code you are willing to execute.

## No direct Claude-to-Codex channel
Claude Code and Codex cannot message each other from this tooling, and no session here has consulted the other. `handoff` prints a prompt; a person pastes it into the other tool and brings the result back, or both read the same committed board.

## Reused versus built (checked 2026-12-26)
| Existing | What it offers | Decision |
| --- | --- | --- |
| [Claude Code subagents](https://code.claude.com/docs/en/sub-agents), [worktrees](https://code.claude.com/docs/en/worktrees) | Delegated workers, `isolation: worktree` | Reuse for running and isolating agents; not rebuilt |
| [Claude Code agent teams](https://code.claude.com/docs/en/agents) | Shared task list and messaging; experimental, off by default, Claude only | Not relied on |
| [Codex subagents](https://learn.chatgpt.com/docs/agent-configuration/subagents) | Parallel agents whose results return to the main thread | Reuse inside Codex; does not reach Claude |
| [obra/superpowers](https://github.com/obra/superpowers) (MIT) | Plan, worktree, fresh subagent per task, review; installs in both tools | Candidate for in-session method; not installed. Ideas taken: per-task brief, separate review |
| [snarktank/ralph](https://github.com/snarktank/ralph) (MIT) | Fresh-context loop over `prd.json`, iteration cap; Amp or Claude Code | Not installed: no Codex option in its documented tools. Ideas taken: bounded attempts, state on disk |

Built here: one board both tools can read with a plain command, dependency and verifier rules, a handoff prompt, and a test-gated local merge queue. None of the above provides these across both tools with no install. Nothing in this folder starts agents or runs unattended.

Only the documentation and READMEs above were reviewed; neither framework was installed or run.
