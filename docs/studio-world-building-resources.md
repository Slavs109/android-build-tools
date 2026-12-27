# 3D world-building resource review — 2026-12-26

Source: [Alex Saint's 20-repository reel](https://www.instagram.com/reel/DhajbCxNikN/). All 20 upstream identifiers were resolved; README descriptions and license metadata/file evidence reviewed at default-branch revisions. Existing Blender MCP review retained; project-specific compatibility and per-file license/security review are still required before installation or redistribution. Branch snapshots are discovery evidence, not recommended release versions. No tools were installed, no GPU compute or paid services started, and no artifact is Android-verified by this review.

## Candidate selection

### Jolt Physics — P1
- Upstream: [jrouwe/JoltPhysics](https://github.com/jrouwe/JoltPhysics); review snapshot: `71ce8f55cefc1abcbbf12b14cba87492583fcc2c`.
- License: MIT code; verify dependencies.
- Role: Native rigid-body physics library and Godot engine reference.
- Adoption boundary: Use engine-provided Jolt and already compatible native physics first; no new native APK library without ABI, deterministic simulation, collision and performance tests.

### Rapier — P2
- Upstream: [dimforge/rapier](https://github.com/dimforge/rapier); review snapshot: `475caa3ff4646fd9a796b67d14116256f4962bc7`.
- License: Apache-2.0 code; verify dependencies.
- Role: Rust 2D/3D physics and WASM reference.
- Adoption boundary: Use existing native engine physics for Android; evaluate Rapier only in a compatible Rust/web or approved GDExtension pilot, verify stable solver and ABI.

### Kenney Starter Kit 3D Platformer — P1
- Upstream: [KenneyNL/Starter-Kit-3D-Platformer](https://github.com/KenneyNL/Starter-Kit-3D-Platformer); review snapshot: `3fa8a04b1c01ab23db43123d4ce814a34c3fc7f0`.
- License: MIT code; README identifies bundled sprites/models/SFX as CC0; verify file provenance.
- Role: Godot starter mechanics reference.
- Adoption boundary: Study original movement, jump, camera and collectible patterns; adapt to touch controls and approved art, do not copy demo levels or substitute a kit for the full original game.

### Godot Engine — P1
- Upstream: [godotengine/godot](https://github.com/godotengine/godot); review snapshot: `1d0a6fe97e8e19781f4915dafa6f745f795ce73e`.
- License: MIT code; retain third-party notices.
- Role: Official Godot source, engine reference.
- Adoption boundary: Use matching version/tag for each project, engine docs and existing binaries; do not build from moving master or migrate game engine just because this reference was added.

### Terrain3D — P1
- Upstream: [TokisanGames/Terrain3D](https://github.com/TokisanGames/Terrain3D); review snapshot: `ea9067bfcecf8f91d2db0cf96697b4ff7010f5a7`.
- License: MIT code; review assets/dependencies.
- Role: Godot high-performance terrain GDExtension.
- Adoption boundary: Pilot same seeded landscape with native collision/navigation and terrain streaming; compare APK architecture/ABI, render compatibility and frame time before promotion.

### ProtonScatter — P1
- Upstream: [HungryProton/scatter](https://github.com/HungryProton/scatter); review snapshot: `7198cc00078ebde61307578137c3f35223c6e438`.
- License: MIT addon; bundled textures may carry separate Textures.com terms.
- Role: Godot procedural scene scattering addon (GitHub mirror).
- Adoption boundary: Use seed-controlled vegetation and props, density and distance limits; verify navmesh and draw/instance counts; do not redistribute restricted source textures separately.

### Material Maker — P1
- Upstream: [RodZill4/material-maker](https://github.com/RodZill4/material-maker); review snapshot: `bc8ed144edba4229d50913ad485664b7bc40b6af`.
- License: MIT unless otherwise specified; verify per-file materials/assets.
- Role: Desktop procedural material and texture authoring.
- Adoption boundary: Create original node graphs and calibrated PBR maps, bake mobile-friendly texture atlases and compare under approved lighting; verify downloaded graph and source image rights.

### Kenney Starter Kit City Builder — P1
- Upstream: [KenneyNL/Starter-Kit-City-Builder](https://github.com/KenneyNL/Starter-Kit-City-Builder); review snapshot: `4535092b740b378b700efd9df9e27a631815b84a`.
- License: MIT code; README identifies bundled assets as CC0; verify file provenance.
- Role: Godot building and persistence mechanics reference.
- Adoption boundary: Review placement/removal, grid, camera, MeshLibrary and save/load; adapt mechanics to original Frontier buildings, test invalid placement, rollback and saves on Android.

### gsplat — P3
- Upstream: [nerfstudio-project/gsplat](https://github.com/nerfstudio-project/gsplat); review snapshot: `512d366b67073d77ca099ede742683c165dfc23b`.
- License: Apache-2.0 code; separately verify captures, data and dependencies.
- Role: CUDA Gaussian-splatting research/desktop authoring.
- Adoption boundary: Optional licensed capture and offline desktop evaluation; not a production mobile environment pipeline. Profile size and convert to optimized native geometry if appropriate.

### Nerfstudio — P3
- Upstream: [nerfstudio-project/nerfstudio](https://github.com/nerfstudio-project/nerfstudio); review snapshot: `50e0e3c70c775e89333256213363badbf074f29d`.
- License: Apache-2.0 code; verify models/data/dependencies.
- Role: Desktop NVIDIA/CUDA neural scene reconstruction.
- Adoption boundary: Test rights-cleared local images for geometry/reference only; avoid remote hosts and mobile runtime training; validate reconstruction and export provenance.

### Open3D-ML — P3
- Upstream: [isl-org/Open3D-ML](https://github.com/isl-org/Open3D-ML); review snapshot: `a3d0f7a51d4eef0b94b9000a7d74af05e2d54c4f`.
- License: MIT license file; GitHub metadata NOASSERTION; verify all files/models/data.
- Role: Research point-cloud processing and segmentation.
- Adoption boundary: Use only when specific original point-cloud/asset processing need is proven; no automatic dataset downloads, training, or Android runtime. Prefer simpler offline geometry tools.

### Three.js — P2
- Upstream: [mrdoob/three.js](https://github.com/mrdoob/three.js); review snapshot: `66e8c9b1d96946332886b8d14f13aff911b8efc1`.
- License: MIT code; verify examples/assets.
- Role: Web 3D rendering and prototype library.
- Adoption boundary: Use for standalone approved browser previews and web apps, not a replacement for native Godot Android. Pin stable version; no remote CDN in offline games.

### TripoSR — P1
- Upstream: [VAST-AI-Research/TripoSR](https://github.com/VAST-AI-Research/TripoSR); review snapshot: `107cefdc244c39106fa830359024f6a2f1c78871`.
- License: MIT per upstream code/model statement; verify weights, dependencies and inputs.
- Role: Local single-image 3D reconstruction candidate.
- Adoption boundary: Use authorized original art inputs for rough meshes, then retopology, clean normals, UVs, materials, LOD, rigging and visual acceptance; no default external generator or cloud.

### InstantMesh — P2
- Upstream: [TencentARC/InstantMesh](https://github.com/TencentARC/InstantMesh); review snapshot: `08822c52fdc399b93ea00e4fa9e596344ed52ccc`.
- License: Apache-2.0 code metadata; verify pretrained weights and dependencies separately.
- Role: GPU single-image multi-view mesh reconstruction.
- Adoption boundary: Pilot rights-cleared original character/prop images locally on supported GPU; inspect silhouette/multi-view consistency, texture and topology; optimize and rig for mobile.

### TRELLIS — P1
- Upstream: [microsoft/TRELLIS](https://github.com/microsoft/TRELLIS); review snapshot: `193e0502b5cb3eb5997ec457d5340e95d09b158e`.
- License: MIT code; verify weights, submodules, dependencies and outputs separately.
- Role: GPU 3D generation/reconstruction authoring candidate.
- Adoption boundary: Local pilot with supporting NVIDIA GPU (upstream specifies >=16 GB VRAM); export/edit original GLB or mesh, compare against immutable art target, rig/retopologize/LOD and test device. No training stack in APK.

### MCP for Blender — P1
- Upstream: [ahujasid/mcp-for-blender](https://github.com/ahujasid/mcp-for-blender); review snapshot: `ed60f22a78d1a30e57178622092dcb6bda0fa9e6` (existing catalog pin retained).
- License: GPL-3.0 (GitHub metadata); separate privacy/service terms.
- Role: Existing reviewed desktop authoring candidate.
- Adoption boundary: Keep existing pin and telemetry/privacy rules; no duplicate or automatic upgrade from reel.

### Unity MCP — P2
- Upstream: [CoplayDev/unity-mcp](https://github.com/CoplayDev/unity-mcp); review snapshot: `0572c1f659fbebbb2712f71bc5ce29ad39d2f244`.
- License: MIT code metadata; verify plugins/services separately.
- Role: Editor bridge for already-approved Unity projects.
- Adoption boundary: Review stable compatible release rather than blindly using beta; use only in isolated Unity project, least-privilege local tools, no external transmission or auto-install. No Godot migration.

### Babylon.js — P2
- Upstream: [BabylonJS/Babylon.js](https://github.com/BabylonJS/Babylon.js); review snapshot: `7a9e88ed79c0498225f288a0d314a6b382a84fed`.
- License: Apache-2.0 code; verify dependencies/examples/assets.
- Role: Browser 3D game/rendering engine.
- Adoption boundary: Use for standalone web prototype and asset previews if already appropriate; pin compatible stable release and bundle offline assets; do not migrate native projects.

### Godogen — P1
- Upstream: [htdt/godogen](https://github.com/htdt/godogen); review snapshot: `07eaa1d11e82dc15bfdee1fcda994ec09cb6d965`.
- License: MIT code; verify separate asset generation dependencies, models and outputs.
- Role: Cross-engine agent skills and asset authoring guidance.
- Adoption boundary: Review selected engine-guide and asset-gen files as references; prefer local existing assets and approved tooling. Paid image/API services, local GPU downloads and provider calls require separate authorization; no auto-install.

### Kenney Starter Kit Racing — P2
- Upstream: [KenneyNL/Starter-Kit-Racing](https://github.com/KenneyNL/Starter-Kit-Racing); review snapshot: `2f2e5f2646dda89cb21d4e8539bab60c6e955dc8`.
- License: MIT code; README identifies bundled models/SFX as CC0; verify file provenance.
- Role: Godot vehicle-control and track-building mechanics reference.
- Adoption boundary: Use only for original vehicle/racing features; investigate controls, camera, GridMap and particles with touch and performance gates. Do not reuse demo layout or visual identity.

## Shared adoption sequence (Claude and Codex)

1. Reuse the approved engine/version and studio-native systems; compare existing implementations first. For Frontier and relevant Godot games prioritize Terrain3D, ProtonScatter, Material Maker, city-builder reference, compatible physics and original asset creation. Evaluate starter-kit mechanics, not levels or game identity. Curate original and appropriately licensed assets only; preserve the approved art bible.
2. Use an immutable, original reference scene and per-project budgets. Run one isolated authoring pilot (e.g. terrain/navigation, material atlas, or original prop mesh). For local AI mesh generation verify hardware, model/file license, privacy and dependencies; never send user files or prompts to an external service without authorization, never embed training/reconstruction stacks in Android APKs. Keep authoring fallbacks via Blender and native Godot.
3. Both agents consult the same pinned review sources and compatible stable releases. For Godot use existing editor/CLI and GDScript or reviewed GDExtension; for web use equivalent local browser/renderer checks; for Unity MCP only when the project is already Unity, use native reviewed integration or Unity editor/CLI fallback. For Godogen use same reviewed portable skills or consult the source as reference; no paid provider activation, automatic install, or unbounded compute. Do not replace studio QA, signing, release or owner checkpoints with external workflow defaults.
4. Pilot a playable representative scenario on the target Android device/emulator; compare fixed-camera screenshots and motion, FPS/frame time, memory, size, collision/navigation, saves, import fidelity and actual controls. Capture evidence and rollback; register compatible original outputs and promote only with real verification. Separate desktop/web-only candidates from production runtime; do not force technology into an incompatible existing game.
