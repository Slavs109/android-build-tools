# Local art review v1

The canonical studio-owned implementation lives in android-build-tools under studio-runtime/control/lab. Git records the introducing commit and author. No independent redistribution license is granted for new studio code. Claude and Codex use the same localhost /lab/ interface and JSON evidence.

Compare two versions with orbit, zoom, mesh toggles, tint, texture visibility, morph weights, skeleton overlay and animation clips. Export each outfit, weapon or armor option as a named mesh, or export separate model versions. Animals and creatures use the same GLB workflow. Use trusted self-contained GLB files up to 64 MiB with embedded PNG/JPEG textures. External buffers, Draco, Meshopt and KTX2 decoders are unsupported. Keep model complexity reasonable for integrated graphics. Use a browser with WebGL2.

Select Pending to request a review. Record reviewer and rationale in notes and use Approved or Rejected for the exact displayed variation. These are local artistic decisions and do not publish or edit originals. The append-only UI stores decisions and model revisions by SHA-256 in IndexedDB for this browser profile and origin. Other machines and other origins have independent data. Browser cleanup or quota eviction can remove drafts. Export JSON and archive original GLBs separately with the asset passport. JSON includes configuration and digest, without file bytes. Technical, licensing, mobile and production gates remain separate.

The included CC0 Army Chess example is copied unchanged from Slavs109/Sodoku commit 1b9c67e441104f57622cc8baef35f7169a4d3162 at app/src/main/assets/chess/army-models.js. Source SHA-256 is 37477a8d1c7ed6774b59318573ac9f1f23e6aa563167ec791acc761c44193ed7. See art/army-chess/ARMY_CHESS_ASSETS.md and create-army-models.py there for licensing and editable source. The six static figures have no skin or clips. Lab lighting and palette are preview settings.

The checked-in offline lab.js bundles source.js and three 0.180.0 under the adjacent MIT notice. To rebuild, install three@0.180.0, esbuild@0.25.12 and playwright-core@1.56.1 into a separate npm prefix with --ignore-scripts. Set NODE_PATH to that prefix's node_modules and run node build.cjs then node test.cjs from the lab directory with Chrome installed. Serve only index.html, lab.css, army-models.js and lab.js for runtime. No external service is required.

Local Chrome smoke tests with a temporary profile and software rendering passed for both panels, mesh visibility, review persistence, switching miniatures, GLB upload, clip pause and revision reload. Rigged characters, production textures, morphs, artistic fidelity and physical GPU performance still need representative assets and independent review.

## Local gallery extension

GET /gallery returns an array of flat GLB filenames. Allow only letters, numbers, underscores and hyphens before .glb. GET /gallery/<filename> supplies the selected binary from a separate, trusted local directory. Keep proprietary binaries and private manifests outside git. The local pilot records source commits, SHA-256 and licenses in Assets/Gallery-sources.json outside the repository. Only import models authorized for the dashboard's audience.

The interactive joint editor freezes playback at the current frame. Select a named bone and set its XYZ offsets in degrees. Play, seek, switch clips or reset to clear the pose. Decisions include clip time, pose offsets and equipment alongside the content digest. Speed controls affect playback only. The frame loop limits animation updates to about 30 Hz and renders static scenes on demand.

The public Sprite-studio assets/3d/modular-knight/v4 catalog at commit 07bd1d4068a380720a31b8669abd8567cfef4994 supplies 22 outfits. The pilot verifies the decompressed GLB digest, embeds equipment.json as scenes[scene].extras.studioEquipment in the local derivative and preserves the source. Equipment options use the named slot lists, hood and hair compatibility and two-handed exclusions. Other models expose individual mesh toggles. No model bytes are embedded in this extension.

Set LAB_GALLERY to the local pilot folder before running test.cjs to exercise gallery models in addition to synthetic tests. LAB_SCREEN optionally points to a private PNG capture. Chrome verified seven GLBs, joint editing, clip switching, seeking, speed selection, preset swaps and two-handed offhand exclusion. Review records persisted across reload in a disposable profile. No actual artistic approval was issued. All-pose equipment fit, mobile GPU performance, arbitrary morph targets and artistic acceptance still need separate review.

## Windows control update
The gallery now reads approved local GLB entries against Assets/Gallery-sources.json checksums. Local artwork and private source metadata stay outside Git. Seven licensed or studio-supplied gallery models were exercised through temporary Chrome profiles with skeleton posing, modular loadouts, offhand exclusion, timeline scrubbing, animation speed and history. No real asset was artistically approved. The browser stores reviews and uploaded versions locally in IndexedDB. Export evidence before changing device, browser profile or origin. Server-side multi-reviewer synchronization remains a separate feature.

The offline bundle also includes @noble/hashes@1.8.0 under the adjacent MIT notice for GLB fingerprints when browser Web Crypto is unavailable. Install that pinned dependency alongside the existing lab dependencies to rebuild. Set LAB_GALLERY to the local gallery directory for the seven-model test.
