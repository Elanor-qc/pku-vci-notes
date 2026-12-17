"""课件页面覆盖检查：把 knowledge.json 中引用的页码与实际课件页数对比。

用法：
    python VCI_Review/scripts/coverage.py            # 汇总 + 未覆盖页清单
    python VCI_Review/scripts/coverage.py --text     # 额外打印未覆盖页的文本首行
"""
import os, re, json, glob, sys

try:
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
except Exception:
    pass

REV = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(REV, 'data')
PAGES = os.path.join(REV, 'work', 'pages')
TEXT = os.path.join(REV, 'work', 'text')

# 课件目录 -> (引用时可能出现的文件名片段, 文本提取文件前缀)
DECKS = {
    '18-simulation': ('18-simulation', '18-simulation_pdf'),
    '19-animation-IK': ('19-animation', '19-animation-IK_pdf'),
    '20-animation__data_driven_': ('20-animation', '20-animation_data_driven__pdf'),
    '21-visualization-volvis': ('21-visualization', '21-visualization-volvis_pdf'),
    '22-flow-vis': ('22-flow', '22-flow-vis_pdf'),
    '23-infovis-1': ('23-infovis-1', '23-infovis-1_pdf'),
    '23-infovis-2': ('23-infovis-2', '23-infovis-2_pdf'),
    '24-visual-analysis': ('24-visual', '24-visual-analysis_pdf'),
    '25-1-interaction': ('25-1', '25-1-Interaction-Pointing-Devices_pptx'),
    '26-History_of_Interaction_Tech': ('26-History', '26-History_of_Interaction_Tech_pdf'),
}

# 25-1：PPTX 幻灯片序号 -> PDF 页码（隐藏页无对应 PDF 页）
# 每段为 (PPTX 起始, PDF 起始, PPTX 结束)，段内偏移恒定。
PTX_SEGMENTS = [(2, 1, 9), (11, 9, 20), (22, 19, 33), (35, 31, 38), (41, 35, 42), (45, 37, 47)]
PTX_TO_PDF = {}
for _a, _b, _end in PTX_SEGMENTS:
    for _s in range(_a, _end + 1):
        PTX_TO_PDF[_s] = _s - (_a - _b)
PTX_HIDDEN = {1, 10, 21, 34, 39, 40, 43, 44}
PDF_TO_PTX = {v: k for k, v in PTX_TO_PDF.items()}
PT_PDF_PAGES = len(PDF_TO_PTX)


def parse_pages(s):
    out = set()
    for part in re.split(r'[,，、;；\s]+', str(s)):
        part = part.strip()
        if not part:
            continue
        m = re.match(r'^(\d+)\s*[-–~]\s*(\d+)$', part)
        if m:
            a, b = int(m.group(1)), int(m.group(2))
            out.update(range(min(a, b), max(a, b) + 1))
        elif part.isdigit():
            out.add(int(part))
    return out


def page_text(deck, n, ptx=False):
    prefix = DECKS[deck][1]
    path = os.path.join(TEXT, prefix + '.txt')
    if not os.path.exists(path):
        return ''
    if deck == '25-1-interaction' and not ptx:
        n = PDF_TO_PTX.get(n, n)      # 文本按 PPTX 幻灯片序号编号
    raw = open(path, encoding='utf-8', errors='ignore').read()
    m = re.search(r'===== (?:PAGE|SLIDE) %d =====(.*?)(?====== (?:PAGE|SLIDE) \d+ =====|\Z)' % n, raw, flags=re.S)
    if not m:
        return ''
    return re.sub(r'\s+', ' ', m.group(1)).strip()


def main():
    show_text = '--text' in sys.argv
    kps = json.load(open(os.path.join(DATA, 'knowledge.json'), encoding='utf-8'))

    covered = {d: set() for d in DECKS}
    unmatched = []
    for k in kps:
        for ref in k.get('ppt') or []:
            f = str(ref.get('file', ''))
            nums = parse_pages(ref.get('pages', ''))
            deck = next((d for d, (frag, _) in DECKS.items() if frag.lower() in f.lower()), None)
            if deck is None:
                unmatched.append((k.get('id'), f, ref.get('pages')))
                continue
            if deck == '25-1-interaction':
                # 知识点统一引用 PDF 页码；隐藏页只能写成"PPTX 隐藏页第 N 页"
                raw_pages = str(ref.get('pages', ''))
                hidden = []
                for grp in re.findall(r'隐藏页第\s*([\d\s、,，]+?)\s*页', raw_pages):
                    hidden.extend(parse_pages(grp))
                nums = parse_pages(re.sub(r'[（）()；;]', ' ', raw_pages.split('隐藏页')[0]))
                for n in nums:
                    if 1 <= n <= PT_PDF_PAGES:
                        covered[deck].add(n)
                    else:
                        unmatched.append((k.get('id'), f, n))
                for n in hidden:
                    covered[deck].add(-n)                  # 负数表示隐藏页（PPTX 序号）
            else:
                covered[deck].update(nums)

    total = uncovered_total = 0
    print(f'{"课件":34s} {"页数":>5s} {"已覆盖":>6s} {"未覆盖":>6s}')
    for deck in DECKS:
        if deck == '25-1-interaction':
            pdf_cov = {p for p in covered[deck] if p > 0}
            hid_cov = {-p for p in covered[deck] if p < 0}
            n_pages = PT_PDF_PAGES + len(PTX_HIDDEN)
            miss = [p for p in range(1, PT_PDF_PAGES + 1) if p not in pdf_cov]
            miss_hidden = sorted(PTX_HIDDEN - hid_cov)
            n_cov = len(pdf_cov) + len(hid_cov)
            total += n_pages
            uncovered_total += len(miss) + len(miss_hidden)
            print(f'{deck:34s} {n_pages:5d} {n_cov:6d} {len(miss) + len(miss_hidden):6d}')
            if show_text:
                for p in miss:
                    print(f'      p.{p:<4d} {page_text(deck, p)[:90]}')
                for s in miss_hidden:
                    print(f'      PPTX 隐藏页 {s:<4d} {page_text(deck, s, ptx=True)[:90]}')
            continue
        n_pages = len(glob.glob(os.path.join(PAGES, deck, 'p*.jpg')))
        total += n_pages
        miss = [p for p in range(1, n_pages + 1) if p not in covered[deck]]
        uncovered_total += len(miss)
        print(f'{deck:34s} {n_pages:5d} {n_pages - len(miss):6d} {len(miss):6d}')
        if show_text and miss:
            for p in miss:
                t = page_text(deck, p)[:90]
                print(f'      p.{p:<4d} {t}')
    print(f'{"合计":34s} {total:5d} {total - uncovered_total:6d} {uncovered_total:6d}')

    if unmatched:
        print('\n无法匹配到课件的引用：')
        for kid, f, pg in unmatched:
            print('  ', kid, '|', f, '|', pg)


if __name__ == '__main__':
    main()
