# Android build tools

Reusable GitHub Actions workflow for native Android Gradle projects. Builds, runs unit tests, optionally signs APKs, verifies signatures, generates SHA-256 checksums and publishes tagged releases.

## Caller setup

Add `.github/workflows/apk.yml` to each Android repository:

```yaml
name: APK
on:
  workflow_dispatch:
  push:
    tags: ['v*']
permissions:
  contents: write
jobs:
  apk:
    uses: Slavs109/android-build-tools/.github/workflows/android-apk.yml@main
    with:
      release: true
    secrets: inherit
```

For an unsigned release build, configure these Actions secrets in the calling repository: KEYSTORE_BASE64, KEYSTORE_PASSWORD, KEY_ALIAS, KEY_PASSWORD. Use the original app signing key to preserve update compatibility. Never commit keys. Without secrets, the workflow requires Gradle to produce an already signed APK.

Manual runs produce downloadable workflow artifacts. Tag pushes produce direct release assets. Set gradle-task to assembleDebug and apk-glob to '**/build/outputs/apk/debug/*.apk' for debug builds; debug signing is not recommended for production.

Inputs: java-version (17), gradle-task (assembleRelease), apk-glob, test-task (test; empty disables tests), release (false). Configure versionCode and versionName in each app before tagging. For a universal APK, configure the app's ABI splits accordingly.

For production callers, pin the reusable workflow to a reviewed commit SHA. This initial workflow has not yet been validated against a caller repository. The workflow now also runs a mandatory emulator smoke test before publishing.

## Emulator testing

The default emulator is Android 15 (API 35), x86_64, Google APIs. Override `emulator-api` when needed. Every collected APK must be independently installable on that emulator. The workflow installs each APK, launches its launcher activity, waits 15 seconds, checks the process and scans logcat for crash/ANR indicators. Screenshots and logs are uploaded as emulator-diagnostics, including on failure where available. This is a startup smoke test, not exhaustive UI testing. App-specific Maestro flows and ARM-only APK testing require additional configuration.
