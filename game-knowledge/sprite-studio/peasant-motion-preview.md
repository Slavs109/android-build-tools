# Sprite Studio peasant motion review app

Project-scoped contribution reference (canonical source, not duplicated):
- Repository: Slavs109/Sprite-studio
- Commit: e991a5e3a1feb55fb1911a67be7506ea46429fe6
- Branch: peasant-motion-demo
- Source files: web/viewer.js, app/src/main/java/com/slavs109/peasantmotion/MainActivity.java, app/src/main/assets/, scripts/test_assets.py, scripts/test_viewer.py, scripts/device-check.sh, .maestro/movement.yaml.
- Original peasant model: commit 99c78b07c01463b499fc5a767c840cc34bd91836; GLB SHA256 3206402a3230748137c426ec8a7d0335638ccbdee9251e88bc6bddc2459f44d9.
- Authorship: original user-project code and character reconstruction; Three.js 0.180.0 MIT, esbuild 0.25.12 MIT build-only. Original model provenance and TripoSR MIT licensing are recorded in the referenced asset README.
- Reuse: Three.js offline GLB animation viewer via isolated WebView, camera orbit, speed, autoplay, motion buttons, no Android permissions. No copy of bundled binary/third-party code required; immutable source reference avoids drift.
- Verification: five static asset tests and local Chromium rendered frame changes, ten controls, playback, zoom, autoplay and portrait/landscape passed; Android CI pending run 51965607726. Do not claim Android verification until run succeeds and reports are reviewed.
- Existing artist pilot limitations remain; no production approval. Separate app ID. Test signing only. Main project and asset branch untouched.
