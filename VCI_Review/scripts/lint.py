"""章节静态检查：未渲染 LaTeX、占位符残留、缺失图片、锚点一致性，并用 KaTeX 校验每条公式。

用法：
    python VCI_Review/scripts/lint.py            # 全部章节
    python VCI_Review/scripts/lint.py 02 04      # 指定章节编号
"""
import os, re, sys, json, glob, subprocess, tempfile

try:
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
except Exception:
    pass

REV = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(REV, 'source')
CH = os.path.join(REV, 'chapters')
DATA = os.path.join(REV, 'data')
KATEX = os.path.join(REV, 'assets', 'math', 'katex.min.js')

NODE_VALIDATE = r'''
const katex = require(process.argv[2]);
const exprs = JSON.parse(require('fs').readFileSync(process.argv[3], 'utf8'));
const bad = [];
exprs.forEach((e, i) => {
  try {
    katex.renderToString(e.tex, {displayMode: e.display, throwOnError: true, strict: false});
  } catch (err) {
    bad.push({i, tex: e.tex, file: e.file, err: String(err.message || err).slice(0, 160)});
  }
});
console.log(JSON.stringify(bad));
'''


def strip_code(text):
    """去掉围栏代码块与行内代码，避免把代码里的 $ 当成公式。"""
    text = re.sub(r'```.*?```', '\x00', text, flags=re.S)
    text = re.sub(r'`[^`\n]+`', '\x00', text)
    return text


def extract_math(text, fname):
    text = strip_code(text)
    out = []
    for m in re.finditer(r'\$\$(.+?)\$\$|\\\[(.+?)\\\]', text, flags=re.S):
        out.append({'tex': (m.group(1) or m.group(2)).strip(), 'display': True, 'file': fname})
    text = re.sub(r'\$\$.+?\$\$|\\\[.+?\\\]', '\x00', text, flags=re.S)
    for m in re.finditer(r'(?<![\\$])\$([^\$\n]+?)\$(?!\$)|\\\((.+?)\\\)', text, flags=re.S):
        out.append({'tex': (m.group(1) or m.group(2)).strip(), 'display': False, 'file': fname})
    return out


def heading_numbers(path):
    nums = set()
    for m in re.finditer(r'^#{2,4}[ \t]+(\d+(?:\.\d+)*)[ \t]', open(path, encoding='utf-8').read(), flags=re.M):
        nums.add(m.group(1))
    return nums


def check_crossrefs(files):
    """检查「第 N 章 X.Y」「见 X.Y.Z」这类小节引用是否真的存在。"""
    nums = {}
    for f in glob.glob(os.path.join(SRC, '*.md')):
        nums[os.path.basename(f)[:2]] = heading_numbers(f)
    out = []
    for f in files:
        name = os.path.basename(f)
        ch = name[:2]
        raw = strip_code(open(f, encoding='utf-8').read())
        for m in re.finditer(r'第\s*(\d+)\s*章[ \t]*(?:的)?[ \t]*(\d+(?:\.\d+)*)[ \t]*节?', raw):
            tgt, sec = m.group(1).zfill(2), m.group(2)
            if sec and tgt in nums and sec not in nums[tgt]:
                out.append(f'{name}: 引用「第 {m.group(1)} 章 {sec}」但该章没有这一节')
        for m in re.finditer(r'(?:见|参见|如)\s*(\d+\.\d+(?:\.\d+)*)\s*节?', raw):
            sec = m.group(1)
            if sec not in nums.get(ch, set()):
                out.append(f'{name}: 引用本章节号 {sec}，但本章没有这一节')
    return out


def main():
    only = set(sys.argv[1:])
    files = sorted(glob.glob(os.path.join(SRC, '*.md')))
    if only:
        files = [f for f in files if os.path.basename(f)[:2] in only]

    problems = []
    exprs = []
    for f in files:
        name = os.path.basename(f)
        raw = open(f, encoding='utf-8').read()
        exprs += extract_math(raw, name)

        html_path = os.path.join(CH, name[:-3] + '.html')
        if not os.path.exists(html_path):
            problems.append(f'{name}: 尚未构建 HTML')
            continue
        h = open(html_path, encoding='utf-8').read()
        body = h.split('<main', 1)[-1]

        if 'data-ph' in body:
            problems.append(f'{name}: 残留占位符 data-ph')
        if '@@' in body:
            problems.append(f'{name}: 残留 @@')
        if re.search(r'\{#[A-Za-z0-9_\-]+\}', body):
            problems.append(f'{name}: 残留未转换的 {{#id}}')
        for m in re.finditer(r'<img src="([^"]+)"', body):
            p = os.path.normpath(os.path.join(CH, m.group(1)))
            if not os.path.exists(p):
                problems.append(f'{name}: 图片缺失 {m.group(1)}')
        # 正文里出现裸的 LaTeX 命令（说明公式没被保护/渲染）
        plain = re.sub(r'<(?:div class="math-display"|span class="math-inline")>.*?</(?:div|span)>', ' ',
                       body, flags=re.S)
        plain = re.sub(r'<pre.*?</pre>', ' ', plain, flags=re.S)
        plain = re.sub(r'<[^>]+>', ' ', plain)
        for cmd in ('\\frac', '\\mathbf', '\\nabla', '\\begin{', '\\operatorname', '\\left', '\\partial'):
            if cmd in plain:
                problems.append(f'{name}: 正文出现未渲染的 LaTeX 命令 {cmd}')
        # 禁止把理解责任推给原始材料
        for bad in ('见 PPT', '详见讲稿', '见课件', '显然可得', '老师上课讲'):
            if bad in plain:
                problems.append(f'{name}: 出现推给原始材料的表达「{bad}」')

    # KaTeX 校验
    if exprs:
        with tempfile.NamedTemporaryFile('w', suffix='.json', delete=False, encoding='utf-8') as tf:
            json.dump(exprs, tf, ensure_ascii=False)
            tmp = tf.name
        js = os.path.join(REV, 'work', 'katex_validate.js')
        open(js, 'w', encoding='utf-8').write(NODE_VALIDATE)
        r = subprocess.run(['node', js, KATEX, tmp], capture_output=True, text=True, encoding='utf-8')
        os.unlink(tmp)
        if r.returncode != 0:
            problems.append('KaTeX 校验脚本执行失败：' + (r.stderr or '')[:300])
        else:
            try:
                bad = json.loads(r.stdout.strip().splitlines()[-1])
            except Exception:
                bad = []
                problems.append('KaTeX 校验输出无法解析：' + r.stdout[:200])
            for b in bad:
                problems.append(f'{b["file"]}: 公式无法渲染 -> {b["tex"][:70]} | {b["err"]}')

    problems += check_crossrefs(files)

    print(f'检查 {len(files)} 个章节，{len(exprs)} 条公式')
    for p in problems:
        print('!!', p)
    print('全部通过' if not problems else f'共 {len(problems)} 个问题')
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main())
