#!/usr/bin/env python3
"""Install the short studio rules in a local game checkout, or check that they are current.

The default only reports. --apply writes files. Nothing is committed or pushed.
The shared rules sit between two markers in the game's AGENTS.md; everything else
there belongs to the game and is kept. Guides are copied to .studio/standards.
--drop-copies also removes old pasted sections, but only sections whose every line
is still present in the shared rules or guides.
"""
import argparse
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WEB = 'https://github.com/Slavs109/android-build-tools/blob/main/'
START = '<!-- studio-standards:start (managed by scripts/sync-standards.py; edit in android-build-tools) -->'
END = '<!-- studio-standards:end -->'
POINTER = '@AGENTS.md\n'
LINK = re.compile(r'\]\((?!https?:|#)([^)]+)\)')


def read(path):
    return path.read_text(encoding='utf-8-sig') if path.is_file() else ''


def relink(text, base):
    """Point links at the copied guides, or at GitHub for files that are not copied."""
    def fix(match):
        name, _, anchor = match.group(1).partition('#')
        rel = (base / name).resolve().relative_to(ROOT).as_posix()
        if rel.startswith('docs/standards/'):
            target = ('.studio/standards/' if base == ROOT else '') + Path(rel).name
        else:
            target = WEB + rel
        return '](' + target + ('#' + anchor if anchor else '') + ')'
    return LINK.sub(fix, text)


def norm(line):
    return re.sub(r'\]\([^)]*\)', ']', line).strip()


def shared_lines():
    texts = [read(ROOT / 'AGENTS.md')] + [read(p) for p in sorted((ROOT / 'docs/standards').glob('*.md'))]
    return {norm(line) for text in texts for line in text.splitlines() if line.strip()}


def split_block(text):
    """Return the game's own text, without the managed block."""
    if text.count(START) != text.count(END) or text.count(START) > 1:
        raise SystemExit('Damaged studio markers in AGENTS.md; repair them by hand first.')
    if START not in text:
        return text.strip()
    before, rest = text.split(START)
    if END not in rest:
        raise SystemExit('Damaged studio markers in AGENTS.md; repair them by hand first.')
    return (before.strip() + '\n\n' + rest.split(END)[1].strip()).strip()


def drop_copies(text, shared):
    """Remove sections fully covered by the shared text. Return the rest and the removed titles."""
    kept, removed = [], []
    for part in re.split(r'(?m)^(?=#{1,6} )', text):
        lines = [norm(line) for line in part.splitlines() if line.strip()]
        if len(lines) > 1 and all(line in shared for line in lines):
            removed.append(lines[0].lstrip('# '))
        else:
            kept.append(part)
    return re.sub(r'\n{3,}', '\n\n', ''.join(kept)).strip(), removed


def plan(target, drop):
    shared = shared_lines()
    own = split_block(read(target / 'AGENTS.md'))
    claude = '\n'.join(l for l in read(target / 'CLAUDE.md').splitlines() if l.strip() != '@AGENTS.md').strip()
    removed = []
    if drop:
        own, a = drop_copies(own, shared)
        claude, b = drop_copies(claude, shared)
        removed = [('AGENTS.md', t) for t in a] + [('CLAUDE.md', t) for t in b]
    block = START + '\n' + relink(read(ROOT / 'AGENTS.md'), ROOT).strip() + '\n' + END + '\n'
    files = {'AGENTS.md': block + ('\n' + own + '\n' if own else ''),
             'CLAUDE.md': POINTER + ('\n' + claude + '\n' if claude else '')}
    for guide in sorted((ROOT / 'docs/standards').glob('*.md')):
        files['.studio/standards/' + guide.name] = relink(read(guide), guide.parent)
    return files, removed


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('target', type=Path)
    p.add_argument('--apply', action='store_true', help='write changes')
    p.add_argument('--check', action='store_true', help='exit 1 if anything is out of date')
    p.add_argument('--drop-copies', action='store_true', help='also remove old pasted copies of shared sections')
    a = p.parse_args()
    target = a.target.resolve()
    if not target.is_dir() or not (target / '.git').exists() or target == ROOT:
        p.error('target must be a separate existing Git checkout')
    files, removed = plan(target, a.drop_copies)
    for name in files:
        if not (target / name).resolve().is_relative_to(target):
            raise SystemExit('Unsafe destination: ' + name)
    size = lambda: sum(len(read(target / n).encode()) for n in ('AGENTS.md', 'CLAUDE.md'))
    before, after = size(), sum(len(files[n].encode()) for n in ('AGENTS.md', 'CLAUDE.md'))
    changed = [n for n, text in files.items() if read(target / n) != text]
    for name in changed:
        print(('WRITE ' if a.apply else 'WOULD WRITE ') + name)
        if a.apply:
            path = target / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(files[name], encoding='utf-8', newline='\n')
    for name, title in removed:
        print(('REMOVED' if a.apply else 'WOULD REMOVE') + f' copied section from {name}: {title}')
    print(f'Always-loaded rules: {before} -> {after} bytes' if changed else 'Up to date')
    return 1 if a.check and changed and not a.apply else 0


if __name__ == '__main__':
    raise SystemExit(main())
