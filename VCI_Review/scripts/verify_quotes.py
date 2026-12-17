"""核对讲义里的【教师强调】是否能在对应讲稿时间段找到出处。

做法：把每条 ::: teacher 标注里声明的「日期 + 时间戳」与讲稿原文对齐，
用字符二元组的重合率粗筛，低于阈值的列出来人工复核。

用法：
    python VCI_Review/scripts/verify_quotes.py            # 只列可疑项
    python VCI_Review/scripts/verify_quotes.py --all      # 全部列出（含重合率）
"""
import os, re, sys, glob

try:
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
except Exception:
    pass

REV = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(REV)
SRC = os.path.join(REV, 'source')
THRESHOLD = 0.35


def load_transcripts():
    out = {}
    for path in glob.glob(os.path.join(ROOT, '可视计算与交互概论 - *.md')):
        m = re.search(r'(20\d\d-\d\d-\d\d)', os.path.basename(path))
        if not m:
            continue
        segs = []
        for line in open(path, encoding='utf-8'):
            mm = re.match(r'\[(\d+):(\d+):(\d+)[–\-](\d+):(\d+):(\d+)\]\s*(.*)', line.strip())
            if mm:
                g = [int(x) for x in mm.groups()[:6]]
                segs.append((g[0] * 3600 + g[1] * 60 + g[2], g[3] * 3600 + g[4] * 60 + g[5], mm.group(7)))
        out[m.group(1)] = segs
    return out


def to_sec(ts):
    """讲稿时间戳是 hh:mm:ss；章节里省略秒时按 mm:ss 补 0（00:16 = 16 分整）。"""
    parts = [int(x) for x in ts.split(':')]
    while len(parts) < 3:
        parts.append(0)
    return parts[0] * 3600 + parts[1] * 60 + parts[2]


def bigrams(s):
    s = re.sub(r'[\s，。、；：？！“”‘’（）()【】《》—…·,.;:?!]', '', s)
    return {s[i:i + 2] for i in range(len(s) - 1)}


def best_windows(segs, claim, dur, top=3):
    """在整份讲稿里滑动同样长度的窗口，找与讲义表述重合率最高的位置。"""
    bg = bigrams(claim)
    if not bg or not segs:
        return []
    scored = []
    for i, (s0, _, _) in enumerate(segs):
        e0 = s0 + dur
        win = ' '.join(t for s, e, t in segs if e > s0 and s < e0)
        if not win:
            continue
        scored.append((len(bg & bigrams(win)) / len(bg), s0, win))
    scored.sort(key=lambda x: -x[0])
    out, seen = [], []
    for ratio, s0, win in scored:
        if any(abs(s0 - p) < dur for p in seen):
            continue
        seen.append(s0)
        out.append((ratio, s0, win))
        if len(out) >= top:
            break
    return out


def fmt(sec):
    return '%02d:%02d:%02d' % (sec // 3600, sec % 3600 // 60, sec % 60)


def main():
    show_all = '--all' in sys.argv
    suggest = '--suggest' in sys.argv
    only = {a for a in sys.argv[1:] if re.fullmatch(r'\d{2}', a)}
    trs = load_transcripts()
    total = flagged = 0
    for f in sorted(glob.glob(os.path.join(SRC, '*.md'))):
        name = os.path.basename(f)
        if only and name[:2] not in only:
            continue
        raw = open(f, encoding='utf-8').read()
        for m in re.finditer(r'^::: teacher\n(.*?)^:::$', raw, flags=re.S | re.M):
            body = m.group(1).strip()
            # 只有带日期的括号才算引用；像「（讲稿只给了 X，课件上也没有）」这种是出处说明，不参与比对
            cites = [c for c in re.finditer(r'[（(][^）)]*?讲稿[^）)]*?[）)]', body)
                     if re.search(r'20\d\d-\d\d-\d\d', c.group(0))]
            if not cites:
                print(f'!! {name}: 教师强调没有标注日期与时间戳 -> {body[:40]}')
                flagged += 1
                continue
            # 每条引用只对应它前面那一句，而不是整个标注框
            prev = 0
            for c in cites:
                claim = body[prev:c.start()]
                prev = c.end()
                claim = re.sub(r'^【[^】]*】', '', claim).strip()
                # 一条引文里可能有多个「日期 + 时间戳」组（用 ； 分隔），
                # 每组内又可能有多个时间段（用 、 分隔）。全部并起来比对。
                groups = []
                for part in re.split(r'[；;]', c.group(0)):
                    d = re.search(r'(20\d\d-\d\d-\d\d)', part)
                    stamps = re.findall(r'(\d+:\d+(?::\d+)?)\s*[–\-]\s*(\d+:\d+(?::\d+)?)', part)
                    if d and stamps:
                        groups.append((d.group(1), stamps))
                if not groups:
                    print(f'!! {name}: 引文里没有可解析的日期与时间戳 -> {c.group(0)[:60]}')
                    flagged += 1
                    continue
                total += 1
                wins, label, missing = [], [], []
                for date, stamps in groups:
                    segs = trs.get(date)
                    if not segs:
                        missing.append(f'找不到 {date} 的讲稿')
                        continue
                    for t0, t1 in stamps:
                        w = ' '.join(t for s, e, t in segs if e > to_sec(t0) - 5 and s < to_sec(t1) + 5)
                        if w:
                            wins.append(w)
                            label.append(f'{date} {t0}–{t1}')
                        else:
                            missing.append(f'{date} {t0}–{t1} 时间段内没有讲稿内容')
                win = ' '.join(wins)
                if not win:
                    for msg in missing:
                        print(f'!! {name}: {msg}')
                    flagged += 1
                    continue
                bg = bigrams(claim)
                ratio = len(bg & bigrams(win)) / max(1, len(bg))
                if show_all or ratio < THRESHOLD:
                    flag = '!!' if ratio < THRESHOLD else '  '
                    if ratio < THRESHOLD:
                        flagged += 1
                    print(f'{flag} {name} {"；".join(label)} 重合率 {ratio:.2f}')
                    print(f'   讲义：{claim[:110]}')
                    print(f'   讲稿：{win[:220]}')
                    if suggest and ratio < THRESHOLD:
                        for date, stamps in groups:
                            for r2, s0, w2 in best_windows(trs[date], claim, 60):
                                print(f'   候选 {date} {fmt(s0)}–{fmt(s0 + 60)} 重合率 {r2:.2f}：{w2[:160]}')
    print(f'共核对 {total} 条引用，标记 {flagged} 条')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
