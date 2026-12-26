---
name: review-build
description: Score an installed game build on the 100-point rubric. Use before any release.
---
# Review a build

1. Refuse if you built any of the work under review.
2. Install and play the exact APK. Capture screenshots and video. If nothing can run it, stop and report that.
3. Fill scorecard.json (see templates/SCORECARD.json). Every category needs a reason and evidence files.
4. List defects with severity. Any open P0 or P1 blocks release.
5. Run `python3 studio/score.py scorecard.json --root <game>`. Fix, rebuild and review again until it passes.
6. Fun and difficulty need a person. If none played it, write "not available" and say so in the release notes.
