# Studio quality maturity: release passports, baselines and repair ledger

This is the next adoption layer for both Claude and Codex. Use evidence before opinion; preserve all current quality gates and approved game scope. Existing build-review collection remains automatic. The new validator is an executable pre-release tool, not an automatic release approval or a rewrite of legacy production workflows.

## 1. Exact-build release passport
Use templates/STUDIO_RELEASE_PASSPORT.json for every production candidate. After real testing and actual visual/playability review, the reviewer records exact repository, branch, source SHA, Actions run and attempt, APK name, byte count, SHA-256 and actual production certificate fingerprint. Record each gate's evidence reference and source identity; reject missing/unknown/skipped gates, preview signing, certificate mismatch, stale run evidence and unresolved P0/P1 or release-blocking findings. A trusted reviewer must independently verify actual signing (apksigner), checksums, download, review claims, and test results. The passport validator cannot authenticate claimed reviewer identity or validate referenced external evidence, and cannot replace a trusted independent approval. Template values are deliberately unknown.

Run against the exact downloaded candidate, with expected source identity from a separately verified CI run (not copied blindly from the passport):
```bash
python3 scripts/studio-release-quality.py validate /path/to/passport.json /path/to/exact.apk \
  --repository OWNER/REPO --commit FULL_40_HEX_SHA --run RUN_ID --attempt ATTEMPT
```
A nonzero exit blocks candidate promotion. A zero exit means structure/hash checks only, not production certification. Recheck the same hash after release download. No rebuilding approved bytes or bypassing test deferral rules. For companion app bundles or multiple APK variants require a passport per delivered artifact. Web/desktop builds use their applicable evidence gates and equivalent exact artifact hash records; this APK validator does not apply to them.

**Rollout:** enforce the passport as an agent-driven release-preparation policy immediately. Pilot the validator on the next real candidate before adding fail-closed hooks to existing publication workflows. Do not silently update pinned production workflows, release new versions, or claim a gate is already installed across every game. Legacy CI publishes in some cases before post-build review; migrate those callers to a separate candidate build/review/promotion flow only after testing an exact-byte promotion prototype and confirming branch/release compatibility. A fully automated gate also needs a trusted review-attestation mechanism separate from self-authored JSON.

## 2. Golden build baselines and regression budgets
Archive a verified candidate's source/attempt, evidence references, stable camera and scenes, replayable seed/input, device/OS, renderer, graphics quality, engine version, build variant and measurement method. Compare equivalent runs, never an emulator against physical thermal/battery performance. Use templates/STUDIO_MEASUREMENT.json and:
```bash
python3 scripts/studio-release-quality.py compare /path/to/baseline.json /path/to/candidate.json
```
Default review leads: APK size +5%, startup +10%, p95 frame time +10%, peak RAM +10%, FPS -10%. These are review thresholds, not mandatory budgets or evidence of degradation by themselves. Use project-defined limits and normal measurement variability. Missing or incompatible measurements are unknown. Reproduce with controlled conditions and inspect actual screenshots/videos, including animation, game feel, UI and art. Preserve original approved designs; no copying protected game assets.

## 3. Reproducible quality scenarios
Maintain small golden scenes and deterministic runs by feature: Tiny Kingdom citizen movement, farming, construction, lifecycle and save/reload; Wizard Chess rule legality, spell and effect cleanup, camera and campaign persistence; Puzzle Arcade puzzle validation, touch and arcade progression. Include accessibility, slow devices, offline and interruption scenarios. Record actual scene/camera, input sequence/seed, expected behavior, frame/performance evidence and test result. A screenshot filename alone is never visual certification. Add regression coverage for confirmed bugs.

## 4. Durable repair ledger and handoffs
Use templates/STUDIO_REPAIR_LEDGER.md or existing equivalent PROJECT_STATE.md. Deduplicate verified defects by repository, subsystem, reproducible scenario and normalized defect description:
```bash
python3 scripts/studio-release-quality.py fingerprint OWNER/REPO subsystem scenario "confirmed defect"
```
Before claiming a task, check current branch head, open matching issue/PR, owner and last attempt; coordinate one implementation owner at a time and record second-provider independent review or fallback. Never overwrite concurrent agent work. Attach exact run/commit, evidence, root cause/hypotheses, attempts, repair commit, regression coverage and retest. Record meaningful new errors emitted by otherwise successful jobs. Escalate after three unsuccessful attempts to materially different strategies; do not bypass mandatory gates. Close only with verification (or documented false positive); keep blockers visible. Fingerprint is a deduplication aid, not a distributed locking service.

## 5. Resource, asset and cost controls
Keep measured APK size/RAM/frame/thermal budgets per target device and game; use low-end fallbacks and verified asset compression. Reuse studio-native modules and rights-cleared assets before adding dependencies; keep source provenance and exact license. Track signing key recovery only in authorized secure storage. Require explicit authorization for external hosted AI, costs, API keys or services. Preserve opt-in status for hosted Claude/Codex jobs. Prefer local tests, existing libraries and deterministic automation; avoid duplicate tools and unnecessary public versions.

## 6. Verification status
The shared standard-library tool, templates, unit tests and role instructions are implemented. Tests exercise synthetic fixture pass/fail behavior including altered bytes, stale evidence, missing gates, signing mismatch, unknown comparison and stable defect fingerprints. These fixtures are not actual APK certification. No game workflow, signing credential, provider service, emulator build, visual approval or public release is changed by this layer. Before promoting a real APK use the validator and genuine independent evidence.
