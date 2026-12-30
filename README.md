# Android build tools

One reusable GitHub Actions workflow for Android apps. It builds, tests, signs, checks the APK on an emulator and publishes a GitHub Release with the APK as a direct download.

## What it does, in order

1. Optional Node setup and a `pre-build` command (for apps that bundle a web or React Native part).
2. Gradle test tasks, then the build tasks, with Gradle caching. `VERSION_CODE` is set to the run number plus `version-code-offset` so each build can install over the last.
3. Collects the release APKs, signs them with the `KEYSTORE_*` secrets when present, verifies each with `apksigner`, records the signing certificate and writes `SHA256SUMS.txt`.
4. Update check: downloads the newest earlier release and refuses to continue if the signing certificate changed, because users would have to uninstall and lose their data.
5. Emulator (Android 15, API 35, x86_64, by default) with hardware acceleration, 4 cores and 4 GB of memory. Before testing it waits for boot to finish, runs the post-boot compile job and waits for the load to drop, which prevents "System UI isn't responding" dialogs on a busy runner.
6. Installs the previous release, updates it with the new APK, launches, and fails on a crash or an ANR of the app. System ANR dialogs are dismissed with Wait and recorded.
7. Runs every Maestro flow in `maestro-flows` (default `.maestro`) against the signed APK.
8. Runs the app's own `device-script`, if given, for checks that need the app's knowledge, such as instrumentation tests or data surviving an update.
9. Uploads screenshots, screen layouts, logcat and Maestro reports as `emulator-diagnostics`, also on failure.
10. Publishes the release only when everything passed, attaches the APKs and checksums, and downloads them again to confirm the files are intact.

## Caller

```yaml
name: APK
on:
  push:
    branches: [main]
  workflow_dispatch:
permissions:
  contents: write
jobs:
  apk:
    uses: Slavs109/android-build-tools/.github/workflows/android-apk.yml@<commit sha>
    with:
      release: ${{ github.event_name == 'push' }}
      tag: v1.0.{code}
    secrets: inherit
```

Pin to a reviewed commit SHA. With `tag` empty, releases are published only for pushed `v*` tags.

| Input | Default | Use |
| --- | --- | --- |
| `java-version` | 17 | |
| `node-version` | empty | Installs Node when set |
| `pre-build` | empty | Shell command before Gradle |
| `test-task` | test | Space-separated; empty disables |
| `gradle-task` | assembleRelease | Space-separated; may also build debug and test APKs for `device-script` |
| `apk-glob` | release APKs | What is signed, tested and published |
| `emulator-api`, `emulator-target` | 35, google_apis | |
| `maestro-flows` | .maestro | Skipped if the folder is missing |
| `device-script` | empty | Runs on the emulator after the generic checks; `dist/`, `previous/` and `GH_TOKEN` are available, and so is the shell function `anr` |
| `check-update` | true | Previous release install and certificate comparison |
| `version-code-offset` | 0 | Added to the run number for `VERSION_CODE`, to stay above releases made by an older workflow |
| `release`, `tag` | false, empty | Publish a release; `{code}` in the tag becomes the version code, as in `v1.2.{code}` |

## Signing

Store the original app signing key as the secrets `KEYSTORE_BASE64`, `KEYSTORE_PASSWORD`, `KEY_ALIAS` and `KEY_PASSWORD` in each app repository. Never commit keys. Without the secrets, Gradle has to produce a signed APK itself. A different key from the one already released makes updates fail, and the update check stops the build before that can reach users.

## Writing Maestro flows

Put one flow per feature in `.maestro/`, each starting with `launchApp` (with `clearState: true` unless it tests persistence). Match on visible text or accessibility labels; for WebView apps the HTML `aria-label` becomes the accessibility label. Use `takeScreenshot` at the important screens; the images land in the diagnostics. Flows in subfolders are not run automatically, so a `device-script` can run them at the right moment, for example after an update or with airplane mode on.

## Studio rules
`AGENTS.md` holds the short rules every session loads, and `CLAUDE.md` only points to it. Details are in `docs/standards`, opened when a task needs them. To give a game the same rules, run `python3 scripts/sync-standards.py PATH_TO_GAME` to preview, then add `--apply`. Add `--drop-copies` to remove old pasted sections that match the shared text.
