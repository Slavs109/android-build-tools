#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")";export OPENBLAS_NUM_THREADS=2
mkdir -p rebuilt
python scripts/remove_fused_plate.py source/frog.glb rebuilt/frog-plate-filtered.glb > rebuilt/plate-removal.json
python scripts/extract_foot_loops.py rebuilt/frog-plate-filtered.glb rebuilt/cap-loops.npz
blender -b -t 2 --python scripts/tessellate_cap_loops.py -- "$PWD/rebuilt/cap-loops.npz" "$PWD/rebuilt/cap-tessellation.json" > rebuilt/tessellate.log
python scripts/cap_frog_feet_exact.py rebuilt/frog-plate-filtered.glb rebuilt/cap-tessellation.json rebuilt/frog-repaired-static.glb > rebuilt/cap-exact.json
blender -b -t 2 --python scripts/decimate_static_frog.py -- "$PWD/rebuilt/frog-repaired-static.glb" "$PWD/rebuilt/frog-static-low-repaired.glb" > rebuilt/decimate.log
python scripts/rig_frog.py rebuilt/frog-repaired-static.glb rebuilt/frog-close-raw.glb > rebuilt/rig-close.json
python scripts/rig_frog.py rebuilt/frog-static-low-repaired.glb rebuilt/frog-mobile-raw.glb > rebuilt/rig-mobile.json
python scripts/texture_lod.py rebuilt/frog-mobile-raw.glb rebuilt/frog-mobile-1k.glb > rebuilt/texture-mobile.json
python scripts/compact_glb.py rebuilt/frog-mobile-1k.glb rebuilt/frog-mobile-intermediate.glb > rebuilt/compact-mobile-pre.json
python scripts/compact_glb.py rebuilt/frog-close-raw.glb rebuilt/frog-close-intermediate.glb > rebuilt/compact-close-pre.json
for T in mobile close;do
 python scripts/refine_frog_material.py rebuilt/frog-$T-intermediate.glb rebuilt/frog-$T-final-tmp.glb > rebuilt/material-$T.json
 python scripts/compact_glb.py rebuilt/frog-$T-final-tmp.glb rebuilt/frog-$T.glb > rebuilt/compact-$T.json
done
sha256sum rebuilt/frog-{mobile,close}.glb
