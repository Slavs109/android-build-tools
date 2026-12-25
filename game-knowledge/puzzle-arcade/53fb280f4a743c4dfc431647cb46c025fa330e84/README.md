# Puzzle Arcade premium preview

The immutable application revision in source.json is canonical. Use the linked project files together. The UI depends on the application DOM, profile schema and Android bridge. References keep the code, verification fixtures, game-specific assets and Sound usage terms together without forking ownership or maintaining divergent copies.

## Integration
Load arcade/puzzles/moments.js after the board container exists. Use PuzzleMoments.pop(tile, index, wrong) on changed tiles. The bounded replay view accepts visible snapshots only. See tests/browser/moments.cjs for all 18 routes. arcade/feedback.js loads relative Vorbis files, observes reduced motion and writes the calm class for slow rendering. See tests/browser/feedback.cjs and pacing.cjs. The Java session adapter shares the LAN handshake with bonded RFCOMM devices. Never enable scanning or persist addresses for this flow.

## Verification
Run node --test tests/*.test.cjs from the application root. Serve app/src/main/assets over loopback and set TEST_ORIGIN to its URL with trailing slash, ARCADE_URL without trailing slash, TOWN_URL to arcade/town/index.html and CHROMIUM_PATH to a compatible local browser. Run the scripts under tests/browser individually. The paired UI test simulates the native bridge. Physical pairing, upgrade certificate and device frame pacing remain separate gates.

## Published test evidence
[Run 51733831070](https://github.com/Slavs109/Sodoku/actions/runs/51733831070) passed security, 99 Node cases, Java loopback, lint, build, APK verification and three Maestro flows (397.69 seconds). Reviewed the emulator contact sheet and launch hierarchy. The startup capture includes the system immersive mode prompt. No app ANR or fatal exception found in captured startup logcat. Emulator startup PSS 77,668 KiB. All 24 startup frames were janky (median 69 ms). Profile cold start on hardware before production. Desktop pacing samples cannot establish Android 60 FPS.

[2.0.155 preview](https://github.com/Slavs109/Sodoku/releases/tag/v2.0.155-preview) is a temporary debug-signed test build of 1,028,578 bytes. Build and re-downloaded release checksums verified. APK SHA-256 797c2a43de13b5c503fa1f85392d77c754e76133028615f88903ef8df73ea143. Certificate SHA-256 b8df2e3eae04dd36c60d1abbbd03792924804cd73875a695fc948c8cccef2303. The 68-entry asset payload differed from the preceding release. Keep the payload comparison gate for subsequent WebView releases. Production remains blocked by incomplete original signing credentials.
