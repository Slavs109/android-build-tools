# NVIDIA MotionBricks and Claude Code Game Studios — candidates
Reviewed upstream documentation and licenses 2026-12-26; no installation,
model execution, Android compatibility or paid account access claimed.
Both resources are registered in the shared machine-readable catalogs.
The pinned commit is the research checkpoint, not production adoption.

## NVIDIA MotionBricks
- Upstream [NVlabs/motionbricks](https://github.com/NVlabs/motionbricks), review commit `54fc563aeaaf819a753d72cc9fdc6713989cdd43`.
- [Project paper/demo](https://nvlabs.github.io/motionbricks/), [SOMA model card](https://github.com/NVlabs/motionbricks/blob/main/docs/soma_model.md), [weights](https://huggingface.co/nvidia/MotionBricks), [licenses](https://github.com/NVlabs/motionbricks/blob/main/LICENSE).
- Pose-conditioned generation creates short transitions between recent and desired skeletal poses. Applications can chain those transitions and define interaction targets around objects. The human SOMA model uses 30 joints at 30 Hz, approximately 200 million checkpoint parameters. The supplied TensorRT demos require an NVIDIA GPU and were tested on RTX 4090 Windows/Linux x86-64. Do not presume Android support, Godot plugin compatibility, or that this model fits a small offline APK.

**Recommended experiment for Tiny Kingdom:** use the human SOMA model on a supported,
authorized desktop GPU. Create original or rights-cleared target poses
for walking, stopping, turning, sitting, carrying, or harvesting;
generate short transitions, retarget to our fitted 95-joint citizen rig,
and bake compatible local animation clips for Godot/Blender. Keep
facial, finger and secondary-motion controls in our runtime. Check
root/in-place variants, hand/foot contact, joint limits, clipping,
edge stretch, loops, camera and original reference appearance. Record
retarget mapping and sampled quality evidence, then export compact
GLB/animation resources rather than bundling the model in the APK.
Evaluate ONNX inference on a device only if ever warranted, with
measured size, memory, latency and offline compatibility. Do not
claim our chibi avatar or 500 citizens are supported before tests.

**Licenses:** source Apache-2.0, NVIDIA-authored documentation/media
CC BY 4.0, models NVIDIA Open Model Agreement (the model card describes
commercial use subject to terms). Bundled BONES motion samples and
listed G1 derivatives have separate NVIDIA Sample Data Evaluation
License terms; use for internal evaluation, not production redistribution.
Review separately licensed rigs, TensorRT packages, transitive assets,
generated output terms and any usage restrictions before shipping.
Do not run an installer or download large weights without a reviewed
resource plan.

## Claude Code Game Studios
- Upstream [Donchitos/Claude-Code-Game-Studios](https://github.com/Donchitos/Claude-Code-Game-Studios), review commit `abc0de79d6ceb0b5d7aa693945849b3937afbe6a`; [MIT license](https://github.com/Donchitos/Claude-Code-Game-Studios/blob/main/LICENSE).
- Studio workflow project template with roles, skills, hooks and
project configuration. Upstream describes Godot, Unity, Unreal and Web;
its own README distinguishes demonstrated browser workflow from engine
routes not yet comparably playtested. Do not presume its framework
tests validate our Android game. It needs a compatible Claude Code
runtime, Git, Python/Bash and optional browser/Node tools; related
provider usage may have independent costs.

**Selective reuse for both providers:** review role specs, design brief,
scoped story and sprint planning, playtest/rubrics, QA and release
checklists. Inspect hooks and permission rules before enabling anything.
Use Claude Code native skills/subagents only after version and security
review; for Codex use shared portable role instructions, scoped
subagents where authorized, project state and deterministic validation
scripts. Adapt useful ideas into our existing canonical shared
standards and document equivalent behavior for both. Do not clone an
entire third-party template over an existing repository, modify
permissions, install hooks or introduce paid APIs without review.
Our signed APK, emulator, visual review and error-repair requirements
remain mandatory; the selected workflow modes cannot waive them.
