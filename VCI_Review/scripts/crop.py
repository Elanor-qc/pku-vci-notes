"""Crop a region of a slide page into assets/images/.

Usage:
  python scripts/crop.py <deck> <page> <x0> <y0> <x1> <y1> <outname>

  deck  : one of  sim ik dda vol flow info1 info2 va pt hist
  page  : 1-based page index inside the PDF
  x0,y0,x1,y1 : fractional coordinates of the crop box, (0,0)=top-left, (1,1)=bottom-right
  outname : file name without extension, e.g. ch02-spring-force

Output: VCI_Review/assets/images/<outname>.png  (rendered at 240 dpi)
"""
import os, sys
import pymupdf

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DECKS = {
    'sim': '18-simulation.pdf',
    'ik': '19-animation-IK.pdf',
    'dda': '20-animation (data driven).pdf',
    'vol': '21-visualization-volvis.pdf',
    'flow': '22-flow-vis.pdf',
    'info1': '23-infovis-1.pdf',
    'info2': '23-infovis-2.pdf',
    'va': '24-visual-analysis.pdf',
    'pt': 'VCI_Review/work/pptx/25-1.pdf',
    'hist': '26-History of Interaction Tech.pdf',
}
OUT = os.path.join(ROOT, 'VCI_Review', 'assets', 'images')
os.makedirs(OUT, exist_ok=True)


def main():
    deck, page, x0, y0, x1, y1, out = sys.argv[1:8]
    path = os.path.join(ROOT, DECKS[deck])
    doc = pymupdf.open(path)
    pg = doc[int(page) - 1]
    r = pg.rect
    clip = pymupdf.Rect(r.x0 + r.width * float(x0), r.y0 + r.height * float(y0),
                        r.x0 + r.width * float(x1), r.y0 + r.height * float(y1))
    pix = pg.get_pixmap(dpi=240, clip=clip)
    dst = os.path.join(OUT, out + '.png')
    pix.save(dst)
    print(f'{dst}  {pix.width}x{pix.height}')


if __name__ == '__main__':
    main()
