# Android development standard

For every app change, inspect the existing architecture and build configuration. Preserve application ID, signing identity, user data and existing functionality. Prefer small changes and stable UI identifiers. Use Android architecture guidance: https://developer.android.com/topic/architecture/recommendations.

## Studio tools (read first)
- Roles: `studio/roles.json` is the source for generated agents. Edit it, then run `python3 studio/gen_agents.py`; never hand-edit a generated agent.
- Before editing a game repository, claim your paths: `python3 studio/tasks.py --root GAME claim ...`. Never edit paths another agent holds. See [studio guide](docs/studio-guide.md).
- Score builds with `studio/score.py` (100 points, 90 to release, any open critical defect blocks).
- New games start with the `game-discovery` skill, then `studio/new_game.py`.
- Candidate tools and role policy: [docs/tooling-candidates.md](docs/tooling-candidates.md). Read it before adopting a tool, skill or orchestration framework.

## Required release process
Use the reusable android-apk.yml workflow. Run unit tests and Android lint. Configure Detekt and ktlint for Kotlin projects where compatible; add their tasks to quality-tasks. Set require-maestro: true for production callers and maintain app-specific flows in .maestro. Test new features, regression cases, navigation, invalid inputs and persistence. Review emulator screenshots and UI hierarchy; compare against approved baselines using Paparazzi or Roborazzi when configured. Do not claim visual review happened unless actually performed.

Review manifest permissions, APK size, signing certificate, memory and rendering reports. Use LeakCanary in debug builds, Chucker only in debug builds with sensitive data redacted, Macrobenchmark for performance-sensitive apps, and MobSF for deeper security review when available. Configure Renovate with reviewed dependency updates, not unconditional auto-merge. Use JADX for APK inspection when needed. Consider R8 and baseline profiles; verify behavior after optimization.

On failure inspect logs, reproduce, fix root cause, add regression coverage and rerun. Never bypass a failed gate to publish. After three failed attempts, report the blocker and switch to a materially different diagnostic or repair strategy; do not repeat unchanged retries or stop solely because of the retry count. Continue within authorized scope while actionable alternatives exist. Stop only for a genuine access, safety, resource or unresolved decision blocker. AI repair requires an active coding agent; CI does not independently repair code.

Publish only verified signed APKs; verify download checksum and report exact version, tested features, screenshots, limitations and direct release link. Use least-privilege credentials and never commit secrets. Pin reviewed workflow/action versions for production.

## App-specific coverage
Woodworking: create/edit cabinets, add doors/drawers/shelves, dimensions, colors, save/reopen.
Murdoku/Sudoku: generation, valid solutions, input, difficulty, persistence.
Clothing deals: search, empty results, discount math, links.
Bluetooth radar: permissions, simulated scanning, saved locations; physical radio accuracy requires real-device testing.
Stock options: calculation correctness, historical backtesting, stale-data handling; no live trades in tests.

## Adoption
Copy these instructions into AGENTS.md and CLAUDE.md in each caller repository, preserving existing project-specific instructions. Keep architecture, testing, design and changelog documentation current. Use Android CLI where available for local agent-driven device inspection. Shared CI is not a replacement for real-device testing.

## Extended agent workflow
Follow [review stages](docs/review-pipeline.md) and define acceptance criteria using [feature template](templates/FEATURE.md). Use [agent tooling](docs/agent-tooling.md) when available; configure and verify MCP servers before use. Follow [shared component guidance](docs/shared-app-components.md) when relevant. Do not install unrelated dependencies or claim unavailable tools ran.

## Project continuity and quality gates
Maintain PROJECT_STATE.md using templates/PROJECT_STATE.md. Follow docs/quality-gates.md; use isolated branches, regression coverage and verified evidence. Configure the reusable security-scan.yml as a required caller job before production release. Developer Hub snapshots are available as workflow artifacts; latest workflow status is not a percentage of feature completion.

## Game workflow (follow first)
Make, continue, overhaul and release every game through [the game workflow](docs/game-workflow.md), using the `make-game` skill and `scripts/game-workflow.py`. Its stage order and owner approvals override conflicting text below, including instructions to proceed without further approval.

## Game development
Follow docs/free-game-tools.md and templates/GAME_DESIGN.md. Maintain an asset manifest using templates/GAME_ASSETS.csv. Default to free local tooling and Godot when appropriate; do not introduce mandatory paid services. Verify asset licenses and game-specific tests before release.

## Resource discovery and dependency selection
Consult docs/resource-catalog.md and resources/catalog.json before reinventing common systems. Use templates/DEPENDENCY_REVIEW.md for new dependencies or assets. Catalog entries are candidates, not preapproved installations. Prefer free local options, official documentation, verified licenses and pinned compatible versions. Keep the catalog current when a useful resource is actually evaluated.

## AI-assisted game production
For every game, also follow [AI game development standards](docs/ai-game-development.md). Require a design document, art bible, playable vertical slice, licensed production assets, rendered gameplay review and game-specific regression evidence before release. Evaluate optional AI and MCP tooling without mandatory subscriptions.

## Slavs Game Studio
For every game consult game-framework/README.md and game-framework/registry.json before implementation. Prefer stable tested shared modules and assets, then verified external dependencies, then custom code. Candidate entries are not approved dependencies; planned modules are not implemented. Contribute generic improvements back with tests and documentation. Preserve existing game-specific behavior and follow Android release gates.

## New game discovery (GrillMe)
Before starting any new game, conduct a GrillMe-style adaptive design interview. Use the GrillMe agent if available; otherwise conduct the interview directly. Ask relevant questions until material design decisions are resolved, one decision at a time by default, with recommended defaults and tradeoffs. Cover core loop, genre, audience, art, controls, progression, world, story, AI, multiplayer, offline behavior, scope, performance, assets, accessibility, monetization and release criteria as applicable. Inspect existing project context first; avoid redundant or irrelevant questions. Record agreed decisions in the game design document and map features to reusable Studio modules. Do not repeatedly request approval during implementation once discovery is complete unless a material unresolved decision or blocker arises.

## Update discovery and release consolidation
For existing games and apps, before implementing an update, inspect current code, known issues, project state and pending changes. Conduct an adaptive GrillMe interview proportional to the scope; use the actual agent when available, otherwise interview directly. Proactively recommend related features, fixes, UX, performance, compatibility and regression improvements, explain tradeoffs and group agreed changes into one coherent release plan. Do not add unrelated scope without agreement. Use development branches and internal commits/builds for iteration; avoid publishing an APK or incrementing public release versions for every small change. Consolidate compatible changes into one tested signed release with a unified changelog. Preserve signing, app ID, saves and migration compatibility. Urgent security, data loss or critical functionality fixes may warrant separate hotfix releases. Never skip quality gates or required Android versionCode increments for published updates. After discovery, execute independently unless a material blocker or new design decision arises.

## Studio-quality production
For new games and updates follow docs/studio-quality.md. Apply proportionate production stages, specialized review roles, game-feel checklist and measured performance budgets. Reuse proven modules; consolidate public releases; never claim tests, agent reviews or visual checks without evidence.

## Autonomous execution and escalation
After discovery and approval, treat the approved scope as authorization to complete all phases without intermediate user approvals. Maintain a durable task queue and PROJECT_STATE.md with acceptance criteria, decisions, commits, test evidence and next action. Continue through implementation, assets, review, build, repair and verified release in the same run whenever tools permit. Use available specialist subagents in parallel on isolated worktrees for independent tasks; otherwise execute roles sequentially. Use bounded repair loops (existing three-attempt limit), checkpoint before context exhaustion, and resume from recorded state. Do not stop merely to report progress or ask whether to continue. Make reversible implementation decisions independently and record assumptions. Escalate only genuine blockers, material scope or creative changes, paid services, missing permissions, destructive actions or unresolved security/release failures. Never bypass platform approval requirements or quality gates. Batch compatible changes into one public release. Evaluate free orchestration candidates such as https://github.com/obra/superpowers and https://github.com/snarktank/ralph before adoption; review licenses, permissions and compatibility, and do not install blindly. CI runs tests and builds; autonomous repair requires a configured coding agent. Report actual completion and remaining limitations, never simulated progress.

## Self-improving studio and independent verification
After each release record root causes, successful approaches, failed approaches, reusable modules, asset prompts and measured lessons; propose evidence-based improvements to shared standards. Keep project-specific secrets and licensed assets out of shared libraries. Assign independent code, art, gameplay and performance review roles when supported; otherwise perform distinct review passes and disclose the lack of independent agents. Define project-specific measurable acceptance criteria and review rubrics before implementation. Suggested rubric targets: visuals, game feel, UI and performance 90/100, audio 85/100, approved content completeness and mandatory test pass rate 100%. Scores are not measured results until supported by evidence; critical defects and failed mandatory gates block release regardless of scores.

## Automated playtesting and shared infrastructure
Use deterministic seeded simulations, game-specific bots, regression tests and long-session tests where appropriate. Cover rules, progression, AI, economy, persistence, invalid input and edge cases. For chess, simulate large batches of legal matches and test rule correctness; simulation is not a substitute for rendered gameplay or human enjoyment review. Develop tested reusable asset, animation, UI, save, localization (English/Spanish where approved), device profiling, gameplay, asset optimization and project generation modules. Preserve licenses and compatibility; do not claim planned modules are implemented.

## Agent recovery and studio dashboard
Checkpoint at verified commits, track task attempts and failures, detect stalls, resume from durable state and avoid repeating failed approaches. Respect bounded retries and existing escalation rules. Maintain a studio dashboard or machine-readable status snapshot across repositories showing actual build status, tasks, bugs, screenshots, releases, agent activity and quality evidence; distinguish unknown or stale data from verified results. Never invent progress percentages.

## Visual production and game feel
Inspect actual rendered gameplay, screenshots and animations; repair visual defects and recheck. Evaluate Appium, Maestro, scrcpy, OpenCV and RenderDoc where supported. Maintain an art bible with proportions, palettes, lighting, textures, animation, typography, references and generation settings. Evaluate ComfyUI, Blender, Pixelorama, Krita, Material Maker, Audacity, FFmpeg, glTF Transform, Kenney and Poly Haven for a repeatable licensed asset pipeline with naming, compression, import settings and duplicate detection. Build reusable configurable particles, haptics, camera shake, impact pauses, layered audio, transitions, responsive controls, reward animations, lighting and environmental effects; provide reduced motion, flashing and vibration options.

## Mandatory ChatGPT/Codex and Claude parity
Every new or updated agent, skill, workflow or shared standard must include a Claude Code equivalent and a ChatGPT/Codex equivalent in the same change, or explicitly document a compatible fallback and any unsupported capability. Prefer shared portable SKILL.md definitions and thin provider-specific adapters. Keep AGENTS.md and CLAUDE.md aligned, share approved design, task queue, decisions, checkpoints and test evidence, and check parity before release. Do not claim provider-specific installation or execution without verification. Avoid duplicate implementation and unnecessary approvals.

## Executable infrastructure implementation priority
Prioritize implementation over further policy expansion: (1) canonical machine-readable agent/skill registry and installer with dry-run and explicit dependency approval; (2) actual portable SKILL.md and specialist agent definitions; (3) validated Claude Code and Codex configuration generators; (4) automated parity, schema and drift checks in CI; (5) durable task queue with acceptance criteria, checkpoints, bounded retries and handoff; (6) executable quality gates that fail on missing mandatory evidence. Implement in isolated branches, test both provider adapters where runtimes are available, preserve existing instructions and permissions, and record unsupported features. Track each deliverable as planned, implemented, or verified with concrete evidence. Do not mark infrastructure operational based on policy text alone. Prefer incremental internal commits and one consolidated verified release.

## Failure recovery escalation
After repeated failures, inspect full logs, verify upstream version-specific documentation, reproduce minimally, compare known-good configurations, and try alternative compatible build paths. Record hypotheses and evidence; retain quality gates. Apply equally to Claude Code and ChatGPT/Codex. CI alone cannot repair code; report when no active agent is running.

## Mandatory error-to-APK closure
Every build, test, lint, runtime, export, signing, CI or release error and failed report must be triaged, tracked and addressed, including errors emitted by otherwise passing jobs. Investigate root causes, implement fixes, add regression coverage where applicable and rerun affected gates until a verified signed APK is produced and available for download. Do not treat a passing exit code as proof that logged errors are resolved. Document evidence for any false positive; never suppress real errors or bypass failed gates. Escalate repeated failures to alternative compatible approaches without waiting for user approval. Only stop for a genuine access, resource, safety or material decision blocker; report the exact blocker and outstanding work. Respect explicitly authorized test deferrals and label such APKs as internal previews, not production-verified releases. CI cannot independently repair code without an active agent; scheduled monitoring must report failures and recovery truthfully. Apply identically to Claude Code and ChatGPT/Codex.


## Reference-driven game development (mandatory)
For every new game and major update, after GrillMe discovery and before implementation, benchmark 5–10 relevant games where practical. Research mechanics, controls, UI, camera, animation, combat feedback, performance and accessibility. Search GitHub and free asset libraries for proven implementations before writing new systems. Record reference URLs, desired behaviors, engine compatibility, maintenance, licenses and attribution; never copy proprietary code or extract protected assets without permission. Prefer free compatible resources and original presentation. Implement and test against measurable reference-quality targets; batch compatible improvements and preserve existing APK quality gates.
Assign equivalent roles in Codex and Claude Code (native agents when available, otherwise explicit task roles): Game Reference Scout, Open-Source Scout, Mechanics Analyst, Animation Researcher, Asset Scout, Quality Benchmark Agent, License Auditor, Integration Agent. Share findings and decisions in project state; execute independently within approved scope. For Wizard Chess, benchmark Battle Chess, Chess Ultra, Warhammer Regicide and Pure Chess; evaluate licensed chess engines, rules libraries, rigs and animations. Document any research gaps and fallback decisions.


## Reuse-first studio architecture
For each feature, search in order: existing studio code, engine-native features, maintained plugins, licensed open-source implementations, complete templates, minimal integration code, then justified custom implementation. Compare total maintenance, compatibility, security and licensing costs, not just lines of code. Prefer Godot for suitable games and free tools; preserve project-specific engine decisions. Maintain shared game-core, game-assets, game-templates and game-knowledge modules (initially directories in this repository until separate repositories are warranted). Extract generic tested components from completed games; never copy project secrets or unlicensed assets. Track reuse, custom code, duplication, build failures and release quality; illustrative 60/25/15 reuse/adaptation/original targets are not quotas. Deploy matching Claude and Codex agent definitions to project roots using the shared sync workflow or script; verify discovery in each runtime before claiming activation. Assign the 12 new agent roles alongside existing research agents. Preserve all error-to-APK gates.


## Mandatory shared contribution gate
Every new or modified original code contribution and every newly created original asset in any studio game or app must be registered and added to the central android-build-tools repository as part of the same development change, before release closure. Store reusable code in game-core, original assets in game-assets, templates in game-templates, and provenance, integration notes and tests in game-knowledge. Preserve exact source project, path, commit, author/ownership, license, version, dependencies and verification status. For project-specific code/assets, retain a versioned project-scoped copy or authorized immutable source reference when copying is unsafe or impractical; document exceptions explicitly. Never copy secrets, personal data, restricted third-party assets or material without redistribution rights; preserve private access and use authorized storage for sensitive or oversized originals. Deduplicate by content hash, keep originals and editable source where permitted, and avoid divergent copies by designating a canonical source. Code Extraction, Asset Scout, License Auditor, Knowledge and Development Coordinator agents jointly enforce the gate. Synchronize Claude and Codex instructions and verify shared contribution commits before declaring a release complete; report genuine blockers without claiming success.


## Mandatory cross-assistant escalation
When Codex/ChatGPT or Claude Code cannot resolve a development problem, seek a second opinion from the other assistant through an authorized available integration or runtime. Escalate earlier for difficult blockers and no later than three unsuccessful attempts. Share a sanitized handoff containing repository, branch, commit, goal, exact errors, relevant code, attempted fixes, test results and constraints. Ask for materially different diagnoses and repair strategies; independently validate suggestions, implement safe fixes and retest through the APK gates. Record handoffs and outcomes in shared project state. If direct cross-assistant access is unavailable, create a ready-to-run handoff in project state and report that limitation; continue independent alternatives rather than waiting unnecessarily. Never claim the other assistant was consulted unless an actual response was received. Apply symmetrically to Claude and Codex.


### User-assisted cross-agent handoff
If direct access to the other assistant is unavailable and its help would materially advance a blocker, proactively notify the user without waiting for a status request. Provide a complete copy-ready prompt for the other assistant containing repository, branch, commit, relevant files, exact errors, attempted fixes, test evidence, desired outcome, shared standards and instructions to return findings or commit safe fixes. Sanitize secrets. Explain why help is needed and what response to bring back. Continue independent actionable work where possible; do not request routine handoffs unnecessarily.


## Mandatory action-first development
When the user approves or requests a change, implement and commit actual changes to the appropriate authorized development branch instead of merely describing them. Reuse existing resources and shared assets; commit reusable original assets and code to the shared repository as appropriate. Verify commits and report their links and test status. If blocked by permissions, tooling, binary upload limitations or another genuine dependency, explicitly request the smallest concrete user action needed, or provide a ready-to-run Claude/ChatGPT handoff prompt. Never imply that uncommitted work is integrated. Preserve existing branch protections and quality gates. Applies equally to Claude and ChatGPT/Codex.


## Mandatory asset factory
Follow [shared asset factory standard](docs/asset-factory.md) for all game asset production, including provenance, modular reuse, batch transformations, validation and shared contribution. Apply equivalent roles in both providers.

## Mandatory technical art and game polish
Follow [Technical art and game polish standard](docs/technical-art-and-game-polish.md) and [review template](templates/TECHNICAL_ART_REVIEW.md) for all games and meaningful updates. Audit actual current implementations and approved art, prioritize high-impact techniques (PBR only for applicable 3D assets, animation/feedback/lighting/particles where useful), select by player benefit versus mobile cost, provide fallbacks, and implement and benchmark a coherent batch. Preserve accessibility, save data, game rules, offline behavior and renderer/device compatibility. Require real gameplay visual comparisons and existing Android quality gates; contribute reusable source and assets to the studio. Claude and Codex use identical criteria and evidence; no indiscriminate effects or claims of unrun tests.


## Resource guides for assets, motion and world building
Before asset, animation, VFX, audio, terrain or game-system work, read the resource sections in [tooling candidates](docs/tooling-candidates.md), [motion and cinematics](docs/studio-motion-and-cinematics.md) and [world building](docs/studio-world-building-resources.md). Entries are candidates to evaluate, not installed tools.

### Reel-inspired rig, cloth, terrain and iterative review workflows
See the motion and cinematics guide for rigs, creature motion, cloth, terrain and review loops.

### Quantified animation, controlled visual polish and game skill routing
See the same guide to specify timing, contact and recovery numerically and compare against a captured baseline.

## Mandatory build review and continuous improvement
For each completed internal or release-candidate build in an active authorized development task, follow [build review and improvement](docs/build-review-and-improvement.md). Activate relevant shared build review roles through the existing sync script (native agents where supported, otherwise separate documented review passes). Inspect exact CI logs including successful jobs, artifacts, installed build, gameplay/screenshot and device evidence; compare to a comparable baseline. Produce a severity-ranked actionable report using [BUILD_REVIEW template](templates/BUILD_REVIEW.md). Fix verified bugs and approved-scope improvements, rerun affected and mandatory release gates, and repeat until resolved or a genuine blocker is recorded. Capture unapproved scope proposals without silently implementing them. CI evidence inventory is not AI review or release certification; no unattended review or external model service is implied. Apply identically in Codex and Claude.


## Operational studio build review automation
Use [studio automation manifest](studio-runtime/targets.json) and [automation operating guide](docs/studio-review-automation.md). Each configured build workflow runs a read-only evidence review job after source jobs finish, including failures. Its artifact is a triage queue, not release certification. During scheduled and active development review new run attempts, deduplicate findings, fix confirmed in-scope defects on approved dev branches, retest and record actual results. Both assistants receive the identical task packet and role definitions; optional provider jobs require repository opt-in and separately authorized credentials/budget. No unattended model service, auto-merge or signing change is implied by CI inventory. Keep Tiny Kingdom main and Sudoku main untouched.


## Studio quality maturity: pre-release passport and golden baselines
Follow [studio quality maturity](docs/studio-quality-maturity.md) for every production candidate and major update. Use the exact-artifact [release passport template](templates/STUDIO_RELEASE_PASSPORT.json), shared quality validator, comparable measured [baseline template](templates/STUDIO_MEASUREMENT.json) and [repair ledger](templates/STUDIO_REPAIR_LEDGER.md) or existing equivalent. Unknown or stale evidence, preview/deferred tests, unresolved P0/P1, signing mismatch and altered bytes block agent-driven release approval. Require real installed-game visual/gameplay review and independently checked gate claims; the validator is structural and cannot certify or authenticate reviewers. Preserve approved project-specific budgets, reproducible scenarios, agent ownership, signing and branch protections. Pilot before migrating legacy publishing workflows. Codex and Claude use the same tools, templates and evidence; no paid provider activation or automatic publish.


## Semi-Realistic 3D Chibi Fantasy
For Frontier: The Forgotten Realm and explicitly compatible projects, use the [approved art direction](docs/art/semi-realistic-3d-chibi-fantasy.md), [registered profile](game-assets/styles/semi-realistic-3d-chibi-fantasy.json) and shared `scripts/check_visual_asset_review.py` against `templates/VISUAL_ASSET_REVIEW.json`. Direction is approved; owner visual acceptance of exact in-engine samples is pending. Reopen vertical-slice when changing style and do not bulk-promote assets before owner approval. Use independent visual review and measured mobile evidence; automation checks structure, not artistic judgment. Maintain immutable reusable asset provenance, same style and review gate for both assistants; preserve other games' existing approved visual directions.

## Operational studio resource routing
Before compatible game or asset work, use the [executable resource router](docs/studio-operational-resource-router.md) and `studio-resource-router` portable skill. Existing game checkouts run `python3 .studio/resource-router.py --check` and `python3 .studio/resource-router.py --task all` (or the relevant task). Follow its native-first project-specific scenario, bounded improvement and evidence workflow. The candidate matrix and profile allowlists are selection checks, not installation, production approval or gameplay/device verification. Keep both providers synchronized, preserve stage/release/signing gates and do not force dependency installations.
