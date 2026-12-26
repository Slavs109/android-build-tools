# Game workflow

The single ordered path for making a game. Other studio documents say how to do each part; this one says what comes next and what blocks it. Where they differ on order or approval, follow this one.

| Stage | Exit question | Owner approves |
| --- | --- | --- |
| concept | Is this worth making, and what will it not include? | yes |
| prototype | Is the core loop fun with plain shapes? | no |
| vertical-slice | Does one short section look, sound and feel finished? | no |
| production | Is every agreed feature built to the slice's standard and tested? | no |
| polish | Does a new player find anything unfinished? | no |
| release | Is the published APK exactly the tested one, scoring 90 or more? | no |

The owner approves the design once. Captures and playable builds are still sent at the prototype and slice so the owner can redirect, but work does not wait. A person's playtest is used when available; when it is not, record "not available" in the playtest file. Games whose state file says `"version": 1` keep the earlier four approvals.

Exact evidence and score minimums are in [GAME_WORKFLOW.json](../templates/GAME_WORKFLOW.json).

## Rules that protect quality

- Fun is tested before art. A weak loop is changed or dropped at the prototype, when that is cheap.
- Content is not mass-produced until the slice is approved. It is the bar for everything after it.
- Cut features before lowering the bar.
- Scores are a reviewer's judgment against the reference targets, not measurements. Each needs its reason in the review file. The builder should not score its own work; if no independent reviewer exists, say so there.
- A person judges fun. Bots and tests find crashes and balance faults.
- After design approval, work continues without asking.
- A changed design, art style or core mechanic reopens that stage and all later ones.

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
