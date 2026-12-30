# Game workflow

The single ordered path for making a game. Other studio documents say how to do each part; this one says what comes next and what blocks it. Where they differ on order or approval, follow this one.

| Stage | Exit question | Owner approves |
| --- | --- | --- |
| concept | Is this worth making, and what will it not include? | yes |
| prototype | Is the core loop fun with plain shapes? | yes |
| vertical-slice | Does one short section look, sound and feel finished? | yes |
| production | Is every agreed feature built to the slice's standard and tested? | no |
| polish | Does a new player find anything unfinished? | no |
| release | Is the published APK exactly the tested one? | yes |

Exact evidence and score minimums are in [GAME_WORKFLOW.json](../templates/GAME_WORKFLOW.json).

## Rules that protect quality

- Fun is tested before art. A weak loop is changed or dropped at the prototype, when that is cheap.
- Content is not mass-produced until the slice is approved. It is the bar for everything after it.
- Cut features before lowering the bar.
- Scores are a reviewer's judgment against the reference targets, not measurements. Each needs its reason in the review file. The builder should not score its own work; if no independent reviewer exists, say so there.
- A person judges fun. Bots and tests find crashes and balance faults.
- Between approvals, work continues without asking.
- A changed design, art style or core mechanic reopens that stage and all later ones.

## Lean local execution (default for both Claude Code and Codex)

The goal is a finished game, not a larger studio. Use this section to resolve conflicting recommendations about orchestration, tool selection, parallelism and render frequency. It does not waive any required evidence, approval, licensing, security, signing or release gate.

### Minimal toolchain

- Use the existing project's engine; default to Godot for compatible new games. Use the installed engine/editor and command-line import, test, run and export directly. MCP is optional except where an established owner-visible workflow is specifically required. Do not migrate working projects merely to standardize the toolchain.
- One lead coding agent (Claude Code **or** Codex) owns the active task and checkout. Use the other for targeted, independent review or a documented handoff, not continuous duplicate implementation. Run specialist review roles sequentially unless independent, bounded work demonstrably benefits from parallel operation. Keep existing independent art/gameplay reviews and disclose unavailable reviewers.
- Use existing local Blender recipes, Python scripts, shared rigs and assets; use the established live Blender route when the owner is watching. Otherwise use local batch/headless processing where supported. Review one small, representative preview at a milestone; render at final quality only for approval, release evidence or a specific defect. Cache unchanged outputs keyed to their sources, settings and versions. Never substitute a concept render for actual gameplay.
- Use existing local Android build tools and a local emulator/device before cloud builds where practical; retain required CI and exact-artifact release verification. Do not run costly repeated builds on unrelated changes. Test the changed feature quickly first, then run full gates at stage/release boundaries.
- Ollama is an optional helper, not a requirement. Check `ollama list` and `ollama ps` on the development machine and use only an installed, genuinely local model proven against a small representative task. A cloud-tagged model is not local inference. Reserve local AI for bounded summaries, simple transformations and draft test cases; review the output. Keep design, difficult code, security, complex debugging and verification with the lead. If local hardware or model quality is insufficient, use deterministic scripts or the lead instead; no automatic paid/cloud fallback.
- Prefer existing scripts for formatting, asset validation, deterministic tests, build commands, log filtering, screenshot capture and reproducible comparisons. No new orchestration platform, agent swarm, dashboard, recurring review job or MCP server without an observed blocker, a small successful pilot and a clear net benefit. Do not remove working infrastructure or disable required checks just to reduce tool count.

### Asset and feature loop

1. Choose one player-facing outcome with acceptance criteria, an approved visual target and the smallest complete playable example. Inspect current game and reusable assets first.
2. Reuse engine-native systems and licensed existing assets. Build modular assets only for genuine gaps: shared skeleton and animation clips, reusable materials, interchangeable clothing/equipment and environment prop sets. Verify fit, deformation, animation and gameplay-camera appearance. Do not mass-generate unapproved variants or introduce assets tied unnecessarily to one character.
3. Implement in the engine, launch immediately, capture the relevant game screen and play the changed interaction. For art, approve one master in-engine before producing a batch. Fix the largest visible/gameplay defect first; recheck against the same scene and inputs.
4. Run cheap deterministic regression checks after each change. Record actual results, screenshot paths, open defects and next step in existing project state. At the established stage approval, collect the required actual gameplay evidence and ask the owner only for that stage's decision.
5. For production, repeat on one complete feature at a time. Run full release tests, installed signed APK verification and independent review before promotion. Do not silently reduce approved scope, substitute primitives for approved art, or call an installable prototype a finished game.

### First real local pilot

Use one existing, small game or approved test scene, not a newly invented studio service. First confirm the engine opens and runs, existing asset library imports, and local build/device tools are available. Capture a baseline of elapsed task time, number of AI sessions, preview render time, build time and defects (record token/cost data only when actually observable). Implement one representative feature using the loop above; capture gameplay, run a relevant regression and produce an internal APK when applicable. Compare the outcome and measured overhead with the baseline. Adopt further tooling only if it fixes a demonstrated problem; preserve working configurations and report what was not tested.

## Commands

Run from a checkout of this repository, pointing at the game:

```bash
W="python3 scripts/game-workflow.py --root /path/to/game"
$W init
$W status
$W evidence design GAME_DESIGN.md
$W approve "the owner's own words"
$W check
$W pass
$W reopen vertical-slice
$W require polish
```

`require` exits nonzero until that stage and all before it have passed, so a release job can use it. No caller workflow does so yet.

## Existing games

Run `init`, then pass each stage with evidence the game already has. Do not rebuild what works. A game without an approved vertical slice makes one from its current build before adding content.

## Limits

The tool checks that evidence files exist and are not empty, that scores meet the minimums and that approval text is recorded. It cannot tell whether the evidence is good or who typed the approval.
