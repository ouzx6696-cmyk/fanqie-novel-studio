#!/usr/bin/env python3
"""Repository documentation, Skill schema, link integrity, and HTML syntax checks."""
from __future__ import annotations

import re
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LINK_RE = re.compile(r'\[([^\]]+)\]\(([^)]+)\)')


class RepoDocsIntegrityTest(unittest.TestCase):
    def test_zero_broken_relative_markdown_links(self):
        broken = []
        for md in sorted(ROOT.rglob('*.md')):
            if any(part in {'.aistudio', '.playwright-cli', '.git'} for part in md.parts):
                continue
            text = md.read_text(encoding='utf-8')
            for label, target in LINK_RE.findall(text):
                if target.startswith(('http://', 'https://', 'mailto:', '#')):
                    continue
                clean = target.split('#', 1)[0]
                if not clean:
                    continue
                resolved = (md.parent / clean).resolve()
                if not resolved.exists():
                    broken.append(f'{md.relative_to(ROOT)} -> [{label}]({target})')
        self.assertEqual(broken, [], f'Found broken Markdown links: {broken}')

    def test_skill_frontmatter_and_agent_config(self):
        skill_text = (ROOT / 'SKILL.md').read_text(encoding='utf-8')
        self.assertTrue(skill_text.startswith('---\n'))
        self.assertIn('name: fanqie-novel-studio', skill_text)
        self.assertIn('compatibility:', skill_text)
        self.assertIn('version: "2.0.0"', skill_text)
        self.assertLessEqual(len(skill_text.splitlines()), 60, 'SKILL.md should remain lean for progressive disclosure')

        openai_yaml = (ROOT / 'agents' / 'openai.yaml').read_text(encoding='utf-8')
        self.assertIn('./assets/icon.svg', openai_yaml)
        self.assertTrue((ROOT / 'assets' / 'icon.svg').is_file())

    def test_core_docs_and_templates_exist(self):
        required = [
            'README.md',
            'ARCHITECTURE.md',
            'OPTIMIZATION_PLAN.md',
            'SKILL.md',
            'index.html',
            'scripts/novel.py',
            'assets/templates/book.yaml',
            'assets/templates/review-scorecard.md',
        ]
        for rel in required:
            self.assertTrue((ROOT / rel).is_file(), f'Missing required file: {rel}')

    def test_html_workbench_inline_js_syntax(self):
        html = (ROOT / 'index.html').read_text(encoding='utf-8')
        m = re.search(r'<script>(.*?)</script>', html, re.S)
        self.assertIsNotNone(m, 'index.html must include inline application script')
        with tempfile.NamedTemporaryFile('w', suffix='.js', encoding='utf-8', delete=True) as tmp:
            tmp.write(m.group(1))
            tmp.flush()
            res = subprocess.run(['node', '--check', tmp.name], capture_output=True, text=True)
            self.assertEqual(res.returncode, 0, f'JS syntax error: {res.stderr}')


if __name__ == '__main__':
    unittest.main()
