"""流水线自检：不依赖 source/ 目录，直接验证 build.py 的各转换环节。"""
import os, sys, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build

SAMPLE = r'''# 第 99 章 冒烟测试

## 一、隐式欧拉 {#smoke-implicit}

行内公式 $x_{n+1}=x_n+h\,v_{n+1}$ 与 $k$ 的关系。

$$
\mathbf{M}\ddot{\mathbf{x}} = \mathbf{f}(\mathbf{x})
$$

::: teacher
这里老师明确强调：隐式欧拉等价于能量最小化。
:::

::: pitfall
不要把显式和隐式的稳定性条件搞反。
:::

### 1.1 子节标题

| 方法 | 稳定性 | 代价 |
|------|--------|------|
| 显式 | 条件稳定 | 每步一次力计算 |
| 隐式 | 无条件稳定 | 需解线性系统 |

![弹簧质点系统示意图（课件 18-simulation p.22）](../assets/images/smoke.png)

```python
def step(x, v, h):
    v = v + h * f(x) / m
    x = x + h * v
    return x, v
```

行内代码 `depth[x][y]` 与链接 [知识清单](../checklist.html)。
'''

text, p = build.protect(SAMPLE)
text = build.convert_headings(text)
body = build.md.render(text)
body = build.restore_ph(body, p)
body = build.wrap_tables(body)
body = build.figures(body)
body = build.add_heading_anchors(body)

print(body)
print('=' * 30)
checks = {
    'h2 带 id': 'id="smoke-implicit"' in body,
    '锚点链接': 'class="anchor"' in body,
    '行内公式': 'class="math-inline"' in body,
    '独立公式': 'class="math-display"' in body,
    '教师强调框': 'callout-teacher' in body,
    '易错点框': 'callout-pitfall' in body,
    '表格包裹': 'table-wrap' in body,
    '图片 figure': '<figure>' in body and 'smoke.png' in body,
    '图注来源': 'class="src"' in body,
    '代码高亮': 'class="hl"' in body,
    '行内代码': '<code>depth[x][y]</code>' in body,
    '无残留占位符': not re.search(r'data-ph=', body),
    '无残留 @@': '@@' not in body,
}
for k, v in checks.items():
    print(('OK  ' if v else 'FAIL'), k)
sys.exit(0 if all(checks.values()) else 1)
