# Studio repair ledger — [repository / branch]
Use one canonical issue/PROJECT_STATE entry per confirmed defect rather than duplicate tracker files.

| Fingerprint | Priority | Scenario / evidence link | Owner / branch / HEAD | Status | Attempt count | Root cause / tried strategies | Repair commit | Retest run / closure evidence |
|---|---|---|---|---|---|---|---|---|

Before starting: search existing issues and PRs, check live HEAD and any assigned provider. Claim an unowned task or coordinate handoff, never overwrite in-flight work. Track attempt history and meaningful blockers. For each repair retain exact source run/attempt, reproducible steps, test added, repair commit and verified retest. Unresolved P0/P1 or release-blocking findings prevent production approval. Keep approved-scope improvements separate from proposed scope changes. No secrets or raw sensitive logs. Use shared fingerprint helper; separate distinct defects even if their log messages look similar.
