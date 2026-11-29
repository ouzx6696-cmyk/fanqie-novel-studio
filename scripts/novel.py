#!/usr/bin/env python3
"""Optional, read-mostly helpers for Chinese fiction (Python 3.10+)."""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HAN = re.compile(r'[\u3400-\u4dbf\u4e00-\u9fff\U00020000-\U0002fa1f]')
CN_NUM_CHARS = r'零〇一二两三四五六七八九十百千万'
CHAPTER = re.compile(
    rf'^(?:C?(\d{{1,5}})(?:[\s_：:、.-].*)?|第\s*(\d{{1,5}}|[{CN_NUM_CHARS}]+)\s*[章节回](?:[\s_：:、.-].*)?)$',
    re.I,
)
TITLE = re.compile(
    rf'^\s*(?:#{{1,6}}\s*)?(?:C\d{{1,5}}(?!\d)|第\s*[{CN_NUM_CHARS}0-9]+\s*[章节回])\s*[:：、.\-]?\s*(.*)$',
    re.I,
)
SENTENCE_END = re.compile(r'[。！？…]')
QUOTES = re.compile(r'“[^”\n]*”|「[^」\n]*」|『[^』\n]*』|"[^"\n]*"')
RESIDUE = re.compile(
    r'<!--|^\s*(?:```|~~~)|\b(?:TODO|TBD|FIXME)\b|【\s*(?:待补|待写|待续|待修改|施工|占位)[^】]*】|\[\s*(?:待补|待写|占位)[^\]]*\]',
    re.I,
)
PUNCT = re.compile(
    r'？。|！。|——。|(?<![\u4e00-\u9fff])(?:轰+|咔嚓|砰|轰隆+|嗡|铮|当|嗤|噗嗤|噗|啪|咚|哗啦|唰)。'
)
OMNISCIENT = ('两人并不知道', '他们不知道的是', '要知道，', '与此同时，千里之外', '与此同时，万里之外')
BOLD = re.compile(r'\*\*[^*\n]+\*\*|__[^_\n]+__')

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
    return ({n: found[n] for n in sorted(found) if lo <= n <= hi},
            [n for n in range(lo, hi+1) if n not in found])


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
                    return m[1].strip(), '\n'.join(lines[i+1:]), i+2
            break
    return '', text, 1


def count(text: str) -> int:
    return len(HAN.findall(text))


def inspect(text: str) -> tuple[int, float, float, list[str], list[str]]:
    _, body, offset = split_title(text)
    size = count(body)
    quoted = sum(count(m[0]) for m in QUOTES.finditer(body))
    hard, hints = [], []
    if not body.strip():
        hard.append('空稿')
    for i, line in enumerate(body.splitlines(), offset):
        if RESIDUE.search(line):
            hard.append(f'第{i}行疑似施工残留')
        if PUNCT.search(line):
            hints.append(f'第{i}行标点待复核')
        if BOLD.search(line):
            hints.append(f'第{i}行粗体标记待复核')
        narrative_line = QUOTES.sub('', line)
        for cue in OMNISCIENT:
            if cue in narrative_line:
                hints.append(f'第{i}行视角/科普线索（{cue}）')
    excl = (body.count('！') + body.count('!')) * 1000 / max(size, 1)
    if size >= 2000 and excl == 0.0:
        hints.append('长章零感叹号（核对是否过度压平情绪）')
    # An editor must decide whether a mechanical hint is a real writing problem.
    return size, quoted * 100 / max(size, 1), excl, hard, hints


def stats(book, args):
    files, missing = chapters(book, args.dir, args.chapters)
    sizes = {n: inspect(read(p))[0] for n, p in files.items()}
    total = sum(sizes.values())
    print(f'{len(files)} 章｜正文汉字 {total:,}｜均章 {total // max(len(files), 1):,}')
    if missing:
        print('缺章：' + short_ranges(missing))
    if args.published is not None or args.daily is not None:
        if args.chapters:
            raise NovelError('存量估算请使用完整目录，不指定范围')
        pub = args.published or 0
        n, stock = pub + 1, 0
        while n in sizes and sizes[n] > 0:
            stock += sizes[n]
            n += 1
        if pub == 0:
            print(f'尚未发布（从 C001 起算）连续正文 {n-1} 章，{stock:,} 汉字（不等于可发布稿）')
        else:
            print(f'已发布到 {cid(pub)} 后连续正文 {n-pub-1} 章，{stock:,} 汉字（不等于可发布稿）')
        if args.daily is not None:
            print(f'按日更 {args.daily:,} 汉字估算 {stock/args.daily:.1f} 天')
    return int(bool(missing))


def qa(book, args):
    files, missing = chapters(book, args.dir, args.chapters)
    hard_found = bool(missing)
    rows = []
    tot_han, sum_q, sum_e = 0, 0.0, 0.0
    for n, p in files.items():
        size, quoted, exclamations, hard, hints = inspect(read(p))
        tot_han += size
        sum_q += quoted
        sum_e += exclamations
        hard_found |= bool(hard)
        rows.append((n, size, quoted, exclamations, hard, hints))
    cnt = max(len(rows), 1)
    flagged = sum(1 for *_, h, s in rows if h or s)
    print(f'范围汇总：{len(rows)} 章｜正文汉字 {tot_han:,}｜均章 {tot_han // cnt:,}｜引号均值 {sum_q / cnt:.1f}%｜感叹号均值 {sum_e / cnt:.1f}/千字｜有提示 {flagged} 章')
    if missing:
        print('缺章：' + short_ranges(missing))
    for n, size, quoted, exclamations, hard, hints in rows:
        if args.brief and not (hard or hints):
            continue
        print(f'{cid(n)}｜{size} 汉字｜引号内 {quoted:.1f}%（对白近似）｜感叹号 {exclamations:.1f}/千字')
        for issue in hard + hints:
            print(f'  - {issue}')
    print('以上仅为机械检查，不代表文学质量、事实连续性或发布验收。')
    return int(hard_found)


def trace(book, args):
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
        paths.update(in_book(book, p) for p in book.iterdir() if p.is_file() and p.suffix.lower() in ('.md', '.txt'))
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
                snippet = line[start:start+150]
                print(f'{p.relative_to(book).as_posix()}:{i}: {"…" if start else ""}{snippet}{"…" if start+150 < len(line) else ""}')
                hits += 1
    print(f'共命中 {hits} 行；请回读相关原文。')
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


def export(book, args):
    files, missing = chapters(book, args.dir, args.chapters)
    if not files:
        raise NovelError('指定范围内无实际章节')
    bad, hints, parts = [], [], []
    for n, p in files.items():
        text = read(p)
        _, _, _, hard, soft = inspect(text)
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
    src_dir = in_book(book, args.dir)
    if dest.suffix.lower() != '.txt' or dest.is_relative_to(src_dir):
        raise NovelError('输出须为独立 TXT 文件，不能放在输入稿件目录内')
    if any(dest.is_relative_to(book / name) for name in ('正文', '草稿', '设定', '记忆', '大纲', '参考')):
        raise NovelError('请将输出放在独立导出目录')
    dest.parent.mkdir(parents=True, exist_ok=True)
    # Exclusive creation: never overwrite a previous export or a source file.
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
    p = argparse.ArgumentParser(description='番茄小说工作室 · 可选文件辅助工具')
    p.add_argument('-C', default='.', metavar='作品目录')
    sub = p.add_subparsers(dest='command', required=True)
    for name, func, help_text in [('stats', stats, '章数与字数统计'), ('qa', qa, '正文机械检查'), ('export', export, '合并 TXT')]:
        s = sub.add_parser(name, help=help_text)
        s.set_defaults(func=func)
        s.add_argument('chapters', nargs='?', help='C001 或 C001-C010；默认全范围')
        s.add_argument('--dir', default='正文', help='书内稿件目录')
        if name == 'qa':
            s.add_argument('--brief', action='store_true', help='仅显示存在待复核提示的章节')
        if name == 'stats':
            s.add_argument('--published', type=chapter_index, help='已发布至章号（0 表示尚未发布）')
            s.add_argument('--daily', type=positive_int, help='日更汉字数（正整数）')
        if name == 'export':
            s.add_argument('--out', default='导出/成稿.txt')
            s.add_argument('--preview', action='store_true')
            s.add_argument('--number-format', choices=['chinese', 'arabic'], default='chinese')
    s = sub.add_parser('trace', help='跨文件关键词检索')
    s.set_defaults(func=trace)
    s.add_argument('word')
    s.add_argument('--keyword', action='append', default=[])
    s.add_argument('--dir', action='append')
    args = p.parse_args(argv)
    try:
        book = Path(args.C).expanduser().resolve()
        if not book.is_dir() or book.is_relative_to(ROOT):
            raise NovelError('请选择 Skill 目录之外的实际作品目录')
        return args.func(book, args)
    except (NovelError, OSError) as exc:
        print(f'错误：{exc}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
