# Hollowmere audio mix and accessibility review (production batch)

Canonical private source: Slavs109/Hollowmere, main, commit `c5db79dafffea89e853321c45e11d765b25b8b59`. Immutable authorized references (access controlled by project repository):
- [Original audio source](https://github.com/Slavs109/Hollowmere/blob/c5db79dafffea89e853321c45e11d765b25b8b59/fx/sfx.gd)
- [Headless mix regression](https://github.com/Slavs109/Hollowmere/blob/c5db79dafffea89e853321c45e11d765b25b8b59/tests/audio_mix_test.gd)
- [Independent discipline assessment and manual acceptance](https://github.com/Slavs109/Hollowmere/blob/c5db79dafffea89e853321c45e11d765b25b8b59/docs/PROFESSIONAL_AUDIO_ACCESSIBILITY_REVIEW.md)

Version: RC1-based improvement batch, Godot 4.8, original studio procedural audio method, mono 16-bit PCM at 22,050 Hz. Ownership: Slavs109's existing Hollowmere project and newly authored studio code; no external clips or soundtrack redistribution, no new third-party dependency, no license grant implied. Private project-specific code remains in canonical repository rather than being copied into a potentially more broadly accessible registry. Existing authored musical beds retained.

Reusable design: eight fixed voices with two critical reserves, rank/age eviction, aggregate nominal headroom cap, music duck/release, stable seed per cue, separate pitch RNG, waveform loop seam correction; distinct original footsteps/swing/contact/dodge/heal effects. Regression tests cover cue selection, peak-budget math, monotonic PCM cache, deterministic generation, loop bounds, mute/category independence and teardown. Actual on-device audio, physical loudness, latency and accessibility tests are **pending**, and no production release or 90/100 rating is claimed. The exact candidate must pass the shared Android release and signing gates. Claude/Codex both use the same immutable source and same tests.

### Follow-up actual audio validation

Canonical follow-up main commit `9fde2bdc3470313d3845144395bd5664435d46b1`:
- [Peak-weighted mixer source](https://github.com/Slavs109/Hollowmere/blob/9fde2bdc3470313d3845144395bd5664435d46b1/fx/sfx.gd)
- [Peak-weighted policy/PCM regression](https://github.com/Slavs109/Hollowmere/blob/9fde2bdc3470313d3845144395bd5664435d46b1/tests/audio_mix_test.gd)
- [Actual engine mixer capture probe](https://github.com/Slavs109/Hollowmere/blob/9fde2bdc3470313d3845144395bd5664435d46b1/tests/audio_runtime_mix_test.gd)
- [Updated evidence and manual acceptance](https://github.com/Slavs109/Hollowmere/blob/9fde2bdc3470313d3845144395bd5664435d46b1/docs/PROFESSIONAL_AUDIO_ACCESSIBILITY_REVIEW.md)

Godot 4.8 isolated local tests: 342/0 policy and waveform assertions; actual in-engine Dummy mix capture 1/0, two captures peak 2,712 and 5,734/32767 (nonzero, no clipping, timing varies). Compared RC1 PCM bytes 1,293,008→1,341,074 (+3.7%) across 16→20 clips. Physical device playback and exact candidate Android QA still required. Preserve evidence and existing shared quality gates.
