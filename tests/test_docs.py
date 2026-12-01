#!/usr/bin/env python3
"""Repository documentation, Skill schema, link integrity, and HTML syntax/parity checks."""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import novel  # noqa: E402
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
        self.assertIn('version: "2.1.0"', skill_text)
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
        if shutil.which('node') is None:
            self.skipTest('node not installed in PATH')
        html = (ROOT / 'index.html').read_text(encoding='utf-8')
        m = re.search(r'<script>(.*?)</script>', html, re.S)
        self.assertIsNotNone(m, 'index.html must include inline application script')
        with tempfile.TemporaryDirectory() as tmpdir:
            js_path = Path(tmpdir) / 'app.js'
            js_path.write_text(m.group(1), encoding='utf-8')
            res = subprocess.run(['node', '--check', str(js_path)], capture_output=True, text=True, encoding='utf-8')
            self.assertEqual(res.returncode, 0, f'JS syntax error: {res.stderr}')

    def test_version_consistency_across_docs_cli_and_workbench(self):
        for rel in ('SKILL.md', 'README.md', 'ARCHITECTURE.md', 'OPTIMIZATION_PLAN.md', 'scripts/novel.py', 'index.html'):
            text = (ROOT / rel).read_text(encoding='utf-8')
            self.assertIn('2.1.0', text, f'Expected version 2.1.0 in {rel}')
        html = (ROOT / 'index.html').read_text(encoding='utf-8')
        self.assertNotIn('v2.0 · 编辑部可视化工作台', html)
        self.assertNotIn('scripts/novel.py v2.0.0', html)
        self.assertNotIn('v2.0.0 整合优化落地', html)

    def test_html_workbench_engine_runtime_and_parity(self):
        if shutil.which('node') is None:
            self.skipTest('node not installed in PATH')
        html = (ROOT / 'index.html').read_text(encoding='utf-8')
        m = re.search(r'<script>(.*?)</script>', html, re.S)
        self.assertIsNotNone(m)

        base_para = '陈默把帐本合上，顺手吹熄了桌角那盏油灯。不过话说回来，他倒也不是真怕那几个管事闹事，只是账房里的煤油味儿实在呛人，而且今天夜里风大，吹得窗纸哗啦响。“这账单不对劲。”他淡淡说了一句。\n\n' * 3
        ell_para = '陈默推门进来……不过风很大，油灯晃了两下……他低声道：“账单不对劲……”说完便合上了书册……窗外雨声渐急。\n\n' * 3
        drift_para = '我岂敢违逆天命！然而此乃天地大劫矣，岂非尔等凡夫俗子所能测度？！纵然万丈狂澜倾覆而来，吾亦往矣！何况区区宵小之徒乎！哈哈哈哈！\n\n' * 3

        chapters_py = [
            (1, '正文/C001.md', f'# 第1章 正常\n\n{base_para}'),
            (2, '正文/C002.md', f'# 第2章 正常二\n\n{base_para}'),
            (3, '正文/C003.md', f'# 第3章 省略号\n\n{ell_para}'),
            (4, '正文/C004.md', f'# 第4章 漂移\n\n{drift_para}'),
        ]
        py_sd = novel.analyze_style_drift(
            ROOT,
            {},
            {},
            gate_path=None,
            chapter_raws={n: (rel, txt) for n, rel, txt in chapters_py},
        )
        py_by_ch = {c['chapter']: c['distance'] for c in py_sd['chapters']}

        driver = r"""
const fs = require('fs');
const payload = JSON.parse(fs.readFileSync(process.argv[2], 'utf-8'));
const eng = globalThis.__FANQIE_STUDIO_ENGINE__;
if (!eng) throw new Error('__FANQIE_STUDIO_ENGINE__ missing');

const demo = eng.createDemoWorkspace();
const c8Voices = demo.voice_issues.filter(v => v.chapter === 8);

const parsedRules = eng.parseLockedVoiceRules([
  { path: '设定/人物.md', text: '# 人物档案\n<!-- 示例：专属自称：本尊（禁用：本座） -->\n`专属自称：贫道（禁用：老道）`\n## 玄霄\n- 专属自称：本尊（禁用：本座）\n' }
]);

const flatText = '# C001 节拍器\n\n' + Array(6).fill('裴铮拎起铁锤走进院子站定在炉台正前方。').join('\n') + '\n';
const qaFlat = eng.inspectChapter(flatText, 'steady');
const flatHint = qaFlat.hints.find(h => h.type === 'rhythm_flatness');

const heavyDlg = eng.inspectChapter('# C002\n\n他站起身。\n' + '“今日这炉铁胚到底还能不能赶在午时前淬出三纹重剑？”'.repeat(50), 'fast');
const zeroExcl = eng.inspectChapter('# C003\n\n' + '炉火照亮了黑漆案面与青石砖阶。'.repeat(160), 'steady');

const jsSd = eng.analyzeStyleDrift(payload.chapters, null);
console.log(JSON.stringify({
  c8Voices,
  demoSeamCount: demo.seam_issues.length,
  demoStyleAvail: Boolean(demo.style_drift && demo.style_drift.available),
  parsedRulesCount: parsedRules.length,
  flatLine: flatHint ? flatHint.line : null,
  hasHighDlg: heavyDlg.hints.some(h => h.type === 'high_dialogue'),
  hasZeroExcl: zeroExcl.hints.some(h => h.type === 'zero_excl'),
  jsByCh: Object.fromEntries(jsSd.chapters.map(c => [c.chapter, c.distance]))
}));
"""
        with tempfile.TemporaryDirectory() as tmpdir:
            script_path = Path(tmpdir) / 'run_engine.js'
            in_path = Path(tmpdir) / 'input.json'
            in_path.write_text(
                json.dumps({
                    'chapters': [
                        {'chapter': n, 'cid': f'C{n:03d}', 'file': rel, 'text': txt}
                        for n, rel, txt in chapters_py
                    ]
                }, ensure_ascii=False),
                encoding='utf-8',
            )
            script_path.write_text(m.group(1) + '\n' + driver, encoding='utf-8')
            res = subprocess.run(['node', str(script_path), str(in_path)], capture_output=True, text=True, encoding='utf-8')
            self.assertEqual(res.returncode, 0, f'Node engine run failed: {res.stderr}')
            out = json.loads(res.stdout)

        self.assertGreaterEqual(len(out['c8Voices']), 1, 'Demo C008 voice drift must be detected by JS engine')
        self.assertGreaterEqual(out['demoSeamCount'], 1)
        self.assertTrue(out['demoStyleAvail'])
        self.assertEqual(out['parsedRulesCount'], 1)
        self.assertEqual(out['flatLine'], 3)
        self.assertTrue(out['hasHighDlg'])
        self.assertTrue(out['hasZeroExcl'])
        for ch_k, py_d in py_by_ch.items():
            js_d = out['jsByCh'][str(ch_k)]
            self.assertLess(abs(py_d - js_d), 0.0005, f'Chapter {ch_k} parity gap: py={py_d} vs js={js_d}')


if __name__ == '__main__':
    unittest.main()
