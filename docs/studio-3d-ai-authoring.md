# AI-assisted 3D creation and scene reconstruction

Source: [Nick Saraev's reel](https://www.instagram.com/reel/DhLyfruh3X5/), reviewed 2026-12-28. Upstream README and license files checked at the immutable revisions below. These are candidate **desktop** tools, not installed or Android-certified dependencies.

| Resource | Review snapshot | Studio role |
| --- | --- | --- |
| [MCP for Blender](https://github.com/ahujasid/mcp-for-blender) | [ed60f22](https://github.com/ahujasid/mcp-for-blender/tree/ed60f22a78d1a30e57178622092dcb6bda0fa9e6) | Existing P1 GPL-3.0 bridge for original mesh/material/scene editing, rigging, and multi-view inspection. Reuse the existing entry rather than duplicate it. |
| [TRELLIS.2](https://github.com/microsoft/TRELLIS.2) | [75fbf01](https://github.com/microsoft/TRELLIS.2/tree/75fbf0183001ed9876c8dbb35de6b68552ee08bd) | P1 image-to-3D textured GLB and PBR authoring. Code MIT; review model weights, dependencies and output rights. Upstream specifies >=24 GB NVIDIA VRAM and a compatible CUDA environment; no Android inference. Preserve previous TRELLIS as a separate candidate. |
| [VGGT](https://github.com/facebookresearch/vggt) | [a288dd0](https://github.com/facebookresearch/vggt/tree/a288dd0f14786c93483e45524328726ab7b1b4ce) | P2 camera, depth, point maps and point-cloud/scene reference from images. Custom VGGT License v1; original VGGT-1B checkpoint non-commercial. Separate gated VGGT-1B-Commercial checkpoint is offered under commercial-use terms with restrictions. Inspect exact terms and seek authorized access before using it for releases. It is not a game-ready textured mesh generator. |

**2026-12-29:** the studio now has its own tested [live Blender connection](blender-live.md). Use it wherever this guide mentions Blender MCP; the package in the table was reviewed again and not installed.

## Shared authoring sequence

1. Start with approved art bible and measurable project budgets; inventory the studio library first. Use only original or individually rights-cleared reference images/photos; retain provenance, source hashes, tool and model revisions, applicable licenses and generation settings. Do not upload private files to remote demos or download gated weights automatically.
2. For a missing individual prop, use manual Blender modeling first or a reviewed local TRELLIS.2 pilot on supported hardware. Export a candidate GLB with base color/metallic/roughness and inspect material color space, texture assignments, seams and silhouette. For photographs of locations or objects, optionally use VGGT to estimate cameras/depth/points, verify scale with known references and convert only rights-cleared data to original, simplified geometry; do not mistake a point cloud for a usable mesh or copy an existing game's scene.
3. Use isolated local Blender (MCP if available) to refine proportions, normals, UVs, topology, pivots, materials, rigging/skinning and animation as required. Keep content telemetry off and `DISABLE_TELEMETRY=true`; disable unnecessary remote tools and use least privilege. No pipe-to-shell installers, unreviewed Python execution or external model/asset calls. Poly Haven and other asset providers are optional only with verified per-item provenance and authorized networking.
4. Export editable permitted source plus mobile-ready GLB; validate import, scale, axis, materials, triangle counts, texture resolution/compression, draw calls, LOD, collision and rig deformation. Record before/after fixed-camera images against the approved art and compare actual Android frame time, memory and APK size within the project's existing budgets. Quarantine failed or unlicensed output.
5. Commit only reusable original/appropriately licensed assets, scripts and provenance in the shared studio; project-specific/private inputs stay private. Record pilot result and keep/revert decision; production art changes require the existing art approval and exact-artifact release gates.

## Suggested pilots (approved scope only)

- **Sprite-studio:** one existing original prop concept to GLB; compare native Blender baseline and TRELLIS.2 candidate. Optional VGGT test using a rights-cleared multi-view capture, then rebuild simplified geometry and verify scale; retain no unauthorized raw photos. Make the result usable by both providers.
- **Tiny Kingdom / Frontier:** select a single original farmhouse, tree or prop within the approved visual direction. Use Sprite-studio for generation and cleanup; compare fixed views, LOD, mobile memory and frame times before any larger batch. Keep Tiny Kingdom main untouched.
- **Wizard Chess:** evaluate a single original sculptural piece or arena prop through the asset factory; verify silhouette, rig/capture animation, board readability and device performance. No wholesale art migration.
- **GMT800 Garage:** optional rights-cleared photos of the user's own part or truck for dimension/shape reference only; verify measurements and rebuilding by hand, not as guaranteed accurate engineering geometry. Keep existing app design and mobile budget.

## Provider parity and runtime boundary

Both Codex and Claude Code use the same catalog, asset routes, reviewed pins and evidence. When a compatible, reviewed local Blender MCP is configured, use its native MCP client with isolated scene and inspect actual renders; otherwise use Blender GUI or reviewed deterministic local Blender Python scripts and report the missing bridge. When the reviewed model runtime is unavailable or GPU/weight rights are unresolved, use original manual Blender, existing library meshes or approved licensed assets. Do not activate external services, costs, account applications or automatic installers. No model/tool installation, GPU inference, approved art promotion, project release or Android verification is implied by this registration.

Router: TRELLIS.2 appears on compatible Godot asset and desktop asset-authoring routes; VGGT is restricted to desktop asset authoring. Their allowlists are limited to existing compatible central profiles (Sprite-studio asset authoring and, for TRELLIS.2, the already-enabled Frontier asset pilot). Existing caller bundles must be synchronized through the studio router maintenance workflow before claiming deployment. Native fallbacks remain first. Existing routing is advisory, not installation or release certification.
