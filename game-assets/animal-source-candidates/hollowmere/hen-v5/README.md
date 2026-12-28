# Hollowmere domestic hen V5 — staged art revision for owner look approval

**Unapproved candidate, no production replacement, no release.** Current approved Hollowmere assets/gameplay and original animal GLBs are unchanged. V5 is a representative ground-bird direction for review, not a claim of full fauna coverage or production quality.

## Provenance and source choice

- Current game reference: Slavs109/Hollowmere main `6b89af7064909333a995516fc1ecbaaecd9a1c47`, `assets/animals/chicken.glb` SHA-256 `37a736021af3b1836d01e57b28c25c6d3ccbf0a9d96427584b3c5dc82be915c1`; original studio pipeline from Slavs109/android-build-tools `claude/studio-infrastructure` pinned `4c110856f6d0006344f2d86c9f14a1f282702668`. Existing model 960 triangles, five compact bones, idle/walk. Asset audit identifies current source as CC0; kept untouched.
- Reviewed all relevant branches and known animal family assets using shared `animal-library-audit/AUDIT.md`: 73 branch recursive inventory, existing Sprite-studio 2D atlas/cutout rigs, CC0 Mesh2Motion bird family pinned `342da14956893dab0d2a4687588c2ce09f423e01`, generic flying bird mesh with 55 joints and nine actual clips (incl rest). Mesh2Motion has different bind pose/flight wings and no hen-specific peck/crouch/scratch clip. Do not blindly use as domestic hen animation; retargeting would require measured validation. Used no third-party mesh/texture/motion data; native Blender authoring chosen for species-specific hen anatomy, ground gait and existing scale/orientation.
- Studio-original geometry, UV textures, rig and authored clips. Rebuild in Blender 4.3.2: `blender -b -t 2 --python build_hen.py -- OUTPUT`; low: add `--lod`. Editable original source retained in `v5/hen-candidate.blend` and `lod-v5/hen-candidate.blend` plus generated texture PNGs. Redistribution under studio owner terms; no invented owner-selected license. No fetched protected asset/music, paid tool or external model.

## Exact final assets

| Model | Bytes | Triangles | Native rig | Material / texture | SHA-256 |
|---|---:|---:|---|---|---|
| `v5/hen-candidate.glb` | 1,776,152 | 9,776 | 27 joints, 8 native clips | 1 opaque atlas material, 1024x1024 color and tangent normal | `5c03ca4198628d5a86d676f99d81166428b6a2f9a3c7ee7e0faa1939188548e7` |
| `lod-v5/hen-candidate.glb` | 789,700 | 5,304 | same 27 joint names and 8 clips | 1 opaque atlas material, 512x512 color and tangent normal | `17c854c915a5e023e1b043efaa9170961ee6d7e265446f6b493684734bee6707` |

Builder SHA-256 `658080b66d62e9c7b7059dd539f4eb5c82559db919d30893dcde3115a775a435`. GLB binary inspection confirmed single indexed skinned mesh primitive, one material, two embedded PNG images, actual vertex/skin weights, 27 skin joints, eight named animations, no external resource references. Two tiers share rig names but are separate authored geometry, not runtime LOD switching. Original range at normal scale about .34m across/.56m tall/.64m long. Candidate similar overall scale; small skull, naturally tapered head/neck, rounded breast, tucked wing silhouette, short tail fan, actual split articulated hocks/toes/claws, natural tiny iris/pupil, modest comb and paired wattles. Vertex-authored feather contours plus color and tangent normal atlas. Not simply a palette swap.

Rig: root body; neck base/top, head, jaw, tail and tail tip; two shoulder/wing-tip pairs; two legs each thigh, shin (to hock), tarsus, toes, four individual digits. Native animations idle, walk, run, peck, drink, alert, wing_stretch, scratch. Foot-height correction samples original deformed mesh each source frame, correcting root elevation, not independent planted-foot IK. Peck/drink lower beak near a flat ground plane but do not interact with water/food or engine terrain. Wing stretch not flight, no claims for migration or aerial landing. Candidate not compatible with compact-rig adapter by name. Must have dedicated native playback/LOD policy before gameplay integration.

## Validation

- Imported both final GLBs independently in Godot 4.8.stable GL Compatibility. Exact post-import `game/studio/hen_candidate_test.gd` creates actual Actor, verifies one mesh/material/27 skeletal joints, samples every native clip at 12 phases, checks finite bone transforms, measurable real motion, and actual CPU-reconstructed skinned mesh floor position using skin binds. **5,274 checks / 0 failures** in `native-test-v5.log`.
- Native source root contact near 0.004 m: walk 0.003827 to 0.004144 m; run 0.003752 to 0.017568 m with brief intentional aerial height; peck 0.003976 to 0.004135 m; drink .003700 to .004001 m. Point on actual forward beak approaches .02314m in peck, .03372m in drink. Source measured all key frames min .02166 and .03332 m. Flat ground testing only; no environmental target contact, terrain fitting, gait slide-on-moving-Actor proof, physical phone rendering or production save claims.
- Rendered staged copy of exact current game using actual game camera and fixed entity position from RC10. Normal game capture hides only one original chicken and inserts candidate in same transform; all other animals/game systems unchanged. Lower tier shown separately in same camera. Rendered gallery front/side/rear/three-quarter and real native walk phases, sampled peck/drink/run/alert/wing stretch/scratch. No concept/generated imagery represented as gameplay.
- V1 reviewed and rejected internally for coarse repetitive carved-wood zigzag texture, excess materials/triangles, rigid shoulder and cartoonish eye. V3 softened finer texture and created one atlas, repaired peck reach. V4 detected bright square thick wing feather edge artifact. V5 narrow fix: opaque two-sided tapered wing vanes (no fake alpha fur cards) conforming to body flank, no wing shell sidewalls, quieter feeder color, smaller integrated eye and ear patch. Still stylized rather than photoreal, and may need another professional authoring pass after owner feedback.
- See `shots/`, `render.log`, actual matched photo montage and measured desktop render counters below.

## Remaining gates

Owner visual approval on exact rendered sample; player-visible natural feather/anatomy tuning; individual planted-foot sliding correction, full terrain IK and animation blends, wing flight if genuinely needed for species, age/sex/breed variations, real LOD switching, device FPS/thermal/long-run and Android/Maestro/security/signing validation. No promotion to main/shared production asset registry or APK without these approvals and gates.


### Matched desktop camera measurements (one candidate hen)

| Scene | Draw calls | Render primitives | Reported VRAM |
|---|---:|---:|---:|
| Original | 340 | 136,403 | 119.643 MiB |
| V5 high | 329 | 140,897 | 128.138 MiB |
| V5 low | 329 | 137,543 | 130.416 MiB |

High versus original: -11 draws (-3.24%), +4,494 primitives (+3.29%). Low versus original: -11 draws (-3.24%), +1,140 primitives (+0.84%). Reported VRAM is whole scene and newly loaded models are retained across captures, so low-scene number includes resident high asset; **not standalone LOD memory nor Android FPS evidence**. Capture completed 33 actual PNGs. Only Mesa VSync driver warning observed. User-facing review sheets are actual render compositions with descriptive labels. Walk GIF comprises 8 sampled native frame images at ~129ms each, not a continuous real-time gameplay video.
