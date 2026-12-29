# MakeHuman / MPFB2 humanoid production route

Status (2026-12-28): **registered; executed one successful desktop generation and Godot import pilot; visual and mobile approval pending**. These entries already existed in both studio catalogs. No APK or existing production character is changed.

## Tool selection

1. Reuse existing original [Sprite Studio 3D citizens](https://github.com/Slavs109/Sprite-studio/tree/main/assets/3d) and their approved art first.
2. For a missing body/face/age/build variation, evaluate MPFB2 in Blender (first choice; minimum Blender 4.2, reviewed source [30c159e](https://github.com/makehumancommunity/mpfb2/tree/30c159e4632ce72a6c0c6ec9650987cf432608cc), manifest version 2.0.18). Standalone [MakeHuman](https://github.com/makehumancommunity/makehuman/tree/a8bc2d54ff0ac92e78ff71431b1023eda42bf482) is the alternative; import a reviewed MHM or supported exchange file offline through MPFB/Blender. Neither ships in Android.
3. Review exact package hash/version, upstream code/dependency licenses and independently sourced clothes, hair, targets, textures and rigs. MPFB manifest declares GPL-3.0-or-later; MakeHuman code and generated/bundled asset licensing are separate. Prior catalog indicates CC0 bundled assets; verify exact files and retain license receipts before using them. No CC0 assumption for community assets. No cloud, socket server, paid service or automatic installer.

## One-character pilot

- Use a clothed original dark fantasy adult ranger as provisional role, following the approved [3D semi-realistic chibi style](art/semi-realistic-3d-chibi-fantasy.md) only for projects authorized for that direction. Start at 3.5 anatomical heads high; preserve believable anatomy and readable silhouette. Use existing approved style otherwise.
- Use a reviewed, enabled MPFB installation and save a dressed character to `human.ranger.json`. This preset should reference cleared assets and have a built-in rig. Preserve the editable preset, source checksums, version and receipts.
- Run in a clean desktop test workspace with Blender, no untrusted blend files or enabled scripts:

```sh
blender -b --python-exit-code 1 --python scripts/humanoid-pilot.py -- --check
blender -b --python-exit-code 1 --python scripts/humanoid-pilot.py -- --preset /path/human.ranger.json --output /path/new-pilot
```

The script intentionally fails closed on missing/mismatched add-on and existing output. It generates only raw staged source; its generation path requires a real MPFB installation and is not yet runtime-verified. Review the upstream [HumanService API](https://github.com/makehumancommunity/mpfb2/blob/30c159e4632ce72a6c0c6ec9650987cf432608cc/docs/services/humanservice.md). For MakeHuman fallback, use the reviewed MPFB MHM import UI and save the same preset; if neither works, use the original citizen generator, never claim an MPFB result.

## Style, rig and wardrobe adaptation

- Maintain body/face/hair/outfit/headwear/gear objects separately, plus armor, boots and accessories as needed; hide underlying body geometry per outfit and test layering. Refit garments for different morphs; do not promise shared fit across different body proportions.
- Preserve MPFB source and make a duplicate for stylization; adjust mesh, joints and skin weights together. Keep canonical Sprite Studio 43-joint citizen rig, attachment sockets, rest transforms and 38 motions + 3 aliases as the target where appropriate. Map donor bones to existing joint names; bake onto the target deform rig, preserve clip timing and root motion, and check contact, shoulders, elbows, knees, fingers and equipment. Use existing retargeter/rig JSON/wardrobe index as references; do not assume MPFB is already compatible. Keep facial or additional control bones only if justified by game budgets.
- Bake game-ready materials (not procedural Blender-only shaders), retain editable source, match project budget for triangles, bones, material slots and textures. Compare to current citizen library's 4,768–7,276 triangles and 43 joints as a baseline, not a hard requirement for all games. Export only the reviewed deform rig and selected modules to GLB, reuse animation data, build LODs where measured useful.
- Validate using existing Sprite Studio GLB/citizen validators (adapt fixture-specific expectations only with tests), glTF Validator and isolated Godot import; check weights, hierarchy, transforms, named sockets, animated garments, idle/walk/run/attack/interact and equipment changes. Capture neutral front/side/3-quarter and animation frames, then compare against approved target art and original in-engine asset. Record mobile crowd performance, memory and actual on-device results before promotion.
- Register approved original/adapted output in Sprite Studio with source, hashes, provenance and existing asset QA/release standards. Obtain exact sample visual approval before bulk generation; never replace existing rigs/assets automatically.

## Current evidence and blocker

- Upstream pinned README and extension manifest inspected through GitHub; manifest identifies version 2.0.18, Blender >= 4.2 and optional local MakeHuman networking.
- Blender 4.3.2 available. Python compilation passed. Actual headless preflight returned exit 1 and `ready: false` because no MPFB add-on is installed/enabled. Direct upstream Git connection failed TLS certificate validation; do not disable verification. No real MPFB generation, outfit, render, retarget, Godot import or mobile performance result exists from this pilot.
- Next: on a trusted Blender host install the reviewed version from verified upstream with valid TLS/package checks; enable it, create one cleared preset, run the pilot, adapt and review one character. Use same script and evidence for both Claude and Codex. No bulk changes before approval.


## Successful follow-up pilot — 2026-12-28
The certificate issue was resolved using the workspace's trusted CA bundle (TLS verification remained enabled). Checked out the exact pinned MPFB source, built its Blender extension package and installed it into an isolated local Blender 4.3.2 user directory; preflight returned ready=true. Downloaded official CC0 system assets, reviewed their pack metadata and upstream asset license, generated a dressed MPFB preset and actually ran the shared pilot runner successfully. The [Sprite Studio source and pilot evidence](https://github.com/Slavs109/Sprite-studio/tree/94b41c42189af3665c37d8d555f7edc7463b4be7/assets/3d/mpfb-ranger-pilot) contains reproducible scripts, preset, logs and provenance. The user-facing review archive and actual render were saved separately; binaries are not yet in GitHub. 22 modular meshes, 53-joint MPFB donor rig, 39,178 triangles, three original pilot clips; GLB imported into isolated Godot 4.8 and all three clips played/seeked in a headless smoke test. CPU Cycles render inspected. Current sample is not canonical 43-joint retargeted, exceeds existing citizen triangle baseline, and requires wardrobe/deformation review, actual gameplay/mobile validation and exact owner art approval before bulk production. Prior blocker evidence above is historical, not current. No existing assets or game releases changed.

## Lessons from the premium witch prototype — 2026-12-28

Reference implementation: Sprite-studio branch `premium-witch-v1`, `assets/3d/premium-witch`. The owner has not yet approved its look; do not copy the style into bulk production before that.

- **Audit winding before export.** Run `python3 scripts/glb_winding_audit.py model.glb`. Blender draws back faces, Godot culls them, so inside-out parts pass every Blender render and fail in the engine.
- **Review in the engine as well as in Blender.** Take a Godot screenshot with a sky or reflection source; metals look black without one.
- **Use the CC0 base data directly.** MPFB's `base.obj`, targets, UV masks and weight tables give real eyelids, lips, teeth and expression units without running the GPL add-on.
- **Keep fingers out of clips.** Store grip angles in the manifest and pose the finger joints on equip, so one clip works for empty and full hands.
- **Skirts need a drape constraint, not only capsules.** Keep each skirt chain outside both legs' silhouette and cap its lag; hide legwear that a long skirt covers.
