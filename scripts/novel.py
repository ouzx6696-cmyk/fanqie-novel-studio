#!/usr/bin/env python3
"""Optional, read-mostly helpers for Chinese fiction (Python 3.10+, stdlib only)."""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
TEMPLATES_DIR = ROOT / 'assets' / 'templates'

HAN = re.compile(r'[\u3400-\u4dbf\u4e00-\u9fff\U00020000-\U0002fa1f]')
FANQIE_CHAR = re.compile(
    r'[\u3400-\u4dbf\u4e00-\u9fff\U00020000-\U0002fa1f'
    r'\u3001-\u303f\uff01-\uff5e0-9A-Za-z—…·“”‘’「」『』《》〈〉【】（）().,!?;:\-\'"]'
)
CN_NUM_CHARS = r'零〇一二两三四五六七八九十百千万'
CHAPTER = re.compile(
    rf'^(?:C?(\d{{1,5}})(?:[\s_：:、.-].*)?|第\s*(\d{{1,5}}|[{CN_NUM_CHARS}]+)\s*[章节回](?:[\s_：:、.-].*)?)$',
    re.I,
)
TITLE = re.compile(
    rf'^\s*(?:#{{1,6}}\s*)?(?:C\d{{1,5}}(?!\d)|第\s*[{CN_NUM_CHARS}0-9]+\s*[章节回])\s*[:：、.\-]?\s*(.*)$',
    re.I,
)
CHAPTER_REF = re.compile(
    rf'(?<![A-Za-z0-9_])C(\d{{1,5}})(?!\d)|第\s*(\d{{1,5}}|[{CN_NUM_CHARS}]+)\s*[章节回]',
    re.I,
)
SENTENCE_END = re.compile(r'[。！？…]')
SENTENCE_SPLIT = re.compile(r'(?<=[。！？…\n])')
QUOTES = re.compile(r'“[^”\n]*”|「[^」\n]*」|『[^』\n]*』|"[^"\n]*"')
RESIDUE = re.compile(
    r'<!--|^\s*(?:```|~~~)|\b(?:TODO|TBD|FIXME)\b|【\s*(?:待补|待写|待续|待修改|施工|占位)[^】]*】|\[\s*(?:待补|待写|占位)[^\]]*\]',
    re.I,
)
PUNCT = re.compile(
    r'？。|！。|——。|(?<![\u4e00-\u9fff])(?:轰+|咔嚓|砰|轰隆+|嗡|铮|当|嗤|噗嗤|噗|啪|咚|哗啦|唰)。'
)
OMNISCIENT = (
    '两人并不知道',
    '他们不知道的是',
    '要知道，',
    '与此同时，千里之外',
    '与此同时，万里之外',
)
AI_CLICHE = (
    '指节发白',
    '指节泛白',
    '指节捏得发白',
    '喉结滚动',
    '喉结上下滚动',
    '瞳孔微缩',
    '瞳孔骤缩',
    '嘴角勾起一抹',
    '空气仿佛凝固',
    '空气安静了两秒',
    '茶已经凉了',
    '寒潭波澜',
    '坚冰悄然融化',
)
PSEUDO_HOOK = (
    '风暴即将拉开序幕',
    '更大的风暴即将拉开序幕',
    '大战，一触即发',
    '大战一触即发',
    '真正的挑战才刚刚开始',
    '命运的齿轮开始转动',
)
BOLD = re.compile(r'\*\*[^*\n]+\*\*|__[^_\n]+__')

WALL_OF_TEXT_LIMIT = 180
EXCL_HIGH_LIMIT = 12.0
SEAM_OVERLAP_THRESHOLD = 0.30
SEAM_MIN_SHARED_BIGRAMS = 4
VALID_RHYTHMS = ('fast', 'steady', 'slow', 'layered')

# Built-in common self-reference drift pairs (checked when co-occurring across manuscript)
DEFAULT_VOICE_PAIRS: tuple[tuple[str, str], ...] = (
    ('本尊', '本座'),
    ('本王', '本殿'),
    ('老夫', '老朽'),
    ('贫道', '老道'),
)

_STOP_HAN = frozenset('的了是在我他她它这那和与也就不都而及着把被让给向从到又还很要会能说看问听走来去里中上下前后')

_CN_DIGITS = {
    '零': 0, '〇': 0, '一': 1, '二': 2, '两': 2, '三': 3,
    '四': 4, '五': 5, '六': 6, '七': 7, '八': 8, '九': 9,
}
_CN_UNITS = {'十': 10, '百': 100, '千': 1000, '万': 10000}


class NovelError(Exception):
    pass


def parse_cn_int(token: str) -> int | None:
    token = token.strip()
    if not token:
        return None
    if token.isdigit():
        return int(token)
    if all(ch in _CN_DIGITS for ch in token):
        val = 0
        for ch in token:
            val = val * 10 + _CN_DIGITS[ch]
        return val
    total, section, num = 0, 0, 0
    for ch in token:
        if ch in _CN_DIGITS:
            num = _CN_DIGITS[ch]
        elif ch in _CN_UNITS:
            unit = _CN_UNITS[ch]
            if unit == 10000:
                section = (section + num) * unit
                total += section
                section, num = 0, 0
            else:
                if num == 0 and unit == 10 and section == 0 and total == 0:
                    num = 1
                section += num * unit
                num = 0
        else:
            return None
    return total + section + num


def read(path: Path) -> str:
    raw = path.read_bytes()
    for encoding in ('utf-8-sig', 'gb18030'):
        try:
            return raw.decode(encoding).replace('\r\n', '\n').replace('\r', '\n')
        except UnicodeDecodeError:
            pass
    raise NovelError(f'无法解码文件：{path}（支持 UTF-8 与 GB18030）')


def in_book(book: Path, relative: str | Path) -> Path:
    path = (book / relative).resolve()
    if not path.is_relative_to(book) or path.is_relative_to(ROOT):
        raise NovelError(f'路径不在作品目录内：{relative}')
    return path


def load_book_config(book: Path) -> dict[str, Any]:
    cfg_path = book / 'book.yaml'
    if not cfg_path.is_file():
        return {}
    cfg: dict[str, Any] = {}
    for raw_line in read(cfg_path).splitlines():
        line = raw_line.strip()
        if not line or line.startswith('#') or ':' not in line:
            continue
        key, val = line.split(':', 1)
        key = key.strip()
        val = val.strip()
        if not key:
            continue
        if val and val[0] in ('"', "'") and len(val) >= 2:
            quote = val[0]
            end = val.find(quote, 1)
            val = val[1:end] if end != -1 else val[1:]
        else:
            if ' #' in val:
                val = val.split(' #', 1)[0].strip()
            elif val.startswith('#'):
                val = ''
        cfg[key] = int(val) if val.isdigit() else val
    return cfg


def chapter_number(path: Path) -> int | None:
    match = CHAPTER.fullmatch(path.stem)
    if not match:
        return None
    raw = match[1] or match[2]
    return parse_cn_int(raw)


def cid(n: int) -> str:
    return f'C{n:03d}'


def span(value: str) -> tuple[int, int]:
    m = re.fullmatch(r'\s*C?(\d{1,5})(?:\s*[-–~～]\s*C?(\d{1,5}))?\s*', value, re.I)
    if not m:
        raise NovelError(f'无效章号：{value}（例如 C001-C010）')
    a, b = int(m[1]), int(m[2] or m[1])
    if not 1 <= a <= b:
        raise NovelError('章号从1开始，范围须按升序填写')
    return a, b


def short_ranges(nums) -> str:
    runs = []
    for n in sorted(set(nums)):
        if runs and runs[-1][1] + 1 == n:
            runs[-1][1] = n
        else:
            runs.append([n, n])
    return '、'.join(cid(a) if a == b else f'{cid(a)}-{cid(b)}' for a, b in runs)


def chapters(book: Path, directory: str, selected: str | None) -> tuple[dict[int, Path], list[int]]:
    folder = in_book(book, directory)
    if not folder.is_dir():
        raise NovelError(f'稿件目录不存在：{directory}')
    found = {}
    ignored = []
    for p in sorted(folder.iterdir()):
        if p.suffix.lower() not in ('.md', '.txt') or not p.is_file():
            continue
        n = chapter_number(p)
        if n is None:
            ignored.append(p.name)
            continue
        if n <= 0 or n in found:
            raise NovelError(f'无效或重复章号：{p.name}')
        found[n] = in_book(book, p)
    if ignored:
        print('未识别章号（未纳入）：' + '、'.join(ignored), file=sys.stderr)
    if not found and not selected:
        raise NovelError(f'{directory} 没有可识别的章节文件')
    lo, hi = span(selected) if selected else (1, max(found))
    return (
        {n: found[n] for n in sorted(found) if lo <= n <= hi},
        [n for n in range(lo, hi + 1) if n not in found],
    )


def split_title(text: str) -> tuple[str, str, int]:
    lines = text.split('\n')
    for i, line in enumerate(lines):
        stripped = line.strip()
        if stripped:
            m = TITLE.match(line)
            if m:
                is_heading = stripped.startswith('#')
                looks_like_title = len(stripped) <= 40 and not SENTENCE_END.search(stripped)
                if is_heading or looks_like_title:
                    return m[1].strip(), '\n'.join(lines[i + 1:]), i + 2
            break
    return '', text, 1


def count_han(text: str) -> int:
    return len(HAN.findall(text))


def count_fanqie(text: str) -> int:
    return len(FANQIE_CHAR.findall(text))


count = count_han


def inspect_detailed(text: str, rhythm: str = 'fast') -> dict[str, Any]:
    title, body, offset = split_title(text)
    size = count_han(body)
    fanqie_size = count_fanqie(body)
    quoted = sum(count_han(m[0]) for m in QUOTES.finditer(body))
    quoted_pct = quoted * 100.0 / max(size, 1)

    hard: list[dict[str, Any]] = []
    hints: list[dict[str, Any]] = []
    long_paragraphs: list[dict[str, Any]] = []

    if not body.strip():
        hard.append({'line': offset, 'type': 'empty', 'message': '空稿'})

    for i, line in enumerate(body.splitlines(), offset):
        stripped = line.strip()
        if not stripped:
            continue
        if RESIDUE.search(line):
            hard.append({'line': i, 'type': 'residue', 'message': f'第{i}行疑似施工残留'})
        if PUNCT.search(line):
            hints.append({'line': i, 'type': 'punct', 'message': f'第{i}行标点待复核'})
        if BOLD.search(line):
            hints.append({'line': i, 'type': 'bold', 'message': f'第{i}行粗体标记待复核'})

        para_han = count_han(stripped)
        if para_han > WALL_OF_TEXT_LIMIT:
            long_paragraphs.append({'line': i, 'han': para_han})
            hints.append({
                'line': i,
                'type': 'wall_of_text',
                'message': f'第{i}行段落偏长（{para_han}字，手机竖屏易形成文字墙）',
            })

        narrative_line = QUOTES.sub('', line)
        for cue in OMNISCIENT:
            if cue in narrative_line:
                hints.append({'line': i, 'type': 'omniscient', 'message': f'第{i}行视角/科普线索（{cue}）'})
        for cue in AI_CLICHE:
            if cue in narrative_line:
                hints.append({'line': i, 'type': 'ai_cliche', 'message': f'第{i}行二阶AI腔/生理标签线索（{cue}）'})
        for cue in PSEUDO_HOOK:
            if cue in narrative_line:
                hints.append({'line': i, 'type': 'pseudo_hook', 'message': f'第{i}行预告片式伪钩子线索（{cue}）'})

    excl = (body.count('！') + body.count('!')) * 1000.0 / max(size, 1)
    if size >= 2000 and excl == 0.0:
        hints.append({'line': None, 'type': 'zero_excl', 'message': '长章零感叹号（核对是否过度压平情绪）'})
    elif size >= 500 and excl > EXCL_HIGH_LIMIT:
        hints.append({
            'line': None,
            'type': 'high_excl',
            'message': f'感叹号高密（{excl:.1f}/千字，超过 {EXCL_HIGH_LIMIT:.0f}/千字复核线）',
        })

    if rhythm == 'fast' and size >= 1000:
        if quoted_pct < 18.0:
            hints.append({
                'line': None,
                'type': 'low_dialogue',
                'message': f'快爽档纯对话占比偏低（{quoted_pct:.1f}%，核对是否滑向纯旁白战报）',
            })
        elif quoted_pct > 55.0:
            hints.append({
                'line': None,
                'type': 'high_dialogue',
                'message': f'快爽档对话占比偏高（{quoted_pct:.1f}%，核对是否缺少现场动作支撑）',
            })

    return {
        'title': title,
        'han': size,
        'fanqie': fanqie_size,
        'quoted_pct': round(quoted_pct, 1),
        'excl_per_1k': round(excl, 1),
        'long_paragraphs': long_paragraphs,
        'hard': hard,
        'hints': hints,
    }


def inspect(text: str, rhythm: str = 'fast') -> tuple[int, float, float, list[str], list[str]]:
    res = inspect_detailed(text, rhythm=rhythm)
    return (
        res['han'],
        res['quoted_pct'],
        res['excl_per_1k'],
        [x['message'] for x in res['hard']],
        [x['message'] for x in res['hints']],
    )


def _content_bigrams(text: str) -> set[str]:
    chars = [ch for ch in HAN.findall(text) if ch not in _STOP_HAN]
    return {chars[i] + chars[i + 1] for i in range(len(chars) - 1)}


def _edge_sentences(body: str, take_last: bool, count_n: int = 3) -> str:
    sents = [s.strip() for s in SENTENCE_SPLIT.split(body) if count_han(s) >= 4]
    picked = sents[-count_n:] if take_last else sents[:count_n]
    return ' '.join(picked)


def analyze_seams(chapter_texts: list[tuple[int, str]]) -> list[dict[str, Any]]:
    """Detect potential micro-rewind seams between adjacent chapters (N end vs N+1 start)."""
    issues: list[dict[str, Any]] = []
    ordered = sorted(chapter_texts, key=lambda x: x[0])
    for idx in range(len(ordered) - 1):
        n1, raw1 = ordered[idx]
        n2, raw2 = ordered[idx + 1]
        if n2 != n1 + 1:
            continue
        _, body1, _ = split_title(raw1)
        _, body2, _ = split_title(raw2)
        tail = _edge_sentences(body1, take_last=True)
        head = _edge_sentences(body2, take_last=False)
        bg1 = _content_bigrams(tail)
        bg2 = _content_bigrams(head)
        if not bg1 or not bg2:
            continue
        shared = sorted(bg1 & bg2)
        ratio = len(shared) / max(min(len(bg1), len(bg2)), 1)
        if len(shared) >= SEAM_MIN_SHARED_BIGRAMS and ratio >= SEAM_OVERLAP_THRESHOLD:
            issues.append({
                'from_chapter': n1,
                'to_chapter': n2,
                'from_cid': cid(n1),
                'to_cid': cid(n2),
                'overlap': round(ratio, 2),
                'shared_terms': shared[:8],
                'tail_snippet': tail[-90:],
                'head_snippet': head[:90],
            })
    return issues


def parse_locked_voice_rules(book: Path) -> list[dict[str, Any]]:
    """Extract optional locked self-reference rules from 设定/人物.md.

    Supported inline syntax in 设定/人物.md:
      - 专属自称：本尊（禁用：本座、老子）
    """
    rules: list[dict[str, Any]] = []
    char_file = book / '设定' / '人物.md'
    if not char_file.is_file():
        return rules
    current_char = '未命名角色'
    for line in read(char_file).splitlines():
        h = re.match(r'^\s*##\s+(.+)$', line)
        if h:
            current_char = h.group(1).strip()
            continue
        m = re.search(r'专属自称[：:]\s*([^\s（(]+)\s*[（(]禁用[：:]\s*([^）)]+)[）)]', line)
        if m:
            canonical = m.group(1).strip()
            forbidden = [x.strip() for x in re.split(r'[、,，/\s]+', m.group(2)) if x.strip()]
            if canonical and forbidden:
                rules.append({'character': current_char, 'canonical': canonical, 'forbidden': forbidden})
    return rules


def analyze_voice_drift(
    chapter_texts: list[tuple[int, str, str]],
    locked_rules: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Check explicit locked self-reference violations and mixed classic self-reference pairs."""
    findings: list[dict[str, Any]] = []

    # 1. Explicit locked rules from 设定/人物.md or CLI --lock
    for rule in locked_rules:
        for ch_num, rel_file, raw in chapter_texts:
            for line_no, line in enumerate(raw.splitlines(), 1):
                for bad in rule['forbidden']:
                    if bad in line:
                        findings.append({
                            'kind': 'locked_violation',
                            'chapter': ch_num,
                            'cid': cid(ch_num),
                            'file': rel_file,
                            'line': line_no,
                            'character': rule['character'],
                            'expected': rule['canonical'],
                            'found': bad,
                            'snippet': line.strip()[:120],
                        })

    # 2. Built-in classic pair co-occurrence check (flags chapters/books mixing e.g. 本尊 & 本座)
    for term_a, term_b in DEFAULT_VOICE_PAIRS:
        hits_a, hits_b = [], []
        for ch_num, rel_file, raw in chapter_texts:
            for line_no, line in enumerate(raw.splitlines(), 1):
                if term_a in line:
                    hits_a.append((ch_num, rel_file, line_no, line.strip()[:100]))
                if term_b in line:
                    hits_b.append((ch_num, rel_file, line_no, line.strip()[:100]))
        if hits_a and hits_b:
            minority = hits_b if len(hits_b) <= len(hits_a) else hits_a
            major_term = term_a if len(hits_b) <= len(hits_a) else term_b
            minor_term = term_b if len(hits_b) <= len(hits_a) else term_a
            for ch_num, rel_file, line_no, snip in minority[:10]:
                findings.append({
                    'kind': 'pair_drift',
                    'chapter': ch_num,
                    'cid': cid(ch_num),
                    'file': rel_file,
                    'line': line_no,
                    'character': f'{term_a}/{term_b} 混用复核',
                    'expected': major_term,
                    'found': minor_term,
                    'snippet': snip,
                })
    return findings


def _resolve_rhythm(args, cfg: dict[str, Any]) -> str:
    if getattr(args, 'rhythm', None):
        return args.rhythm
    if not getattr(args, 'no_config', False):
        cfg_r = str(cfg.get('rhythm', '')).strip().lower()
        if cfg_r in VALID_RHYTHMS:
            return cfg_r
    return 'fast'


def _resolve_dir(args, cfg: dict[str, Any]) -> str:
    if getattr(args, 'dir', None):
        return args.dir
    if not getattr(args, 'no_config', False) and cfg.get('chapters_dir'):
        return str(cfg['chapters_dir'])
    return '正文'


def stats(book: Path, args) -> int:
    cfg = {} if getattr(args, 'no_config', False) else load_book_config(book)
    directory = _resolve_dir(args, cfg)
    files, missing = chapters(book, directory, args.chapters)
    han_sizes: dict[int, int] = {}
    fq_sizes: dict[int, int] = {}
    for n, p in files.items():
        d = inspect_detailed(read(p))
        han_sizes[n] = d['han']
        fq_sizes[n] = d['fanqie']

    total_han = sum(han_sizes.values())
    total_fq = sum(fq_sizes.values())
    avg_han = total_han // max(len(files), 1)
    avg_fq = total_fq // max(len(files), 1)

    pub = args.published
    daily = args.daily
    if not args.chapters and not getattr(args, 'no_config', False):
        if pub is None and isinstance(cfg.get('published_chapter'), int):
            pub = cfg['published_chapter']
        if daily is None and isinstance(cfg.get('daily_target'), int) and cfg['daily_target'] > 0:
            daily = cfg['daily_target']

    stock_info = None
    if args.published is not None or args.daily is not None or (pub is not None and not args.chapters):
        if args.chapters and (args.published is not None or args.daily is not None):
            raise NovelError('存量估算请使用完整目录，不指定范围')
        if not args.chapters:
            pub_val = pub or 0
            n_cur, stock_han, stock_fq = pub_val + 1, 0, 0
            while n_cur in han_sizes and han_sizes[n_cur] > 0:
                stock_han += han_sizes[n_cur]
                stock_fq += fq_sizes[n_cur]
                n_cur += 1
            cont_count = n_cur - pub_val - 1
            stock_info = {
                'published': pub_val,
                'continuous_chapters': cont_count,
                'stock_han': stock_han,
                'stock_fanqie': stock_fq,
                'daily': daily,
                'days_han': round(stock_han / daily, 1) if daily else None,
                'days_fanqie': round(stock_fq / daily, 1) if daily else None,
            }

    if getattr(args, 'json', False):
        payload = {
            'chapters': len(files),
            'total_han': total_han,
            'total_fanqie': total_fq,
            'avg_han': avg_han,
            'avg_fanqie': avg_fq,
            'missing': missing,
            'stock': stock_info,
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return int(bool(missing))

    print(
        f'{len(files)} 章｜正文汉字 {total_han:,}（番茄口径约 {total_fq:,} 字）｜'
        f'均章 {avg_han:,} 汉字（番茄约 {avg_fq:,}）'
    )
    if missing:
        print('缺章：' + short_ranges(missing))
    if stock_info:
        pub_val = stock_info['published']
        cont_count = stock_info['continuous_chapters']
        if pub_val == 0:
            print(
                f'尚未发布（从 C001 起算）连续正文 {cont_count} 章，'
                f'{stock_info["stock_han"]:,} 汉字 / 番茄约 {stock_info["stock_fanqie"]:,} 字（不等于可发布稿）'
            )
        else:
            print(
                f'已发布到 {cid(pub_val)} 后连续正文 {cont_count} 章，'
                f'{stock_info["stock_han"]:,} 汉字 / 番茄约 {stock_info["stock_fanqie"]:,} 字（不等于可发布稿）'
            )
        if stock_info['daily']:
            print(
                f'按日更 {stock_info["daily"]:,} 字估算：'
                f'纯汉字 {stock_info["days_han"]:.1f} 天 / 番茄口径 {stock_info["days_fanqie"]:.1f} 天'
            )
    return int(bool(missing))


def qa(book: Path, args) -> int:
    cfg = {} if getattr(args, 'no_config', False) else load_book_config(book)
    directory = _resolve_dir(args, cfg)
    rhythm = _resolve_rhythm(args, cfg)
    files, missing = chapters(book, directory, args.chapters)
    hard_found = bool(missing)
    rows = []
    tot_han, tot_fq, sum_q, sum_e = 0, 0, 0.0, 0.0
    for n, p in files.items():
        d = inspect_detailed(read(p), rhythm=rhythm)
        tot_han += d['han']
        tot_fq += d['fanqie']
        sum_q += d['quoted_pct']
        sum_e += d['excl_per_1k']
        hard_found |= bool(d['hard'])
        rows.append({'chapter': n, 'cid': cid(n), 'file': p.relative_to(book).as_posix(), **d})

    cnt = max(len(rows), 1)
    flagged = sum(1 for r in rows if r['hard'] or r['hints'])

    if getattr(args, 'json', False):
        payload = {
            'rhythm': rhythm,
            'summary': {
                'chapters': len(rows),
                'total_han': tot_han,
                'total_fanqie': tot_fq,
                'avg_han': tot_han // cnt,
                'avg_fanqie': tot_fq // cnt,
                'avg_quoted_pct': round(sum_q / cnt, 1),
                'avg_excl_per_1k': round(sum_e / cnt, 1),
                'flagged_chapters': flagged,
                'missing': missing,
                'hard_found': hard_found,
            },
            'chapters': [r for r in rows if (not args.brief or r['hard'] or r['hints'])],
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return int(hard_found)

    print(
        f'范围汇总（节奏：{rhythm}）：{len(rows)} 章｜正文汉字 {tot_han:,}（番茄约 {tot_fq:,}）｜'
        f'均章 {tot_han // cnt:,}｜引号均值 {sum_q / cnt:.1f}%｜感叹号均值 {sum_e / cnt:.1f}/千字｜有提示 {flagged} 章'
    )
    if missing:
        print('缺章：' + short_ranges(missing))
    for r in rows:
        if args.brief and not (r['hard'] or r['hints']):
            continue
        print(
            f'{r["cid"]}｜{r["han"]} 汉字（番茄约 {r["fanqie"]}）｜'
            f'引号内 {r["quoted_pct"]:.1f}%（对白近似）｜感叹号 {r["excl_per_1k"]:.1f}/千字'
        )
        for issue in r['hard'] + r['hints']:
            print(f'  - {issue["message"]}')
    print('以上仅为机械检查，不代表文学质量、事实连续性或发布验收。')
    return int(hard_found)


def seam_check(book: Path, args) -> int:
    cfg = {} if getattr(args, 'no_config', False) else load_book_config(book)
    directory = _resolve_dir(args, cfg)
    files, _ = chapters(book, directory, args.chapters)
    texts = [(n, read(p)) for n, p in files.items()]
    issues = analyze_seams(texts)
    if getattr(args, 'json', False):
        print(json.dumps({'seam_count': len(issues), 'issues': issues}, ensure_ascii=False, indent=2))
        return 0
    if not issues:
        print('跨章接缝扫描完成：未检出高重合微倒带线索。')
        return 0
    print(f'跨章接缝扫描检出 {len(issues)} 处疑似微倒带接缝（请实读连读核对）：')
    for it in issues:
        print(f'  - {it["from_cid"]} → {it["to_cid"]}（重合度 {int(it["overlap"] * 100)}%，高频重合：{"、".join(it["shared_terms"])}）')
        print(f'    上章尾：{it["tail_snippet"]}')
        print(f'    下章首：{it["head_snippet"]}')
    return 0


def check_voice(book: Path, args) -> int:
    cfg = {} if getattr(args, 'no_config', False) else load_book_config(book)
    directory = _resolve_dir(args, cfg)
    files, _ = chapters(book, directory, args.chapters)
    rules = parse_locked_voice_rules(book)
    for raw_lock in getattr(args, 'lock', []) or []:
        # Format: 角色=正称:误称1,误称2
        if '=' in raw_lock and ':' in raw_lock:
            char_name, rest = raw_lock.split('=', 1)
            canonical, bads = rest.split(':', 1)
            forbidden = [x.strip() for x in bads.split(',') if x.strip()]
            if canonical.strip() and forbidden:
                rules.append({'character': char_name.strip(), 'canonical': canonical.strip(), 'forbidden': forbidden})

    texts = [(n, p.relative_to(book).as_posix(), read(p)) for n, p in files.items()]
    findings = analyze_voice_drift(texts, rules)
    if getattr(args, 'json', False):
        print(json.dumps({'rules_loaded': len(rules), 'finding_count': len(findings), 'findings': findings}, ensure_ascii=False, indent=2))
        return 0
    if not findings:
        print(f'人物声线与专属自称扫描完成（加载锁定规则 {len(rules)} 条）：未发现串词漂移线索。')
        return 0
    print(f'检出 {len(findings)} 处人物专属自称/称谓漂移复核线索（严禁全局正则盲替，请按说话人语境逐处核对）：')
    for f in findings:
        print(f'  - {f["file"]}:{f["line"]} [{f["character"]}] 出现「{f["found"]}」（核对是否应为「{f["expected"]}」）| {f["snippet"]}')
    return 0


def trace(book: Path, args) -> int:
    words = [w.strip().casefold() for w in [args.word, *args.keyword] if w.strip()]
    if not words:
        raise NovelError('关键词不能为空')
    paths = set()
    for directory in args.dir or ['正文', '设定', '记忆', '大纲']:
        folder = in_book(book, directory)
        if not folder.exists() and not args.dir:
            continue
        if not folder.is_dir():
            raise NovelError(f'检索目录不存在：{directory}')
        for p in folder.rglob('*'):
            if p.is_file() and p.suffix.lower() in ('.md', '.txt'):
                if not args.dir and '旧版' in p.relative_to(folder).parts:
                    continue
                paths.add(in_book(book, p))
    if not args.dir:
        paths.update(
            in_book(book, p)
            for p in book.iterdir()
            if p.is_file() and p.suffix.lower() in ('.md', '.txt')
        )

    def sort_key(p):
        n = chapter_number(p)
        return (str(p.parent.relative_to(book)), n is None, n or 0, p.name)

    hits = 0
    for p in sorted(paths, key=sort_key):
        for i, line in enumerate(read(p).splitlines(), 1):
            folded = line.casefold()
            locations = [folded.find(w) for w in words if w in folded]
            if locations:
                pos = min(locations)
                start = max(pos - 45, 0)
                snippet = line[start:start + 150]
                print(
                    f'{p.relative_to(book).as_posix()}:{i}: '
                    f'{"…" if start else ""}{snippet}{"…" if start + 150 < len(line) else ""}'
                )
                hits += 1
    print(f'共命中 {hits} 行；请回读相关原文。')
    return 0


def scan_overflow_refs(book: Path, max_chapter: int) -> list[dict[str, Any]]:
    targets: list[Path] = []
    for folder_name in ('设定', '大纲', '记忆', '参考'):
        folder = book / folder_name
        if folder.is_dir():
            for p in sorted(folder.rglob('*')):
                if p.is_file() and p.suffix.lower() in ('.md', '.txt', '.yaml', '.yml'):
                    if '旧版' in p.relative_to(folder).parts:
                        continue
                    targets.append(in_book(book, p))
    for p in sorted(book.iterdir()):
        if p.is_file() and (p.suffix.lower() in ('.md', '.txt') or p.name == 'book.yaml'):
            targets.append(in_book(book, p))

    findings: list[dict[str, Any]] = []
    for p in targets:
        rel = p.relative_to(book).as_posix()
        for line_no, line in enumerate(read(p).splitlines(), 1):
            for m in CHAPTER_REF.finditer(line):
                raw_num = m.group(1) or m.group(2)
                num = parse_cn_int(raw_num)
                if num is not None and num > max_chapter:
                    start = max(m.start() - 30, 0)
                    snippet = line[start:m.end() + 40].strip()
                    findings.append({
                        'file': rel,
                        'line': line_no,
                        'token': m.group(0),
                        'chapter_num': num,
                        'max_chapter': max_chapter,
                        'snippet': snippet,
                    })
    return findings


def audit_refs(book: Path, args) -> int:
    cfg = {} if getattr(args, 'no_config', False) else load_book_config(book)
    directory = _resolve_dir(args, cfg)
    if args.max_chapter is not None:
        max_ch = args.max_chapter
    else:
        files, _ = chapters(book, directory, None)
        max_ch = max(files)
    findings = scan_overflow_refs(book, max_ch)
    if getattr(args, 'json', False):
        print(json.dumps({
            'max_chapter': max_ch,
            'overflow_count': len(findings),
            'findings': findings,
        }, ensure_ascii=False, indent=2))
        return int(bool(findings))

    if not findings:
        print(f'溢出章号审计通过：未发现大于 {cid(max_ch)}（第{max_ch}章）的旧章号引用。')
        return 0
    print(f'发现 {len(findings)} 处大于 {cid(max_ch)}（第{max_ch}章）的溢出章号引用：')
    for f in findings:
        print(f'  - {f["file"]}:{f["line"]} [{f["token"]}] {f["snippet"]}')
    return 1


def verify_pack(book: Path, args) -> int:
    cfg = {} if getattr(args, 'no_config', False) else load_book_config(book)
    directory = _resolve_dir(args, cfg)
    rhythm = _resolve_rhythm(args, cfg)
    files, missing = chapters(book, directory, None)
    max_ch = max(files)

    hard_chapters = []
    tot_han, tot_fq = 0, 0
    for n, p in files.items():
        d = inspect_detailed(read(p), rhythm=rhythm)
        tot_han += d['han']
        tot_fq += d['fanqie']
        if d['hard']:
            hard_chapters.append(n)

    overflow = scan_overflow_refs(book, max_ch)
    checks: list[dict[str, Any]] = [
        {
            'name': '正文连续性（无缺章）',
            'passed': not missing,
            'detail': '完整连续' if not missing else f'缺章：{short_ranges(missing)}',
        },
        {
            'name': '硬性施工残留与空稿拦截',
            'passed': not hard_chapters,
            'detail': '无空稿或施工残留' if not hard_chapters else f'待处理：{short_ranges(hard_chapters)}',
        },
        {
            'name': '溢出旧章号清零（设定/大纲/记忆/参考）',
            'passed': not overflow,
            'detail': f'无大于 {cid(max_ch)} 的旧引用' if not overflow else f'发现 {len(overflow)} 处溢出引用',
        },
    ]

    if cfg.get('published_chapter') is not None and isinstance(cfg['published_chapter'], int):
        pub_ok = cfg['published_chapter'] <= max_ch
        checks.append({
            'name': 'book.yaml 已发布章号边界',
            'passed': pub_ok,
            'detail': f'published_chapter={cfg["published_chapter"]} <= {max_ch}' if pub_ok else f'配置已发布章号 {cfg["published_chapter"]} 超出当前最大章号 {max_ch}',
        })

    if args.exported:
        exp_path = in_book(book, args.exported)
        if not exp_path.is_file():
            checks.append({
                'name': '导出 TXT 存在与章数一致性',
                'passed': False,
                'detail': f'导出文件不存在：{args.exported}',
            })
        else:
            exp_text = read(exp_path)
            exp_headings = re.findall(
                rf'^第\s*(?:\d{{1,5}}|[{CN_NUM_CHARS}]+)\s*章.*$',
                exp_text,
                re.M,
            )
            exp_ok = len(exp_headings) == len(files)
            checks.append({
                'name': '导出 TXT 章数与正文 100% 一致',
                'passed': exp_ok,
                'detail': f'导出 {len(exp_headings)} 章 / 正文 {len(files)} 章（正文 {tot_han:,} 汉字，番茄约 {tot_fq:,} 字）',
            })

    all_passed = all(c['passed'] for c in checks)
    if getattr(args, 'json', False):
        print(json.dumps({
            'passed': all_passed,
            'chapters': len(files),
            'max_chapter': max_ch,
            'total_han': tot_han,
            'total_fanqie': tot_fq,
            'checks': checks,
            'overflow_refs': overflow,
        }, ensure_ascii=False, indent=2))
        return 0 if all_passed else 1

    print(f'发布包一致性核验（共 {len(files)} 章，正文 {tot_han:,} 汉字 / 番茄约 {tot_fq:,} 字）：')
    for c in checks:
        mark = 'PASS' if c['passed'] else 'FAIL'
        print(f'  [{mark}] {c["name"]}：{c["detail"]}')
    return 0 if all_passed else 1


def _parse_md_table(text: str) -> list[dict[str, str]]:
    lines = [ln.strip() for ln in text.splitlines()]
    rows: list[dict[str, str]] = []
    i = 0
    while i < len(lines) - 2:
        if lines[i].startswith('|') and lines[i + 1].startswith('|') and '---' in lines[i + 1]:
            headers = [c.strip() for c in lines[i].strip('|').split('|')]
            i += 2
            while i < len(lines) and lines[i].startswith('|'):
                cells = [c.strip() for c in lines[i].strip('|').split('|')]
                if any(cells):
                    row = {headers[idx]: (cells[idx] if idx < len(cells) else '') for idx in range(len(headers))}
                    rows.append(row)
                i += 1
        else:
            i += 1
    return rows


def report(book: Path, args) -> int:
    cfg = {} if getattr(args, 'no_config', False) else load_book_config(book)
    directory = _resolve_dir(args, cfg)
    rhythm = _resolve_rhythm(args, cfg)
    files, missing = chapters(book, directory, None)
    max_ch = max(files)

    chapter_rows = []
    raw_pairs: list[tuple[int, str]] = []
    raw_triples: list[tuple[int, str, str]] = []
    for n, p in files.items():
        raw = read(p)
        rel = p.relative_to(book).as_posix()
        raw_pairs.append((n, raw))
        raw_triples.append((n, rel, raw))
        d = inspect_detailed(raw, rhythm=rhythm)
        entry = {'chapter': n, 'cid': cid(n), 'file': rel, **d}
        if not args.no_text:
            entry['text'] = raw
        chapter_rows.append(entry)

    def _first_existing(candidates: list[str]) -> tuple[str, str]:
        for rel in candidates:
            p = book / rel
            if p.is_file():
                return rel, read(p)
        return '', ''

    _, outline_text = _first_existing(['大纲/全书规划.md', '大纲/全书纲.md', '大纲.md'])
    _, hot_text = _first_existing(['记忆/热账.md', '热账.md'])
    _, long_text = _first_existing(['记忆/长线.md', '长线.md'])
    _, promises_text = _first_existing(['记忆/伏笔与承诺.md', '记忆/伏笔.md', '伏笔与承诺.md'])

    volumes_data = []
    outline_dir = book / '大纲'
    if outline_dir.is_dir():
        for vp in sorted(outline_dir.glob('*卷*.md')):
            if vp.is_file():
                raw_v = read(vp)
                volumes_data.append({
                    'file': vp.relative_to(book).as_posix(),
                    'raw': raw_v,
                    'acts': _parse_md_table(raw_v),
                })

    overflow = scan_overflow_refs(book, max_ch)
    seams = analyze_seams(raw_pairs)
    voice_rules = parse_locked_voice_rules(book)
    voice_issues = analyze_voice_drift(raw_triples, voice_rules)

    payload = {
        'schema': 'fanqie-novel-studio-report/v2',
        'generated_at': _dt.datetime.now().isoformat(timespec='seconds'),
        'book': {
            'title': cfg.get('title') or book.name,
            'genre': cfg.get('genre') or '未标注题材',
            'rhythm': rhythm,
            'perspective': cfg.get('perspective') or '未标注视角',
            'target_chapter_words': cfg.get('target_chapter_words', 2200),
            'daily_target': cfg.get('daily_target', 4000),
            'published_chapter': cfg.get('published_chapter', 0),
        },
        'missing': missing,
        'chapters': chapter_rows,
        'outline_table': _parse_md_table(outline_text) if outline_text else [],
        'volumes': volumes_data,
        'memory': {
            'hot_raw': hot_text,
            'long_term': _parse_md_table(long_text) if long_text else [],
            'promises': _parse_md_table(promises_text) if promises_text else [],
        },
        'overflow_refs': overflow,
        'seam_issues': seams,
        'voice_issues': voice_issues,
    }

    dest = in_book(book, args.out)
    src_dir = in_book(book, directory)
    if dest.suffix.lower() != '.json' or dest.is_relative_to(src_dir):
        raise NovelError('报告输出须为独立 JSON 文件，不能放在输入稿件目录内')
    if any(dest.is_relative_to(book / name) for name in ('正文', '草稿', '设定', '记忆', '大纲', '参考')):
        raise NovelError('请将报告输出放在独立导出目录（如 导出/workbench-report.json）')
    dest.parent.mkdir(parents=True, exist_ok=True)
    mode = 'w' if args.force else 'x'
    try:
        with dest.open(mode, encoding='utf-8', newline='\n') as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
    except FileExistsError:
        raise NovelError(f'目标报告已存在：{dest}（可更换 --out 或加 --force 覆盖）')
    print(f'已生成工作台数据快照 v2（{len(chapter_rows)} 章，接缝线索 {len(seams)}，声线线索 {len(voice_issues)}）：{dest}')
    return 0


def init_book(book: Path, args) -> int:
    book.mkdir(parents=True, exist_ok=True)
    profile = args.profile
    dirs = ['设定', '大纲', '正文', '记忆']
    if profile == 'standard':
        dirs += ['草稿', '参考', '导出']
    for d in dirs:
        (book / d).mkdir(parents=True, exist_ok=True)

    template_map: list[tuple[str, str]] = [
        ('book.md', '设定/作品设定.md'),
        ('outline.md', '大纲/全书规划.md'),
        ('current.md', '记忆/热账.md'),
    ]
    if profile == 'standard':
        template_map += [
            ('character.md', '设定/人物.md'),
            ('world.md', '设定/规则.md'),
            ('style.md', '设定/风格.md'),
            ('long-term.md', '记忆/长线.md'),
            ('promises.md', '记忆/伏笔与承诺.md'),
            ('borrow.md', '参考/借用.md'),
            ('review-scorecard.md', '参考/审稿评分卡.md'),
        ]

    created, skipped = [], []
    cfg_dest = in_book(book, 'book.yaml')
    if cfg_dest.exists():
        skipped.append('book.yaml')
    else:
        title = args.title or book.name
        genre = args.genre or '待定题材'
        rhythm = args.rhythm or 'fast'
        daily = args.daily or 4000
        cfg_content = (
            '# 作品元信息配置（可选）\n'
            f'title: {title}\n'
            f'genre: {genre}\n'
            f'rhythm: {rhythm}\n'
            'perspective: 第三人称限制视角\n'
            'chapters_dir: 正文\n'
            'target_chapter_words: 2200\n'
            f'daily_target: {daily}\n'
            'published_chapter: 0\n'
            'status: 筹备中\n'
        )
        cfg_dest.write_text(cfg_content, encoding='utf-8', newline='\n')
        created.append('book.yaml')

    for src_name, rel_dest in template_map:
        src = TEMPLATES_DIR / src_name
        dest = in_book(book, rel_dest)
        if dest.exists():
            skipped.append(rel_dest)
            continue
        if src.is_file():
            dest.write_text(read(src), encoding='utf-8', newline='\n')
            created.append(rel_dest)

    print(f'已按 {profile} 规格初始化作品目录：{book}')
    if created:
        print('  新建：' + '、'.join(created))
    if skipped:
        print('  已保留（不覆盖）：' + '、'.join(skipped))
    return 0


def chinese(n):
    if n > 9999:
        return str(n)
    digits, result, zero = '零一二三四五六七八九', '', False
    for base, unit in [(1000, '千'), (100, '百'), (10, '十'), (1, '')]:
        d, n = divmod(n, base)
        if d:
            if zero:
                result += '零'
            result += ('' if base == 10 and d == 1 and not result else digits[d]) + unit
            zero = False
        elif result and n:
            zero = True
    return result or '零'


def export(book: Path, args) -> int:
    cfg = {} if getattr(args, 'no_config', False) else load_book_config(book)
    directory = _resolve_dir(args, cfg)
    rhythm = _resolve_rhythm(args, cfg)
    files, missing = chapters(book, directory, args.chapters)
    if not files:
        raise NovelError('指定范围内无实际章节')
    bad, hints, parts = [], [], []
    for n, p in files.items():
        text = read(p)
        _, _, _, hard, soft = inspect(text, rhythm=rhythm)
        if hard:
            bad.append(n)
        if soft:
            hints.append(n)
        title, body, _ = split_title(text)
        number = str(n) if args.number_format == 'arabic' else chinese(n)
        heading = f'第{number}章' + (f' {title}' if title else '')
        parts.append(heading + '\n\n' + body.strip('\n'))
    if missing:
        print('缺章：' + short_ranges(missing), file=sys.stderr)
    if bad:
        print('空稿或疑似施工残留：' + short_ranges(bad), file=sys.stderr)
    if hints:
        print('复核提示：' + short_ranges(hints), file=sys.stderr)
    if (missing or bad) and not args.preview:
        print('未导出；核对稿件，或使用 --preview 预览。', file=sys.stderr)
        return 1
    dest = in_book(book, args.out)
    src_dir = in_book(book, directory)
    if dest.suffix.lower() != '.txt' or dest.is_relative_to(src_dir):
        raise NovelError('输出须为独立 TXT 文件，不能放在输入稿件目录内')
    if any(dest.is_relative_to(book / name) for name in ('正文', '草稿', '设定', '记忆', '大纲', '参考')):
        raise NovelError('请将输出放在独立导出目录')
    dest.parent.mkdir(parents=True, exist_ok=True)
    created = False
    try:
        with dest.open('x', encoding='utf-8', newline='\n') as f:
            created = True
            f.write('\n\n'.join(parts) + '\n')
    except FileExistsError:
        raise NovelError(f'目标文件已存在：{dest}（为防覆盖旧导出，请更换 --out 文件名）')
    except BaseException:
        if created:
            dest.unlink(missing_ok=True)
        raise
    print(f'已{"预览" if args.preview else "导出"} {len(parts)} 章：{dest}')
    return 0


def chapter_index(value: str) -> int:
    m = re.fullmatch(r'C?(\d{1,5})', value.strip(), re.I)
    if not m:
        raise argparse.ArgumentTypeError('请输入非负章号（如 0 或 C010）')
    return int(m[1])


def positive_int(value: str) -> int:
    if not re.fullmatch(r'\d{1,9}', value.strip()) or int(value.strip()) <= 0:
        raise argparse.ArgumentTypeError('请输入大于0的纯数字整数')
    return int(value.strip())


def main(argv=None):
    p = argparse.ArgumentParser(description='番茄小说工作室 · 可选文件辅助工具（v2.0.0）')
    p.add_argument('-C', default='.', metavar='作品目录')
    sub = p.add_subparsers(dest='command', required=True)

    for name, func, help_text in [
        ('stats', stats, '章数、双口径字数与存量统计'),
        ('qa', qa, '正文机械检查（含 AI 腔/文字墙/叹号线索）'),
        ('export', export, '合并规范 TXT 成稿'),
    ]:
        s = sub.add_parser(name, help=help_text)
        s.set_defaults(func=func)
        s.add_argument('chapters', nargs='?', help='C001 或 C001-C010；默认全范围')
        s.add_argument('--dir', default=None, help='书内稿件目录（默认读取 book.yaml 或 正文）')
        s.add_argument('--no-config', action='store_true', help='忽略 book.yaml 默认配置')
        if name == 'qa':
            s.add_argument('--brief', action='store_true', help='仅显示存在待复核提示的章节')
            s.add_argument('--rhythm', choices=VALID_RHYTHMS, default=None, help='节奏档位（影响对话占比线索）')
            s.add_argument('--json', action='store_true', help='输出结构化 JSON')
        if name == 'stats':
            s.add_argument('--published', type=chapter_index, help='已发布至章号（0 表示尚未发布）')
            s.add_argument('--daily', type=positive_int, help='日更字数（正整数）')
            s.add_argument('--json', action='store_true', help='输出结构化 JSON')
        if name == 'export':
            s.add_argument('--out', default='导出/成稿.txt')
            s.add_argument('--preview', action='store_true')
            s.add_argument('--number-format', choices=['chinese', 'arabic'], default='chinese')
            s.add_argument('--rhythm', choices=VALID_RHYTHMS, default=None)

    s_seam = sub.add_parser('seam-check', help='跨章接缝微倒带启发式扫描')
    s_seam.set_defaults(func=seam_check)
    s_seam.add_argument('chapters', nargs='?', help='C001-C020；默认全范围')
    s_seam.add_argument('--dir', default=None)
    s_seam.add_argument('--no-config', action='store_true')
    s_seam.add_argument('--json', action='store_true')

    s_voice = sub.add_parser('check-voice', help='人物专属自称与称谓漂移核查')
    s_voice.set_defaults(func=check_voice)
    s_voice.add_argument('chapters', nargs='?', help='C001-C020；默认全范围')
    s_voice.add_argument('--dir', default=None)
    s_voice.add_argument('--lock', action='append', default=[], help='临时锁定规则：角色=正称:误称1,误称2')
    s_voice.add_argument('--no-config', action='store_true')
    s_voice.add_argument('--json', action='store_true')

    s_trace = sub.add_parser('trace', help='跨文件关键词检索')
    s_trace.set_defaults(func=trace)
    s_trace.add_argument('word')
    s_trace.add_argument('--keyword', action='append', default=[])
    s_trace.add_argument('--dir', action='append')

    s_audit = sub.add_parser('audit-refs', help='扫描设定/大纲/记忆中大于最大章号的溢出旧章号')
    s_audit.set_defaults(func=audit_refs)
    s_audit.add_argument('--dir', default=None, help='正文目录')
    s_audit.add_argument('--max-chapter', type=positive_int, default=None, help='手动指定最大章号')
    s_audit.add_argument('--no-config', action='store_true')
    s_audit.add_argument('--json', action='store_true')

    s_verify = sub.add_parser('verify-pack', help='发布包与大纲/配置/导出稿一致性核验')
    s_verify.set_defaults(func=verify_pack)
    s_verify.add_argument('--dir', default=None, help='正文目录')
    s_verify.add_argument('--exported', default=None, help='待核验的导出 TXT 路径（相对作品目录）')
    s_verify.add_argument('--rhythm', choices=VALID_RHYTHMS, default=None)
    s_verify.add_argument('--no-config', action='store_true')
    s_verify.add_argument('--json', action='store_true')

    s_report = sub.add_parser('report', help='导出标准 JSON 快照供 HTML 可视化工作台载入')
    s_report.set_defaults(func=report)
    s_report.add_argument('--dir', default=None, help='正文目录')
    s_report.add_argument('--out', default='导出/workbench-report.json')
    s_report.add_argument('--rhythm', choices=VALID_RHYTHMS, default=None)
    s_report.add_argument('--no-text', action='store_true', help='仅导出指标，不内嵌正文全文')
    s_report.add_argument('--no-config', action='store_true')
    s_report.add_argument('--force', action='store_true', help='允许覆盖已有 JSON 报告')

    s_init = sub.add_parser('init', help='按需初始化作品目录（绝不覆盖已有文件）')
    s_init.set_defaults(func=init_book)
    s_init.add_argument('--profile', choices=['minimal', 'standard'], default='minimal')
    s_init.add_argument('--title', default=None)
    s_init.add_argument('--genre', default=None)
    s_init.add_argument('--rhythm', choices=VALID_RHYTHMS, default='fast')
    s_init.add_argument('--daily', type=positive_int, default=4000)

    args = p.parse_args(argv)
    try:
        book = Path(args.C).expanduser().resolve()
        if book.is_relative_to(ROOT):
            raise NovelError('请选择 Skill 目录之外的实际作品目录')
        if args.command != 'init' and not book.is_dir():
            raise NovelError('请选择 Skill 目录之外的实际作品目录')
        return args.func(book, args)
    except (NovelError, OSError) as exc:
        print(f'错误：{exc}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
