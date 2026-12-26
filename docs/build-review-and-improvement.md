# Build review and continuous improvement

## Candidate review resources
Checked 2026-12-26: upstream existence, non-archived status, repository description, license metadata and default branch review commit for 15 resources. Exact licenses, separate rules/assets, dependency licenses, costs, security and runtime compatibility need verification before pinning/installation. These are candidate resources, not approved dependencies or services. Existing Maestro, GUT/GdUnit4, APK quality gates and shared performance tools remain in place.

| Repository (review snapshot) | Priority | Initial license metadata | Application |
|---|---|---|---|
| [PR-Agent](https://github.com/The-PR-Agent/pr-agent) ([snapshot](https://github.com/The-PR-Agent/pr-agent/tree/7d2f080b63e2cd0d8f783491baac9e6b89b834e2)) | P1 | MIT | AI PR diff reviewer; use reviewed local/existing model configuration, sanitize code, verify model costs and provider data terms. Suggestions require validation, never auto-merge. |
| [Reviewdog](https://github.com/reviewdog/reviewdog) ([snapshot](https://github.com/reviewdog/reviewdog/tree/a10db3fbdf37b6035011e757df4fb6517e76ba1c)) | P1 | MIT | Attach lint and static-analysis findings to changed lines; keep standard reports and enforce real failing gates. |
| [Danger JS](https://github.com/danger/danger-js) ([snapshot](https://github.com/danger/danger-js/tree/d68632c882461112ab07f8b95878c46b6dea0a4d)) | P2 | MIT | Deterministic PR checks: changelog, test evidence, size reports and required files; no autonomous AI. |
| [Semgrep](https://github.com/semgrep/semgrep) ([snapshot](https://github.com/semgrep/semgrep/tree/1ddf67633d7d8330ca701918e1904a750772017c)) | P1 | LGPL-2.1 | Source pattern analysis for supported languages; verify LGPL core and separate rules or hosted service terms. |
| [Mobile MCP](https://github.com/mobile-next/mobile-mcp) ([snapshot](https://github.com/mobile-next/mobile-mcp/tree/20075509ce2717af1d8a2ea545511ec1fcd519dc)) | P1 | Apache-2.0 | Agent-driven test-device launch, screenshot, inspection and input; only isolated emulator/test device, review permissions and sanitize data. |
| [Appium](https://github.com/appium/appium) ([snapshot](https://github.com/appium/appium/tree/81cd67664c3b6c4a645d48a3f01118f58a06d35f)) | P2 | Apache-2.0 | Cross-platform device automation; use only if additional coverage beyond Maestro is needed; custom game canvases may require coordinate/image checks. |
| [Airtest](https://github.com/AirtestProject/Airtest) ([snapshot](https://github.com/AirtestProject/Airtest/tree/d729c631d2032521be1e2168a249a2a89d79af2a)) | P1 | Apache-2.0 | Screenshot-based game UI automation for rendered canvases; use reproducible visual anchors and actual gameplay assertions. |
| [pixelmatch](https://github.com/mapbox/pixelmatch) ([snapshot](https://github.com/mapbox/pixelmatch/tree/40558aa7a835ce822771b564c88b644b455627df)) | P1 | ISC | Offline pixel diffs against approved equivalent captures; mask dynamic regions, require human/agent visual interpretation. |
| [Paparazzi](https://github.com/cashapp/paparazzi) ([snapshot](https://github.com/cashapp/paparazzi/tree/adcf624ea83416dd282f81d9390bed6778c5d9c7)) | P2 | Apache-2.0 | Android JVM screenshot tests for compatible native UI, not evidence of Godot or actual GPU gameplay. |
| [Roborazzi](https://github.com/takahirom/roborazzi) ([snapshot](https://github.com/takahirom/roborazzi/tree/2ec73efb4f005dbe938925501c35c96216c8b769)) | P2 | Apache-2.0 | Screenshot regression for compatible JVM UI tests; not a replacement for Android device rendering. |
| [Android GPU Inspector](https://github.com/google/agi) ([snapshot](https://github.com/google/agi/tree/d08ae4f58566327881a8faf51758b8a2cc9ebfbe)) | P2 | Apache-2.0 | Profile supported Android devices and graphics APIs; verify current host/device support. |
| [Perfetto](https://github.com/google/perfetto) ([snapshot](https://github.com/google/perfetto/tree/da20a771b1383c926a598cb1f16f10a1f7543654)) | P1 | Apache-2.0 | Capture and analyze local performance traces; compare frame times, scheduling and memory with controlled runs. |
| [Trivy](https://github.com/aquasecurity/trivy) ([snapshot](https://github.com/aquasecurity/trivy/tree/b2f6600b80d2763e67901dc84b5a028efc8f6d65)) | P2 | Apache-2.0 | Dependency, config and SBOM scan when appropriate; examine findings and avoid duplicate security tooling. |
| [Gitleaks](https://github.com/gitleaks/gitleaks) ([snapshot](https://github.com/gitleaks/gitleaks/tree/5f6ec56cfa6f8c67648d863582c7ae2f206d5c1c)) | P1 | MIT | Scan repository changes for secrets without printing raw secrets; preserve least-privilege access. |
| [Playwright upstream](https://github.com/microsoft/playwright) ([snapshot](https://github.com/microsoft/playwright/tree/758d2a26ba923120bd214c04d7f626183bdbaa05)) | P2 | Apache-2.0 | Browser/web game regression and screenshot tests, not a native Android or Godot emulator substitute. |

PR-Agent provides an AI diff-review workflow but requires an authorized model/runtime and configuration; no free hosted usage is assumed. Reviewdog and Danger automate analysis checks, not creative review. Mobile MCP and Airtest drive actual test builds; screenshots and gameplay have to be inspected, and assertions need to be game-specific. Fastbot Android was considered but excluded from this free/open-source candidate list because its reviewed license restricts third-party distribution and internal usage.

## Reviewer roles (shared adapters)
- **build-review-director** — Coordinate the build review, evidence and prioritized improvement cycle.
- **build-doctor** — Diagnose build, export, CI, crashes and failed checks.
- **code-regression-reviewer** — Review diffs for defects, maintainability, compatibility and security.
- **visual-gameplay-reviewer** — Inspect actual rendered gameplay and visual regressions.
- **autonomous-playtester** — Exercise real emulator gameplay and reproduce defects.
- **player-experience-reviewer** — Evaluate gameplay feel, accessibility, onboarding and feature usefulness.
- **release-evidence-reviewer** — Independently check release evidence and regression closure.
- **improvement-planner** — Convert build-review findings into a small actionable improvement backlog.
Reuse existing technical-art-polish, mobile-render-performance and quality-benchmark where applicable. Use existing scripts/sync-studio-agents.py to preview and apply compatible role definitions in caller checkouts, preserving unrelated or conflicting definitions. Verify discovery in each actual agent runtime before claiming activation. Both use equivalent role instructions. If subagents are unavailable, perform distinct review passes and disclose that independent agent execution did not happen. Use scopes and read-only review first; only the implementation step makes authorized changes.

## Execution loop
1. On each completed internal or release candidate build while actively developing, acquire exact repository, branch, commit SHA, run URL, APK version and artifact names. For failures inspect the failing and passing job logs, test output and previous comparable successful run. Never expose secrets.
2. Download authorized CI artifacts to an isolated directory, including quality-diagnostics, emulator-diagnostics, verified-apks if present, and app-specific reports/captures. Obtain actual installed-build screenshots and gameplay video where feasible. Use an isolated test device, not personal phone data. The evidence helper below inventories available files and flags possible crash and test-failure markers.
3. Build doctor and code reviewer inspect logs/diffs; visual reviewer and technical artist open the real captures; playtester executes core loops; performance reviewer measures comparable metrics; player reviewer checks onboarding, game feel and clarity. Use agents only where authorized, otherwise separate passes. Mark unavailable/missing evidence as unknown, and do not infer visual quality from file existence.
4. Use templates/BUILD_REVIEW.md. Classify findings: P0 blockers (crashes, broken installs, data loss, severe security, failed mandatory test); P1 serious gameplay/performance, P2 quality/polish, P3 optional proposals. Attach evidence, concrete fix, benefit, risk/effort, and acceptance test. Compare same scene/device/graphics settings and build variants. Use budgets from approved game-specific design; no invented score or synthetic test claim.
5. Fix confirmed defects and compatible approved-scope improvements independently, create tests, commit within authorized branch and retest. Flag materially new features or paid services for approval. New suggestions never automatically modify game design, add dependencies or authorize cost. Avoid pointless separate public versions, prioritize fixes, and retain shared contribution and APK gates. For repeated failures follow escalation policy.
6. Repeat review of affected evidence; record resolved, regressed, deferred or blocked items in PROJECT_STATE and the build review report. Release only through existing mandatory gates. CI alone does not supply AI/visual/playability judgments. A configured active agent is needed for review and repair; this change does not schedule unattended agent runs.

## Evidence helper (local, standard library only)
From the shared standards checkout, after downloading artifacts into a trusted local directory:

```bash
python3 scripts/build-review-evidence.py /path/to/current-artifacts \
  --run-url https://github.com/OWNER/REPO/actions/runs/RUN_ID \
  --commit FULL_40_HEX_SHA --output /path/to/review-evidence.json
```

Optional: pass `--baseline /path/to/previous-artifacts --baseline-run-url https://github.com/OWNER/REPO/actions/runs/OLD_RUN_ID` for relative-path APK size comparisons. Substitute actual values. The helper inventories files, reports missing groups and tentative crash/ANR and JUnit observations; it does not interpret images, execute builds, upload data, verify signatures, or declare releases passed. Inspect full raw logs separately; it scans at most 8 MiB per log and flags truncated logs. Treat file existence as inventory, not valid evidence. Run local tests using `python3 -m unittest discover -s tests -p 'test_build_review_evidence.py' -v`.

## Game-specific starter review
- Tiny Kingdom: compare citizen rig/skin/cloth, foot contact, task animation, camera, PBR materials, terrain and population performance; test harvesting, construction, progression and save/reopen.
- Wizard Chess: rules, movement and custom powers, combat feedback, AI difficulty, readability, camera and mobile frame times; persist and reload campaign.
- Puzzle Arcade: board legibility and touch, validation of puzzle/chess rules, progress and profile persistence, difficulty, transitions and game-specific regression.
- For native apps review actual UI states, accessibility, navigation and data persistence. Use applicable tools without forcing game-specific review on unrelated apps.

## Status
Portable agent files, evidence helper, test and catalog are shared implementation artifacts; upstream tools are evaluation candidates. No new provider installation, external model authorization, game build test, emulator execution or APK release is claimed by this standards change.

## Operational deployment
See [studio review automation](studio-review-automation.md) for CI and scheduled review, branch registry, and explicitly opt-in provider jobs.
