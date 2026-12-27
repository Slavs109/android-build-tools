# Asset factory tools

## Catalog and gates (`studio/catalog.py`, standard library only)

```
python3 studio/catalog.py build game-assets       # writes game-assets/catalog.json
python3 studio/catalog.py search game-assets --skeleton ID --clip walk
python3 studio/catalog.py validate game-assets    # exit 1 on any rejection
```

Rejects: unaccepted licence, no source, CC BY without author or attribution, broken references, triangle/material/bone/texture budgets (values in `BUDGETS`, a starting point not measured on a device), textured meshes without UVs, bad or unnormalized joints/weights, size outside 0.02 to 100 m, compressed or sparse data it cannot read. Rebuild `catalog.json` after changing assets.

Not automated: topology, clipping, collision, LOD, visual consistency, deformation quality, full glTF conformance (use the Khronos validator for that; not run here). Size is measured in bind pose for skinned meshes and ignores animation. Licence and source are per pack, taken on trust from `pack.json`. Audio, fonts and shaders are not cataloged (`studio/assets.py` indexes them). Model previews appear only if a same-named `.png` sits beside the model.

## External tools

Web lookup 2026-12-26. None was installed or run. This machine has no GPU. Recheck terms before use.

| Tool | License (code; weights/output) | Hardware | Cost | Integration | Status |
|---|---|---|---|---|---|
| [MCP for Blender](https://github.com/ahujasid/mcp-for-blender) (was blender-mcp) | GPL-3.0-or-later from 2.4.0, MIT up to 2.3.4. Third party. Minimal anonymous telemetry on by default | Blender 3.0+, Python 3.10+, uv | Free; optional paid generators and cloud rendering | MCP server plus Blender add-on | not tested |
| [Godot MCP (Coding-Solo)](https://github.com/Coding-Solo/godot-mcp) | MIT | Local Godot, Node (`npx`) | Free | MCP: launch editor, run project, read debug output | not tested |
| [MotionBricks](https://github.com/NVlabs/motionbricks) | Apache-2.0 code; NVIDIA Open Model Agreement weights (commercial use allowed, terms apply); sample motions evaluation-only | NVIDIA GPU (TensorRT; demos tested on RTX 4090) | Free | Offline baking and retarget; SOMA and G1 skeletons, not our rigs | not tested |
| [Meshy](https://www.meshy.ai/pricing) | Hosted service. Free output CC BY 4.0 (credit Meshy); paid output private, customer-owned | None local | Free: 100 credits/month, up to 10 Meshy 6 Lite downloads. Pro listed at $20/month, $12 billed yearly on sale | Web, API and MCP on paid plans | not tested |
| [TripoSR](https://github.com/VAST-AI-Research/TripoSR) | MIT code and model | About 6 GB VRAM per image | Free | Python: image to mesh; needs cleanup and budgets check | not tested |
| [Hunyuan3D 2.1](https://github.com/Tencent-Hunyuan/Hunyuan3D-2.1) | Tencent community license: **no license in EU, UK or South Korea**; separate license above 1M monthly active users ([text](https://github.com/Tencent-Hunyuan/Hunyuan3D-2.1/blob/main/LICENSE)) | VRAM: 10 GB shape, 21 GB texture, 29 GB both | Free weights | Python, HTTP API, ComfyUI. Avoid for globally released games without legal review | not tested |
| [TRELLIS.2](https://github.com/microsoft/TRELLIS.2) | MIT code and weights; NVIDIA dependencies (nvdiffrast/nvdiffrec) have their own terms, [commercial question raised](https://github.com/microsoft/TRELLIS.2/issues/22) | NVIDIA GPU 24 GB+, Linux | Free | Python, ComfyUI | not tested |
| [Mixamo](https://helpx.adobe.com/creative-cloud/faq/mixamo-faq.html) (FAQ dated 2021) | Royalty-free in projects; do not redistribute raw files (so not in this repo); [no ML training](https://community.adobe.com/questions-696/mixamo-faq-licensing-royalties-ownership-eula-and-tos-589400) | Browser | Free with Adobe ID (not Enterprise/Federated) | Manual web rig and download; humanoids | not tested |
| [ComfyUI](https://github.com/comfy-org/comfyui) | GPL-3.0; each model has its own license | README: large models from 4 GB VRAM + 8 GB RAM, model dependent | Free local; paid cloud and API nodes | Local API, CLI, MCP | not tested |
| [Material Maker](https://github.com/RodZill4/material-maker) | MIT | GPU; 1.4 needs Vulkan ([author's note](https://rodzilla.itch.io/material-maker)) | Free | Desktop graph editor, exports PBR textures | not tested |
