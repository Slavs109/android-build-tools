# Shared game framework
Status: roadmap; modules and assets are not yet implemented.

Build free, offline-first Godot modules with isolated demos, documented APIs, pinned dependencies, license notices, headless regression tests and Android performance evidence. Import only modules needed by each game. Follow ../docs/free-game-tools.md and ../AGENTS.md.

## Planned modules
- `animation/`
- `physics/`
- `npc-ai/`
- `offline-ai/`
- `world-generation/`
- `world-simulation/`
- `quests/`
- `dialogue/`
- `combat/`
- `inventory/`
- `crafting/`
- `economy/`
- `audio/`
- `weather/`
- `camera/`
- `save-system/`
- `mobile-controls/`

## Planned shared assets
Under assets/: characters, pets, buildings, environments, animations, effects, sounds. Keep medieval-kingdom pack with 100 distinct citizen designs and Dante, Tofu and Kiki companions. Preserve reference markings and asymmetric ears. Store source art, exported transparent sprites, rigs, manifests, previews and license records. Do not claim assets exist until committed and validated.

## Planned templates
Under game-templates/: kingdom-simulator, rpg, platformer, strategy, board-game, survival.

## Acceptance
Each module requires a minimal playable demo, documented integration and version compatibility, tests, save compatibility where applicable, and actual Android profiling before promotion to stable. Build vertical slices before expanding. No mandatory paid APIs or services.
