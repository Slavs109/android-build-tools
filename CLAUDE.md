@AGENTS.md

Follow the shared Android development standard in AGENTS.md. Verify actual test results before reporting success.

## Shared studio standards
Read AGENTS.md in full at session start and follow its current autonomous execution, game production, specialist agent and Claude Code integration requirements. Treat approved scope as authorization for routine implementation through verified release, subject to tool permissions and quality gates.

## Failure recovery escalation
After repeated failures, inspect full logs, verify upstream version-specific documentation, reproduce minimally, compare known-good configurations, and try alternative compatible build paths. Record hypotheses and evidence; retain quality gates. Apply equally to Claude Code and ChatGPT/Codex. CI alone cannot repair code; report when no active agent is running.

## Mandatory error-to-APK closure
Every build, test, lint, runtime, export, signing, CI or release error and failed report must be triaged, tracked and addressed, including errors emitted by otherwise passing jobs. Investigate root causes, implement fixes, add regression coverage where applicable and rerun affected gates until a verified signed APK is produced and available for download. Do not treat a passing exit code as proof that logged errors are resolved. Document evidence for any false positive; never suppress real errors or bypass failed gates. Escalate repeated failures to alternative compatible approaches without waiting for user approval. Only stop for a genuine access, resource, safety or material decision blocker; report the exact blocker and outstanding work. Respect explicitly authorized test deferrals and label such APKs as internal previews, not production-verified releases. CI cannot independently repair code without an active agent; scheduled monitoring must report failures and recovery truthfully. Apply identically to Claude Code and ChatGPT/Codex.


## Reference-driven game development (mandatory)
For every new game and major update, after GrillMe discovery and before implementation, benchmark 5–10 relevant games where practical. Research mechanics, controls, UI, camera, animation, combat feedback, performance and accessibility. Search GitHub and free asset libraries for proven implementations before writing new systems. Record reference URLs, desired behaviors, engine compatibility, maintenance, licenses and attribution; never copy proprietary code or extract protected assets without permission. Prefer free compatible resources and original presentation. Implement and test against measurable reference-quality targets; batch compatible improvements and preserve existing APK quality gates.
Assign equivalent roles in Codex and Claude Code (native agents when available, otherwise explicit task roles): Game Reference Scout, Open-Source Scout, Mechanics Analyst, Animation Researcher, Asset Scout, Quality Benchmark Agent, License Auditor, Integration Agent. Share findings and decisions in project state; execute independently within approved scope. For Wizard Chess, benchmark Battle Chess, Chess Ultra, Warhammer Regicide and Pure Chess; evaluate licensed chess engines, rules libraries, rigs and animations. Document any research gaps and fallback decisions.
