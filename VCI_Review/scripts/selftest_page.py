"""页面外壳自检：生成一个临时页面，用于在浏览器中验证 KaTeX、目录、搜索、图片放大。

用法：
    python VCI_Review/scripts/selftest_page.py
生成：VCI_Review/work/selftest/page.html（用完可删）
"""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build

OUT = os.path.join(build.REV, 'work', 'selftest')
os.makedirs(OUT, exist_ok=True)

MD = r'''# 第 98 章 外壳测试

## 一、公式渲染 {#t-math}

行内：$x_{n+1}=x_n+h\,v_{n+1}$，以及 $\mathbf{A}\mathbf{x}=\mathbf{b}$。

$$
\frac{\partial \mathbf{u}}{\partial t}+(\mathbf{u}\cdot\nabla)\mathbf{u}=-\frac{1}{\rho}\nabla p+\nu\nabla^2\mathbf{u}+\mathbf{f}
$$

## 二、表格与代码 {#t-table}

| 方法 | 稳定性 |
|------|--------|
| 显式欧拉 | 条件稳定 |
| 隐式欧拉 | 无条件稳定 |

```python
if z < depth[x][y]:
    depth[x][y] = z
```

::: teacher
老师强调：深度比较方向取决于深度约定。
:::

## 三、图片 {#t-fig}

![弹簧质点系统示意图（课件 18-simulation p.22）](../../assets/images/ch02-particle-system.png)
'''

text, p = build.protect(MD)
text = build.convert_headings(text)
body = build.md.render(text)
body = build.restore_ph(body, p)
body = build.wrap_tables(body)
body = build.figures(body)
body = build.add_heading_anchors(body)

sections = [{'level': 2, 'id': m.group(1), 'title': build.strip_html(m.group(2)).replace('#', '').strip()}
            for m in __import__('re').finditer(r'<h2 id="([^"]+)">(.*?)</h2>', body, flags=__import__('re').S)]
chapters = [
    {'num': '98', 'id': 'selftest-a', 'title': '外壳测试', 'sections': sections, 'html': body},
    {'num': '99', 'id': 'selftest-b', 'title': '第二章占位', 'sections': [], 'html': ''},
]
open(os.path.join(OUT, 'page.html'), 'w', encoding='utf-8').write(
    build.page('外壳测试', body + build.pager(chapters, 'selftest-a'), chapters, current='selftest-a', root='../..'))

entries = [{'where': '第 98 章 外壳测试', 'url': 'work/selftest/page.html#t-math',
            'title': '公式渲染', 'text': '行内公式与纳维-斯托克斯方程 深度缓冲 隐式欧拉 无条件稳定'}]
open(os.path.join(build.REV, 'assets', 'js', 'search-index.js'), 'w', encoding='utf-8').write(
    'window.VCI_SEARCH = ' + json.dumps(entries, ensure_ascii=False) + ';\n')

print(os.path.join(OUT, 'page.html'))
