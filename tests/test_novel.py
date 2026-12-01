#!/usr/bin/env python3
"""Automated regression test suite for scripts/novel.py v2.1.0 (stdlib unittest)."""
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

    def test_title_line_residue_and_concept_quotes_excluded(self):
        title_bad = '# C001 TODO 未定章题\n\n他盯着桌上那张写着“守夜人”和“青霜”的旧木牌看了一眼，随即收进袖中。'
        res = novel.inspect_detailed(title_bad, rhythm='fast')
        self.assertTrue(any(h['type'] == 'residue' and h['line'] == 1 for h in res['hard']))
        self.assertEqual(res['quoted_pct'], 0.0)

        spoken = '# C001 真对话\n\n陆沉皱眉问道：“守夜人什么时候到的？”旁人连忙低声答道：“刚进门。”'
        res_spoken = novel.inspect_detailed(spoken, rhythm='fast')
        self.assertGreater(res_spoken['quoted_pct'], 20.0)

    def test_chapter_ref_avoids_vitamin_c_and_train_car_false_positives(self):
        self._run('init', '--profile', 'standard', '--title', '防误报测试')
        (self.book / '正文/C001.md').write_text('# 第1章 试验\n\n他喝下热水。\n', encoding='utf-8')
        (self.book / '设定/规则.md').write_text(
            '# 规则\n每天补充维生素C500毫克，随后登上第十五节车厢去往北站。\n',
            encoding='utf-8',
        )
        (self.book / '大纲/全书规划.md').write_text('# 全书\n计划在 C050 大结局。\n', encoding='utf-8')
        (self.book / '记忆/伏笔与承诺.md').write_text(
            '| P001 | 伏笔 | C001 | 读者知 | C030 | 未回收 |\n',
            encoding='utf-8',
        )
        # Serialized mode ignores 大纲/ and 伏笔与承诺.md and avoids C500 / 第十五节车厢 false positives
        code_ser, out_ser, _ = self._run('audit-refs', '--mode', 'serialized', '--json')
        self.assertEqual(code_ser, 0, out_ser)
        self.assertEqual(json.loads(out_ser)['overflow_count'], 0)

        # Complete mode checks 大纲/ and 记忆/伏笔与承诺.md too (C050 + C030 = 2)
        code_cmp, out_cmp, _ = self._run('audit-refs', '--mode', 'complete', '--json')
        self.assertEqual(code_cmp, 1)
        self.assertEqual(json.loads(out_cmp)['overflow_count'], 2)

    def test_split_char_dir_dialogue_only_and_speaker_attribution(self):
        self._run('init', '--profile', 'standard', '--title', '声线边界测试')
        char_dir = self.book / '设定' / '人物'
        char_dir.mkdir(parents=True, exist_ok=True)
        (char_dir / '玄霄.md').write_text('# 玄霄\n- 专属自称：本尊（禁用：本座）\n', encoding='utf-8')
        (self.book / '正文/C001.md').write_text(
            '# 第1章 正误对照\n\n'
            '江湖传闻他早已不自称本座多年。\n'
            '黑袍长老冷笑说道：“本座倒要看看你有何本事！”\n'
            '玄霄垂眸淡淡道：“本尊从未答应过你。”\n',
            encoding='utf-8',
        )
        # Narration mention + attributed different speaker should yield zero locked violations
        c_ok, o_ok, _ = self._run('check-voice', '--json')
        self.assertEqual(c_ok, 0)
        locked_c1 = [f for f in json.loads(o_ok)['findings'] if f['kind'] == 'locked_violation']
        self.assertEqual(len(locked_c1), 0)

        # Unattributed or self-attributed violation inside dialogue MUST trigger
        (self.book / '正文/C002.md').write_text(
            '# 第2章 串词\n\n玄霄沉声道：“本座今日必斩此寮！”\n',
            encoding='utf-8',
        )
        c_bad, o_bad, _ = self._run('check-voice', '--lock', '韩立=在下：老夫', '--json')
        self.assertEqual(c_bad, 0)
        data_bad = json.loads(o_bad)
        self.assertEqual(data_bad['rules_loaded'], 2)
        self.assertTrue(any(f['found'] == '本座' and f['chapter'] == 2 for f in data_bad['findings']))

    def test_chinese_volume_sort_and_published_c020_config(self):
        self._run('init', '--profile', 'minimal', '--title', '分卷与配置测试')
        (self.book / 'book.yaml').write_text(
            'title: "测试:冒号"\nrhythm: fast\npublished_chapter: C020\n',
            encoding='utf-8',
        )
        for i in range(1, 22):
            (self.book / f'正文/C{i:03d}.md').write_text(f'# 第{i}章 测试\n\n内容推进第{i}回。\n', encoding='utf-8')
        for vname in ('第一卷.md', '第二卷.md', '第三卷.md', '第十卷.md'):
            (self.book / '大纲' / vname).write_text('| 幕 | 跨度 | 入局 | 转折 | 落袋 |\n|---|---|---|---|---|\n| 第一幕 | C001-C002 | 甲 | 乙 | 丙 |\n', encoding='utf-8')
        rep_code, _, _ = self._run('report', '--out', '导出/r.json', '--force')
        self.assertEqual(rep_code, 0)
        rep = json.loads((self.book / '导出/r.json').read_text(encoding='utf-8'))
        self.assertEqual(rep['book']['published_chapter'], 20)
        self.assertEqual([v['volume_num'] for v in rep['volumes']], [1, 2, 3, 10])

    def test_verify_pack_exported_detects_tampered_txt(self):
        self._run('init', '--profile', 'minimal', '--title', '导出核验测试')
        for i in (1, 2):
            (self.book / f'正文/C{i:03d}.md').write_text(
                f'# 第{i}章 试炼\n\n' + ('铁锤砸在炉砧上火星四溅。' * 15) + '\n',
                encoding='utf-8',
            )
        self._run('export', '--out', '导出/ok.txt')
        code_ok, out_ok, _ = self._run('verify-pack', '--exported', '导出/ok.txt', '--json')
        self.assertEqual(code_ok, 0, out_ok)

        # Truncate exported content so Han count diverges despite having 2 chapter headings
        tampered = '第一章 试炼\n\n短。\n\n第9章 错号\n\n短。\n'
        (self.book / '导出/bad.txt').write_text(tampered, encoding='utf-8')
        code_bad, out_bad, _ = self._run('verify-pack', '--exported', '导出/bad.txt', '--json')
        self.assertEqual(code_bad, 1)
        self.assertFalse(json.loads(out_bad)['passed'])

    def test_style_drift_self_baseline_and_external_gate(self):
        self._run('init', '--profile', 'standard', '--title', '文风漂移测试')
        base_para = '陈默把帐本合上，顺手吹熄了桌角那盏油灯。不过话说回来，他倒也不是真怕那几个管事闹事，只是账房里的煤油味儿实在呛人，而且今天夜里风大，吹得窗纸哗啦响。“这账单不对劲。”他淡淡说了一句。\n\n'
        drift_para = '我岂敢违逆天命！然而此乃天地大劫矣，岂非尔等凡夫俗子所能测度？！纵然万丈狂澜倾覆而来，吾亦往矣！何况区区宵小之徒乎！哈哈哈哈！\n\n'
        for i in (1, 2, 3):
            (self.book / f'正文/C{i:03d}.md').write_text(f'# 第{i}章 账房\n\n' + base_para * 3, encoding='utf-8')
        (self.book / '正文/C004.md').write_text(f'# 第4章 突变\n\n' + drift_para * 3, encoding='utf-8')

        code, out, _ = self._run('style-drift', '--baseline-chapters', 'C001-C003', '--json')
        data = json.loads(out)
        self.assertTrue(data['available'])
        self.assertEqual(data['mode'], 'self_baseline')
        d_by_ch = {c['chapter']: c['distance'] for c in data['chapters']}
        self.assertGreater(d_by_ch[4], d_by_ch[1])
        self.assertGreater(d_by_ch[4], 0.25)

        # Also verify style_gate.json auto-discovery
        base_vec = novel._counts_to_style_vector(novel._extract_style_counts(base_para * 3))
        gate_obj = {
            'schema': 'aps-style-gate/v1',
            'work_id': 'GATE_DEMO',
            'display_title': '门禁样板',
            'stylometry': {
                'vector': base_vec['vector'],
                'raw_rates_per_1k': base_vec['raw_rates_per_1k'],
                'self_distance_band': {'ideal_ceiling': 0.14, 'acceptable_ceiling': 0.22, 'hard_fail_ceiling': 0.32},
            },
        }
        (self.book / '设定/style_gate.json').write_text(json.dumps(gate_obj, ensure_ascii=False), encoding='utf-8')
        g_code, g_out, _ = self._run('style-drift', '--json')
        g_data = json.loads(g_out)
        self.assertEqual(g_code, 1)
        self.assertEqual(g_data['mode'], 'gate')
        self.assertIn('C004', g_data['drift_chapters'])

    def test_init_standard_loads_zero_phantom_voice_rules(self):
        self._run('init', '--profile', 'standard', '--title', '空模板声线测试')
        (self.book / '正文/C001.md').write_text('# 第1章 起势\n\n“本尊在此，谁敢放肆？”他说道。\n', encoding='utf-8')
        code, out, _ = self._run('check-voice', '--json')
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)['rules_loaded'], 0)

    def test_voice_drift_comma_clause_pronoun_and_distinct_owners(self):
        self._run('init', '--profile', 'standard', '--title', '逗号与代词归属')
        (self.book / '设定/人物.md').write_text(
            '# 人物档案\n'
            '## 贺宗衡\n- 专属自称：本坊主（禁用：本座）\n'
            '## 黑袍魔主\n- 专属自称：本座（禁用：本尊）\n',
            encoding='utf-8',
        )
        (self.book / '正文/C001.md').write_text(
            '# 第1章 同场对话\n\n'
            '贺宗衡拂袖起身，冷声道：“本座今日便叫全峡匠人看看规矩。”\n'
            '黑袍魔主冷笑道：“本座等你多时。”\n'
            '他淡淡道：“本座从不食言。”\n',
            encoding='utf-8',
        )
        code, out, _ = self._run('check-voice', '--json')
        self.assertEqual(code, 0)
        data = json.loads(out)
        locked = [f for f in data['findings'] if f['kind'] == 'locked_violation' and f['character'] == '贺宗衡']
        # Line 3 (贺宗衡...) and Line 5 (他淡淡道...) caught; Line 4 (黑袍魔主...) skipped
        self.assertEqual(len(locked), 2)
        self.assertEqual([x['line'] for x in locked], [3, 5])

        # Also test malformed --lock exits 2 and distinct canonical owners suppress false pair_drift
        (self.book / '设定/人物.md').write_text(
            '# 人物档案\n'
            '## 玄霄\n- 专属自称：本尊（禁用：本座）\n'
            '## 魔主\n- 专属自称：本座（禁用：本尊）\n',
            encoding='utf-8',
        )
        (self.book / '正文/C001.md').write_text(
            '# 第1章 双雄\n\n玄霄道：“本尊在此。”\n魔主道：“本座在此。”\n',
            encoding='utf-8',
        )
        c2, o2, _ = self._run('check-voice', '--json')
        self.assertEqual(c2, 0)
        self.assertFalse(any(f['kind'] == 'pair_drift' for f in json.loads(o2)['findings']))

        bad_code, _, _ = self._run('check-voice', '--lock', '角色:误称=正称')
        self.assertEqual(bad_code, 2)

    def test_qa_rhythm_flatness_high_dialogue_zero_excl_and_title_punc(self):
        # 6 uniform 20-char sentences trigger rhythm_flatness with integer line number
        flat_lines = '\n'.join(['裴铮拎起铁锤走进院子站定在炉台正前方。'] * 6)
        res_flat = novel.inspect_detailed('# C001 节拍器\n\n' + flat_lines + '\n', rhythm='steady')
        flat_hits = [h for h in res_flat['hints'] if h['type'] == 'rhythm_flatness']
        self.assertEqual(len(flat_hits), 1)
        self.assertIsInstance(flat_hits[0]['line'], int)
        self.assertEqual(flat_hits[0]['line'], 3)

        # high_dialogue > 50% (han >= 1000)
        heavy_dlg = '“今日这炉铁胚到底还能不能赶在午时前淬出三纹重剑？”' * 50
        res_hd = novel.inspect_detailed('# C002 高对话\n\n他站起身。\n' + heavy_dlg + '\n', rhythm='fast')
        self.assertIn('high_dialogue', {h['type'] for h in res_hd['hints']})

        # zero_excl checks exclCount == 0 (1 exclamation in 21,000+ han does NOT falsely trigger)
        long_zero = '# C003 无叹\n\n' + ('炉火照亮了黑漆案面与青石砖阶。' * 160)
        res_z = novel.inspect_detailed(long_zero, rhythm='steady')
        self.assertIn('zero_excl', {h['type'] for h in res_z['hints']})

        huge_one_excl = '# C004 一叹\n\n' + ('炉火照亮了黑漆案面与青石砖阶。' * 1600) + '好！\n'
        res_one = novel.inspect_detailed(huge_one_excl, rhythm='steady')
        self.assertNotIn('zero_excl', {h['type'] for h in res_one['hints']})

        # split_title with ！/？ vs prose starting with 第一章回
        t1, b1, _ = novel.split_title('# 第一章 谁敢来？\n正文内容。')
        t2, b2, _ = novel.split_title('第一章 谁敢来！\n正文内容。')
        t3, b3, _ = novel.split_title('第一章回来了，他推开门。\n第二行。')
        self.assertEqual((t1, b1.strip()), ('谁敢来？', '正文内容。'))
        self.assertEqual((t2, b2.strip()), ('谁敢来！', '正文内容。'))
        self.assertEqual(t3, '')
        self.assertIn('第一章回来了', b3)

    def test_yaml_escaped_quotes_and_custom_chapters_dir_for_stats_and_trace(self):
        self._run('init', '--profile', 'minimal', '--title', 'a"b\\c', '--rhythm', 'steady')
        cfg = novel.load_book_config(self.book)
        self.assertEqual(cfg['title'], 'a"b\\c')

        custom_dir = self.book / '正文稿'
        custom_dir.mkdir()
        (self.book / 'book.yaml').write_text(
            (self.book / 'book.yaml').read_text(encoding='utf-8').replace('chapters_dir: 正文', 'chapters_dir: 正文稿'),
            encoding='utf-8',
        )
        (custom_dir / 'C001.md').write_text('# 第1章 自定义目录\n\n青霜剑出鞘。\n', encoding='utf-8')
        s_code, s_out, _ = self._run('stats', '--json')
        self.assertEqual(s_code, 0)
        self.assertEqual(json.loads(s_out)['chapters'], 1)
        t_code, t_out, _ = self._run('trace', '青霜剑')
        self.assertEqual(t_code, 0)
        self.assertIn('正文稿/C001.md', t_out)

    def test_style_drift_edge_cases_and_report_3_chapters(self):
        self._run('init', '--profile', 'minimal', '--title', '边界与三章自建')
        base_para = '陈默把帐本合上，顺手吹熄了桌角那盏油灯……不过话说回来，他也倒不是真怕那几个管事闹事，只是账房里的煤油味儿实在呛人……风吹得窗纸哗啦响。\n\n' * 3
        for i in (1, 2):
            (self.book / f'正文/C{i:03d}.md').write_text(f'# 第{i}章 测试\n\n{base_para}', encoding='utf-8')
        c_short, o_short, _ = self._run('style-drift', '--json')
        self.assertEqual(c_short, 0)
        self.assertFalse(json.loads(o_short)['available'])

        (self.book / '正文/C003.md').write_text(f'# 第3章 第三章\n\n{base_para}', encoding='utf-8')
        rep_code, _, _ = self._run('report', '--out', '导出/r3.json')
        self.assertEqual(rep_code, 0)
        rep3 = json.loads((self.book / '导出/r3.json').read_text(encoding='utf-8'))
        self.assertTrue(rep3['style_drift']['available'])

        # Ellipsis-bearing prose sentence split parity: …… must not fragment sentences
        sents_ell = novel._split_prose_sentences('陈默推门进来……不过风很大。下一句在这里。\n')
        self.assertEqual(len(sents_ell), 2)

        # 0 matching chapters -> exit 2
        zero_code, _, _ = self._run('style-drift', 'C050-C060', '--json')
        self.assertEqual(zero_code, 2)

        # Malformed style_gate -> exit 2; null ceiling -> safe fallback
        (self.book / '设定').mkdir(exist_ok=True)
        (self.book / '设定/style_gate.json').write_text('{"stylometry": {"vector": {}}}', encoding='utf-8')
        bad_gate_code, _, _ = self._run('style-drift', '--json')
        self.assertEqual(bad_gate_code, 2)

        vec_info = novel._counts_to_style_vector(novel._extract_style_counts(base_para))
        (self.book / '设定/style_gate.json').write_text(
            json.dumps({
                'stylometry': {
                    'vector': vec_info['vector'],
                    'raw_rates_per_1k': vec_info['raw_rates_per_1k'],
                    'self_distance_band': {'ideal_ceiling': None, 'acceptable_ceiling': None, 'hard_fail_ceiling': None},
                }
            }, ensure_ascii=False),
            encoding='utf-8',
        )
        ok_null_code, ok_null_out, _ = self._run('style-drift', '--json')
        self.assertEqual(ok_null_code, 0, ok_null_out)
        self.assertEqual(json.loads(ok_null_out)['self_distance_band']['hard_fail_ceiling'], 0.32)

    def test_verify_pack_out_of_order_exported_and_check_style(self):
        self._run('init', '--profile', 'standard', '--title', '导出序与文风门禁')
        base_para = '陈默把帐本合上，顺手吹熄了桌角那盏油灯。不过话说回来，他倒也不是真怕那几个管事闹事，只是账房里的煤油味儿实在呛人，而且今天夜里风大，吹得窗纸哗啦响。\n\n' * 3
        drift_para = '我岂敢违逆天命！然而此乃天地大劫矣，岂非尔等凡夫俗子所能测度？！纵然万丈狂澜倾覆而来，吾亦往矣！何况区区宵小之徒乎！哈哈哈哈！\n\n' * 3
        (self.book / '正文/C001.md').write_text('# 第1章 甲\n\n' + base_para, encoding='utf-8')
        (self.book / '正文/C002.md').write_text('# 第2章 乙\n\n' + base_para, encoding='utf-8')
        (self.book / '正文/C003.md').write_text('# 第3章 丙\n\n' + base_para, encoding='utf-8')

        self._run('export', '--out', '导出/ordered.txt')
        # Reversed order (第二章 before 第一章) must fail verify-pack
        reversed_txt = (
            '第二章 乙\n\n' + base_para + '\n\n'
            '第一章 甲\n\n' + base_para + '\n\n'
            '第三章 丙\n\n' + base_para + '\n'
        )
        (self.book / '导出/reversed.txt').write_text(reversed_txt, encoding='utf-8')
        rev_code, rev_out, _ = self._run('verify-pack', '--exported', '导出/reversed.txt', '--json')
        self.assertEqual(rev_code, 1)
        self.assertFalse(json.loads(rev_out)['passed'])

        # Clean book passes verify-pack --check-style
        cs_ok, cs_out, _ = self._run('verify-pack', '--exported', '导出/ordered.txt', '--check-style', '--json')
        self.assertEqual(cs_ok, 0, cs_out)
        self.assertTrue(json.loads(cs_out)['passed'])

        # Add drifted C004 vs style_gate -> verify-pack --check-style fails
        base_vec = novel._counts_to_style_vector(novel._extract_style_counts(base_para))
        (self.book / '设定/style_gate.json').write_text(
            json.dumps({'stylometry': {'vector': base_vec['vector'], 'raw_rates_per_1k': base_vec['raw_rates_per_1k'], 'self_distance_band': {'ideal_ceiling': 0.14, 'acceptable_ceiling': 0.22, 'hard_fail_ceiling': 0.32}}}, ensure_ascii=False),
            encoding='utf-8',
        )
        (self.book / '正文/C004.md').write_text('# 第4章 漂移\n\n' + drift_para, encoding='utf-8')
        self._run('export', '--out', '导出/with_drift.txt')
        cs_bad, cs_bad_out, _ = self._run('verify-pack', '--exported', '导出/with_drift.txt', '--check-style', '--json')
        self.assertEqual(cs_bad, 1)
        self.assertFalse(json.loads(cs_bad_out)['passed'])


if __name__ == '__main__':
    unittest.main()
