#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=2
mkdir -p rebuilt
# Exact frozen decimated source included. For a new decimation use:
# blender -b -t 2 --python scripts/decimate_static_wolf.py -- "$PWD/source/green-dragon.glb" "$PWD/rebuilt/dragon-static-low.glb"
python scripts/rig_dragon.py source/green-dragon.glb rebuilt/dragon-close-uncompacted.glb > rebuilt/rig-close.json
python scripts/rig_dragon.py source/dragon-static-low.glb rebuilt/dragon-mobile-2k.glb > rebuilt/rig-mobile.json
python scripts/texture_lod.py rebuilt/dragon-mobile-2k.glb rebuilt/dragon-mobile-1k.glb > rebuilt/texture-mobile.json
python scripts/compact_glb.py rebuilt/dragon-close-uncompacted.glb rebuilt/dragon-close-glossy.glb > rebuilt/compact-close-glossy.json
python scripts/compact_glb.py rebuilt/dragon-mobile-1k.glb rebuilt/dragon-mobile-glossy.glb > rebuilt/compact-mobile-glossy.json
for T in mobile close;do
 python scripts/refine_dragon_material.py rebuilt/dragon-$T-glossy.glb rebuilt/dragon-$T-matte-tmp.glb > rebuilt/material-$T.json
 python scripts/compact_glb.py rebuilt/dragon-$T-matte-tmp.glb rebuilt/dragon-$T.glb > rebuilt/final-$T.json
 cmp rebuilt/dragon-$T.glb final/dragon-$T.glb
 echo "BYTE-IDENTICAL dragon-$T.glb"
done
