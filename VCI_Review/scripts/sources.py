"""生成 data/sources.json：原始课程材料清单（课件 / 讲稿 / 笔记），以及每份材料被哪些章节使用。

用法：
    python VCI_Review/scripts/sources.py
"""
import os, re, json, glob

REV = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(REV)
DATA = os.path.join(REV, 'data')
SRC = os.path.join(REV, 'source')
PAGES = os.path.join(REV, 'work', 'pages')
TEXT = os.path.join(REV, 'work', 'text')

# 课件文件名 -> (讲义中引用的名字片段, 提取文本前缀, 所属章节)
DECKS = [
    ('18-simulation.pdf', '18-simulation', '18-simulation_pdf', ['01', '02', '03', '04']),
    ('19-animation-IK.pdf', '19-animation', '19-animation-IK_pdf', ['05']),
    ('20-animation (data driven).pdf', '20-animation', '20-animation_data_driven__pdf', ['06']),
    ('21-visualization-volvis.pdf', '21-visualization', '21-visualization-volvis_pdf', ['07', '08']),
    ('22-flow-vis.pdf', '22-flow', '22-flow-vis_pdf', ['09']),
    ('23-infovis-1.pdf', '23-infovis-1', '23-infovis-1_pdf', ['10']),
    ('23-infovis-2.pdf', '23-infovis-2', '23-infovis-2_pdf', ['10']),
    ('24-visual-analysis.pdf', '24-visual', '24-visual-analysis_pdf', ['11']),
    ('25-1-Interaction-Pointing-Devices.pptx', '25-1', '25-1-Interaction-Pointing-Devices_pptx', ['12']),
    ('26-History of Interaction Tech.pdf', '26-History', '26-History_of_Interaction_Tech_pdf', ['13']),
]

OUT_OF_SCOPE_TRANSCRIPTS = {
    '2026-11-09': '第 18 讲之前的内容，不在考试范围',
    '2026-11-10': '第 18 讲之前的内容，不在考试范围',
    '2026-11-17': '对应第 18 讲之前的课件，不在考试范围',
}


def chapter_files():
    return sorted(glob.glob(os.path.join(SRC, '*.md')))


def cited_decks():
    """每章正文里以「课件 … p.NN」形式引用了哪些课件。"""
    out = {}
    for f in chapter_files():
        num = os.path.basename(f)[:2]
        raw = open(f, encoding='utf-8').read()
        for _, frag, _, _ in DECKS:
            if re.search(r'课件[^。\n]{0,20}?' + re.escape(frag), raw):
                out.setdefault(frag, set()).add(num)
    return out


def cited_transcripts():
    out = {}
    for f in chapter_files():
        num = os.path.basename(f)[:2]
        raw = open(f, encoding='utf-8').read()
        for m in re.finditer(r'(20\d\d-\d\d-\d\d)', raw):
            out.setdefault(m.group(1), set()).add(num)
    return out


def main():
    deck_refs = cited_decks()
    tr_refs = cited_transcripts()

    decks = []
    for fname, frag, prefix, chapters in DECKS:
        path = os.path.join(ROOT, fname)
        key = re.sub(r'[^A-Za-z0-9]+', '_', fname.rsplit('.', 1)[0]).strip('_')
        pages_dir = os.path.join(PAGES, key)
        if not os.path.isdir(pages_dir):
            cand = [d for d in glob.glob(os.path.join(PAGES, '*')) if frag.split('-')[0] in os.path.basename(d)]
            pages_dir = cand[0] if cand else pages_dir
        n_pages = len(glob.glob(os.path.join(pages_dir, 'p*.jpg')))
        decks.append({
            'file': fname,
            'type': 'pptx' if fname.endswith('.pptx') else 'pdf',
            'in_scope': True,
            'pages': n_pages,
            'rendered_pages': os.path.relpath(pages_dir, REV).replace('\\', '/') if os.path.isdir(pages_dir) else None,
            'extracted_text': 'work/text/%s.txt' % prefix,
            'assigned_chapters': chapters,
            'cited_by_chapters': sorted(deck_refs.get(frag, [])),
            'note': 'PPTX 已用 PowerPoint 转成 work/pptx/25-1.pdf；隐藏页见 scripts/coverage.py 的 PTX_HIDDEN'
                    if fname.endswith('.pptx') else '',
        })

    transcripts = []
    for path in sorted(glob.glob(os.path.join(ROOT, '可视计算与交互概论 - *.md'))):
        name = os.path.basename(path)
        m = re.search(r'(20\d\d-\d\d-\d\d)', name)
        date = m.group(1) if m else ''
        in_scope = date not in OUT_OF_SCOPE_TRANSCRIPTS
        transcripts.append({
            'file': name,
            'date': date,
            'in_scope': in_scope,
            'cited_by_chapters': sorted(tr_refs.get(date, [])) if in_scope else [],
            'note': '' if in_scope else OUT_OF_SCOPE_TRANSCRIPTS[date],
        })

    others = [
        {'file': 'notes/vci-part1.pdf', 'in_scope': False, 'note': '用户自己的笔记，非课程原始材料'},
        {'file': 'notes/vci-part2.pdf', 'in_scope': False, 'note': '用户自己的笔记，非课程原始材料'},
        {'file': 'vci-part2.pdf', 'in_scope': False, 'note': '用户自己的笔记，非课程原始材料'},
        {'file': 'notes/bresenham.pdf', 'in_scope': False, 'note': '第 18 讲之前的内容，不在考试范围'},
        {'file': 'vci-part2.tmu', 'in_scope': False, 'note': '用户自己的笔记源文件'},
    ]

    data = {
        'generated_by': 'scripts/sources.py',
        'scope_note': '考试范围自第 18 讲（18-simulation.pdf）起，以第三次区间测试之后的内容为主；'
                      '内容以课件与讲稿为准，电子书课后题仅作补充。',
        'decks': decks,
        'transcripts': transcripts,
        'other_materials': others,
        'pending': [
            {'item': 'Lab 材料', 'note': '用户尚未提供；到位后按 README「吸收新材料」一节并入对应章节与知识点'}
        ],
    }
    out = os.path.join(DATA, 'sources.json')
    with open(out, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print('写入', out)
    print('课件 %d 份，讲稿 %d 份（范围内 %d 份）' % (
        len(decks), len(transcripts), sum(1 for t in transcripts if t['in_scope'])))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
