"""压缩 assets/images 下的 PNG：限制最大宽度并重新编码，避免讲义页面过重。

用法：
    python VCI_Review/scripts/optimize_images.py [最大宽度，默认 1400]
"""
import os, sys, glob
from PIL import Image

REV = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMG = os.path.join(REV, 'assets', 'images')
MAXW = int(sys.argv[1]) if len(sys.argv) > 1 else 1400

total_before = total_after = 0
for path in sorted(glob.glob(os.path.join(IMG, '*.png'))):
    before = os.path.getsize(path)
    total_before += before
    im = Image.open(path)
    if im.mode not in ('RGB', 'RGBA', 'L'):
        im = im.convert('RGB')
    w, h = im.size
    if w > MAXW:
        im = im.resize((MAXW, max(1, round(h * MAXW / w))), Image.LANCZOS)
    # 截图类内容用调色板量化可大幅减小体积且肉眼几乎无差别
    if im.mode == 'RGBA':
        im = im.convert('RGB')
    q = im.quantize(colors=256, method=Image.MEDIANCUT, dither=Image.FLOYDSTEINBERG)
    q.save(path, optimize=True)
    after = os.path.getsize(path)
    total_after += after
    print(f'{os.path.basename(path):38s} {w}x{h} {before/1024:8.0f}K -> {after/1024:7.0f}K')

print(f'合计 {total_before/1048576:.1f}M -> {total_after/1048576:.1f}M')
