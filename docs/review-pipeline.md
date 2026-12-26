# Agent review stages
1. Product: write acceptance criteria using templates/FEATURE.md.
2. Architecture: inspect existing symbols, dependencies and data migrations.
3. Design: review screen states, accessibility, dark mode and responsive layouts.
4. Implementation: make scoped changes, preserve existing data and signing.
5. Independent review: inspect diff against acceptance criteria; do not weaken tests.
6. QA: run shared APK workflow and app-specific Maestro flows; use Mobile MCP or Android CLI on a test emulator to explore new features. Record screenshots and actual observations.
7. Performance: compare startup, memory, rendering and APK size against baseline.
8. Release: verify signing, upgrade path, checksums and download; report failures and limitations.
Repair failures with bounded retries and regression tests. Do not claim a stage passed without evidence. These are agent-driven stages, not autonomous CI agents.

## Build-by-build continuous improvement
Use the [expanded review workflow](build-review-and-improvement.md) after completed builds in an active development task. Require evidence-linked findings and post-fix retests; do not confuse a deterministic inventory with a completed agent review.
