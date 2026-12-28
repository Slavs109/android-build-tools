# On-device performance recorder (Godot 4)

`perf_report.gd` records three minutes of ordinary play on a real phone: frame times (median, p95, p99, share at 60 and 30 FPS),
memory, draw calls, Android thermal status and battery level in ten-second windows. It is opt-in, stays on the device, and leaves a
reading out when the phone does not provide it.

1. Add it as a child node and call `sample(paused)` every frame.
2. Start it from a settings button with `start()`. Listen to `finished(report)`.
3. Show `summary(report)` and offer to copy the JSON.

First used in Hollowmere RC4. Emulator results are never evidence of phone performance.
Test: `godot --headless --path game-core/godot/diagnostics --script perf_report_test.gd`
