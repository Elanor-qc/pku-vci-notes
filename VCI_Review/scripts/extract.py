"""Phase 0/1: extract text from all raw course materials into VCI_Review/work/text."""
import os, re, sys, json, glob
import pymupdf

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, 'VCI_Review', 'work', 'text')
os.makedirs(OUT, exist_ok=True)


def slug(p):
    b = os.path.basename(p)
    ext = os.path.splitext(b)[1].lower().lstrip('.')
    b = re.sub(r'\.pdf$|\.pptx$|\.tmu$|\.html$', '', b, flags=re.I)
    parent = os.path.basename(os.path.dirname(p))
    pre = 'notes_' if parent == 'notes' else ''
    return pre + re.sub(r'[^\w\-\u4e00-\u9fff]+', '_', b) + '_' + ext


def pdf_text(path):
    doc = pymupdf.open(path)
    parts = []
    for i, page in enumerate(doc):
        t = page.get_text('text')
        parts.append(f'===== PAGE {i+1} =====\n{t}')
    doc.close()
    return '\n'.join(parts)


def pptx_text(path):
    from pptx import Presentation
    prs = Presentation(path)
    parts = []
    for i, slide in enumerate(prs.slides):
        chunks = []
        for shape in slide.shapes:
            if shape.has_text_frame:
                txt = shape.text_frame.text.strip()
                if txt:
                    chunks.append(txt)
            if shape.shape_type == 6 or shape.__class__.__name__ == 'GroupShape':
                try:
                    for sub in shape.shapes:
                        if sub.has_text_frame and sub.text_frame.text.strip():
                            chunks.append('[G] ' + sub.text_frame.text.strip())
                except Exception:
                    pass
            if shape.has_table:
                for row in shape.table.rows:
                    chunks.append(' | '.join(c.text.strip() for c in row.cells))
        if slide.has_notes_slide:
            nt = slide.notes_slide.notes_text_frame.text.strip()
            if nt:
                chunks.append('[NOTES] ' + nt)
        parts.append(f'===== SLIDE {i+1} =====\n' + '\n'.join(chunks))
    return '\n'.join(parts)


def tmu_text(path):
    """TeXmacs document: strip markup, keep readable text."""
    raw = open(path, encoding='utf-8', errors='replace').read()
    raw = re.sub(r'<image\|[^>]*>', '[IMAGE]', raw)
    raw = re.sub(r'<image[^>]*>', '[IMAGE]', raw)
    # drop binary-ish blobs (base64 payloads)
    raw = re.sub(r'<[a-zA-Z\-\*\|]+>', '\n', raw)
    raw = re.sub(r'</[a-zA-Z\-\*\|]+>', '\n', raw)
    raw = re.sub(r'\\[a-zA-Z]+', ' ', raw)
    raw = re.sub(r'<[^\n>]{0,80}>', '', raw)
    lines = [l.strip() for l in raw.split('\n')]
    lines = [l for l in lines if l and not set(l) <= set('|. -_=*\\')]
    return '\n'.join(lines)


def html_text(path):
    from lxml import html as LH
    doc = LH.parse(path)
    for bad in doc.xpath('//script|//style'):
        bad.getparent().remove(bad)
    txt = doc.getroot().text_content()
    txt = re.sub(r'\n{3,}', '\n\n', txt)
    return txt


jobs = []
for pat in ['*.pdf', 'notes/*.pdf', '*.pptx', 'notes/*.tmu', '*.tmu', 'notes/*.html']:
    jobs += glob.glob(os.path.join(ROOT, pat))

report = {}
for p in sorted(set(jobs)):
    ext = os.path.splitext(p)[1].lower()
    try:
        if ext == '.pdf':
            t = pdf_text(p)
        elif ext == '.pptx':
            t = pptx_text(p)
        elif ext == '.tmu':
            t = tmu_text(p)
        elif ext == '.html':
            t = html_text(p)
        else:
            continue
    except Exception as e:
        report[os.path.relpath(p, ROOT)] = f'ERROR {e}'
        continue
    name = slug(p) + '.txt'
    with open(os.path.join(OUT, name), 'w', encoding='utf-8') as f:
        f.write(t)
    report[os.path.relpath(p, ROOT)] = f'ok {len(t)} chars -> {name}'

print(json.dumps(report, ensure_ascii=False, indent=1))
