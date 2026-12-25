# Android development standard

For every app change, inspect the existing architecture and build configuration. Preserve application ID, signing identity, user data and existing functionality. Prefer small changes and stable UI identifiers. Use Android architecture guidance: https://developer.android.com/topic/architecture/recommendations.

## Required release process
Use the reusable android-apk.yml workflow. Run unit tests and Android lint. Configure Detekt and ktlint for Kotlin projects where compatible; add their tasks to quality-tasks. Set require-maestro: true for production callers and maintain app-specific flows in .maestro. Test new features, regression cases, navigation, invalid inputs and persistence. Review emulator screenshots and UI hierarchy; compare against approved baselines using Paparazzi or Roborazzi when configured. Do not claim visual review happened unless actually performed.

Review manifest permissions, APK size, signing certificate, memory and rendering reports. Use LeakCanary in debug builds, Chucker only in debug builds with sensitive data redacted, Macrobenchmark for performance-sensitive apps, and MobSF for deeper security review when available. Configure Renovate with reviewed dependency updates, not unconditional auto-merge. Use JADX for APK inspection when needed. Consider R8 and baseline profiles; verify behavior after optimization.

On failure inspect logs, reproduce, fix root cause, add regression coverage and rerun. Never bypass a failed gate to publish. Limit automatic retries to three attempts before reporting a blocker. AI repair requires an active coding agent; CI does not independently repair code.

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

## Autonomous orchestration adoption
Use Superpowers (https://github.com/obra/superpowers) for planning, specialist delegation, test-driven development and review, and Ralph (https://github.com/snarktank/ralph) for bounded persistent task execution, where compatible and verified. Before enabling either, inspect source, license, permissions, dependencies and runtime availability; pin reviewed versions and test in an isolated branch. Maintain prd.json, progress.txt, DECISIONS.md, TEST_REPORT.md, PROJECT_STATE.md, GAME_DESIGN.md and CHANGELOG.md as appropriate. Synchronize CLAUDE.md with these standards. Run GitHub Actions for automated quality gates and releases. Prefer free tooling; do not incur new costs or bypass required approvals. If the frameworks are unavailable, implement the same workflow using available tools and durable checkpoints. Do not claim unattended execution or installation without evidence.

## Self-improving studio and independent verification
After each release record root causes, successful approaches, failed approaches, reusable modules, asset prompts and measured lessons; propose evidence-based improvements to shared standards. Keep project-specific secrets and licensed assets out of shared libraries. Assign independent code, art, gameplay and performance review roles when supported; otherwise perform distinct review passes and disclose the lack of independent agents. Define project-specific measurable acceptance criteria and review rubrics before implementation. Suggested rubric targets: visuals, game feel, UI and performance 90/100, audio 85/100, approved content completeness and mandatory test pass rate 100%. Scores are not measured results until supported by evidence; critical defects and failed mandatory gates block release regardless of scores.

## Automated playtesting and shared infrastructure
Use deterministic seeded simulations, game-specific bots, regression tests and long-session tests where appropriate. Cover rules, progression, AI, economy, persistence, invalid input and edge cases. For chess, simulate large batches of legal matches and test rule correctness; simulation is not a substitute for rendered gameplay or human enjoyment review. Develop tested reusable asset, animation, UI, save, localization (English/Spanish where approved), device profiling, gameplay, asset optimization and project generation modules. Preserve licenses and compatibility; do not claim planned modules are implemented.

## Agent recovery and studio dashboard
Checkpoint at verified commits, track task attempts and failures, detect stalls, resume from durable state and avoid repeating failed approaches. Respect bounded retries and existing escalation rules. Maintain a studio dashboard or machine-readable status snapshot across repositories showing actual build status, tasks, bugs, screenshots, releases, agent activity and quality evidence; distinguish unknown or stale data from verified results. Never invent progress percentages.

## Additional free-first tooling candidates
Evaluate OpenHands (https://github.com/All-Hands-AI/OpenHands), Aider (https://github.com/Aider-AI/aider), Goose (https://github.com/block/goose), Spec Kit (https://github.com/github/spec-kit), Serena (https://github.com/oraios/serena), GdUnit4 (https://github.com/MikeSchulze/gdUnit4), Playwright (https://github.com/microsoft/playwright) and LangGraph (https://github.com/langchain-ai/langgraph). Review license, maintenance, security, runtime, costs and compatibility; select complementary tools rather than installing overlapping agents indiscriminately. Pin and test before adoption. Synchronize caller instructions and CLAUDE.md when adopting. No unattended runtime, dashboard or tool installation is implied by this policy.
