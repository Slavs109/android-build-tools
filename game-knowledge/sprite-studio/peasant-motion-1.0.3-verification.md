# Peasant Motion Studio 1.0.3 verified preview

Canonical source: Slavs109/Sprite-studio, branch peasant-motion-demo, final code commit 61fdd7cf9661a35a294ff3854a8e250571a579e7. Immutable original model at 99c78b07c01463b499fc5a767c840cc34bd91836. Source paths in peasant-motion-preview.md. Authorship and dependency licenses unchanged. The final revision upgrades the desktop-tooling Pillow pin to 13.0.0 and exposes current playback speed in the Android accessibility name.

Verified CI: https://github.com/Slavs109/Sprite-studio/actions/runs/51966828654, security passed, Android lint/build passed, signature v2 verified, emulator install/launch and 1/1 Maestro flow passed, offline launch with live 3D verified. Five static tests and local Chromium portrait/landscape + all ten controls + changing walk frames passed. Emulator screenshot reviewed; idle face/limb deviations remain known art-pilot limitations. Android offline process PSS snapshot 81,025 KiB, not a physical device benchmark.

Download: https://github.com/Slavs109/Sprite-studio/releases/download/peasant-motion-v1.0.3-preview/PeasantMotion-1.0.3-preview.apk
770618 bytes, SHA256 523a1ef4052cb5f2dfbd8d5853d2384cf5dbe9dc6d080649bd248ef81e173d01. Released download checksum confirmed. Test signing only, package com.slavs109.peasantmotion; Tiny Kingdom unaffected.

Lessons: dependency scan caught old unrelated desktop Pillow pin; upgrade to patched 13.0.0. Actual screenshot showed correct speed change but UIAutomator exposed a static accessible label; update the dynamic accessible name and assert the real state, rather than weakening the regression test. Emulator boot displayed transient adb connection warnings then recovered and performed actual successful install and launch. No failed gate waived.
