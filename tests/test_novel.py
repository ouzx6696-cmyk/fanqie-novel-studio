#!/usr/bin/env python3
"""Automated regression test suite for scripts/novel.py v2.0.0 (stdlib unittest)."""
from __future__ import annotations

import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import novel  # noqa: E402


class NovelHelpersTest(unittest.TestCase):
    def test_cn_int_roundtrip(self):
        cases = [
            ('一', 1),
            ('十', 10),
            ('十一', 11),
            ('二十', 20),
            ('一百零五', 105),
            ('一千零二十', 1020),
            ('两百三十四', 234),
            ('007', 7),
        ]
        for token, expected in cases:
            self.assertEqual(novel.parse_cn_int(token), expected)
        for n in (1, 10, 11, 20, 105, 1020, 9999):
            self.assertEqual(novel.parse_cn_int(novel.chinese(n)), n)

    def test_dual_word_count(self):
        sample = '# 第1章 开炉\n\n裴铮举起大锤，“砰！”三百斤赤煞铁震裂，123块碎渣落地。\n'
        res = novel.inspect_detailed(sample)
        self.assertEqual(res['title'], '开炉')
        self.assertGreater(res['fanqie'], res['han'])
        self.assertEqual(res['han'], novel.count_han('裴铮举起大锤砰三百斤赤煞铁震裂块碎渣落地'))

    def test_qa_new_editorial_clues(self):
        long_para = '炉火呼啸，赤煞铁胎在铁砧上剧烈震颤。' * 14
        sample = (
            '# C001 测试章\n\n'
            '他喉结滚动了一下，指节发白。\n'
            f'{long_para}\n'
            '“快闪开！”他大喊！\n'
            '一场更大的风暴即将拉开序幕。\n'
        )
        res = novel.inspect_detailed(sample, rhythm='fast')
        hint_types = {h['type'] for h in res['hints']}
        self.assertIn('ai_cliche', hint_types)
        self.assertIn('wall_of_text', hint_types)
        self.assertIn('pseudo_hook', hint_types)

    def test_qa_rhythm_dialogue_adaptation(self):
        prose = '# C001 静夜\n\n' + ('雨点敲在瓦片上，屋檐下灯火微摇，他推开门看向雾港。' * 65)
        fast_res = novel.inspect_detailed(prose, rhythm='fast')
        slow_res = novel.inspect_detailed(prose, rhythm='slow')
        self.assertIn('low_dialogue', {h['type'] for h in fast_res['hints']})
        self.assertNotIn('low_dialogue', {h['type'] for h in slow_res['hints']})

    def test_qa_high_exclamation_ceiling(self):
        body = ('他一剑劈出！火星四溅！众人惊呼！石碑震颤！' * 35)
        res = novel.inspect_detailed('# C001 高密叹号\n\n' + body, rhythm='fast')
        self.assertIn('high_excl', {h['type'] for h in res['hints']})

    def test_seam_micro_rewind_detection(self):
        c1 = '# C001 第一章\n\n裴铮举起玄铁重锤，对准赤煞铁胎狠狠砸落，青芒贴地劈开黑雾。'
        c2 = '# C002 第二章\n\n裴铮抬手举起玄铁重锤，对准赤煞铁胎呼啸砸落，青芒劈开黑雾。'
        c3 = '# C003 第三章\n\n次日清晨，炭行掌柜推开偏棚木门，把三张红泥契书放在石桌上。'
        issues = novel.analyze_seams([(1, c1), (2, c2), (3, c3)])
        self.assertEqual(len(issues), 1)
        self.assertEqual(issues[0]['from_cid'], 'C001')
        self.assertEqual(issues[0]['to_cid'], 'C002')

    def test_voice_drift_detection(self):
        texts = [
            (1, '正文/C001.md', '“本尊立下的规矩，谁敢擅改？”'),
            (2, '正文/C002.md', '“本座今日便叫你知道厉害。”'),
        ]
        rules = [{'character': '玄霄', 'canonical': '本尊', 'forbidden': ['本座']}]
        findings = novel.analyze_voice_drift(texts, rules)
        kinds = {f['kind'] for f in findings}
        self.assertIn('locked_violation', kinds)
        self.assertIn('pair_drift', kinds)


class NovelCliFlowTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.book = Path(self.tmp.name) / 'demo_book'

    def tearDown(self):
        self.tmp.cleanup()

    def _run(self, *cli_args: str) -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = novel.main(['-C', str(self.book), *cli_args])
        return code, out.getvalue(), err.getvalue()

    def test_init_non_destructive_and_skill_root_guard(self):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = novel.main(['-C', str(ROOT), 'init'])
        self.assertEqual(code, 2)

        code, _, _ = self._run('init', '--profile', 'standard', '--title', '铁炉记', '--daily', '4000')
        self.assertEqual(code, 0)
        self.assertTrue((self.book / 'book.yaml').is_file())
        self.assertTrue((self.book / '参考/审稿评分卡.md').is_file())

        marker = '作者手写设定，不可覆盖'
        (self.book / '设定/作品设定.md').write_text(marker, encoding='utf-8')
        code2, stdout2, _ = self._run('init', '--profile', 'standard')
        self.assertEqual(code2, 0)
        self.assertEqual((self.book / '设定/作品设定.md').read_text(encoding='utf-8'), marker)
        self.assertIn('已保留', stdout2)

    def test_end_to_end_audit_seam_voice_verify_and_report_v2(self):
        self._run('init', '--profile', 'standard', '--title', '死炉开锋')
        (self.book / '设定/人物.md').write_text(
            '# 人物档案\n## 贺宗衡\n- 专属自称：本坊主（禁用：本座）\n',
            encoding='utf-8',
        )
        (self.book / '正文/C001.md').write_text(
            '# 第1章 砸契\n\n“本坊主立下的规矩不容挑衅。”裴铮举起玄铁重锤砸向赤煞铁胎，火星四溅劈开黑雾。\n',
            encoding='utf-8',
        )
        (self.book / '正文/C002.md').write_text(
            '# 第2章 断炭\n\n裴铮抬手举起玄铁重锤砸向赤煞铁胎，火星四溅劈开黑雾。“本座看你拿什么烧炉。”\n',
            encoding='utf-8',
        )
        (self.book / '记忆/热账.md').write_text('# 热账\n截至正文 C002\n- 计划在 C015 回收旧账，第十八章摊牌。\n', encoding='utf-8')

        # audit-refs catches overflow
        code, out, _ = self._run('audit-refs', '--json')
        self.assertEqual(code, 1)
        self.assertEqual(json.loads(out)['overflow_count'], 2)

        # seam-check catches micro-rewind
        sc_code, sc_out, _ = self._run('seam-check', '--json')
        self.assertEqual(sc_code, 0)
        self.assertEqual(json.loads(sc_out)['seam_count'], 1)

        # check-voice catches locked violation
        vc_code, vc_out, _ = self._run('check-voice', '--json')
        self.assertEqual(vc_code, 0)
        vc_data = json.loads(vc_out)
        self.assertEqual(vc_data['rules_loaded'], 1)
        self.assertGreaterEqual(vc_data['finding_count'], 1)

        # Export & verify-pack
        exp_code, _, _ = self._run('export', '--out', '导出/成稿.txt')
        self.assertEqual(exp_code, 0)
        vp_code, vp_out, _ = self._run('verify-pack', '--exported', '导出/成稿.txt', '--json')
        self.assertEqual(vp_code, 1)
        self.assertFalse(json.loads(vp_out)['passed'])

        (self.book / '记忆/热账.md').write_text('# 热账\n截至正文 C002\n- 下一章接续开闸。\n', encoding='utf-8')
        vp_code2, vp_out2, _ = self._run('verify-pack', '--exported', '导出/成稿.txt', '--json')
        self.assertEqual(vp_code2, 0)
        self.assertTrue(json.loads(vp_out2)['passed'])

        # Report v2 includes seam_issues and voice_issues
        rep_code, _, _ = self._run('report', '--out', '导出/workbench-report.json')
        self.assertEqual(rep_code, 0)
        rep = json.loads((self.book / '导出/workbench-report.json').read_text(encoding='utf-8'))
        self.assertEqual(rep['schema'], 'fanqie-novel-studio-report/v2')
        self.assertEqual(len(rep['seam_issues']), 1)
        self.assertGreaterEqual(len(rep['voice_issues']), 1)


if __name__ == '__main__':
    unittest.main()
