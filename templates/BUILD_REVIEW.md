# Build review — [project / version]
- Repo / branch / exact commit:
- CI run / APK artifact / checksum:
- Baseline run / device / engine / graphics settings:
- Review roles actually executed (independent or sequential):
- Known limitations / missing evidence:

## Evidence matrix
| Gate/area | Observed result (pass/fail/unknown/not applicable) | Exact evidence / run / file / timestamp |
|---|---|---|
| Build, lint, unit, export | Unknown | |
| Signing, install/update, checksum | Unknown | |
| Emulator and game-specific regression | Unknown | |
| Gameplay and visual inspection | Unknown | |
| Performance, size, memory | Unknown | |
| Security / accessibility / persistence | Unknown | |

## Prioritized findings
| ID / P0–P3 | Observed defect or proposed improvement | Evidence / repro | Concrete fix | Impact / effort / risk | Acceptance test | Status / commit / retest |
|---|---|---|---|---|---|---|

## Compared against baseline
Record equivalent captures and actual measured FPS/frame-time, RAM, startup, APK size, device and scene settings where available. Missing measurements remain unknown.

## Next actions
- Fix and retest confirmed in-scope issues.
- Batch compatible improvements; separate unapproved proposals.
- Record release verdict with unresolved blockers and evidence. No production claim if required tests or reviews are unknown.
