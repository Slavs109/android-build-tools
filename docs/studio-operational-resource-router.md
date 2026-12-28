# Operational resource routing

The studio-owned, dependency-free Python router selects reviewed resource references by the actual game engine/layout and task. It does not install tools or invoke upstream scripts, cloud services, GPU model downloads, providers, release actions or game builds. The portable skill is byte-identical for Codex and Claude Code. Upstream Awesome GameDev Agent Skills at the reviewed catalog revision is an advisory source for selected discipline guides (Apache-2.0); the router and skill are original studio adaptations, not a vendor installation.

## Use in an existing game

```
python3 .studio/resource-router.py --check
python3 .studio/resource-router.py --task all
python3 .studio/resource-router.py --task animation
```

The deployment bundle includes the script, the same resource matrix snapshot, a profile tied to the inspected game branch, paired provider skill files, and a read-only CI workflow. The route returns native-first fallback, matching pinned guides, a maximum of three candidate resources for review and additional eligible alternatives, project-specific scenario/acceptance, and evidence requirements. Incompatible tasks, missing layout markers, unpinned rows, unauthorized promotion, and provider drift fail preflight. Profiles are conservative allowlists, not proof of installations. Recheck inspected engine/API compatibility and source licensing before each pilot. Resource matrix lists all 27 reviewed resources; Unity/Web/desktop/GPU research tools stay conditional and must not be forced into existing games.

## Active project scope

- **Slavs109/tiny-kingdom / godot-rebuild** — godot; first task: animation; scenario: Hybrid atlas town: fixed-seed citizen walk/rest, crowd, harvesting and combat on approved camera.
- **Slavs109/wizard-chess-shattered-kingdoms / android-preview-shared-pipeline** — godot; first task: animation; scenario: Replay same knight/rook capture, arena and camera with normal and reduced motion.
- **Slavs109/Sodoku / puzzle-arcade** — android_web; first task: ui; scenario: Replay Sudoku input, board transition, town progression and a chess/pinball move on the same device.
- **Slavs109/Mordoku / main** — android_web; first task: playtest; scenario: Generate and solve a seeded puzzle, undo/restart, reload from existing profile and check feedback.
- **Slavs109/Mordoku / mordoku-2.0** — android_web; first task: playtest; scenario: Replay fixed-seed puzzle, hints, reset, focus and resume in existing UI.
- **Slavs109/little-blacksmith / main** — godot; first task: playtest; scenario: Repeat forge action, upgrade, resource tick and save/reload using same starting state.
- **Slavs109/little-blacksmith / cursor/crownfall-kingdom-builder-9507** — android_native; first task: ui; scenario: Replay upgrade, decree, combat and season change in existing Compose ledger.
- **Slavs109/poke-pet / main** — web; first task: playtest; scenario: Use ordinary mouse/touch to feed, interact, reload and verify persisted pet state.
- **Slavs109/Sprite-studio / main** — asset_authoring; first task: animation; scenario: Rebuild existing original rig library, test two motions and layered outfits, import and compare fixed-view preview.
- **Slavs109/Sprite-studio / peasant-motion-demo** — asset_authoring; first task: animation; scenario: Use same peasant motion clip and camera, compare foot/root motion, rig LOD and playback UI.
- **Slavs109/frontier-the-forgotten-realm / claude/prototype** — godot; first task: world; scenario: Seeded world route: walk from start, encounter, construction, save and reload; same seed/device.
- **Slavs109/frontier-the-forgotten-realm / frontier-lookdev-review** — design_only; first task: visual; scenario: Review actual fixed-camera asset captures and immutable art references from separate Sprite-studio lookdev.
- **Slavs109/Sprite-studio / frontier-chibi-fantasy** — asset_authoring; first task: assets; scenario: Compare approved immutable reference to actual farmhouse/oak and rig preview at fixed views, LOD and distances.
- **Slavs109/Sprite-studio / frontier-lookdev-viewer-apk** — android_web; first task: playtest; scenario: Open existing viewer, select all approved comparison models, orbit/zoom and replay animation.

The central profile records reviewed base SHA, actual source markers and target scenario, not a current build or gameplay quality claim. Profile/skill changes on protected branches require existing branch process. Do not trigger public version changes merely for tooling rollout. The design-only Frontier branch must not be treated as a playable build. Main-branch projects use isolated adoption PRs; development branches may receive the verified changes after branch-specific CI/release trigger checks.

## Playtest and measured iteration

The agent reads the emitted plan, runs existing tests and captures a baseline with actual inputs/seed, implements one compatible native change (or pilot of a vetted tool), repeats the same scenario, collects actual visual or performance metrics and records a keep/revert decision. Separate routing checks from game logic, actual rendered device review, authoring and Android release gates. The routing CI only validates the plan and mirrored skill; neither hosted AI service is needed. No automatic runtime package execution or provider/release credentials.

## Maintenance

Update the shared matrix only against the catalog and registry's reviewed pins, adjust profile allowlists when project evidence warrants it, and run the self-tests. Replace the mirrored bundle as one batch after verifying branch identity and baseline. Keep user/project-specific files intact.

## AI 3D authoring candidates
See [AI 3D authoring review](studio-3d-ai-authoring.md). TRELLIS.2 and VGGT are separately pinned desktop-authoring candidates. Only the compatible central profile allowlists were extended; previously mirrored game bundles remain at their prior reviewed snapshot until synchronized. No model installation, download, network transfer or Android verification is implied.
