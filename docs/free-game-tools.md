# Free-first game development
Default: Godot + GDScript, no paid engine or subscription. Alternatives: Defold, Phaser, LÖVE, raylib, Bevy, libGDX. Review engine notices before distribution.
## Art
Kenney https://kenney.nl/assets ; Quaternius https://quaternius.com/ ; Poly Haven https://polyhaven.com/ ; ambientCG https://ambientcg.com/ (prefer CC0). Poly Pizza https://poly.pizza/ ; OpenGameArt https://opengameart.org/ ; Game Icons https://game-icons.net/ ; itch.io https://itch.io/game-assets/free (verify each asset license).
## Creation tools
Blender https://blender.org/ ; Krita https://krita.org/ ; Pixelorama https://orama-interactive.itch.io/pixelorama ; LibreSprite https://github.com/LibreSprite/LibreSprite ; Blockbench https://blockbench.net/ ; Tiled https://mapeditor.org/ ; LDtk https://ldtk.io/ ; Material Maker https://www.materialmaker.org/ .
## Audio
Audacity https://audacityteam.org/ ; LMMS https://lmms.io/ ; jsfxr https://sfxr.me/ ; Freesound https://freesound.org/ (filter CC0 or compatible attribution licenses).
## Game systems
Godot Asset Library https://godotengine.org/asset-library/asset ; GUT https://github.com/bitwes/Gut ; GdUnit4 https://github.com/MikeSchulze/gdUnit4 ; LimboAI https://github.com/limbonaut/limboai ; Dialogic https://github.com/dialogic-godot/dialogic ; Nakama https://github.com/heroiclabs/nakama (self-hosting costs may apply). Pin compatible versions and verify licenses.
## Local AI
Optional ComfyUI https://github.com/comfyanonymous/ComfyUI for local asset generation; verify model weights and output rights separately. No mandatory paid API. Hardware costs may apply.
## Process
Prefer original assets or CC0, record source URL, author, license, attribution and modifications in asset manifest. Reject unknown licenses and noncommercial assets for commercial releases. Avoid copyrighted franchise assets without permission. Test deterministic game mechanics, saves, touch controls, screen sizes, offline behavior, frame time and memory. Use headless Godot tests plus actual Android playtesting. Do not claim headless tests verify visuals. Use existing signed APK validation for Android exports. No paid services without explicit approval.

## Reusable animation and production pipeline
Evaluate Rigby2D (https://github.com/jaisurya-dev-art/rigby2d), Synfig (https://github.com/synfig/synfig), OpenToonz (https://github.com/opentoonz/opentoonz), and Godot native Skeleton2D, AnimationPlayer and AnimationTree. External tools are optional candidates; verify repository availability, license, export compatibility and Android performance before adoption. Prefer native Godot fallback. Separate character artwork into layered parts, define shared humanoid and quadruped rigs, preserve asymmetric markings, and maintain idle, walk, run, work, attack, hit, sleep and emote clips. Test loops, pivots, transitions, clipping and touch-device frame time. Keep source art, exported sprites, rigs, manifests and previews under assets/medieval-kingdom/ for reuse; do not treat concept sheets as production-ready. Target 100 distinct citizens and separate Dante, Tofu and Kiki companion assets; these are planned assets, not completed files.
## Additional game production candidates
Evaluate Godot Jolt (https://github.com/godot-jolt/godot-jolt) only where appropriate for engine version and 3D physics; Godot Shaders (https://godotshaders.com/) for effects with per-shader license review; Godot native NavigationServer2D and AStarGrid2D for pathfinding; FastNoiseLite for procedural terrain; Godot native particles and audio buses for effects and mixing; Godot native resource serialization for data-driven NPC schedules and balancing. Evaluate TexturePacker alternatives such as Free Texture Packer (https://github.com/odrick/free-tex-packer) for atlases, and Godot native atlas textures as fallback. Require reproducible imports, consistent pixels-per-unit, texture budgets, deterministic simulation tests, and visual review. No mandatory paid tooling.

## Accelerated game development candidates
- Godot Agent Kit: https://github.com/Godot4-Addons/godot-agent-kit — evaluate MCP editor control, sprite atlas imports, animation authoring, procedural assets/audio and headless QA. Disable optional paid APIs by default; restrict agent permissions and review generated changes.
- QuestSystem: https://github.com/ShomyKohai/quest-system — MIT quest system; current version targets Godot 4.4+, older branch for 4.0–4.3.
- CodingQuests: https://github.com/CodingQuests — evaluate standalone inventory, save, leveling, menu and dialogue/quest examples. Dialogue/quest repository https://github.com/CodingQuests/godot-dialogue-quest-system advertises Godot 4.7+ and MIT code; verify actual engine compatibility and asset notices.
- Gaea: https://github.com/BenjaTK/Gaea — procedural world generation.
- ProtonScatter: https://github.com/HungryProton/scatter — 3D environmental scattering.
- Constraint solving: https://github.com/AlexeyBond/godot-constraint-solving — procedural layout generation.
- Touch Input Manager: https://github.com/Federico-Ciuffardi/GodotTouchInputManager — mobile input.
- Top-down template: https://github.com/8bitbyadog/godot-topdown-template — Godot 4.4+ starting point; review before copying.
- Discovery: https://github.com/Godngine/awesome-godot — curated addon index, not a dependency.
Before implementing a new subsystem, consult this catalog, compare native Godot and existing project code, and prototype only the smallest suitable dependency. Verify license, maintenance, pinned version, mobile compatibility, offline behavior, size and regression tests. Avoid overlapping frameworks. These are research candidates, not installed or tested dependencies.

## Physics and simulation
Default to native Godot 2D/3D physics and built-in Jolt where supported. Evaluate alternatives only against measured project needs:
- https://github.com/appsinacup/godot-rapier-physics — alternative Godot physics backend; verify supported platforms and engine versions.
- https://github.com/godot-jolt/godot-jolt — external Jolt integration for compatible versions; prefer built-in integration when available.
- https://github.com/erincatto/box2d — 2D rigid bodies and joints.
- https://github.com/google/liquidfun — legacy fluid/particle reference; assess maintenance before adoption.
- https://github.com/liabru/matter-js — browser 2D physics.
- https://github.com/bulletphysics/bullet3 — 3D physics reference/library.
- https://github.com/InteractiveComputerGraphics/PositionBasedDynamics — cloth and deformable simulation reference.
- https://github.com/recastnavigation/recastnavigation — navigation meshes and crowd movement, not a rigid-body engine.
Maintain reusable character movement, collision layers, projectiles, knockback, joints, secondary motion, ragdoll and pinball components as appropriate. Use fixed physics steps, continuous collision detection for fast bodies where supported, bounded simulation complexity, and device profiling. Preserve asymmetric pet artwork during secondary motion. Test tunneling, collision masks, slopes, frame-rate independence, stable joints, save/reload and touch input. Do not assume cross-platform determinism. Verify licenses, maintenance, pinned compatibility and Android exports; native libraries require ABI checks. Avoid installing multiple competing physics backends without a demonstrated need. These are candidate resources, not validated integrations.

## NPC intelligence and living-world simulation
Prefer offline deterministic gameplay AI: utility scoring for needs and priorities, behavior trees or state machines for execution, goal-oriented planning when warranted, and native Godot navigation. Candidate repositories (verify URL, maintenance, license, engine compatibility and mobile exports before adoption): LimboAI https://github.com/limbonaut/limboai ; Beehave https://github.com/bitbrain/beehave ; GOAP https://github.com/Daylily-Zeleen/GOAP ; Dialogic https://github.com/dialogic-godot/dialogic ; llama.cpp https://github.com/ggml-org/llama.cpp ; Generative Agents https://github.com/joonspk-research/generative_agents (research reference, not a free offline drop-in); Flecs https://github.com/SanderMertens/flecs (optional ECS, not an AI engine). Avoid overlapping behavior frameworks. Define reusable NPC profiles with stable ID, profession, traits, needs, schedule, skills, relationships, bounded event memory, inventory and goals. Simulate work, sleep, meals, social interactions, emergencies, resource shortages, combat and pet behaviors. Use staggered decision ticks, offscreen simulation, bounded pathfinding and memory, deterministic seeds and versioned saves. Optional local LLM dialogue must be asynchronous, opt-in, benchmarked on target hardware, and never authoritative over game state; validate model licenses separately, provide scripted fallback, and require no paid APIs. Test 100+ citizens, save/reload, blocked paths, starvation/deadlock prevention, economy conservation, social events, frame time and memory on Android. These are standards and candidate resources, not installed or validated integrations.
