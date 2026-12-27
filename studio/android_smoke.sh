#!/usr/bin/env bash
# Install an APK on the running emulator, launch it, and fail on a crash or script error.
# usage: android_smoke.sh APK PACKAGE OUTDIR
set -euo pipefail
apk=$1 pkg=$2 out=$3
mkdir -p "$out"
adb logcat -c
adb install -r "$apk"
adb shell monkey -p "$pkg" -c android.intent.category.LAUNCHER 1 >/dev/null
sleep 60
adb exec-out screencap -p > "$out/launch.png"
adb shell dumpsys meminfo "$pkg" > "$out/memory.txt"
adb shell input tap 400 400
sleep 5
adb logcat -d > "$out/logcat.txt"
grep -E 'TOTAL( PSS)?:' "$out/memory.txt" | head -2 || echo "no memory total reported"
diagnose() {
  echo "--- crash buffer"; adb logcat -b crash -d | head -70
  echo "--- first engine and fatal lines"; grep -E " godot *:|Godot|SCRIPT ERROR|USER ERROR|Fatal signal|FATAL EXCEPTION|has died" "$out/logcat.txt" | head -60
}
adb shell pidof "$pkg" >/dev/null || { echo "FAILED: app is not running"; diagnose; exit 1; }
if grep -E "FATAL EXCEPTION|SCRIPT ERROR|Parse Error|Fatal signal|shader failed to compile|Program linking failed" "$out/logcat.txt"; then echo "FAILED: errors in logcat"; diagnose; exit 1; fi
# A black or single-colour screen means the game did not render.
python3 - "$out/launch.png" <<'PY'
import sys
from PIL import Image, ImageStat
spread = max(ImageStat.Stat(Image.open(sys.argv[1]).convert("RGB")).stddev)
print(f"screen colour spread {spread:.1f}")
sys.exit(0 if spread > 20 else 1)
PY
echo "PASSED: installed, launched, rendering, no crash after 65 s"
