# Giant spider fantasy library candidate — staged only
Actual verified Mint CC0 wolf-spider source (source static model and texture
rights; animal-library-expansion/final-inventory.csv exact receipt):
https://mint.gg/free-3d-models/wolf-spider source SHA256
6565bbd3f7b9f75f5985eefe9ef426d4e17ccb9451cdc58b0eafa61cb9f74499.
Original giant fantasy adaptation scales natural eight-legged anatomy to 1.60m
spread, with bespoke authored rig and motion. No unrelated fantasy model or
retargeted incompatible skeleton; source previously static, no native rig.
No source file overwritten, no production promotion and no enemy/combat claims.

Editable Blender authoring build_spider.py and high/low .blend files.
28 actual joints: body, abdomen, eight separate femur/tibia/tarsus chains,
two pedipalps. Landmark positions fit actual source leg apex and floor
centerlines. Nearest-segment blend weights local to each limb, rigid abdomen and
body. Authored walk uses analytic two-link IK knee solve and staggered
tetrapod cycles with linear planted stance and smooth swing lift, fixed
tarsal orientation. Idle subtle abdomen and pedipalp motion; alert raises
front pair, no attack/bite/combat/collision/venom/fantasy skill mechanics.
The existing full-rig native adapter uses actual clips and supports only
idle/walk plus explicit one-shot request_action("alert"). Do not invent other states.

High original 18,614 triangles; mobile 2,885 triangles and 512px textures
(normalized normals, linear ORM and gamma-aware color; texture/compact receipts
within mobile/). High is close inspection/library only, mobile recommended for
normal play. No skin shadow normal gameplay; small soft ground contact quad
recommended (separate visual, not a substitute for actual contact). Native
rate .24m/s at base model scale, max rate 2.5× => .60m/s if original pose
quality retained. No claimed physical terrain IK or actual game actor yet;
controlled flat authored toe target verification only.

Adapter IDs giant_spider_cc0 (high) or giant_spider_mobile (normal).
Copy exact art/spider_high_floor.json or spider_low_floor.json with adapter.
Godot import optimized original static body track out; adapter adds actual
private root Y track from exact rest and 61 CPU sampled per-clip correction.
Original GLB and source animation unchanged. CPU source 61 samples/clip and
independent dense corrected 241 samples/clip each tier: source bind error
<2.67e-7m, worst p95 edge ratio 1.036, max >1.5x edge fraction <=0.115%.
Corrected floor min high +1.23–1.50mm, mobile +0.87–1.50mm. All 366 sampled
native copied root correction values independently checked. Native full suite
6043/0, actual independent toe contact probe 1046/0, all eight legs both tiers.
Controlled straight gait at .24m/s, consecutive stance longitudinal tip spread
<=8.01mm; stance vertical spread <=2.70mm high/11.33mm mobile; actual swing
toe lift >=54mm. Not a zero-slip assertion under arbitrary turn/terrain
conditions and no runtime terrain IK certification. No combat.

CPU receipts cpu-source.json, cpu-high-corrected.json, cpu-low-corrected.json.
Native test animal-rigs/studio/animal_rig_adapter_test.gd and
spider_contact_probe.gd. Exact source provenance and tests staged. Render
fixture real frozen game scene normal camera and separate inspection angle;
not active AI integration, not installed Android evidence.

Actual frozen same normal game camera comparison:
baseline 222,538 primitives /446 draws /119.49MiB renderer VRAM;
high with skinned shadows 250,456 (+27,918 /+12.55%)/449/168.60MiB;
mobile with shadows 231,193 (+8,655 /+3.89%)/449/122.73MiB;
mobile shadowless with soft contact quad 225,425 (+2,887 /+1.30%)/448/122.73MiB.
Incremental primitive cost reduced 89.66% from high to mobile+contact.
Native normal camera shows actual recognizable 8-leg silhouette. Enlarged
mobile inspection reveals faceted torso/leg-base shading seams; normal-only,
do not use mobile as close-inspection-quality asset. Six exact local PNG
captures, including normal alert and explicitly labeled inspection view,
and Giant-spider-review.jpg. Local software GL no physical Android FPS claims.
