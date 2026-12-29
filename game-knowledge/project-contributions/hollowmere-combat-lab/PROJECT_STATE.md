# Hollowmere Combat Lab — project state

Current approved scope: standalone minimal prototype, one original knight vs one original skeleton. Owner chose this deliberately to refine combat before adding content back. Full Hollowmere main and wildlife review branches remain untouched.

Development branch: combat-lab. Android package com.slavs109.hollowmere.combatlab, versionName 0.1.0, versionCode 1. Permanent-in-scope internal signing certificate SHA256 097fa5daa9212be8a28364ea95577debf284afb11c2e967ed5644641da55026d. Increase versionCode for future delivered updates without changing app ID or certificate. Private key/passphrase backed up owner-only outside Git; never expose credentials. This signer is not a production full-game signer.

Current implemented native loop: movement, three-step melee combo, directional dodge, telegraphed skeleton strike/recovery, actual damage feedback, victory/defeat/reset. 25/25 fresh native source and 25/25 exact signed compiled APK desktop tests. Actual 4 scene screenshots show start, real attack telegraph, real defeat/victory. Source asset receipts and screenshots available. Phone build 27,254,978 B, SHA256 e2e46a3a4de768679deae40041751d91a760e0c93848384a76702b9051fea881. ARM64 Android, nonproduction preview only.
 
Next owner-guided refinement: feel and read of duel. Visual review suggests lower/offset camera and clear fighter ground silhouettes at close contact. Mobile hints already hidden when mobile OS feature present. Do not add unrelated systems or armor/campaign until owner requests it. Native Android install/touch/thermal/FPS/emulator/Maestro remains unavailable; no stable release claims.
