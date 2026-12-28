# Hollowmere migration and project-scoped contributions

- Original source: Slavs109/android-build-tools, claude/studio-infrastructure, 4c110856f6d0006344f2d86c9f14a1f282702668. Original branch unchanged.
- Standalone migration: Slavs109/Hollowmere, main, ebc901ebc01c7dd52378bcf206bc867ee70f2a18. Exact 120 original blob hashes verified.
- Standards branch immutable snapshot: https://github.com/Slavs109/Hollowmere/tree/aacd0ec5ddd92d72b530b535462693ebc4341acf
- Project-owned changes: save_store.gd, main.gd, tests/save_store_test.gd (save format validation and modal combat guards). Shared-module candidate changes: fx/hud.gd and fx/feel_test.gd (modal controls). License inherited from existing module metadata (MIT-studio); owner Slavs109. No new external assets. Keep project-specific source as immutable private reference; generalize only after reviewed compatibility with other callers.
- Local Godot 4.8: 8 save checks, 699 HUD/feel checks, main script parse passed. CI and Android evidence pending. This is not production approval or a claim of stable signing.
- Both Codex and Claude use the same review workflow and project state. Hosted provider optional jobs disabled.
