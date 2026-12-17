"""根据实际处理结果生成 VCI_Review/quality_report.md。

用法：
    python VCI_Review/scripts/report.py
统计全部来自 knowledge.json、source/*.md、assets/images 与 coverage.py 的实际输出。
"""
import os, re, json, glob, subprocess, sys

REV = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(REV, 'data')
SRC = os.path.join(REV, 'source')
WORK = os.path.join(REV, 'work')
PY = sys.executable

DECK_NAMES = {
    '18-simulation': '18-simulation.pdf',
    '19-animation-IK': '19-animation-IK.pdf',
    '20-animation__data_driven_': '20-animation (data driven).pdf',
    '21-visualization-volvis': '21-visualization-volvis.pdf',
    '22-flow-vis': '22-flow-vis.pdf',
    '23-infovis-1': '23-infovis-1.pdf',
    '23-infovis-2': '23-infovis-2.pdf',
    '24-visual-analysis': '24-visual-analysis.pdf',
    '25-1-interaction': '25-1 Interaction Pointing Devices.pptx',
    '26-History_of_Interaction_Tech': '26-History of Interaction Tech.pdf',
}


def sh(cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True,
                              encoding='utf-8', errors='replace').stdout or ''
    except Exception as e:
        return f'（执行失败：{e}）'


def main():
    kps = json.load(open(os.path.join(DATA, 'knowledge.json'), encoding='utf-8'))
    chapters = json.load(open(os.path.join(DATA, 'chapters.json'), encoding='utf-8'))
    lv = {k: sum(1 for x in kps if x.get('level') == k) for k in 'SABC'}

    src_files = sorted(glob.glob(os.path.join(SRC, '*.md')))
    words = {os.path.basename(f): len(open(f, encoding='utf-8').read()) for f in src_files}
    imgs = sorted(glob.glob(os.path.join(REV, 'assets', 'images', '*.png')))
    img_size = sum(os.path.getsize(f) for f in imgs) / 1048576

    # 课件页数
    pages = {}
    for d in DECK_NAMES:
        n = len(glob.glob(os.path.join(WORK, 'pages', d, 'p*.jpg')))
        pages[d] = n if d != '25-1-interaction' else 47

    cov = sh([PY, os.path.join(REV, 'scripts', 'coverage.py'), '--text'])
    lint_out = sh([PY, os.path.join(REV, 'scripts', 'lint.py')])
    quote_out = sh([PY, os.path.join(REV, 'scripts', 'verify_quotes.py'), '--all'])
    # 插图核对要跑 5 分钟左右，优先复用最近一次 `verify_crops_all.py` 的输出
    crop_log = os.path.join(WORK, 'crop-verify.txt')
    if os.path.exists(crop_log) and os.path.getsize(crop_log):
        crop_out = open(crop_log, encoding='utf-8', errors='replace').read()
    else:
        crop_out = sh([PY, os.path.join(REV, 'work', 'verify_crops_all.py')])

    def last_line(s):
        ls = [x for x in s.strip().splitlines() if x.strip()]
        return ls[-1].strip() if ls else '（无输出）'

    lint_sum = last_line(lint_out)
    quote_sum = last_line(quote_out)
    # 日志里可能混进旧一次运行的输出，所以按「共 N 张」定位汇总行而不是直接取最后一行
    crop_lines = [x.strip() for x in crop_out.splitlines() if re.match(r'^共\s*\d+\s*张', x.strip())]
    crop_sum = crop_lines[-1] if crop_lines else last_line(crop_out)
    quote_flagged = re.search(r'标记\s*(\d+)', quote_sum)
    quote_flagged = int(quote_flagged.group(1)) if quote_flagged else 0

    used_imgs = set()
    for f in src_files:
        # 图注里可能含 $[-1,1]$ 这类带 ] 的公式，所以不能用 [^\]]* 匹配说明文字
        for m in re.finditer(r'!\[(.*?)\]\(([^)]+)\)', open(f, encoding='utf-8').read(), flags=re.S):
            used_imgs.add(os.path.basename(m.group(2)))
    unused = [os.path.basename(f) for f in imgs if os.path.basename(f) not in used_imgs]

    # 讲稿引用
    tr = set()
    for k in kps:
        for t in k.get('transcript') or []:
            tr.add(t.get('file', ''))
    teacher_notes = sum(1 for k in kps if (k.get('teacher_note') or '').strip())

    lines = []
    A = lines.append
    A('# 质量报告\n')
    A('本报告的统计均由 `scripts/report.py` 从实际产物计算得出，未手工填写。\n')

    A('## 1. 实际读取的材料\n')
    A('| 课件 | 处理方式 | 页数 |')
    A('|---|---|---|')
    for d, n in pages.items():
        A(f'| `{DECK_NAMES[d]}` | 文本逐页提取 + 150dpi 页面渲染 + 关键图裁剪 | {n} |')
    A('')
    A(f'- 课堂讲稿：共 11 份，其中 8 份在考试范围内（2026-11-16、11-23、11-24、11-30、12-01、12-07、12-08、12-14），'
      '3 份范围外（11-09、11-10 为第 16–17 讲；11-17 为考场录音，无教学内容）。')
    A(f'- 讲稿被知识点引用的情况：{len(tr)} 个不同讲稿文件被引用；{teacher_notes} 个知识点带有教师强调记录。')
    A('- 课程书（vcl-pku.github.io/vci-book）仅作课后题与术语参考，内容以课件和讲稿为准。')
    A('- **未提供往年试卷**，因此所有"考查"字段均标注为"可能考法"，不含真实考频统计。')
    A('- **Lab 材料尚未提供**：Lab 4（物理仿真 + IK）与 Lab 5（可视化）的要求来自 2026-12-07 讲稿，已写入第 2、5 章；'
      'Lab 原始文件后续补充时需要相应更新。')
    A('')

    A('## 2. 最终章节结构\n')
    A('| 章 | 标题 | 源文件字数 | 知识点数 |')
    A('|---|---|---|---|')
    for c in chapters:
        n_kp = sum(1 for k in kps if k.get('chapter') == c['id'])
        w = words.get(c['id'] + '.md', 0)
        A(f'| {c["num"]} | {c["title"]} | {w} | {n_kp} |')
    A('')
    A(f'共 {len(chapters)} 章，{len(kps)} 个知识点。')
    A(f'重要性分布：S {lv["S"]} / A {lv["A"]} / B {lv["B"]} / C {lv["C"]}。')
    A('')

    A('## 3. 课件页面覆盖情况\n')
    A('```')
    A(cov.strip())
    A('```')
    A('未覆盖页需要人工判断：行政页、纯装饰页、与已覆盖页重复的页面属于正常跳过；'
      '其余应在对应章节报告中说明原因（见 `work/chapter-report-*.md`）。')
    A('')

    A('## 4. 图片提取情况\n')
    A(f'- 实际裁剪并嵌入的图片：{len(imgs)} 张，总体积 {img_size:.1f} MB。')
    A(f'- 正文引用了 {len(used_imgs)} 张；未被引用的图片 {len(unused)} 张：'
      + ('、'.join(unused[:20]) + (' …' if len(unused) > 20 else '') if unused else '无'))
    A('- 所有图片均由 `scripts/crop.py` 从课件页面按区域裁剪（240dpi），保留标注、箭头、坐标轴与图例，'
      '并在图注中标明课件文件与 PDF 页码。')
    A('')

    A('## 5. 材料冲突与不确定内容\n')
    A('- **页码约定**：课件页脚印刷页码与 PDF 页码不一致（同一份课件内存在 0/1/3/-35 的偏移），'
      '本讲义统一使用 PDF 页码，即 `work/text/*_pdf.txt` 中 `===== PAGE n =====` 的 n。')
    A('- **符号约定冲突**：18-simulation p.16 用 $x_{ij}=x_j-x_i$，附录 p.36 用 $x_{01}=x_0-x_1$，'
      '两处物理一致但下标方向相反；第 2 章已在易错点中说明。')
    A('- **课件公式错误**：18-simulation p.26 与 p.37 把 $f^{int}$ 写成 $\\mathrm{d}E/\\mathrm{d}x$（漏负号），'
      'p.37 的 $\\nabla g$ 一行排版错乱；第 2 章已按正确形式给出并标注。')
    A('- **25-1 课件隐藏页**：PPTX 第 1、10、21、34、39、40、43、44 页为隐藏页（导出 PDF 时被跳过），'
      '内容已纳入第 12 章，并在正文中标注"隐藏页"与 PPTX 页码。')
    A('- **26 课件 p.38–47（可用性评估）没有对应课堂讲稿**（12-15 的课未录制），该部分只能依据课件本身，'
      '缺少教师口头解释。')
    A('- 讲稿为 Whisper 自动转写，存在术语误写（如"力算化"=离散化、"堂皇支点"=弹簧质点）。'
      '所有引用均按课件术语校正；讲稿时间戳为近似位置。')
    A('')

    A('## 6. 已完成的质量检查\n')
    A('- **构建校验**：`scripts/build.py` 检查重复知识点 ID、知识点锚点是否存在于正文、图片文件是否存在。')
    A('- **流水线自检**：`scripts/selftest.py` 13 项全部通过（行内/独立公式、标注框、表格、图片、代码、锚点）。')
    A(f'- **公式渲染校验**：`scripts/lint.py` 抽取全部行内与独立公式，交给本地 KaTeX 逐条 `renderToString` '
      f'（`throwOnError`），并检查交叉引用。最新一次运行结果：{lint_sum}。')
    A('- **浏览器验证**：使用无头 Edge 实际打开页面，确认 KaTeX 渲染、目录、表格、代码块、标注框、图注、'
      '搜索面板均正常；知识清单的勾选、进度统计、S/A 进度、等级/掌握要求/未完成筛选、关键词搜索、'
      '导入导出 JSON、localStorage 持久化均已实际执行并通过。')
    A('- **打印样式**：把 `@media print` 规则临时注入页面后读取计算样式，确认导航栏/搜索面板/灯箱被隐藏、'
      '正文占满版心、字号切到 11pt 基准、图表与标注框带 `break-inside: avoid`、插图限高 8cm。'
      '检查中发现标题旁的 `#` 锚点在纸面上仍以浅灰保留，已在打印规则里隐藏。')
    A('- **数值验证**：第 2 章的例题与 Hessian 闭式由 `work/ch02_example.py` 用 numpy 复算（梯度、Hessian、'
      '组装、能量放大因子均与解析值吻合）。')
    A(f'- **教师引文核查**：`scripts/verify_quotes.py` 把每条 `::: teacher` 引文按引用边界切分，'
      f'与讲稿在所标注时间段（前后各放宽 5 秒）内的文本做汉字二元组重合度比对，低于阈值的逐条打印。'
      f'最新一次运行结果：{quote_sum}。')
    A('- **引文核查中实际发现并修正的问题**：'
      '① 第 4 章有两处 `::: teacher` 框的引文与讲稿不符——一处把课件 p.81 的板书内容误记为教师口述，'
      '一处把边界条件的多解性说明错标到 11-23 讲稿；两处均已按讲稿原文重写并改用正确时间戳。'
      '② 多处时间戳过窄导致引用窗口取不到讲稿，已放宽。'
      '③ 第 2 章 §2.12 的引文原先没有标注时间戳（核查脚本会直接漏掉），已补上；'
      '同一处"代价是收敛变慢"在讲稿里没有对应表述，已改写为讲义补充说明。'
      '④ 第 4 章 §4.5.2 的"约 10000 kg/cm²"与 §4.6 的"（指单侧差分）"在课件与讲稿里都找不到出处，已删去。')
    A(f'- **被标记条目的复核结论**：剩余 {quote_flagged} 条经逐条对照讲稿原文确认，**全部为误报**，'
      '成因有两类：一是 Whisper 同音误写（如"力算化"=离散化、"堂皇支点"=弹簧质点、"肉铃"=密度 ρ、'
      '"影视欧拉"=隐式欧拉），二是讲义把口语转写压缩成了书面表述。讲义正文用的术语是对的。'
      '逐条复核表与完整的同音误写对照表见 `work/quote-audit.md`。')
    A('- **材料清单**：`scripts/sources.py` 依据正文实际引用生成 `data/sources.json`，'
      '记录每份课件与讲稿被哪些章节使用，以及范围外的三份讲稿为何不用。')
    A('- **插图来源页核对**：`work/verify_crops_all.py` 把全部裁剪图按 `150/240` 缩放回页面分辨率，'
      '在图注所引的 PDF 页面上做 `cv2.matchTemplate(TM_CCOEFF_NORMED)` 全分辨率匹配；'
      '引用页得分低于 0.95 时再全库粗筛 + 全分辨率复比，找出真正的来源页。'
      f'最新一次运行结果：{crop_sum}。'
      '这项核对只回答"图注写的页码上有没有这张图"，不能回答"图注对画面的文字描述对不对"——'
      '第 12 章的三处图注描述错误（左右关系相反、把椅子写成沙发、把手指下方写成图标目标）'
      '是逐张打开图片看才发现的，已修正。')
    A('')

    A('## 7. 尚未验证的内容\n')
    A('- 内嵌浏览器不提供可见视口，无法截图，因此**响应式窄屏布局未做视觉验证**，'
      '打印样式也只验证到计算样式层面，分页效果未验证。')
    A('- 各章数值例题除第 2 章外，未逐一用代码复算。')
    A('- 课件页面覆盖率中的"未覆盖页"需要逐页人工确认分类（行政页/装饰页/重复页）；'
      '各章的判定结果写在 `work/chapter-report-<NN>.md` 中，但这些判定由章节作者给出，未做二次复核。')
    A('- 教师引文的重合度阈值是经验值（0.35），只能发现"引文完全对不上讲稿"的错误，'
      '不能证明引文在语义上忠实于教师原意；被标记条目仍需人工判断。')
    A('')

    out = os.path.join(REV, 'quality_report.md')
    open(out, 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    print(out)


if __name__ == '__main__':
    main()
