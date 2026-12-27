#!/usr/bin/env python3
"""Assemble the village demo from shared modules and assets into build/medieval-village."""
import argparse, shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PARTS = {"examples/medieval-village": ".", "game-core/godot/framework": "framework",
         "game-core/godot/procgen": "procgen", "game-core/godot/feel": "fx",
         "game-assets/medieval-demo": "assets"}


def build(out):
    shutil.rmtree(out, ignore_errors=True)
    for source, target in PARTS.items():
        shutil.copytree(ROOT / source, out / target, dirs_exist_ok=True)
    return out


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, default=ROOT / "build/medieval-village")
    print(build(p.parse_args().out))
