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

For production callers, pin the reusable workflow to a reviewed commit SHA. This initial workflow has not yet been validated against a caller repository. Signature verification is not an emulator installation test.
