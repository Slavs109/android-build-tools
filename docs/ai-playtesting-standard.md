# AI playtesting standard

Mandatory for all compatible studio games and meaningful updates. Preserve existing approvals, branch restrictions, signing, saves and offline behavior.

## Candidate tools (not approved or installed)
Validate repository existence, license, maintenance, security, engine compatibility and costs; pin and pilot before adoption. Prefer existing native tests and free local tooling.
- https://github.com/Preponderous-Software/playtester
- https://github.com/64ix/godot-playtest
- https://github.com/marcushale/godot-ai-playtest
- https://github.com/gua-project/gua
- https://github.com/AirtestProject/Airtest
- https://github.com/AirtestProject/Poco
- https://github.com/glitchless-gg/glitchless
- https://github.com/Tencent/GAutomator

## Shared tester roles
Beginner, casual, hardcore, completionist, explorer, speedrunner, chaos/exploit, economy, combat, NPC AI, animation, art, UX/accessibility, game critic, performance, stability, save integrity and release inspector. Select applicable roles and run independently in parallel when supported; otherwise separate documented passes. Claude native subagents and Codex equivalents use these same roles; deterministic scripts and manual review are fallback, with limitations disclosed.

## Execution
Every commit: deterministic unit and smoke tests. Every meaningful build: actual game interaction, regression and screenshots. Major updates: applicable specialist reviews. Nightly where configured: seeded long-session, balance and stability tests. Before release: full applicable suite on exact signed APK. Use isolated saves, reproducible seeds and bounded sessions. Capture build SHA, device, scenario, actions, expected/actual results, screenshots/logs, severity, FPS/frame times and memory where relevant. Record subjective assessments separately; human enjoyment requires human feedback.

Deduplicate findings, prioritize severity and player impact, assign confirmed in-scope fixes, commit, rebuild, retest and convert failures into permanent regression cases. Integrate with existing CI evidence, build review, shared contribution and release passport gates. Missing mandatory evidence blocks production release. No fabricated results, paid services without authorization, production debug control interfaces, or automatic merging. Report genuine blockers and use cross-assistant escalation rules. CI alone cannot perform AI repair or subjective review. Implement and verify project-specific adapters before claiming operational adoption.
