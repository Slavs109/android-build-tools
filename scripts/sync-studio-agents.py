#!/usr/bin/env python3
"""Copy shared agent definitions into a local game checkout; preserve unrelated files."""
import argparse
from pathlib import Path
import shutil

p = argparse.ArgumentParser(description=__doc__)
p.add_argument('target', type=Path)
p.add_argument('--apply', action='store_true', help='write changes; default is dry run')
p.add_argument('--overwrite', action='store_true', help='allow replacement of differing files')
a = p.parse_args()
root = Path(__file__).resolve().parents[1]
target = a.target.resolve()
if not target.is_dir() or not (target / '.git').exists() or target == root:
    p.error('target must be a separate existing Git checkout')
conflicts = []
for folder, pattern in [('.claude/agents', '*.md'), ('.codex/agents', '*.toml')]:
    for src in sorted((root / folder).glob(pattern)):
        dst = target / folder / src.name
        if not dst.resolve().is_relative_to(target):
            raise SystemExit(f'Unsafe destination: {dst}')
        if dst.exists() and dst.read_bytes() == src.read_bytes():
            continue
        if dst.exists() and not a.overwrite:
            conflicts.append(str(dst)); continue
        print(('COPY ' if a.apply else 'WOULD COPY ') + str(dst))
        if a.apply:
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst)
if conflicts:
    raise SystemExit('Conflicts preserved; review before --overwrite:\n' + '\n'.join(conflicts))
