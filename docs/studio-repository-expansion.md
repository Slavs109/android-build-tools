# Studio repository expansion — 2026-12-26

24 upstream GitHub repositories registered as evaluation candidates. Repository existence, non-archived status, descriptions, GitHub license metadata (and upstream license text where metadata was inconclusive), and default-branch commit IDs were checked. These commit IDs are research checkpoints, **not** installation pins or approved production dependencies. Verify actual license files, per-file and asset terms, transitive dependencies, maintenance, engine version, security and device compatibility before adoption. Existing tools mentioned here (such as Blender and Maestro) retain their existing roles; this catalog adds official upstream references, not a new requirement to reinstall them.

**P1:** first evaluation when applicable; **P2:** optional after native/existing solutions; **P3:** specialized or external-service-dependent. Prefer free local workflows. No paid account, GPU service, proprietary rig, or downloaded asset is required.

## Character and art pipeline

| Repository | Priority / scope | Initial license indication | Suggested use |
|---|---|---|---|
| [Blender](https://github.com/blender/blender) ([review snapshot](https://github.com/blender/blender/tree/322b32c6356a3eb85a78b3a3d7151f6478610f55)) | P1: Desktop authoring | GPL; tool code | Model, rig, skin, animate and export original GLB assets; do not ship Blender itself. |
| [MPFB2](https://github.com/makehumancommunity/mpfb2) ([review snapshot](https://github.com/makehumancommunity/mpfb2/tree/30c159e4632ce72a6c0c6ec9650987cf432608cc)) | P1: Blender add-on | GPL-3.0-or-later code; CC0-1.0 bundled assets | Generate adjustable human bases, clothing, rigs and variations; verify any extra assets separately. |
| [MakeHuman](https://github.com/makehumancommunity/makehuman) ([review snapshot](https://github.com/makehumancommunity/makehuman/tree/a8bc2d54ff0ac92e78ff71431b1023eda42bf482)) | P2: Desktop alternative | AGPL-3.0-or-later code; CC0-1.0 bundled assets | Alternative base-mesh generator; prefer MPFB2 in Blender if compatible; check third-party clothes. |
| [Ucupaint](https://github.com/ucupumar/ucupaint) ([review snapshot](https://github.com/ucupumar/ucupaint/tree/9fa3f9413af446bd3f4cacc2f97438aa0507b2f3)) | P1: Blender add-on | GPL-3.0 (GitHub metadata) | Layer PBR textures and bake surface detail; validate normal/roughness/color-space and atlas seams. |
| [Ozz Animation](https://github.com/guillaumeblanc/ozz-animation) ([review snapshot](https://github.com/guillaumeblanc/ozz-animation/tree/744eb9d99f606eda849acb0b1204f7a3dc20bca1)) | P2: C++ animation library / offline tooling | MIT | Evaluate compression, sampling and skeletal animation benchmarks only if built-in Godot animation is insufficient. |
| [Rokoko Studio Live for Blender](https://github.com/Rokoko/rokoko-studio-live-blender) ([review snapshot](https://github.com/Rokoko/rokoko-studio-live-blender/tree/a0741767d1be631dec889c7bf4e164e64b3cd9b6)) | P3: Optional mocap authoring | LGPL-3.0 (GitHub metadata) | Retarget authorized motion capture in Blender; separate app/account/hardware terms and costs; optional only. |

## Asset optimization

| Repository | Priority / scope | Initial license indication | Suggested use |
|---|---|---|---|
| [glTF Validator](https://github.com/KhronosGroup/glTF-Validator) ([review snapshot](https://github.com/KhronosGroup/glTF-Validator/tree/40a561dad1bfaee4f1adbcb3d0fb0718fdf6b200)) | P1: Offline validation / CI | Apache-2.0 | Validate exported glTF/GLB assets, report errors and review warnings before import. |
| [glTF Transform](https://github.com/donmccurdy/glTF-Transform) ([review snapshot](https://github.com/donmccurdy/glTF-Transform/tree/c5cfdeb0d57162b4d920104d2e8c203331f2810b)) | P1: Offline CLI / SDK | MIT | Deduplicate, prune, optimize and inspect models; compare before/after animation and material fidelity. |
| [meshoptimizer](https://github.com/zeux/meshoptimizer) ([review snapshot](https://github.com/zeux/meshoptimizer/tree/67a14bf4845963b35b67f857234ab3baf62260d9)) | P1: Offline tool / optional runtime | MIT | Evaluate simplification, LODs and vertex/index optimization; require skinning/visual checks and mobile decoding support. |
| [KTX Software](https://github.com/KhronosGroup/KTX-Software) ([review snapshot](https://github.com/KhronosGroup/KTX-Software/tree/186a0b4a3a02f4c3606344f83c4e246033799a63)) | P1: Offline texture tools | Apache-2.0 generally; multiple component licenses | Evaluate KTX2 texture encoding; verify imported formats, mipmaps, alpha and normal map fidelity. |
| [Basis Universal](https://github.com/BinomialLLC/basis_universal) ([review snapshot](https://github.com/BinomialLLC/basis_universal/tree/c0a6c16fdc2bc1e0c8478d5834fec88af3550e6a)) | P2: Texture encoder / optional transcoder | Apache-2.0 | Alternative texture codec; check GPU/device support and avoid redundant compression with Godot imports. |
| [xatlas](https://github.com/jpcy/xatlas) ([review snapshot](https://github.com/jpcy/xatlas/tree/f700c7790aaa030e794b52ba7791a05c085faf0c)) | P2: Offline C++ UV tool | MIT | Automatic UV charts for baked textures and lightmaps; inspect seams and texel density. |

## World and gameplay systems

| Repository | Priority / scope | Initial license indication | Suggested use |
|---|---|---|---|
| [Godot HeightMap terrain](https://github.com/Zylann/godot_heightmap_plugin) ([review snapshot](https://github.com/Zylann/godot_heightmap_plugin/tree/49887ff956f02263d9013006fa1994d34643a199)) | P2: Godot plugin | MIT | Compare with existing Terrain3D and native terrain; do not install two terrain stacks without justification. |
| [LDtk](https://github.com/deepnight/ldtk) ([review snapshot](https://github.com/deepnight/ldtk/tree/2b7b5512f2f88fa281cb6492debbb26ead7838d4)) | P2: Desktop level editor | MIT | Author 2D maps and collision/entity data for Puzzle Arcade or 2D projects; validate import and coordinate units. |
| [Godot Mod Loader](https://github.com/GodotModding/godot-mod-loader) ([review snapshot](https://github.com/GodotModding/godot-mod-loader/tree/2fbf7b0671aec9e1999617055e40c275214d3ae9)) | P2: Godot plugin | CC0-1.0 (GitHub metadata) | Evaluate for approved sandbox mod support; prefer validated data packs, no arbitrary untrusted script execution by default. |
| [chess.js](https://github.com/jhlywa/chess.js) ([review snapshot](https://github.com/jhlywa/chess.js/tree/d43e6683efeefbd07f8c53e8e7a47c62cf612439)) | P1: Test oracle / TypeScript library | BSD-2-Clause | Cross-check standard chess moves, legality, draws and checkmates; custom wizard powers need separate tests. |
| [Stockfish](https://github.com/official-stockfish/Stockfish) ([review snapshot](https://github.com/official-stockfish/Stockfish/tree/288d1d9fddece1bad83f05e7415bd9010a7ba8bb)) | P2: Desktop test oracle; optional engine | GPL-3.0 | Benchmark standard chess AI and legal positions offline; review GPL obligations before APK redistribution and engine/network data terms. |

## Engine and performance engineering

| Repository | Priority / scope | Initial license indication | Suggested use |
|---|---|---|---|
| [Godot C++ bindings](https://github.com/godotengine/godot-cpp) ([review snapshot](https://github.com/godotengine/godot-cpp/tree/7d69bf214ce5f4bd2a75ce9047f606bdd536e679)) | P2: GDExtension development | MIT | Use only when profiler proves need for native code; match Godot version and Android ABI; provide GDScript fallback where appropriate. |
| [Godot C++ template](https://github.com/godotengine/godot-cpp-template) ([review snapshot](https://github.com/godotengine/godot-cpp-template/tree/5d4da5752fd808de7bdaf3860e0a155aede3889d)) | P2: GDExtension template | Unlicense (GitHub metadata) | Start minimal compatible isolated extension experiments; do not overwrite existing game architecture. |
| [Godot benchmarks](https://github.com/godotengine/godot-benchmarks) ([review snapshot](https://github.com/godotengine/godot-benchmarks/tree/ff8e67af1eac6054f011ee7137163b64bd0bf7fb)) | P1: Reference benchmark suite | MIT | Use relevant engine benchmarks plus project-specific device tests; desktop scores are not Android evidence. |
| [RenderDoc](https://github.com/baldurk/renderdoc) ([review snapshot](https://github.com/baldurk/renderdoc/tree/0fbee98867bedfbbbd3d451ffce58f7d9547fc34)) | P2: Graphics debugger | MIT | Inspect frames, overdraw, draw calls, textures and shaders on supported host/API/device paths. |
| [Tracy](https://github.com/wolfpld/tracy) ([review snapshot](https://github.com/wolfpld/tracy/tree/7b9b4c13729688edc45a8a35e33d8f80aef91c60)) | P2: Instrumented frame profiler | BSD-3-Clause | Measure CPU/GPU frame costs in supported profiling builds; no unnecessary release instrumentation. |
| [scrcpy](https://github.com/Genymobile/scrcpy) ([review snapshot](https://github.com/Genymobile/scrcpy/tree/ac19d5fc07d4fa6c14afd90c9f882952f7a5b59b)) | P1: Android desktop tooling | Apache-2.0 | Capture/review physical Android device gameplay, input and orientation; preserve emulator/Maestro gate. |
| [Maestro upstream](https://github.com/mobile-dev-inc/Maestro) ([review snapshot](https://github.com/mobile-dev-inc/Maestro/tree/0d4114241c437a476bd0ae873bc3d219842cc225)) | P1: Android UI automation | Apache-2.0 | Official repository for existing mandatory Maestro gate; evaluate pinned versions and game-specific touch smoke/regression flows. |

## Project-specific evaluation order

- **Tiny Kingdom / citizen studio:** keep existing Godot rig and approved original visual direction. In an isolated pilot, make an adjustable citizen base using Blender/MPFB2, fit modular outfits, paint/bake PBR with Ucupaint, retarget rights-cleared animation (existing rig/MotionBricks candidate), export GLB, validate, and compare optimized versions using glTF Transform and meshoptimizer. Verify foot and hand contact, deformation, animation timing, skinning, texture seams, original appearance and crowd performance. Choose one terrain pipeline only after comparison against existing implementation.
- **Wizard Chess:** first add legal-move test fixtures using chess.js as an independent standard-rules reference; consider Stockfish as a desktop opponent/analysis oracle with no runtime distribution until GPL and compatibility review. Keep custom spells, armies, visual designs and game rules original. Apply GLB validation and texture optimization to animated pieces.
- **Puzzle Arcade:** use LDtk only if it reduces map authoring effort for the arcade. Evaluate chess rules independently for standard variants; preserve offline functionality and existing game data. Use shared Android screen capture and regression tests.
- **All projects:** benchmark the integration on the actual target hardware and existing emulator; record APK size, CPU/GPU frame time, memory, startup and representative gameplay. Use RenderDoc/Tracy only when supported. Keep mandatory signed APK, emulator, visual review and existing regression gates.

## Adoption workflow (Codex and Claude parity)

1. Read the existing project architecture, approved scope, asset manifest and both catalogs. Use existing native or shared implementation first. Select only relevant candidates. Do not duplicate a terrain, AI, profiler, texture or animation stack.
2. Review exact version/licensing, source and installer behavior, dependency tree, required permissions, platform, cost and any external account requirements using templates/DEPENDENCY_REVIEW.md. Record the selected pinned version and acceptance criteria in project state. Track output asset provenance separately, including sample assets, model weights, textures and motion clips.
3. In an isolated branch, run smallest representative pilot; compare functional, visual and measured performance against baseline. Keep original editable sources, rollback and mobile fallbacks. Do not add runtime libraries to an APK simply because a desktop tool was useful.
4. Adopt only on passing evidence. Add reusable original code/assets to the shared studio under the contribution policy; keep the exact license notices, tests and provenance. Update candidate status only after verified evidence and run applicable mandatory release gates for real app changes.
5. Both Codex and Claude use this same resource list, selection rubric and deterministic CLI/import/test workflow. Use native supported tools and scoped roles where available, otherwise execute the same checks manually and disclose the missing capability. No agent-specific install, hook, external runtime or automatic dependency activation is implied.

## Validation scope

This change is a catalog/standards update only. No source repositories cloned, tool installations, production dependencies added, external accounts connected, application changes, Android builds, device benchmarks or APK releases are claimed.
