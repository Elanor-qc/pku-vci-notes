"""Render every PDF page (and PPTX slides via PowerPoint->PDF) to JPEG for visual review."""
import os, glob, sys
import pymupdf

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, 'VCI_Review', 'work', 'pages')
DPI = 150

jobs = sorted(glob.glob(os.path.join(ROOT, '*.pdf')) + glob.glob(os.path.join(ROOT, 'notes', '*.pdf')))
for p in jobs:
    name = os.path.splitext(os.path.basename(p))[0]
    name = ''.join(c if (c.isalnum() or c in '-_') else '_' for c in name)
    d = os.path.join(OUT, name)
    os.makedirs(d, exist_ok=True)
    doc = pymupdf.open(p)
    for i, page in enumerate(doc):
        pix = page.get_pixmap(dpi=DPI)
        pix.save(os.path.join(d, f'p{i+1:03d}.jpg'), jpg_quality=88)
    print(name, doc.page_count, flush=True)
    doc.close()
