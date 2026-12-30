"""Keep the always-loaded rules short, complete and installable in game repositories."""
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CORE_LIMIT = 8192  # bytes, about 2,000 tokens
LINK = re.compile(r'\]\((?!https?:|#)([^)#]+)')
guides = sorted((ROOT / 'docs/standards').glob('*.md'))


def all_standards():
    return '\n'.join(p.read_text(encoding='utf-8') for p in [ROOT / 'AGENTS.md', *guides])


class LeanStandardsTest(unittest.TestCase):
    def test_core_stays_short_and_claude_only_points(self):
        self.assertLessEqual((ROOT / 'AGENTS.md').stat().st_size, CORE_LIMIT, 'Move detail into docs/standards')
        self.assertEqual((ROOT / 'CLAUDE.md').read_text(encoding='utf-8').strip(), '@AGENTS.md')

    def test_every_guide_is_routed_and_links_resolve(self):
        core = (ROOT / 'AGENTS.md').read_text(encoding='utf-8')
        self.assertTrue(guides)
        for guide in guides:
            self.assertIn('docs/standards/' + guide.name, core)
        for page in [ROOT / 'AGENTS.md', *guides]:
            for link in LINK.findall(page.read_text(encoding='utf-8')):
                self.assertTrue((page.parent / link).exists(), f'{page.name}: {link}')

    def test_no_section_is_duplicated(self):
        titles = re.findall(r'(?m)^## (.+)$', '\n'.join(g.read_text(encoding='utf-8') for g in guides))
        self.assertEqual(len(titles), len(set(titles)))


class SyncStandardsTest(unittest.TestCase):
    def run_sync(self, target, *args):
        return subprocess.run([sys.executable, str(ROOT / 'scripts/sync-standards.py'), str(target), *args],
                              capture_output=True, text=True)

    def test_install_keeps_game_rules_and_is_repeatable(self):
        section = re.split(r'(?m)^(?=## )', (ROOT / 'docs/standards/recovery.md').read_text(encoding='utf-8'))[1]
        title = section.splitlines()[0]
        with tempfile.TemporaryDirectory() as folder:
            game = Path(folder)
            (game / '.git').mkdir()
            original = '# My game\n\nKeep the hero blue.\n\n' + section + '\n' + title + '\nChanged by this game.\n'
            (game / 'AGENTS.md').write_text(original, encoding='utf-8')
            (game / 'CLAUDE.md').write_text('@AGENTS.md\n\nClaude note.\n', encoding='utf-8')
            self.assertEqual(self.run_sync(game, '--check').returncode, 1)
            self.assertEqual((game / 'AGENTS.md').read_text(encoding='utf-8'), original)
            self.assertEqual(self.run_sync(game, '--apply', '--drop-copies').returncode, 0)
            text = (game / 'AGENTS.md').read_text(encoding='utf-8')
            self.assertIn('Keep the hero blue.', text)
            self.assertIn('Changed by this game.', text)
            self.assertEqual(text.count(title), 1)
            self.assertIn('Claude note.', (game / 'CLAUDE.md').read_text(encoding='utf-8'))
            for page in [game / 'AGENTS.md', *(game / '.studio/standards').glob('*.md')]:
                for link in LINK.findall(page.read_text(encoding='utf-8')):
                    self.assertTrue((page.parent / link).exists(), f'{page.name}: {link}')
            self.assertEqual(self.run_sync(game, '--check').returncode, 0)

    def test_damaged_markers_are_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            game = Path(folder)
            (game / '.git').mkdir()
            damaged = '<!-- studio-standards:end -->\nmine\n'
            (game / 'AGENTS.md').write_text(damaged, encoding='utf-8')
            self.assertNotEqual(self.run_sync(game, '--apply').returncode, 0)
            self.assertEqual((game / 'AGENTS.md').read_text(encoding='utf-8'), damaged)


if __name__ == '__main__':
    unittest.main()
