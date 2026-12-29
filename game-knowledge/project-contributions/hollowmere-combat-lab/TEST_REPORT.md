# Combat Lab 0.1.0 internal preview test evidence

**Narrow scope:** one player, one skeleton, one bounded arena, no campaign or unrelated content.

## Verified
- Godot 4.8-stable clean import, source actual SceneTree tests 25/25. Actual touch drag/multitouch attack/dodge and neutral release, reset during held joystick; real keyboard movement; out of range miss; real enemy warning windup, evade strike, death and body disable; player hit combo and victory; eight rounds with exactly two actors.
- Exact signed APK's assets-only compiled Godot runtime reconstructed without source overlay. External actual duel fixture again passed 25/25, eight rounds and real three-hit combo.
- Four actual desktop GL captures: start, warning, defeat and victory. Real defeat after nine enemy hits, victory after four player hits, HP88. 91–99 draws, 19,461–19,545 rendered primitives and ~111.90–113.69MiB desktop renderer static counter. These are software renderer counters, not Android FPS/PSS.
- Independent visual check: pass for minimal prototype, provisional 77/100 on narrow visual/readability scope. Improve camera angle and close fighter separation in the next owner-approved iteration. Keyboard hints appear on desktop only.
- APK 27,254,978B, SHA256 e2e46a3a4de768679deae40041751d91a760e0c93848384a76702b9051fea881. 145 CRC valid entries; no test helper packaged, 32 runtime assets in exact payload.
- Android package com.slavs109.hollowmere.combatlab, code1/name0.1.0, nondebuggable release template, API24/36, ARM64 only. No uses-permission entries in AAPT permissions. v2/v3 signing verification with dedicated fixed certificate SHA256 097fa5daa9212be8a28364ea95577debf284afb11c2e967ed5644641da55026d; ZIP and all native ELF LOAD segments 16KiB aligned.
- Free official Godot export template verified publisher SHA256/SHA512; official Google SDK build-tools 36.1.0/API36r2.

## Not verified
No physical Android device connected, no emulator/KVM or Maestro here. No actual Android install, touch, PSS/FPS/heat or in-place upgrade was mechanically exercised. Dedicated unchanged package+signing cert and strictly increasing versionCode are necessary to enable ordinary Android in-place updates; retain the same signer and do not uninstall existing lab. Existing full game and wildlife review remain separate packages and are not replaced. This candidate is an internal test APK, not production or stable 1.0. No public release published.
