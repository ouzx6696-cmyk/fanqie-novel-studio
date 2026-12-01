#!/usr/bin/env python3
"""Optional, read-mostly helpers for Chinese fiction (Python 3.10+, stdlib only)."""
from __future__ import annotations

import argparse
from collections import Counter
import datetime as _dt
import json
import math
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
    rf'^\s*(?:#{{1,6}}\s*(?:C\d{{1,5}}(?!\d)|第\s*[{CN_NUM_CHARS}0-9]+\s*[章节回])\s*[:：、.\-]?\s*(.*)|'
    rf'(?:C\d{{1,5}}(?!\d)|第\s*[{CN_NUM_CHARS}0-9]+\s*[章节回])(?:\s*[:：、.\-]\s*|\s+|$)\s*(.*))$',
    re.I,
)
CHAPTER_REF = re.compile(
    rf'(?<![A-Za-z0-9_\u4e00-\u9fff])C(\d{{1,5}})(?!\d)|第\s*(\d{{1,5}}|[{CN_NUM_CHARS}]+)\s*[章回]',
    re.I,
)
SENTENCE_END = re.compile(r'[。！？…]')
SENTENCE_SPLIT = re.compile(r'(?<=[。！？…\n])')
_PROSE_SENT_SPLIT_RE = re.compile(r'[。！？!?]+[”」』"\'’]*|\n+')
_SEAM_SENT_SPLIT_RE = re.compile(r'[。！？…!?]+[”」』"\'’]*|\n+')
_PROSE_SENT_CONTENT_RE = re.compile(r'[\u4e00-\u9fff\u3400-\u4dbfA-Za-z0-9]')
QUOTES = re.compile(r'“[^”\n]*”|「[^」\n]*」|『[^』\n]*』|"[^"\n]*"')
_INNER_DIALOGUE_PUNC = re.compile(r'[，。！？、；：…—,.!?;:]')
_DIALOGUE_TAG_ADJ_RE = re.compile(
    r'(?:说道|问道|答道|喝道|冷笑道|笑道|低声道|沉声道|淡淡道|轻声道|冷声道|厉声道|喃喃道|怒道|叹道|叫道|喊道|开口|接话|打断|回道|嘀咕|嘱咐|叮嘱|反问|追问|质问|说|问|答|喊|叫|道)[：:\s]*$'
)
_NON_SPEAKER_WORDS = frozenset({
    '他', '她', '它', '我', '你', '咱', '这', '那', '谁', '自己', '对方', '那人', '这人', '众人', '几人', '旁人', '两人',
    '冷笑', '微笑', '轻笑', '苦笑', '嗤笑', '冷哼', '皱眉', '叹气', '叹息', '挑眉', '点头', '摇头',
    '低声', '沉声', '冷声', '轻声', '厉声', '淡淡', '缓缓', '漫不经心', '面无表情',
    '开口', '说道', '问道', '答道', '喝道', '喊道', '叫道', '笑骂', '嘀咕', '嘱咐', '叮嘱', '打断', '接话', '反问', '追问', '质问', '说', '问', '答', '道', '喊', '叫', '哼',
})
_SPEAKER_ATTR_RE = re.compile(
    r'([\u4e00-\u9fff]{2,6}?)\s*(?:冷笑|微笑|轻笑|苦笑|嗤笑|冷哼|皱眉|叹气|叹息|挑眉|点头|摇头|低声|沉声|冷声|轻声|厉声|淡淡|缓缓|漫不经心|面无表情)?\s*'
    r'(?:地)?\s*(?:开口|说道|问道|答道|喝道|喊道|叫道|笑骂|嘀咕|嘱咐|叮嘱|打断|接话|反问|追问|质问|说|问|答|道|喊|叫|哼)[：:，,\s]*$'
)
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
    '深吸一口气',
    '心中五味杂陈',
    '眼神闪烁着复杂的光芒',
    '不禁陷入了沉思',
    '一时间竟不知该如何开口',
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
FAST_DIALOGUE_MAX_PCT = 50.0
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
            if quote == '"':
                chars_out: list[str] = []
                idx_q = 1
                escaped = False
                while idx_q < len(val):
                    ch = val[idx_q]
                    if escaped:
                        chars_out.append(ch)
                        escaped = False
                    elif ch == '\\':
                        escaped = True
                    elif ch == '"':
                        break
                    else:
                        chars_out.append(ch)
                    idx_q += 1
                val = ''.join(chars_out)
            else:
                end = val.find("'", 1)
                val = val[1:end] if end != -1 else val[1:]
        else:
            if ' #' in val:
                val = val.split(' #', 1)[0].strip()
            elif val.startswith('#'):
                val = ''
        cfg[key] = int(val) if val.isdigit() else val
        if key == 'published_chapter' and isinstance(cfg[key], str):
            pm = re.fullmatch(r'C?(\d{1,5})', val, re.I)
            if pm:
                cfg[key] = int(pm[1])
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
                looks_like_title = len(stripped) <= 40 and '。' not in stripped and '……' not in stripped
                if is_heading or looks_like_title:
                    title_txt = (m.group(1) if m.group(1) is not None else (m.group(2) or '')).strip()
                    return title_txt, '\n'.join(lines[i + 1:]), i + 2
            break
    return '', text, 1


def count_han(text: str) -> int:
    return len(HAN.findall(text))


def count_fanqie(text: str) -> int:
    return len(FANQIE_CHAR.findall(text))


count = count_han


def _iter_dialogue_quotes(text: str) -> list[tuple[int, int, str]]:
    """Extract dialogue quotes while excluding short inline concept quotes (e.g. “守夜人”)."""
    out: list[tuple[int, int, str]] = []
    for m in QUOTES.finditer(text):
        inner = m.group(0)[1:-1].strip()
        if not inner:
            continue
        ls = text.rfind('\n', 0, m.start()) + 1
        le = text.find('\n', m.end())
        if le == -1:
            le = len(text)
        left_inline = text[ls : m.start()].strip()
        right_inline = text[m.end() : le].strip()
        if len(inner) <= 5 and not _INNER_DIALOGUE_PUNC.search(inner) and left_inline and right_inline:
            left_w = text[max(ls, m.start() - 12) : m.start()]
            right_w = text[m.end() : min(le, m.end() + 12)]
            if not _DIALOGUE_TAG_ADJ_RE.search(left_w) and not re.match(r'^\s*(?:他|她|它|我|你)?\s*(?:道|说|问|答)', right_w):
                continue
        out.append((m.start(), m.end(), m.group(0)))
    return out


def _split_prose_sentences(text: str) -> list[str]:
    return [
        s.strip()
        for s in _PROSE_SENT_SPLIT_RE.split(text)
        if s.strip() and _PROSE_SENT_CONTENT_RE.search(s)
    ]


def inspect_detailed(text: str, rhythm: str = 'fast') -> dict[str, Any]:
    lines = text.split('\n')
    title, body, offset = split_title(text)
    size = count_han(body)
    fanqie_size = count_fanqie(body)
    quoted = sum(count_han(qtext) for _, _, qtext in _iter_dialogue_quotes(body))
    quoted_pct = quoted * 100.0 / max(size, 1)

    hard: list[dict[str, Any]] = []
    hints: list[dict[str, Any]] = []
    long_paragraphs: list[dict[str, Any]] = []

    # Check stripped title / leading lines for construction residue or bold markers too
    for lead_no in range(1, offset):
        lead_line = lines[lead_no - 1]
        if RESIDUE.search(lead_line):
            hard.append({'line': lead_no, 'type': 'residue', 'message': f'第{lead_no}行疑似施工残留'})
        if BOLD.search(lead_line):
            hints.append({'line': lead_no, 'type': 'bold', 'message': f'第{lead_no}行粗体标记待复核'})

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

    # Metronome sentence-length flatness detection (tracks starting line number)
    sents_with_ln = [
        (ln_no, st)
        for ln_no, ln in enumerate(body.splitlines(), offset)
        if ln.strip()
        for st in _split_prose_sentences(ln)
    ]
    if len(sents_with_ln) >= 6:
        slens = [len(x[1]) for x in sents_with_ln]
        flat_hit = False
        idx = 0
        while idx <= len(slens) - 6:
            win = slens[idx : idx + 6]
            mean_w = sum(win) / 6.0
            var_w = sum((x - mean_w) ** 2 for x in win) / 6.0
            if all(15 <= x <= 30 for x in win) and (var_w ** 0.5) < 3.2:
                hints.append({
                    'line': sents_with_ln[idx][0],
                    'type': 'rhythm_flatness',
                    'message': f'第{sents_with_ln[idx][0]}行附近句长节奏均质（连续6句均长 {mean_w:.1f} 字低方差，防节拍器 AI 腔）',
                })
                flat_hit = True
                break
            idx += 1
        if not flat_hit and len(slens) >= 12:
            mean_all = sum(slens) / len(slens)
            cv_all = ((sum((x - mean_all) ** 2 for x in slens) / len(slens)) ** 0.5) / max(mean_all, 1.0)
            if mean_all >= 15.0 and cv_all < 0.22:
                hints.append({
                    'line': sents_with_ln[0][0],
                    'type': 'rhythm_flatness',
                    'message': f'全章句长过度均质（CV={cv_all:.2f}，缺少长短句错落起伏）',
                })

    excl_raw_count = body.count('！') + body.count('!')
    excl_round = round(excl_raw_count * 1000.0 / max(size, 1), 1)
    if size >= 2000 and excl_raw_count == 0:
        hints.append({'line': None, 'type': 'zero_excl', 'message': '长章零感叹号（核对是否过度压平情绪）'})
    elif size >= 500 and excl_round > EXCL_HIGH_LIMIT:
        hints.append({
            'line': None,
            'type': 'high_excl',
            'message': f'感叹号高密（{excl_round:.1f}/千字，超过 {EXCL_HIGH_LIMIT:.0f}/千字复核线）',
        })

    if rhythm == 'fast' and size >= 1000:
        if quoted_pct < 18.0:
            hints.append({
                'line': None,
                'type': 'low_dialogue',
                'message': f'快爽档纯对话占比偏低（{quoted_pct:.1f}%，核对是否滑向纯旁白战报）',
            })
        elif quoted_pct > FAST_DIALOGUE_MAX_PCT:
            hints.append({
                'line': None,
                'type': 'high_dialogue',
                'message': f'快爽档对话占比偏高（{quoted_pct:.1f}%，超过 {FAST_DIALOGUE_MAX_PCT:.0f}% 复核线，核对是否缺少现场动作支撑）',
            })

    return {
        'title': title,
        'han': size,
        'fanqie': fanqie_size,
        'quoted_pct': round(quoted_pct, 1),
        'excl_per_1k': excl_round,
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
    sents = [s.strip() for s in _SEAM_SENT_SPLIT_RE.split(body) if count_han(s) >= 4]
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


def _extract_char_aliases(name: str) -> list[str]:
    parts = [p.strip() for p in re.split(r'[（(）)/、,，\s]+', str(name or '')) if p.strip()]
    return [p for p in parts if len(p) >= 2 and p != '未命名角色']


def parse_locked_voice_rules(book: Path) -> list[dict[str, Any]]:
    """Extract optional locked self-reference rules from 设定/人物.md and 设定/人物/*.md."""
    candidates: list[Path] = []
    main_char = book / '设定' / '人物.md'
    if main_char.is_file():
        candidates.append(main_char)
    char_dir = book / '设定' / '人物'
    if char_dir.is_dir():
        for cp in sorted(char_dir.glob('*.md')):
            if cp.is_file():
                candidates.append(cp)

    rules: list[dict[str, Any]] = []
    seen: set[tuple[str, str, tuple[str, ...]]] = set()
    for char_file in candidates:
        current_char = char_file.stem if char_file.parent.name == '人物' else '未命名角色'
        raw_doc = re.sub(r'<!--.*?-->', '', read(char_file), flags=re.S)
        for line in raw_doc.splitlines():
            h = re.match(r'^\s*#{1,2}\s+(.+)$', line)
            if h:
                heading = h.group(1).strip()
                if heading not in ('人物档案', '角色档案', '人物姓名（别称）'):
                    current_char = heading
                continue
            cleaned_line = re.sub(r'`[^`]*`', '', line)
            m = re.search(r'专属自称[：:]\s*([^\s（(]+)\s*[（(]禁用[：:]\s*([^）)]+)[）)]', cleaned_line)
            if m:
                canonical = m.group(1).strip()
                forbidden = [x.strip() for x in re.split(r'[、,，/\s]+', m.group(2)) if x.strip()]
                sig = (current_char, canonical, tuple(forbidden))
                if canonical and forbidden and sig not in seen:
                    seen.add(sig)
                    rules.append({'character': current_char, 'canonical': canonical, 'forbidden': forbidden})
    return rules


def _same_turn_speaker(line: str, quote_start: int) -> str:
    last_q_end = 0
    for pq in QUOTES.finditer(line):
        if pq.end() <= quote_start:
            last_q_end = pq.end()
    return line[last_q_end:quote_start]


def _explicit_named_speaker(same_turn_ctx: str) -> str | None:
    tail = re.split(r'[。！？；]', same_turn_ctx)[-1]
    sm = _SPEAKER_ATTR_RE.search(tail)
    if not sm:
        return None
    cand = sm.group(1).strip()
    if cand in _NON_SPEAKER_WORDS or len(cand) < 2:
        return None
    if cand[0] in '他她它我你这那':
        return None
    return cand


def analyze_voice_drift(
    chapter_texts: list[tuple[int, str, str]],
    locked_rules: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Check speaker-aware dialogue violations and mixed classic self-reference pairs."""
    findings: list[dict[str, Any]] = []

    # 1. Explicit locked rules checked strictly inside dialogue quotes (avoids narration false positives)
    canonical_owners: dict[str, list[str]] = {}
    for rule in locked_rules:
        can = str(rule.get('canonical', '')).strip()
        aliases = _extract_char_aliases(str(rule.get('character', '')))
        if can and aliases:
            canonical_owners.setdefault(can, []).extend(aliases)

    for rule in locked_rules:
        target_char = str(rule.get('character', '')).strip()
        target_aliases = _extract_char_aliases(target_char)
        for ch_num, rel_file, raw in chapter_texts:
            for line_no, line in enumerate(raw.splitlines(), 1):
                for qm in QUOTES.finditer(line):
                    qtxt = qm.group(0)
                    ctx = _same_turn_speaker(line, qm.start())
                    if not (target_aliases and any(al in ctx for al in target_aliases)):
                        explicit_spk = _explicit_named_speaker(ctx)
                        if explicit_spk and (not target_aliases or all(explicit_spk not in al and al not in explicit_spk for al in target_aliases)):
                            continue
                    for bad in rule['forbidden']:
                        if bad in qtxt:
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

    # 2. Built-in classic pair co-occurrence check (inside quotes when chapters mix e.g. 本尊 & 本座)
    for term_a, term_b in DEFAULT_VOICE_PAIRS:
        # If distinct characters explicitly lock both sides of the pair, contrast is intentional
        owners_a = canonical_owners.get(term_a, [])
        owners_b = canonical_owners.get(term_b, [])
        if owners_a and owners_b and set(owners_a) != set(owners_b):
            continue
        hits_a, hits_b = [], []
        for ch_num, rel_file, raw in chapter_texts:
            for line_no, line in enumerate(raw.splitlines(), 1):
                for qm in QUOTES.finditer(line):
                    qtxt = qm.group(0)
                    ctx = _same_turn_speaker(line, qm.start())
                    spk = _explicit_named_speaker(ctx)
                    if term_a in qtxt:
                        # Skip if explicitly spoken by someone locked to term_a when term_b has no owner
                        if not (spk and owners_a and any(spk in al or al in spk for al in owners_a)):
                            hits_a.append((ch_num, rel_file, line_no, line.strip()[:100]))
                    if term_b in qtxt:
                        if not (spk and owners_b and any(spk in al or al in spk for al in owners_b)):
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
        _, body, _ = split_title(read(p))
        han_sizes[n] = count_han(body)
        fq_sizes[n] = count_fanqie(body)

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
        # Format: 角色=正称:误称1,误称2 (supports full-width ： / ， / 、)
        norm_lock = raw_lock.replace('：', ':').replace('，', ',')
        if '=' not in norm_lock:
            raise NovelError(f'Invalid --lock format (expected 角色=正称:误称1,误称2): {raw_lock}')
        char_name, rest = norm_lock.split('=', 1)
        if ':' not in rest:
            raise NovelError(f'Invalid --lock format (expected 角色=正称:误称1,误称2): {raw_lock}')
        canonical, bads = rest.split(':', 1)
        forbidden = [x.strip() for x in re.split(r'[、,/\s]+', bads) if x.strip()]
        if not (char_name.strip() and canonical.strip() and forbidden):
            raise NovelError(f'Invalid --lock rule (empty character, canonical, or forbidden): {raw_lock}')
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
    cfg = {} if getattr(args, 'no_config', False) else load_book_config(book)
    ch_dir = str(cfg.get('chapters_dir') or '正文').strip() or '正文'
    paths = set()
    for directory in args.dir or [ch_dir, '设定', '记忆', '大纲']:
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


STYLE_FW2_TERMS: tuple[str, ...] = (
    '不是', '而是', '不过', '只是', '但是', '然而', '可是', '却也',
    '倒是', '居然', '竟然', '原来', '仿佛', '似乎', '宛若', '犹如',
    '如同', '未尝', '颇为', '终究', '毕竟', '未免', '大抵', '无非',
    '而已', '罢了', '于是', '随即', '紧接着', '与此同时', '其实', '虽然',
    '尽管', '哪怕', '只要', '只有', '如果', '若是', '倘若', '既然',
    '因为', '所以', '而且', '并且', '甚至', '反而', '究竟', '难道',
)
STYLE_FW1_CHARS: tuple[str, ...] = tuple(
    '的了着过地得把被将向往从在于与和跟同却倒便就才竟又也还仍再更最很颇甚略微只仅都皆乃亦岂何呢吗吧啊呀'
)
_STYLE_PUNC_SPEC: tuple[tuple[str, str], ...] = (
    ('COM', '逗号'), ('PER', '句号'), ('EXC', '感叹号'), ('QST', '问号'),
    ('SEM', '分号'), ('COL', '冒号'), ('ENU', '顿号'), ('ELL', '省略号'),
    ('DSH', '破折号'), ('QOP', '开引号'), ('QCL', '闭引号'),
)
STYLE_PUNC_TOKENS: tuple[str, ...] = tuple(k for k, _ in _STYLE_PUNC_SPEC)
_STYLE_PUNC_NAME_MAP: dict[str, str] = dict(_STYLE_PUNC_SPEC)
STYLE_PUNC_BIGRAMS: tuple[str, ...] = (
    'COM>COM', 'COM>PER', 'PER>QOP', 'QCL>PER', 'QCL>QOP',
    'COL>QOP', 'COM>QOP', 'PER>PER', 'QST>QCL', 'EXC>QCL',
    'PER>DSH', 'COM>DSH', 'ELL>QCL', 'QCL>COM', 'COM>SEM',
    'PER>COM', 'QCL>QST',
)
_STYLE_SLEN_BUCKETS: tuple[tuple[int, str], ...] = (
    (5, '极短句(1-5字)'), (10, '短句(6-10字)'), (15, '中短句(11-15字)'), (22, '常中句(16-22字)'),
    (30, '中长句(23-30字)'), (42, '长句(31-42字)'), (60, '超长句(43-60字)'), (10**9, '极长句(61+字)'),
)
_STYLE_BLOCK_WEIGHTS: dict[str, float] = {'fw2': 0.25, 'fw1': 0.30, 'punc': 0.25, 'slen': 0.20}
_STYLE_FW2_RE = re.compile('|'.join(sorted((re.escape(t) for t in STYLE_FW2_TERMS), key=len, reverse=True)))
_STYLE_FW1_SET = frozenset(STYLE_FW1_CHARS)
_STYLE_PUNC_STREAM_RE = re.compile(r'…+|\.{3,}|—+|--+|[，,。！!？?；;：:、“「『”」』"]')


def _style_feature_label(key: str) -> str:
    if key.startswith('fw2:'):
        return f'虚词「{key[4:]}」'
    if key.startswith('fw1:'):
        return f'功能字「{key[4:]}」'
    if key.startswith('punc:'):
        code = key[5:]
        return _STYLE_PUNC_NAME_MAP.get(code, code)
    if key.startswith('punc2:'):
        left, _, right = key[6:].partition('>')
        return f'标点转移[{_STYLE_PUNC_NAME_MAP.get(left, left)}→{_STYLE_PUNC_NAME_MAP.get(right, right)}]'
    if key == 'slen:burstiness':
        return '相邻句长跃变率(Burstiness)'
    if key == 'slen:stability':
        return '相邻句长平稳度'
    if key.startswith('slen:b'):
        try:
            return _STYLE_SLEN_BUCKETS[int(key[6:])][1]
        except (ValueError, IndexError):
            return key
    return key


def _map_style_punc_token(tok: str, ascii_quote_open: bool) -> tuple[str, bool]:
    if tok.startswith('…') or tok.startswith('...'):
        return 'ELL', ascii_quote_open
    if tok.startswith('—') or tok.startswith('--'):
        return 'DSH', ascii_quote_open
    if tok in ('，', ','):
        return 'COM', ascii_quote_open
    if tok == '。':
        return 'PER', ascii_quote_open
    if tok in ('！', '!'):
        return 'EXC', ascii_quote_open
    if tok in ('？', '?'):
        return 'QST', ascii_quote_open
    if tok in ('；', ';'):
        return 'SEM', ascii_quote_open
    if tok in ('：', ':'):
        return 'COL', ascii_quote_open
    if tok == '、':
        return 'ENU', ascii_quote_open
    if tok in ('“', '「', '『'):
        return 'QOP', ascii_quote_open
    if tok in ('”', '」', '』'):
        return 'QCL', ascii_quote_open
    if tok == '"':
        return ('QOP' if not ascii_quote_open else 'QCL'), (not ascii_quote_open)
    return 'COM', ascii_quote_open


def _extract_style_counts(text: str) -> dict[str, Any]:
    _, body, _ = split_title(text)
    clean = body
    total_chars = len(re.sub(r'\s+', '', clean))

    fw2_counts: Counter[str] = Counter()
    if clean:
        for m in _STYLE_FW2_RE.finditer(clean):
            fw2_counts[m.group(0)] += 1

    fw1_counts: Counter[str] = Counter()
    for ch in clean:
        if ch in _STYLE_FW1_SET:
            fw1_counts[ch] += 1

    punc_stream: list[str] = []
    ascii_open = False
    for m in _STYLE_PUNC_STREAM_RE.finditer(clean):
        code, ascii_open = _map_style_punc_token(m.group(0), ascii_open)
        punc_stream.append(code)

    punc1_counts: Counter[str] = Counter(punc_stream)
    punc2_counts: Counter[str] = Counter()
    allowed_bg = frozenset(STYLE_PUNC_BIGRAMS)
    for i in range(len(punc_stream) - 1):
        bg = f'{punc_stream[i]}>{punc_stream[i + 1]}'
        if bg in allowed_bg:
            punc2_counts[bg] += 1

    sents = _split_prose_sentences(clean)
    slen_buckets = [0] * len(_STYLE_SLEN_BUCKETS)
    sent_lens = [len(s) for s in sents]
    for slen in sent_lens:
        for b_idx, (ceiling, _) in enumerate(_STYLE_SLEN_BUCKETS):
            if slen <= ceiling:
                slen_buckets[b_idx] += 1
                break

    burst_diff_sum = 0.0
    for i in range(len(sent_lens) - 1):
        burst_diff_sum += abs(sent_lens[i + 1] - sent_lens[i])

    return {
        'total_chars': total_chars,
        'total_sents': len(sent_lens),
        'sent_len_sum': sum(sent_lens),
        'burst_diff_sum': burst_diff_sum,
        'fw2': {t: int(fw2_counts.get(t, 0)) for t in STYLE_FW2_TERMS},
        'fw1': {c: int(fw1_counts.get(c, 0)) for c in STYLE_FW1_CHARS},
        'punc1': {p: int(punc1_counts.get(p, 0)) for p in STYLE_PUNC_TOKENS},
        'punc2': {bg: int(punc2_counts.get(bg, 0)) for bg in STYLE_PUNC_BIGRAMS},
        'slen_buckets': slen_buckets,
    }


def _merge_style_counts(counts_list: list[dict[str, Any]]) -> dict[str, Any]:
    merged: dict[str, Any] = {
        'total_chars': 0,
        'total_sents': 0,
        'sent_len_sum': 0,
        'burst_diff_sum': 0.0,
        'fw2': {t: 0 for t in STYLE_FW2_TERMS},
        'fw1': {c: 0 for c in STYLE_FW1_CHARS},
        'punc1': {p: 0 for p in STYLE_PUNC_TOKENS},
        'punc2': {bg: 0 for bg in STYLE_PUNC_BIGRAMS},
        'slen_buckets': [0] * len(_STYLE_SLEN_BUCKETS),
    }
    for item in counts_list:
        merged['total_chars'] += int(item.get('total_chars', 0))
        merged['total_sents'] += int(item.get('total_sents', 0))
        merged['sent_len_sum'] += int(item.get('sent_len_sum', 0))
        merged['burst_diff_sum'] += float(item.get('burst_diff_sum', 0.0))
        for k, v in (item.get('fw2') or {}).items():
            if k in merged['fw2']:
                merged['fw2'][k] += int(v)
        for k, v in (item.get('fw1') or {}).items():
            if k in merged['fw1']:
                merged['fw1'][k] += int(v)
        for k, v in (item.get('punc1') or {}).items():
            if k in merged['punc1']:
                merged['punc1'][k] += int(v)
        for k, v in (item.get('punc2') or {}).items():
            if k in merged['punc2']:
                merged['punc2'][k] += int(v)
        buckets = item.get('slen_buckets') or []
        for idx in range(min(len(buckets), len(_STYLE_SLEN_BUCKETS))):
            merged['slen_buckets'][idx] += int(buckets[idx])
    return merged


def _counts_to_style_vector(counts: dict[str, Any]) -> dict[str, Any]:
    total_chars = max(int(counts.get('total_chars', 0)), 1)
    k1000 = 1000.0 / total_chars
    total_sents = int(counts.get('total_sents', 0))
    sent_len_sum = int(counts.get('sent_len_sum', 0))

    raw_rates: dict[str, float] = {}
    blocks: dict[str, dict[str, float]] = {'fw2': {}, 'fw1': {}, 'punc': {}, 'slen': {}}

    fw2_raw = {f'fw2:{t}': float(counts['fw2'].get(t, 0)) for t in STYLE_FW2_TERMS}
    fw2_sum = sum(fw2_raw.values())
    if fw2_sum > 0:
        for k, v in fw2_raw.items():
            blocks['fw2'][k] = v / fw2_sum
    for k, v in fw2_raw.items():
        raw_rates[k] = round(v * k1000, 3)

    fw1_raw = {f'fw1:{c}': float(counts['fw1'].get(c, 0)) for c in STYLE_FW1_CHARS}
    fw1_sum = sum(fw1_raw.values())
    if fw1_sum > 0:
        for k, v in fw1_raw.items():
            blocks['fw1'][k] = v / fw1_sum
    for k, v in fw1_raw.items():
        raw_rates[k] = round(v * k1000, 3)

    p1_raw = {f'punc:{p}': float(counts['punc1'].get(p, 0)) for p in STYLE_PUNC_TOKENS}
    p2_raw = {f'punc2:{bg}': float(counts['punc2'].get(bg, 0)) for bg in STYLE_PUNC_BIGRAMS}
    p1_sum = sum(p1_raw.values())
    p2_sum = sum(p2_raw.values())
    if p1_sum > 0 and p2_sum > 0:
        for k, v in p1_raw.items():
            blocks['punc'][k] = 0.65 * (v / p1_sum)
        for k, v in p2_raw.items():
            blocks['punc'][k] = 0.35 * (v / p2_sum)
    elif p1_sum > 0:
        for k, v in p1_raw.items():
            blocks['punc'][k] = v / p1_sum
    for k, v in {**p1_raw, **p2_raw}.items():
        raw_rates[k] = round(v * k1000, 3)

    buckets = counts.get('slen_buckets') or [0] * len(_STYLE_SLEN_BUCKETS)
    mean_slen = (sent_len_sum / total_sents) if total_sents > 0 else 0.0
    if total_sents >= 2 and mean_slen > 0:
        avg_diff = float(counts.get('burst_diff_sum', 0.0)) / (total_sents - 1)
        burstiness = min(2.0, max(0.0, avg_diff / mean_slen))
    else:
        burstiness = 0.0

    b_sum = sum(buckets)
    if b_sum > 0:
        b_norm = burstiness / 2.0
        for idx, cnt in enumerate(buckets):
            pct = cnt / b_sum
            blocks['slen'][f'slen:b{idx}'] = 0.85 * pct
            raw_rates[f'slen:b{idx}'] = round(pct * 100.0, 2)
        blocks['slen']['slen:burstiness'] = 0.15 * b_norm
        blocks['slen']['slen:stability'] = 0.15 * (1.0 - b_norm)
    else:
        for idx in range(len(_STYLE_SLEN_BUCKETS)):
            raw_rates[f'slen:b{idx}'] = 0.0
    raw_rates['slen:burstiness'] = round(burstiness, 3)

    base_weights = dict(_STYLE_BLOCK_WEIGHTS)
    if fw2_sum < 10:
        base_weights['fw2'] = _STYLE_BLOCK_WEIGHTS['fw2'] * (fw2_sum / 10.0)

    active_weight = sum(base_weights.get(b, 0.0) for b, vec in blocks.items() if vec and base_weights.get(b, 0.0) > 0.0)
    effective_weights: dict[str, float] = {b: 0.0 for b in _STYLE_BLOCK_WEIGHTS}
    vector: dict[str, float] = {}
    if active_weight > 0:
        for bname, bvec in blocks.items():
            bw = base_weights.get(bname, 0.0)
            if not bvec or bw <= 0.0:
                continue
            scale = bw / active_weight
            effective_weights[bname] = round(scale, 6)
            for k, val in bvec.items():
                if val > 0:
                    vector[k] = round(val * scale, 7)

    vsum = sum(vector.values())
    if vsum > 0:
        vector = {k: round(v / vsum, 7) for k, v in vector.items()}

    return {
        'vector': vector,
        'raw_rates_per_1k': raw_rates,
        'effective_block_weights': effective_weights,
        'fw2_count': int(fw2_sum),
    }


def _reweight_style_vector(vec: dict[str, float], target_weights: dict[str, float]) -> dict[str, float]:
    grouped: dict[str, dict[str, float]] = {'fw2': {}, 'fw1': {}, 'punc': {}, 'slen': {}}
    for k, val in vec.items():
        if val <= 0:
            continue
        if k.startswith('fw2:'):
            grouped['fw2'][k] = val
        elif k.startswith('fw1:'):
            grouped['fw1'][k] = val
        elif k.startswith('punc'):
            grouped['punc'][k] = val
        elif k.startswith('slen:'):
            grouped['slen'][k] = val

    out: dict[str, float] = {}
    active_w = sum(target_weights.get(b, 0.0) for b, g in grouped.items() if g and target_weights.get(b, 0.0) > 0.0)
    if active_w <= 0:
        return vec
    for b, g in grouped.items():
        bw = target_weights.get(b, 0.0)
        if not g or bw <= 0.0:
            continue
        gsum = sum(g.values())
        if gsum <= 0:
            continue
        scale = (bw / active_w) / gsum
        for k, val in g.items():
            out[k] = round(val * scale, 7)
    osum = sum(out.values())
    if osum > 0:
        out = {k: round(v / osum, 7) for k, v in out.items()}
    return out


def _hellinger_cosine_distance(vec_a: dict[str, float], vec_b: dict[str, float]) -> float:
    if not vec_a or not vec_b:
        return 1.0
    keys = set(vec_a.keys()) | set(vec_b.keys())
    dot = norm_a = norm_b = 0.0
    for k in keys:
        va = math.sqrt(max(0.0, float(vec_a.get(k, 0.0))))
        vb = math.sqrt(max(0.0, float(vec_b.get(k, 0.0))))
        dot += va * vb
        norm_a += va * va
        norm_b += vb * vb
    denom = math.sqrt(norm_a) * math.sqrt(norm_b)
    if denom <= 0.0:
        return 1.0
    sim = max(0.0, min(1.0, dot / denom))
    return round(1.0 - sim, 4)


def _style_percentile(sorted_vals: list[float], p: float) -> float:
    if not sorted_vals:
        return 0.0
    if len(sorted_vals) == 1:
        return float(sorted_vals[0])
    pos = (len(sorted_vals) - 1) * p
    lo = int(pos)
    hi = min(lo + 1, len(sorted_vals) - 1)
    frac = pos - lo
    return float(sorted_vals[lo] * (1.0 - frac) + sorted_vals[hi] * frac)


def _shared_style_block_weights(wa: dict[str, float], wb: dict[str, float]) -> dict[str, float]:
    return {b: min(float(wa.get(b, 0.0)), float(wb.get(b, 0.0))) for b in _STYLE_BLOCK_WEIGHTS}


def _infer_style_block_weights(vec: dict[str, float]) -> dict[str, float]:
    sums = {b: 0.0 for b in _STYLE_BLOCK_WEIGHTS}
    for k, val in (vec or {}).items():
        if val <= 0:
            continue
        if k.startswith('fw2:'):
            sums['fw2'] += float(val)
        elif k.startswith('fw1:'):
            sums['fw1'] += float(val)
        elif k.startswith('punc'):
            sums['punc'] += float(val)
        elif k.startswith('slen:'):
            sums['slen'] += float(val)
    return sums


def _safe_band_val(band: dict[str, Any], key: str, default: float) -> float:
    raw_v = (band or {}).get(key, default)
    if raw_v is None:
        return default
    try:
        val = float(raw_v)
        return val if math.isfinite(val) else default
    except (TypeError, ValueError):
        return default


def _compare_style_vector(
    cand_text: str,
    ref_vec: dict[str, float],
    ref_rates: dict[str, float],
    band: dict[str, Any],
    top_k: int = 4,
) -> dict[str, Any]:
    counts = _extract_style_counts(cand_text)
    cand_info = _counts_to_style_vector(counts)
    if counts.get('total_chars', 0) <= 0 or not cand_info.get('vector'):
        return {
            'distance': None,
            'status': 'unavailable',
            'top_overused': [],
            'top_underused': [],
        }

    cand_rates = cand_info['raw_rates_per_1k']
    common_w = _shared_style_block_weights(_infer_style_block_weights(ref_vec), cand_info['effective_block_weights'])
    eff_ref_vec = _reweight_style_vector(ref_vec, common_w)
    cand_vec = _reweight_style_vector(cand_info['vector'], common_w)
    dist = _hellinger_cosine_distance(eff_ref_vec, cand_vec)

    ideal = _safe_band_val(band, 'ideal_ceiling', 0.14)
    acceptable = _safe_band_val(band, 'acceptable_ceiling', 0.22)
    hard_fail = _safe_band_val(band, 'hard_fail_ceiling', 0.32)
    if dist <= ideal:
        status = 'excellent'
    elif dist <= acceptable:
        status = 'passed'
    elif dist <= hard_fail:
        status = 'advisory'
    else:
        status = 'failed'

    overused: list[dict[str, Any]] = []
    underused: list[dict[str, Any]] = []
    for k in set(eff_ref_vec.keys()) | set(cand_vec.keys()):
        if k in ('slen:burstiness', 'slen:stability'):
            continue
        rv = float(eff_ref_vec.get(k, 0.0))
        cv = float(cand_vec.get(k, 0.0))
        contrib = (math.sqrt(max(0.0, cv)) - math.sqrt(max(0.0, rv))) ** 2
        if contrib < 1e-4:
            continue
        ref_r = float(ref_rates.get(k, 0.0))
        cand_r = float(cand_rates.get(k, 0.0))
        ratio = round(cand_r / max(ref_r, 0.05), 2) if cv > rv else round((cand_r + 0.01) / max(ref_r, 0.05), 2)
        entry = {
            'feature': k,
            'label': _style_feature_label(k),
            'ref_rate': round(ref_r, 2),
            'cand_rate': round(cand_r, 2),
            'ratio': ratio,
            'contribution': round(contrib, 5),
        }
        (overused if cv > rv else underused).append(entry)

    overused.sort(key=lambda x: (-x['contribution'], x['feature']))
    underused.sort(key=lambda x: (-x['contribution'], x['feature']))
    return {
        'distance': dist,
        'status': status,
        'top_overused': overused[:top_k],
        'top_underused': underused[:top_k],
    }


def _resolve_style_gate(book: Path, args, cfg: dict[str, Any]) -> Path | None:
    raw_gate = getattr(args, 'gate', None)
    if raw_gate:
        gp = Path(raw_gate).expanduser()
        gp = (book / gp).resolve() if not gp.is_absolute() else gp.resolve()
        if not gp.is_file():
            raise NovelError(f'文风门禁文件不存在：{raw_gate}')
        return gp
    if not getattr(args, 'no_config', False) and cfg.get('style_gate'):
        gp = in_book(book, str(cfg['style_gate']))
        if not gp.is_file():
            raise NovelError(f'book.yaml 配置的文风门禁文件不存在：{cfg["style_gate"]}')
        return gp
    default_gp = book / '设定' / 'style_gate.json'
    return default_gp if default_gp.is_file() else None


def analyze_style_drift(
    book: Path,
    files: dict[int, Path],
    cfg: dict[str, Any],
    gate_path: Path | None = None,
    baseline_chapters_arg: str | None = None,
    chapter_raws: dict[int, tuple[str, str]] | None = None,
) -> dict[str, Any]:
    """Compute 134-dim Hellinger-Cosine Delta drift against style_gate.json or book opening baseline."""
    raw_map: dict[int, tuple[str, str]] = {}
    if chapter_raws is not None:
        raw_map = chapter_raws
    else:
        for n, p in files.items():
            raw_map[n] = (p.relative_to(book).as_posix(), read(p))

    if gate_path is not None:
        try:
            gate = json.loads(read(gate_path))
        except json.JSONDecodeError as exc:
            raise NovelError(f'style_gate JSON 解析失败：{exc}') from exc
        if not isinstance(gate, dict):
            raise NovelError(f'style_gate 须为 JSON 对象：{gate_path}')
        st = gate.get('stylometry')
        if not isinstance(st, dict) or not isinstance(st.get('vector'), dict) or not st.get('vector'):
            raise NovelError(f'style_gate 缺少有效 stylometry.vector：{gate_path}')
        ref_vec = st['vector']
        ref_rates = st.get('raw_rates_per_1k') if isinstance(st.get('raw_rates_per_1k'), dict) else {}
        raw_band = st.get('self_distance_band') if isinstance(st.get('self_distance_band'), dict) else {}
        band = {
            'ideal_ceiling': _safe_band_val(raw_band, 'ideal_ceiling', 0.14),
            'acceptable_ceiling': _safe_band_val(raw_band, 'acceptable_ceiling', 0.22),
            'hard_fail_ceiling': _safe_band_val(raw_band, 'hard_fail_ceiling', 0.32),
        }
        rows = []
        for n in sorted(raw_map):
            rel, raw = raw_map[n]
            cmp_res = _compare_style_vector(raw, ref_vec, ref_rates, band)
            rows.append({'chapter': n, 'cid': cid(n), 'file': rel, 'role': 'gate_eval', **cmp_res})
        mode = 'gate'
        source = f"{gate.get('display_title') or gate.get('work_id') or gate_path.name} ({gate_path.name})"
    else:
        ordered = sorted(raw_map)
        if baseline_chapters_arg:
            lo, hi = span(baseline_chapters_arg)
            base_cands = [n for n in ordered if lo <= n <= hi]
        else:
            base_n = min(10, max(3, len(ordered) // 2)) if len(ordered) >= 3 else len(ordered)
            base_cands = ordered[:base_n]

        all_base_counts = {n: _extract_style_counts(raw_map[n][1]) for n in base_cands}
        valid_base = [n for n in base_cands if all_base_counts[n].get('total_chars', 0) >= 200]
        if len(ordered) < 3 or len(valid_base) < (2 if baseline_chapters_arg else 3):
            return {
                'available': False,
                'mode': 'self_baseline',
                'reason': '至少需要 3 章非空正文（每章≥200字）或提供 设定/style_gate.json 才能运行文风漂移检测',
                'chapters': [],
            }

        base_set = set(valid_base)
        base_counts = {n: all_base_counts[n] for n in valid_base}
        loo_dists: list[float] = []
        if len(valid_base) >= 3:
            for n in valid_base:
                cur_info = _counts_to_style_vector(base_counts[n])
                rest_info = _counts_to_style_vector(_merge_style_counts([base_counts[k] for k in valid_base if k != n]))
                cw = _shared_style_block_weights(cur_info['effective_block_weights'], rest_info['effective_block_weights'])
                cur_v = _reweight_style_vector(cur_info['vector'], cw)
                rest_v = _reweight_style_vector(rest_info['vector'], cw)
                loo_dists.append(_hellinger_cosine_distance(cur_v, rest_v))
            loo_dists.sort()
        if loo_dists:
            p75 = round(_style_percentile(loo_dists, 0.75), 4)
            p90 = round(_style_percentile(loo_dists, 0.90), 4)
            band = {
                'slice_count': len(loo_dists),
                'p75': p75,
                'p90': p90,
                'ideal_ceiling': round(max(0.14, p75 * 1.25), 4),
                'acceptable_ceiling': round(max(0.22, p90 * 1.35), 4),
                'hard_fail_ceiling': round(max(0.32, p90 * 1.80), 4),
            }
        else:
            band = {'slice_count': 0, 'ideal_ceiling': 0.14, 'acceptable_ceiling': 0.22, 'hard_fail_ceiling': 0.32}

        full_base = _counts_to_style_vector(_merge_style_counts(list(base_counts.values())))
        rows = []
        for n in ordered:
            rel, raw = raw_map[n]
            if n in base_set and len(valid_base) >= 3:
                rest_info = _counts_to_style_vector(_merge_style_counts([base_counts[k] for k in valid_base if k != n]))
                cmp_res = _compare_style_vector(raw, rest_info['vector'], rest_info['raw_rates_per_1k'], band)
                role = 'baseline_loo'
            else:
                cmp_res = _compare_style_vector(raw, full_base['vector'], full_base['raw_rates_per_1k'], band)
                role = 'eval'
            rows.append({'chapter': n, 'cid': cid(n), 'file': rel, 'role': role, **cmp_res})
        mode = 'self_baseline'
        source = f'开篇自建基线 ({short_ranges(valid_base)}, 共 {len(valid_base)} 章)'

    dists = [r['distance'] for r in rows if isinstance(r.get('distance'), (int, float))]
    return {
        'available': True,
        'mode': mode,
        'source': source,
        'self_distance_band': band,
        'mean_distance': round(sum(dists) / max(len(dists), 1), 4) if dists else 0.0,
        'max_distance': round(max(dists) if dists else 0.0, 4),
        'drift_chapters': [r['cid'] for r in rows if r['status'] == 'failed'],
        'advisory_chapters': [r['cid'] for r in rows if r['status'] == 'advisory'],
        'chapters': rows,
    }


def style_drift(book: Path, args) -> int:
    cfg = {} if getattr(args, 'no_config', False) else load_book_config(book)
    directory = _resolve_dir(args, cfg)
    files, missing = chapters(book, directory, args.chapters)
    if not files:
        raise NovelError('指定范围内无实际章节')
    gate_path = _resolve_style_gate(book, args, cfg)
    res = analyze_style_drift(book, files, cfg, gate_path=gate_path, baseline_chapters_arg=getattr(args, 'baseline_chapters', None))
    if missing:
        res['missing'] = missing
    if getattr(args, 'json', False):
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 1 if res.get('drift_chapters') else 0

    if missing:
        print('缺章：' + short_ranges(missing), file=sys.stderr)
    if not res.get('available'):
        print(res.get('reason', '无法执行文风漂移检测'))
        return 0

    band = res['self_distance_band']
    print(f"文风漂移监测（{res['mode']} · {res['source']} | 绿线≤{band.get('acceptable_ceiling')} / 红线>{band.get('hard_fail_ceiling')}）：")
    for r in res['chapters']:
        tag = {'excellent': 'EXCELLENT', 'passed': 'PASS', 'advisory': 'ADVISORY', 'failed': 'DRIFT', 'unavailable': 'SKIP'}.get(r['status'], r['status'].upper())
        hint_parts = []
        if r['top_overused']:
            hint_parts.append('过量:' + '/'.join(f"{x['label']}({x['ratio']}x)" for x in r['top_overused'][:2]))
        if r['top_underused']:
            hint_parts.append('偏弱:' + '/'.join(x['label'] for x in r['top_underused'][:2]))
        suffix = f" | {' ; '.join(hint_parts)}" if (r['status'] in ('advisory', 'failed') and hint_parts) else ''
        dist_s = '-' if r['distance'] is None else f"{r['distance']:.4f}"
        print(f"  - {r['cid']} D_HC={dist_s} [{tag}]{suffix}")
    return 1 if res.get('drift_chapters') else 0


def _resolve_audit_mode(args, cfg: dict[str, Any]) -> str:
    mode = getattr(args, 'mode', None)
    if mode in ('serialized', 'complete'):
        return mode
    if not getattr(args, 'no_config', False) and str(cfg.get('status', '')).strip() == '已完本':
        return 'complete'
    return 'serialized'


def scan_overflow_refs(book: Path, max_chapter: int, include_future_plans: bool = False) -> list[dict[str, Any]]:
    targets: list[Path] = []
    folders = ('设定', '大纲', '记忆', '参考') if include_future_plans else ('设定', '记忆')
    for folder_name in folders:
        folder = book / folder_name
        if folder.is_dir():
            for p in sorted(folder.rglob('*')):
                if p.is_file() and p.suffix.lower() in ('.md', '.txt', '.yaml', '.yml'):
                    if '旧版' in p.relative_to(folder).parts:
                        continue
                    if not include_future_plans and '伏笔' in p.name:
                        continue
                    targets.append(in_book(book, p))
    if not include_future_plans and (book / '参考' / '审稿评分卡.md').is_file():
        targets.append(in_book(book, book / '参考' / '审稿评分卡.md'))
    for p in sorted(book.iterdir()):
        if p.is_file() and (p.suffix.lower() in ('.md', '.txt') or p.name == 'book.yaml'):
            if not include_future_plans and '伏笔' in p.name:
                continue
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
    mode = _resolve_audit_mode(args, cfg)
    if args.max_chapter is not None:
        max_ch = args.max_chapter
    else:
        files, _ = chapters(book, directory, None)
        max_ch = max(files)
    findings = scan_overflow_refs(book, max_ch, include_future_plans=(mode == 'complete'))
    if getattr(args, 'json', False):
        print(json.dumps({
            'mode': mode,
            'max_chapter': max_ch,
            'overflow_count': len(findings),
            'findings': findings,
        }, ensure_ascii=False, indent=2))
        return int(bool(findings))

    if not findings:
        print(f'溢出章号审计通过（{mode} 模式）：未发现大于 {cid(max_ch)}（第{max_ch}章）的异常旧章号引用。')
        return 0
    print(f'发现 {len(findings)} 处大于 {cid(max_ch)}（第{max_ch}章）的溢出旧章号引用（{mode} 模式）：')
    for f in findings:
        print(f'  - {f["file"]}:{f["line"]} [{f["token"]}] {f["snippet"]}')
    return 1


def verify_pack(book: Path, args) -> int:
    cfg = {} if getattr(args, 'no_config', False) else load_book_config(book)
    directory = _resolve_dir(args, cfg)
    rhythm = _resolve_rhythm(args, cfg)
    mode = _resolve_audit_mode(args, cfg)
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

    overflow = scan_overflow_refs(book, max_ch, include_future_plans=(mode == 'complete'))
    scope_label = '设定/大纲/记忆/参考' if mode == 'complete' else '已成事实文档（连载跳过大纲/伏笔/拆书参考）'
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
            'name': f'溢出旧章号清零（{scope_label}）',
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
            head_re = re.compile(rf'^第\s*(\d{{1,5}}|[{CN_NUM_CHARS}]+)\s*章.*$', re.M)
            matches = list(head_re.finditer(exp_text))
            exp_nums: list[int] = []
            exp_han = 0
            for idx, m in enumerate(matches):
                num = parse_cn_int(m.group(1))
                if num is not None:
                    exp_nums.append(num)
                seg_start = m.end()
                seg_end = matches[idx + 1].start() if idx + 1 < len(matches) else len(exp_text)
                exp_han += count_han(exp_text[seg_start:seg_end])
            expected_nums = sorted(files.keys())
            id_match = exp_nums == expected_nums
            han_diff = abs(exp_han - tot_han)
            han_tol = max(20, len(files) * 15)
            exp_ok = id_match and han_diff <= han_tol
            detail = f'导出 {len(exp_nums)} 章（{exp_han:,} 汉字）/ 正文 {len(files)} 章（{tot_han:,} 汉字）'
            if not id_match:
                miss_ids = sorted(set(expected_nums) - set(exp_nums))
                extra_ids = sorted(set(exp_nums) - set(expected_nums))
                if miss_ids or extra_ids:
                    detail += f'；章号差异（缺 {miss_ids[:5]}，多 {extra_ids[:5]}）'
                elif len(exp_nums) != len(set(exp_nums)):
                    detail += '；存在重复章号'
                else:
                    detail += '；导出章序乱序（与正文递增顺序不一致）'
            elif han_diff > han_tol:
                detail += f'；正文字数偏差 {han_diff:,} 汉字（超出容差 {han_tol:,}）'
            checks.append({
                'name': '导出 TXT 章号与正文字数 100% 一致',
                'passed': exp_ok,
                'detail': detail,
            })

    if getattr(args, 'check_style', False):
        gate_path = _resolve_style_gate(book, args, cfg)
        sd_res = analyze_style_drift(book, files, cfg, gate_path=gate_path)
        if not sd_res.get('available'):
            checks.append({
                'name': '134 维 Hellinger-Cosine 文风门禁',
                'passed': True,
                'detail': sd_res.get('reason', '样本不足，跳过文风漂移门禁'),
            })
        else:
            drifts = sd_res.get('drift_chapters') or []
            checks.append({
                'name': '134 维 Hellinger-Cosine 文风门禁',
                'passed': len(drifts) == 0,
                'detail': f"{sd_res['mode']} · 均值 D_HC={sd_res['mean_distance']:.4f}" + (f'；严重漂移章节：{", ".join(drifts)}' if drifts else '（无严重漂移）'),
            })

    all_passed = all(c['passed'] for c in checks)
    if getattr(args, 'json', False):
        print(json.dumps({
            'passed': all_passed,
            'mode': mode,
            'chapters': len(files),
            'max_chapter': max_ch,
            'total_han': tot_han,
            'total_fanqie': tot_fq,
            'checks': checks,
            'overflow_refs': overflow,
        }, ensure_ascii=False, indent=2))
        return 0 if all_passed else 1

    print(f'发布包一致性核验（{mode} 模式 · 共 {len(files)} 章，正文 {tot_han:,} 汉字 / 番茄约 {tot_fq:,} 字）：')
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


def _volume_sort_key(vp: Path) -> tuple[int, int, str]:
    m = re.search(rf'第\s*(\d+|[{CN_NUM_CHARS}]+)\s*卷', vp.stem)
    if m:
        num = parse_cn_int(m.group(1))
        if num is not None:
            return (0, num, vp.name)
    m2 = re.match(r'^(?:vol(?:ume)?|v)?[-_\s]*(\d+)', vp.stem, re.I)
    if m2:
        return (0, int(m2.group(1)), vp.name)
    return (1, 999999, vp.name)


def report(book: Path, args) -> int:
    cfg = {} if getattr(args, 'no_config', False) else load_book_config(book)
    directory = _resolve_dir(args, cfg)
    rhythm = _resolve_rhythm(args, cfg)
    files, missing = chapters(book, directory, None)
    max_ch = max(files)

    chapter_rows = []
    raw_pairs: list[tuple[int, str]] = []
    raw_triples: list[tuple[int, str, str]] = []
    raw_map: dict[int, tuple[str, str]] = {}
    for n, p in files.items():
        raw = read(p)
        rel = p.relative_to(book).as_posix()
        raw_pairs.append((n, raw))
        raw_triples.append((n, rel, raw))
        raw_map[n] = (rel, raw)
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
        for vp in sorted(outline_dir.glob('*卷*.md'), key=_volume_sort_key):
            if vp.is_file():
                raw_v = read(vp)
                sort_k = _volume_sort_key(vp)
                volumes_data.append({
                    'file': vp.relative_to(book).as_posix(),
                    'volume_num': sort_k[1] if sort_k[0] == 0 else None,
                    'raw': raw_v,
                    'acts': _parse_md_table(raw_v),
                })

    include_future = str(cfg.get('status', '')).strip() == '已完本'
    overflow = scan_overflow_refs(book, max_ch, include_future_plans=include_future)
    seams = analyze_seams(raw_pairs)
    voice_rules = parse_locked_voice_rules(book)
    voice_issues = analyze_voice_drift(raw_triples, voice_rules)

    gate_path = _resolve_style_gate(book, args, cfg)
    style_drift_res = analyze_style_drift(book, files, cfg, gate_path=gate_path, chapter_raws=raw_map)

    target_w = cfg.get('target_chapter_words')
    daily_t = cfg.get('daily_target')
    pub_ch = cfg.get('published_chapter')

    payload = {
        'schema': 'fanqie-novel-studio-report/v2',
        'tool_version': '2.1.0',
        'generated_at': _dt.datetime.now().isoformat(timespec='seconds'),
        'book': {
            'title': cfg.get('title') or book.name,
            'genre': cfg.get('genre') or '未标注题材',
            'rhythm': rhythm,
            'perspective': cfg.get('perspective') or '未标注视角',
            'target_chapter_words': target_w if isinstance(target_w, int) and target_w > 0 else 2200,
            'daily_target': daily_t if isinstance(daily_t, int) and daily_t > 0 else 4000,
            'published_chapter': pub_ch if isinstance(pub_ch, int) else 0,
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
        'style_drift': style_drift_res,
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


def _yaml_scalar(val: str) -> str:
    s = str(val)
    if not s or s != s.strip() or any(ch in s for ch in (':', '#', '"', "'", '\n', '\r')) or s[0] in '-?[]{}&*!|>%@`':
        escaped = s.replace('\\', '\\\\').replace('"', '\\"')
        return f'"{escaped}"'
    return s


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
            f'title: {_yaml_scalar(title)}\n'
            f'genre: {_yaml_scalar(genre)}\n'
            f'rhythm: {rhythm}\n'
            'perspective: 第三人称限制视角\n'
            'chapters_dir: 正文\n'
            'total_volumes: 3\n'
            'target_chapter_words: 2200\n'
            f'daily_target: {daily}\n'
            'published_chapter: 0\n'
            'status: 筹备中\n'
            '# style_gate: 设定/style_gate.json\n'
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
    p = argparse.ArgumentParser(description='番茄小说工作室 · 可选文件辅助工具（v2.1.0）')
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

    s_style = sub.add_parser('style-drift', help='134 维 Hellinger-Cosine 跨章文风漂移监测（支持 style_gate.json）')
    s_style.set_defaults(func=style_drift)
    s_style.add_argument('chapters', nargs='?', help='C001-C020；默认全范围')
    s_style.add_argument('--dir', default=None)
    s_style.add_argument('--gate', default=None, help='style_gate.json 路径（默认 设定/style_gate.json 或开篇自建基线）')
    s_style.add_argument('--baseline-chapters', default=None, help='无外部 gate 时手动指定自建基线章节范围，如 C001-C008')
    s_style.add_argument('--no-config', action='store_true')
    s_style.add_argument('--json', action='store_true')

    s_trace = sub.add_parser('trace', help='跨文件关键词检索')
    s_trace.set_defaults(func=trace)
    s_trace.add_argument('word')
    s_trace.add_argument('--keyword', action='append', default=[])
    s_trace.add_argument('--dir', action='append')

    s_audit = sub.add_parser('audit-refs', help='扫描大于最大章号的异常溢出旧章号')
    s_audit.set_defaults(func=audit_refs)
    s_audit.add_argument('--dir', default=None, help='正文目录')
    s_audit.add_argument('--max-chapter', type=positive_int, default=None, help='手动指定最大章号')
    s_audit.add_argument('--mode', choices=['serialized', 'complete'], default=None, help='连载期跳过大纲与伏笔未来计划；完本模式全库扫描')
    s_audit.add_argument('--no-config', action='store_true')
    s_audit.add_argument('--json', action='store_true')

    s_verify = sub.add_parser('verify-pack', help='发布包与大纲/配置/导出稿一致性核验')
    s_verify.set_defaults(func=verify_pack)
    s_verify.add_argument('--dir', default=None, help='正文目录')
    s_verify.add_argument('--exported', default=None, help='待核验的导出 TXT 路径（相对作品目录）')
    s_verify.add_argument('--mode', choices=['serialized', 'complete'], default=None, help='serialized 或 complete 审计模式')
    s_verify.add_argument('--rhythm', choices=VALID_RHYTHMS, default=None)
    s_verify.add_argument('--check-style', action='store_true', help='联动 style-drift 校验 134 维文风是否发生严重漂移')
    s_verify.add_argument('--gate', default=None, help='配合 --check-style 指定 style_gate.json 路径')
    s_verify.add_argument('--no-config', action='store_true')
    s_verify.add_argument('--json', action='store_true')

    s_report = sub.add_parser('report', help='导出标准 JSON 快照供 HTML 可视化工作台载入')
    s_report.set_defaults(func=report)
    s_report.add_argument('--dir', default=None, help='正文目录')
    s_report.add_argument('--out', default='导出/workbench-report.json')
    s_report.add_argument('--rhythm', choices=VALID_RHYTHMS, default=None)
    s_report.add_argument('--gate', default=None, help='可选 style_gate.json 路径')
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
