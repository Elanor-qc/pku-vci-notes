# VCI 期末复习资料（第 18–26 讲）

北京大学《可视计算与交互概论》期末复习用的自包含讲义与知识清单。
覆盖范围：动画与物理仿真 → 可视化 → 人机交互，即课件 `18-simulation` 至 `26-History of Interaction Tech`
及其对应课堂讲稿。第 1–17 讲不在范围内。

## 怎么用

1. 双击 `index.html`（推荐 Edge / Chrome）。不需要联网、不需要本地服务器：
   公式（KaTeX）、图片、搜索索引、脚本全部本地化。
2. `checklist.html` 是四天复习的进度管理工具：
   - 按章节与主题列出全部知识点，可勾选完成状态；
   - 可按重要性（S/A/B/C）、掌握要求、是否完成、关键词筛选；
   - 显示全课程、各章、S 级与 A 级的完成进度；
   - 勾选状态保存在浏览器本地存储中，刷新不丢失；
   - 「导出进度 / 导入进度」可把进度存成 JSON 作为备份或换机迁移；
   - 每个知识点的「查看讲义」可直接跳到正文对应位置。
3. 讲义页面：左侧目录可折叠，`Ctrl+K` 全文搜索，点击插图可放大，页末有上一章/下一章。
4. 打印：直接 `Ctrl+P`，已配置打印样式（隐藏导航、避免图片与公式被不合理分页）。

## 目录结构

```
VCI_Review/
├── index.html            讲义入口
├── checklist.html        交互式知识清单
├── chapters/             各章 HTML（构建产物）
├── source/               各章 Markdown 源文件（唯一需要手改的地方）
├── data/
│   ├── chapters.json     章节顺序与标题
│   ├── kp/NN.json        每章知识点数据库（id/等级/掌握要求/来源/锚点）
│   └── knowledge.json    合并后的知识点总库（构建产物）
├── assets/
│   ├── images/           从课件裁剪的插图
│   ├── css/ js/ math/    样式、脚本、KaTeX（本地化）
├── scripts/
│   ├── build.py          source/*.md + data/kp/*.json -> 全部 HTML
│   ├── lint.py           公式 KaTeX 校验、占位符/图片/交叉引用检查
│   ├── coverage.py       课件页码覆盖率统计
│   ├── verify_quotes.py  教师引文与讲稿原文的重合度核查
│   ├── report.py         生成 quality_report.md
│   ├── crop.py           从课件页面裁剪插图
│   ├── optimize_images.py 压缩插图体积
│   ├── extract.py render_pages.py  课件文本提取与页面渲染
│   └── selftest.py selftest_page.py  流水线自检
├── work/                 中间产物（课件文本、页面渲染、章节报告、进度记录）
│   ├── chapter-report-NN.md  各章的覆盖判定与材料冲突记录
│   ├── quote-audit.md        教师引文核查的逐条复核表
│   └── verify_crops_all.py   裁剪图与图注来源页的模板匹配核对
├── AUTHORING.md          写作规范（章节作者与后续维护者必读）
├── quality_report.md     质量报告
└── README.md
```

## 修改与重建

讲义正文只改 `source/*.md`，知识点只改 `data/kp/*.json`，然后：

```bash
python VCI_Review/scripts/build.py     # 重新生成 chapters/、index.html、checklist.html、搜索索引
python VCI_Review/scripts/lint.py      # 静态检查（公式、占位符、图片、交叉引用）
python VCI_Review/scripts/coverage.py  # 课件页面覆盖率
python VCI_Review/scripts/verify_quotes.py            # 教师引文 vs 讲稿原文
python VCI_Review/work/verify_crops_all.py            # 裁剪图 vs 图注里的课件页码
python VCI_Review/scripts/report.py    # 重新生成 quality_report.md
```

知识点 ID 与正文锚点保持稳定，因此重新构建不会影响学生已有的勾选进度
（进度按知识点 ID 存储；新增知识点不影响旧进度，删除知识点会在导入/加载时自动忽略）。

依赖：Python 3 + `markdown-it-py`、`pygments`、`pillow`、`pymupdf`（仅重新裁图时需要）、`numpy`（仅复算例题时需要），
以及 Node.js（`lint.py` 用它调用 KaTeX 校验公式）。仓库内已带 `work/venv` 虚拟环境可直接使用：

```bash
VCI_Review/work/venv/Scripts/python.exe VCI_Review/scripts/build.py
```

## 后续补充材料时怎么办

- **老师公布考试重点**：在 `data/kp/NN.json` 里调整对应知识点的 `level`、`level_basis`，
  必要时在正文补一句 `::: teacher`，然后重新构建。知识点 ID 不要改。
- **补充 Lab 材料**：把 Lab 说明放进工作目录后，在相关章节（第 2、5 章已有 Lab 4 的实现要点）
  增加实现逻辑与伪代码，并在 `data/kp/*.json` 里新增知识点。
- **新增课件页**：先跑 `scripts/extract.py` 与 `scripts/render_pages.py` 提取文本和页面图，
  再按 `AUTHORING.md` 的规范补充正文与插图，最后跑 `coverage.py` 确认覆盖。

## 已知限制

- 本课程没有提供往年试卷，知识清单里的「考查」一栏是基于课件、讲稿、Lab 与课程小测的**可能考法**，
  不是真实考频统计。
- 课件 `25-1 Interaction Pointing Devices` 的 8 张隐藏页已纳入第 12 章，并标注「隐藏页」。
- 课件 `26-History of Interaction Tech` 第 38–47 页（可用性评估）没有对应课堂讲稿，只能依据课件本身。
- 讲稿为自动转写，存在术语误写；正文一律按课件术语校正，引文时间戳为近似位置。
- `scripts/optimize_images.py` 是**有损**的（限宽 1400 + 256 色量化），会改变图片像素，
  跑完之后 `work/verify_crops_all.py` 的模板匹配得分不再可信，需要重新核对。
  目前 274 张图共 129.6 MB，本地离线使用没有压力，默认不跑。
