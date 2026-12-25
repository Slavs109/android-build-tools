# Slavs Game Studio
## Delivery order
1. Machine-readable registry (initial candidate inventory created).
2. Python standard-library CLI and Godot project generator; safe non-overwriting defaults, feature manifests, pinned dependency resolution; evaluate Copier for template upgrades.
3. Tested core modules: saves, settings, touch controls, audio, inventory, event bus; then advanced modules.
4. Shared asset packs with source files, licenses, style bible and previews. Initial targets: 100 citizens, 30 animals, 50 monsters, 100 buildings, 150 equipment items, 200 environmental objects, 100 UI elements, 50 animations, 200 sound effects, 30 music tracks.
5. Feature showroom Godot project with isolated playable scenes and visual regression baselines.
6. Dependency integration and upgrade tooling; evaluate Task, Renovate, Dagger, MkDocs and Godot MCP.
7. Quality gates and Android profiling.
8. Verified APK publishing via existing standards.
## CLI contract (planned)
game create NAME --template GENRE; game add MODULE; game assets import PACK; game test; game optimize; game build android; game release. Never silently install unverified dependencies or overwrite user projects.
## Quality score
Functionality 25, visual quality 20, performance 20, reliability 15, integration 10, storage 5, maintainability 5. Scores require evidence; failed mandatory gates cannot be offset by scores. Promote candidate -> experimental -> tested -> stable only with recorded compatibility, license, test and performance evidence.
## Registry
Extend registry.json with feature tags, genres, engine versions, exact pinned versions, dependency relationships, license evidence, installation instructions, examples, benchmarks and alternatives as verified. Unknown values remain unknown. Prefer stable internal modules, verified external dependencies, then custom development. Contribute reusable fixes upstream to shared framework without breaking existing callers.
