# Hollowmere migration and project-scoped contributions

- Original source: Slavs109/android-build-tools, claude/studio-infrastructure, 4c110856f6d0006344f2d86c9f14a1f282702668. Original branch unchanged.
- Standalone migration: Slavs109/Hollowmere, main, ebc901ebc01c7dd52378bcf206bc867ee70f2a18. Exact 120 original blob hashes verified.
- Standards branch immutable snapshot: https://github.com/Slavs109/Hollowmere/tree/aacd0ec5ddd92d72b530b535462693ebc4341acf
- Project-owned changes: save_store.gd, main.gd, tests/save_store_test.gd (save format validation and modal combat guards). Shared-module candidate changes: fx/hud.gd and fx/feel_test.gd (modal controls). License inherited from existing module metadata (MIT-studio); owner Slavs109. No new external assets. Keep project-specific source as immutable private reference; generalize only after reviewed compatibility with other callers.
- Local Godot 4.8: 8 save checks, 699 HUD/feel checks, main script parse passed. CI and Android evidence pending. This is not production approval or a claim of stable signing.
- Both Codex and Claude use the same review workflow and project state. Hosted provider optional jobs disabled.


## 1.0 development target change (2026-12-27 Central)
Owner explicitly redirected the active Hollowmere development branch to main. The reviewed history was fast-forwarded and new work committed at [988ef4a8b7b8](https://github.com/Slavs109/Hollowmere/commit/988ef4a8b7b833974841d43d0facfc120279bac6); studio-standards is now monitor-only. Main is a development preview (0.2.0-dev), not a production release.

Reusable findings: distinguish unreachable grid cells from movement stalls; align navigation bounds with runtime movement; separate friendly-body and solid-world collision; validate versioned save nested contents and seed before applying; compare canonical quest-completion sets; test all persisted fields rather than coins only; use real touch/save/relaunch evidence for custom-rendered controls. Source/test snapshots are linked by the exact [commit](https://github.com/Slavs109/Hollowmere/commit/988ef4a8b7b833974841d43d0facfc120279bac6), not installed automatically into other games. Evaluate regression compatibility before adopting as generic modules. Both Codex and Claude use this registry change and the same project state.

### Expanded local regression evidence
Exact game candidate [511b9994d568](https://github.com/Slavs109/Hollowmere/commit/511b9994d56806b61dd86bae54416a55fcc2a13b): 20/20 distinct seeded Godot headless playthroughs (1–17, 23, 31, 47) completed all 11 quests, checked canonical persisted state after reload, and logged zero movement stalls. Three sampled exploration targets were disconnected and rejected explicitly; nearby alternatives were used. Two initial final-well regressions (9, 13) were reproduced and corrected before this full rerun. Local 1,496 module checks passed on the implementation prior to the narrow well adjustment; seven regression seeds and all module tests run in latest [Android CI 52222101238](https://github.com/Slavs109/Hollowmere/actions/runs/52222101238). Explicit Jolt Physics is recognized by Godot 4.8; controlled local GodotPhysics3D comparison seeds 7/23/47 also completed with zero stalls. No device FPS advantage or signing compatibility claimed. Android touch and production gates remain pending.
