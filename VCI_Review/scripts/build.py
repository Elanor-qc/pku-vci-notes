"""构建 VCI 复习资料：source/*.md -> chapters/*.html、index.html、checklist.html、搜索索引。

用法：
    python VCI_Review/scripts/build.py
"""
import os, re, json, glob, html as ihtml, datetime, sys

from markdown_it import MarkdownIt
from pygments import highlight
from pygments.lexers import get_lexer_by_name, TextLexer
from pygments.formatters import HtmlFormatter

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
REV = os.path.join(ROOT, 'VCI_Review')
SRC = os.path.join(REV, 'source')
OUT_CH = os.path.join(REV, 'chapters')
DATA = os.path.join(REV, 'data')

CALLOUT_LABEL = {
    'teacher': '【教师强调】',
    'exam': '【可能考法】',
    'pitfall': '【易错点】',
    'mastery': '【掌握要求】',
    'convention': '【课程约定】',
}

md = MarkdownIt('commonmark', {'html': True, 'breaks': False})
md.enable('table')
md.enable('strikethrough')


# ---------------------------------------------------------------- markdown 预处理
class Pre:
    def __init__(self):
        self.store = {}

    def put(self, kind, payload):
        key = f'{kind}{len(self.store)}'
        self.store[key] = payload
        return key

    def restore(self, s):
        def repl(m):
            return self.store[m.group(1)]
        return re.sub(r'@@([A-Z]+\d+)@@', repl, s)


def protect(text):
    p = Pre()

    # 0) 图片 alt 文本先存起来，避免被后续的公式/代码保护改写（alt 是属性，无法渲染公式）
    def imgalt(m):
        return '![%%' + p.put('ALT', m.group(1)) + '%%](' + m.group(2) + ')'
    text = re.sub(r'!\[((?:[^\]]|\](?!\())*)\]\(([^)\s]+)\)', imgalt, text)

    # 1) 围栏代码块
    def fence(m):
        lang = (m.group(1) or '').strip().lower()
        body = m.group(2)
        try:
            lexer = get_lexer_by_name(lang) if lang else TextLexer()
        except Exception:
            lexer = TextLexer()
        code = highlight(body, lexer, HtmlFormatter(nowrap=True, cssclass='hl'))
        return '\n\n<div data-ph="%s"></div>\n\n' % p.put('CODE', f'<pre><code class="hl">{code}</code></pre>')
    text = re.sub(r'```([A-Za-z0-9_+-]*)\n(.*?)```', fence, text, flags=re.S)

    # 2) 行内代码
    def icode(m):
        return '<span data-ph="%s"></span>' % p.put('ICODE', '<code>%s</code>' % ihtml.escape(m.group(1)))
    text = re.sub(r'(?<!`)`([^`\n]+)`(?!`)', icode, text)

    # 3) 数学
    def mathd(m):
        body = m.group(1).strip()
        return '\n\n<div data-ph="%s"></div>\n\n' % p.put('MATHD', body)
    text = re.sub(r'\$\$(.+?)\$\$', mathd, text, flags=re.S)
    text = re.sub(r'\\\[(.+?)\\\]', mathd, text, flags=re.S)

    def mathi(m):
        return '<span data-ph="%s"></span>' % p.put('MATHI', m.group(1).strip())
    text = re.sub(r'(?<![\\$])\$([^\$\n]+?)\$(?!\$)', mathi, text)
    text = re.sub(r'\\\((.+?)\\\)', mathi, text, flags=re.S)

    # 4) 标注框  ::: name ... :::
    def callout(m):
        name = m.group(1).strip().lower()
        inner = m.group(2).strip()
        label = CALLOUT_LABEL.get(name, '【提示】')
        inner = re.sub(r'^【[^】]{1,12}】\s*', '', inner)
        body = md.render(inner)
        cls = name if name in CALLOUT_LABEL else 'convention'
        return ('\n\n<div data-ph="%s"></div>\n\n'
                % p.put('CALLOUT',
                        f'<div class="callout callout-{cls}"><span class="label">{label}</span>{body}</div>'))
    text = re.sub(r'^:::[ \t]*([A-Za-z]+)[ \t]*\n(.*?)\n:::[ \t]*$', callout, text, flags=re.S | re.M)

    return text, p


def convert_headings(text):
    """## 标题 {#id}  ->  <h2 id="id">标题</h2>；独立成行的 {#id} -> 锚点；无锚点的自动生成 id。"""
    auto = [0]

    def repl(m):
        level = len(m.group(1))
        title = m.group(2).strip()
        hid = m.group(3)
        if not hid:
            auto[0] += 1
            hid = f'sec-{auto[0]}'
        return f'<h{level} id="{hid}">{title}</h{level}>'
    text = re.sub(r'^[ \t]*\{#([A-Za-z0-9_\-]+)\}[ \t]*$', r'<span id="\1"></span>', text, flags=re.M)
    return re.sub(r'^(#{1,6})[ \t]+(.+?)[ \t]*(?:\{#([A-Za-z0-9_\-]+)\})?[ \t]*$', repl, text, flags=re.M)


def restore_ph(html_text, p):
    def repl(m):
        key = m.group(1)
        val = p.store[key]
        if key.startswith('MATHD'):
            return f'<div class="math-display">\\[{ihtml.escape(val)}\\]</div>'
        if key.startswith('MATHI'):
            return f'<span class="math-inline">\\({ihtml.escape(val)}\\)</span>'
        return val
    pat = r'<(?:div|span|code) data-ph="([A-Z]+\d+)"></(?:div|span|code)>'
    for _ in range(6):          # 标注框内还可能嵌套公式占位符，需要多轮还原
        new = re.sub(pat, repl, html_text)
        if new == html_text:
            break
        html_text = new
    return html_text


def wrap_tables(h):
    return re.sub(r'(<table>.*?</table>)', r'<div class="table-wrap">\1</div>', h, flags=re.S)


def cap_html(s):
    """图注里的 $...$ 转成可渲染的行内公式，其余文本做 HTML 转义。"""
    out, pos = [], 0
    for m in re.finditer(r'(?<!\$)\$([^\$\n]+?)\$(?!\$)', s):
        out.append(ihtml.escape(s[pos:m.start()]))
        out.append('<span class="math-inline">\\(' + ihtml.escape(m.group(1)) + '\\)</span>')
        pos = m.end()
    out.append(ihtml.escape(s[pos:]))
    return ''.join(out)


def figures(h, p=None):
    """![说明](path) -> <figure><img><figcaption>"""
    def repl(m):
        src, alt = m.group(1), m.group(2)
        src = re.sub(r'^(\.\./)+assets/', '../assets/', src)
        if p is not None:
            alt = re.sub(r'%%([A-Z]+\d+)%%', lambda mm: p.store.get(mm.group(1), ''), alt)
        cap, srcnote = alt, ''
        m2 = re.search(r'(.*?)[（(]?\s*(课件[^）)]*)[）)]?\s*$', alt, flags=re.S)
        if m2 and m2.group(1).strip():
            cap = m2.group(1).strip()
            srcnote = m2.group(2).strip()
        plain_alt = re.sub(r'\$', '', alt)
        fig = f'<figure><img src="{src}" alt="{ihtml.escape(plain_alt)}" loading="lazy">'
        if cap or srcnote:
            fig += '<figcaption>' + cap_html(cap)
            if srcnote:
                fig += f'<span class="src">{ihtml.escape(srcnote)}</span>'
            fig += '</figcaption>'
        fig += '</figure>'
        return fig
    return re.sub(r'<p>\s*<img src="([^"]+)" alt="([^"]*)"[^>]*>\s*</p>', repl, h)


def add_heading_anchors(h):
    def repl(m):
        lvl, hid, inner = m.group(1), m.group(2), m.group(3)
        if 'class="anchor"' in inner:
            return m.group(0)
        return (f'<h{lvl} id="{hid}">{inner}'
                f'<a class="anchor" href="#{hid}" aria-label="链接">#</a></h{lvl}>')
    return re.sub(r'<h([2-4]) id="([^"]+)">(.*?)</h\1>', repl, h, flags=re.S)


def strip_html(h):
    t = re.sub(r'<script.*?</script>|<style.*?</style>', ' ', h, flags=re.S)
    t = re.sub(r'<[^>]+>', ' ', t)
    t = ihtml.unescape(t)
    return re.sub(r'\s+', ' ', t).strip()


# ---------------------------------------------------------------- 页面模板
def page(title, body, chapters, current=None, extra_head='', extra_js='', root='..'):
    toc = []
    for ch in chapters:
        open_attr = ' open' if ch['id'] == current else ''
        subs = ''.join(
            f'<a class="lv3" href="#{s["id"]}">{ihtml.escape(s["title"])}</a>'
            for s in ch['sections'] if ch['id'] == current)
        toc.append(
            f'<details{open_attr}><summary>{ch["num"]} {ihtml.escape(ch["title"])}</summary>'
            f'<a href="{root}/chapters/{ch["id"]}.html">本章首页</a>{subs}</details>')

    return f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{ihtml.escape(title)} · VCI 期末复习</title>
<link rel="stylesheet" href="{root}/assets/math/katex.min.css">
<link rel="stylesheet" href="{root}/assets/css/style.css">
{extra_head}
</head>
<body data-root="{root}">
<div class="topbar">
  <button id="sidebar-toggle" type="button">目录</button>
  <button type="button" data-search-open>搜索</button>
</div>
<div class="layout">
<nav class="sidebar">
  <div class="sidebar-head">
    <a class="sidebar-title" href="{root}/index.html">可视计算与交互概论 · 期末复习</a>
    <div class="sidebar-sub">第 18–26 讲 · 动画仿真 / 可视化 / 交互</div>
  </div>
  <div class="sidebar-tools">
    <a href="{root}/index.html">首页</a>
    <a href="{root}/checklist.html">知识清单</a>
    <button type="button" id="search-open">搜索 (Ctrl+K)</button>
  </div>
  <div class="toc">
    {''.join(toc)}
  </div>
</nav>
<main class="content">
  <div class="content-inner">
{body}
  </div>
</main>
</div>
<div class="search-panel" id="search-panel">
  <div class="search-box">
    <div class="search-input-row">
      <input id="search-input" type="search" placeholder="搜索全课程内容…" autocomplete="off">
    </div>
    <div class="search-hint" id="search-hint">输入关键词…</div>
    <div class="search-results" id="search-results"></div>
  </div>
</div>
<script src="{root}/assets/math/katex.min.js"></script>
<script src="{root}/assets/math/contrib/auto-render.min.js"></script>
<script src="{root}/assets/js/search-index.js"></script>
<script src="{root}/assets/js/app.js"></script>
{extra_js}
</body>
</html>
'''


def pager(chapters, current):
    i = next((k for k, c in enumerate(chapters) if c['id'] == current), None)
    if i is None:
        return ''
    parts = []
    if i > 0:
        p = chapters[i - 1]
        parts.append(f'<a class="prev" href="{p["id"]}.html">← 第 {p["num"]} 章 {ihtml.escape(p["title"])}</a>')
    if i < len(chapters) - 1:
        n = chapters[i + 1]
        parts.append(f'<a class="next" href="{n["id"]}.html">第 {n["num"]} 章 {ihtml.escape(n["title"])} →</a>')
    return f'<nav class="pager">{"".join(parts)}</nav>'


# ---------------------------------------------------------------- 主流程
def main():
    chapters_meta = json.load(open(os.path.join(DATA, 'chapters.json'), encoding='utf-8'))
    os.makedirs(OUT_CH, exist_ok=True)

    chapters = []
    for meta in chapters_meta:
        path = os.path.join(SRC, meta['id'] + '.md')
        if not os.path.exists(path):
            print('!! 缺少章节源文件：', path)
            continue
        raw = open(path, encoding='utf-8').read()
        text, p = protect(raw)
        text = convert_headings(text)
        body = md.render(text)
        body = restore_ph(body, p)
        body = wrap_tables(body)
        body = figures(body, p)
        body = add_heading_anchors(body)

        sections = []
        for m in re.finditer(r'<h([23]) id="([^"]+)">(.*?)</h\1>', body, flags=re.S):
            sections.append({'level': int(m.group(1)), 'id': m.group(2),
                             'title': strip_html(m.group(3)).replace('#', '').strip()})
        for m in re.finditer(r'<img src="([^"]+)"', body):
            if not os.path.exists(os.path.normpath(os.path.join(OUT_CH, m.group(1)))):
                print('!! 图片不存在：', meta['id'], m.group(1))
        chapters.append(dict(meta, sections=sections, html=body))

    # ---- 章节页
    for ch in chapters:
        title = f'第 {ch["num"]} 章 {ch["title"]}'
        body = f'{ch["html"]}\n{pager(chapters, ch["id"])}'
        out = page(title, body, chapters, current=ch['id'], root='..')
        open(os.path.join(OUT_CH, ch['id'] + '.html'), 'w', encoding='utf-8').write(out)

    # ---- 搜索索引
    entries = []
    for ch in chapters:
        parts = re.split(r'(<h[23] id="[^"]+">.*?</h[23]>)', ch['html'], flags=re.S)
        cur_title = ch['title']
        cur_id = ''
        buf = ''
        for part in parts:
            m = re.match(r'<h([23]) id="([^"]+)">(.*?)</h\1>', part, flags=re.S)
            if m:
                if buf.strip():
                    entries.append({'where': f'第 {ch["num"]} 章 {cur_title}',
                                    'url': f'chapters/{ch["id"]}.html' + (f'#{cur_id}' if cur_id else ''),
                                    'title': cur_title, 'text': strip_html(buf)})
                cur_title = strip_html(m.group(3)).replace('#', '').strip()
                cur_id = m.group(2)
                buf = ''
            else:
                buf += part
        if buf.strip():
            entries.append({'where': f'第 {ch["num"]} 章 {cur_title}',
                            'url': f'chapters/{ch["id"]}.html' + (f'#{cur_id}' if cur_id else ''),
                            'title': cur_title, 'text': strip_html(buf)})
    with open(os.path.join(REV, 'assets', 'js', 'search-index.js'), 'w', encoding='utf-8') as f:
        f.write('window.VCI_SEARCH = ' + json.dumps(entries, ensure_ascii=False) + ';\n')

    # ---- 知识点数据库
    kps = []
    for f in sorted(glob.glob(os.path.join(DATA, 'kp', '*.json'))):
        try:
            arr = json.load(open(f, encoding='utf-8'))
        except Exception as e:
            print('!! kp 解析失败', f, e)
            continue
        if isinstance(arr, dict):
            arr = arr.get('items', [])
        kps.extend(arr)
    kps.sort(key=lambda k: (k.get('chapter', ''), k.get('id', '')))
    json.dump(kps, open(os.path.join(DATA, 'knowledge.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)

    chmap = {c['id']: c for c in chapters}
    problems = []
    seen = set()
    for k in kps:
        kid = k.get('id')
        if kid in seen:
            problems.append(f'重复的知识点 ID：{kid}')
        seen.add(kid)
        c = chmap.get(k.get('chapter'))
        if not c:
            problems.append(f'{kid}: chapter 不存在（{k.get("chapter")}）')
            continue
        if f'id="{k.get("anchor") or kid}"' not in c['html']:
            problems.append(f'{kid}: 讲义中找不到锚点 #{k.get("anchor") or kid}（章节 {k.get("chapter")}）')
    for p_ in problems:
        print('!!', p_)

    lv_count = write_checklist(chapters, kps)
    n_img = write_index(chapters, kps, lv_count)
    print(f'章节 {len(chapters)} 个，知识点 {len(kps)} 个，搜索条目 {len(entries)} 条，图片 {n_img} 张')
    if problems:
        print(f'!! 共 {len(problems)} 个问题需要修复')
    return problems


def write_checklist(chapters, kps):
    lv_count = {lv: sum(1 for k in kps if k.get('level') == lv) for lv in 'SABC'}
    ch_json = [{'id': c['id'], 'num': c['num'], 'title': c['title'],
                'file': f'chapters/{c["id"]}.html'} for c in chapters]

    ch_rows = ''.join(
        f'<div class="stat"><div class="v" id="ck-ch-{c["id"]}">0 / 0</div>'
        f'<div class="k">第 {c["num"]} 章 {ihtml.escape(c["title"])}</div>'
        f'<div class="ck-bar" style="margin-top:.35rem"><i id="ck-ch-{c["id"]}-bar"></i></div></div>'
        for c in chapters)

    ck_body = f'''
<h1>知识清单</h1>
<p>按章节与主题列出全部知识点。勾选状态保存在本机浏览器中，刷新不会丢失；
建议每天结束时用「导出进度」存一份 JSON 作为备份。</p>

<div class="ck-toolbar">
  <input type="search" id="ck-q" placeholder="搜索知识点…">
  <label><input type="checkbox" data-level="S"> <span class="badge badge-S">S</span></label>
  <label><input type="checkbox" data-level="A"> <span class="badge badge-A">A</span></label>
  <label><input type="checkbox" data-level="B"> <span class="badge badge-B">B</span></label>
  <label><input type="checkbox" data-level="C"> <span class="badge badge-C">C</span></label>
  <select id="ck-mastery">
    <option value="">全部掌握要求</option>
    <option>了解</option><option>理解</option><option>记忆</option><option>辨析</option>
    <option>计算</option><option>推导</option><option>实现</option>
  </select>
  <label><input type="checkbox" id="ck-undone"> 只看未完成</label>
  <button type="button" id="ck-expand" data-state="open">全部折叠</button>
  <button type="button" id="ck-reset">重置筛选</button>
  <button type="button" id="ck-export">导出进度</button>
  <button type="button" id="ck-import">导入进度</button>
  <input type="file" id="ck-file" accept="application/json" hidden>
  <button type="button" id="ck-clear">清空记录</button>
</div>

<div class="ck-progress">
  <div class="ck-bar"><i id="ck-total-bar"></i></div>
  <p class="ck-summary">全课程已完成 <b id="ck-total-text">0 / 0</b> 个知识点
    （共 {len(kps)} 个：S {lv_count["S"]} / A {lv_count["A"]} / B {lv_count["B"]} / C {lv_count["C"]}）</p>
</div>

<div class="stat-row">
  <div class="stat"><div class="v" id="ck-lv-S">0 / 0</div><div class="k">S 级（核心重点）</div>
    <div class="ck-bar" style="margin-top:.35rem"><i id="ck-lv-S-bar"></i></div></div>
  <div class="stat"><div class="v" id="ck-lv-A">0 / 0</div><div class="k">A 级（重要知识）</div>
    <div class="ck-bar" style="margin-top:.35rem"><i id="ck-lv-A-bar"></i></div></div>
</div>

<h2>各章进度</h2>
<div class="stat-row">{ch_rows}</div>

<h2>知识点</h2>
<div id="ck-root"></div>
'''
    ck_html = page('知识清单', ck_body, chapters, current=None, root='.',
                   extra_js='<script src="assets/js/checklist-data.js"></script>\n'
                            '<script src="assets/js/checklist.js"></script>')
    open(os.path.join(REV, 'checklist.html'), 'w', encoding='utf-8').write(ck_html)

    with open(os.path.join(REV, 'assets', 'js', 'checklist-data.js'), 'w', encoding='utf-8') as f:
        f.write('window.VCI_CHAPTERS = ' + json.dumps(ch_json, ensure_ascii=False) + ';\n')
        f.write('window.VCI_KP = ' + json.dumps(kps, ensure_ascii=False) + ';\n')
    return lv_count


def write_index(chapters, kps, lv_count):
    items = ''.join(
        f'<li><a href="chapters/{c["id"]}.html"><span class="num">{c["num"]}</span>'
        f'{ihtml.escape(c["title"])}</a>'
        f'<span class="desc">{ihtml.escape(c["blurb"])}</span></li>' for c in chapters)
    n_img = len(glob.glob(os.path.join(REV, 'assets', 'images', '*.png')))
    home = f'''
<h1>可视计算与交互概论 · 期末复习讲义</h1>
<p>覆盖第 18–26 讲：<strong>动画与物理仿真</strong>、<strong>可视化</strong>、<strong>人机交互</strong>。
本讲义按"先建立问题、再给方法"的顺序重构，不依赖课堂讲稿，可独立阅读。</p>

<div class="stat-row">
  <div class="stat"><div class="v">{len(chapters)}</div><div class="k">章</div></div>
  <div class="stat"><div class="v">{len(kps)}</div><div class="k">知识点</div></div>
  <div class="stat"><div class="v">{n_img}</div><div class="k">课件插图</div></div>
  <div class="stat"><div class="v">{lv_count["S"]}+{lv_count["A"]}</div><div class="k">S / A 级知识点</div></div>
</div>

<p><a href="checklist.html"><strong>→ 打开知识清单（复习进度管理）</strong></a></p>

<h2>使用方式</h2>
<ol>
  <li>直接双击本文件即可离线使用，数学公式与图片全部本地化，不需要联网。</li>
  <li>左侧目录可折叠；<code>Ctrl+K</code> 或点「搜索」可全文检索。</li>
  <li>点击任意插图可放大查看。</li>
  <li>四天复习建议：先通读第 1–4 章（仿真）与第 7–9 章（可视化），再按知识清单的 S → A → B 顺序逐项勾掉。</li>
  <li>需要打印时直接用浏览器打印（Ctrl+P），已配置打印样式。</li>
</ol>

<h2>目录</h2>
<ul class="home-list">{items}</ul>

<h2>关于考试范围</h2>
<p>本讲义覆盖第 18 讲之后的全部课件与课堂讲稿。第 1–17 讲（几何、渲染等）不在期末范围内。
课件中 <code>25-1 Interaction Pointing Devices</code> 的 8 张隐藏页（含一张课程 Quiz）已一并纳入。
<strong>本课程未提供往年试卷</strong>，因此知识清单中的"考查"一栏只给出基于课件、讲稿与作业的<em>可能考法</em>，
不代表真实考频。</p>
'''
    open(os.path.join(REV, 'index.html'), 'w', encoding='utf-8').write(
        page('首页', home, chapters, current=None, root='.'))
    return n_img


if __name__ == '__main__':
    sys.exit(1 if main() else 0)
