# 质量报告

本报告的统计均由 `scripts/report.py` 从实际产物计算得出，未手工填写。

## 1. 实际读取的材料

| 课件 | 处理方式 | 页数 |
|---|---|---|
| `18-simulation.pdf` | 文本逐页提取 + 150dpi 页面渲染 + 关键图裁剪 | 107 |
| `19-animation-IK.pdf` | 文本逐页提取 + 150dpi 页面渲染 + 关键图裁剪 | 43 |
| `20-animation (data driven).pdf` | 文本逐页提取 + 150dpi 页面渲染 + 关键图裁剪 | 69 |
| `21-visualization-volvis.pdf` | 文本逐页提取 + 150dpi 页面渲染 + 关键图裁剪 | 65 |
| `22-flow-vis.pdf` | 文本逐页提取 + 150dpi 页面渲染 + 关键图裁剪 | 53 |
| `23-infovis-1.pdf` | 文本逐页提取 + 150dpi 页面渲染 + 关键图裁剪 | 76 |
| `23-infovis-2.pdf` | 文本逐页提取 + 150dpi 页面渲染 + 关键图裁剪 | 32 |
| `24-visual-analysis.pdf` | 文本逐页提取 + 150dpi 页面渲染 + 关键图裁剪 | 23 |
| `25-1 Interaction Pointing Devices.pptx` | 文本逐页提取 + 150dpi 页面渲染 + 关键图裁剪 | 47 |
| `26-History of Interaction Tech.pdf` | 文本逐页提取 + 150dpi 页面渲染 + 关键图裁剪 | 48 |

- 课堂讲稿：共 11 份，其中 8 份在考试范围内（2026-11-16、11-23、11-24、11-30、12-01、12-07、12-08、12-14），3 份范围外（11-09、11-10 为第 16–17 讲；11-17 为考场录音，无教学内容）。
- 讲稿被知识点引用的情况：8 个不同讲稿文件被引用；238 个知识点带有教师强调记录。
- 课程书（vcl-pku.github.io/vci-book）仅作课后题与术语参考，内容以课件和讲稿为准。
- **未提供往年试卷**，因此所有"考查"字段均标注为"可能考法"，不含真实考频统计。
- **Lab 材料尚未提供**：Lab 4（物理仿真 + IK）与 Lab 5（可视化）的要求来自 2026-12-07 讲稿，已写入第 2、5 章；Lab 原始文件后续补充时需要相应更新。

## 2. 最终章节结构

| 章 | 标题 | 源文件字数 | 知识点数 |
|---|---|---|---|
| 01 | 动画与物理仿真总览 | 10550 | 20 |
| 02 | 弹簧质点系统与时间积分 | 30920 | 23 |
| 03 | 连续介质力学与有限元方法简介 | 8020 | 13 |
| 04 | 流体仿真 | 35568 | 35 |
| 05 | 骨骼动画与反向运动学 | 36297 | 22 |
| 06 | 数据驱动的角色动画 | 25118 | 22 |
| 07 | 可视化基础与数据类型 | 14589 | 19 |
| 08 | 体渲染 | 22074 | 23 |
| 09 | 流场可视化 | 23908 | 22 |
| 10 | 信息可视化 | 47621 | 30 |
| 11 | 可视分析 | 22778 | 22 |
| 12 | 交互技术与指点设备 | 33242 | 22 |
| 13 | 交互技术史与可用性评估 | 32864 | 25 |

共 13 章，298 个知识点。
重要性分布：S 68 / A 141 / B 70 / C 19。

## 3. 课件页面覆盖情况

```
课件                                    页数    已覆盖    未覆盖
18-simulation                        107     97     10
      p.1    Physics Simulation 1
      p.10   Some Basics… 10
      p.38   Fluid Simulation 39
      p.39   Fluid Qu et al. SIGGRAPH 2019 Macklin et al. SIGGRAPH 2013 Huang et al. SIGGRAPH Asia 2021
      p.51   A More Physical Way Discretize the space into Grid, solve NS equation on it Online Demo: h
      p.88   Summary • Navier-Stokes Equation • Lagrangian and Eulerian perspective • Eulerian method w
      p.97   Resources 100 Bridson et al. 2015. Fluid Simulation For Computer Graphics (The second edit
      p.102  Summary 105
      p.103  What We’ve Covered • The three building blocks of simulator: spatial discretization, tempo
      p.107  Thanks 110
19-animation-IK                       43     31     12
      p.1    Animation
      p.4    Movie and Game Toy’s story, Pixar/Disney, 1995 Game How NBA 2K Makes Basketball Players Lo
      p.5    Skeleton Animation Basics 5
      p.6    Skeleton Animation 6 https://www.gdcvault.com/play/1023280/Motion-Matching-and-The-Road ht
      p.12   Keyframe Animation and Inverse Kinematics 12
      p.17   Keyframe Animation How to generate key frame? How to generate inbetweening?
      p.18   Inverse Kinematics (IK) 18
      p.21   Application of IK 21 Human Body Rig in Blender https://www.youtube.com/watch?v=MAM7mF2v7dE
      p.33   Simple Demo for CCD IK 33
      p.34   Demo for CCD IK 34
      p.40   Rigging and Skinning/Binding 40
      p.43   Skinning/Binding 43 Face Rig https://www.youtube.com/watch?v=ueYtM2KprqY
20-animation__data_driven_            69     49     20
      p.1    Data-driven Character Animation
      p.2    Outline • Motion Capture • History and modern mocap systems • Motion Synthesis • Motion re
      p.6    Modern Mocap System 6
      p.18   Motion Synthesis How to use motion data? 21
      p.36   Motion Transition 39
      p.37   Motion Transition 𝑥 𝑦 𝑥′ 𝑦′
      p.38   Motion Transition 𝑥 𝑦 𝑥′ 𝑦′ 𝑥′ 𝑦′ 𝑅, 𝒕
      p.44   Motion Transition 47
      p.45   Motion Transition 48
      p.55   Motion Matching? 58
      p.59   Outline • Motion Capture • History and modern mocap systems • Motion Synthesis • Motion re
      p.61   Character Animation & Motion Simulation 角色动画与运动仿真 64 Libin Liu School of Intelligence Scie
      p.62   Introduction to Character Animation Rotation, Transformation, and Forward Kinematics Inver
      p.63   • What will not be covered • How to use Maya/Motion Builder/Houdini/Unity/Unreal Engine… •
      p.64   图形学相关课程 • 《几何计算前沿》 • 主讲教师：王鹏帅 • 《角色动画与运动仿真》 • 主讲教师：刘利斌 • 《图形学物理仿真》 • 主讲教师：楚梦渝
      p.65   
      p.66   69 https://www.bilibili.com/video/BV1Fg4y1N7Wv/
      p.67   Online Resources: rendering • GAMES101, GAMES202, GAMES204 on Bilibili • SIGGRAPH(Asia) pa
      p.68   Online Resources: geometry • GAMES102, GAMES203 on Bilibili • SIGGRAPH(Asia) papers, cours
      p.69   Online Resources: animation • GAMES103, GAMES201, GAMES401 on Bilibili • Physics-based Ani
21-visualization-volvis               65     62      3
      p.1    Visualization
      p.30   Volume Visualization 34 Some pictures are from https://www.powershow.com/view/aff1f-ODc5Z/
      p.65   Thanks 73
22-flow-vis                           53     47      6
      p.1    Scientific Visualization & Flow Visualization
      p.2    Catalogue • Introduction of Scientific Visualization • Interpretation of Flow Visualizatio
      p.3    Introduction of Scientific Visualization 3
      p.17   Experiments and Simulation 20
      p.39   Some examples of LIC 45 From http://www.zhanpingliu.org/Research/FlowVis/LIC/LIC_Movies/LI
      p.53   Thanks http://www.zhanpingliu.org/Research/FlowVis/FlowVis.htm
23-infovis-1                          76     70      6
      p.1    Information Visualization
      p.2    2 ?
      p.13   Basics and More examples 13
      p.15   Simple Plots
      p.35   Simple Plots Simple plotting techniques
      p.76   Thanks 103
23-infovis-2                          32     26      6
      p.1    Information Visualization
      p.3    1. Simple Plots and High Dimensional Plots
      p.4    http://www.statsoft.com/Textbook/Graphical-Analytic-Techniques 1. Simple Plots and High Di
      p.5    2. Text Visualization 5
      p.11   Graph Visualization 14
      p.32   Thanks 60
24-visual-analysis                    23     20      3
      p.9    Using Visualization to Communicate and Analyze 9
      p.22   Resources and Lectures 北京大学 袁晓如 浙江大学 陈为 22 https://www.icours e163.org/learn/ZJU -12064528
      p.23   Thanks 23
25-1-interaction                      47     44      3
      p.10   Pointing Devices and Fitts’ Law 12
      p.39   Thanks 47
      PPTX 隐藏页 1    Quiz Both force-directed graphs and parallel coordinates are valuable tools in information
26-History_of_Interaction_Tech        48     44      4
      p.1    Historical Interaction Techniques
      p.5    5 History of Mobile Devices and their Interaction Techniques © 2022 - Brad Myers
      p.23   Timeline © 2014 - Brad Myers 23 Palm Pilot 1996
      p.48   Thanks 55
合计                                   563    490     73
```
未覆盖页需要人工判断：行政页、纯装饰页、与已覆盖页重复的页面属于正常跳过；其余应在对应章节报告中说明原因（见 `work/chapter-report-*.md`）。

## 4. 图片提取情况

- 实际裁剪并嵌入的图片：274 张，总体积 129.6 MB。
- 正文引用了 274 张；未被引用的图片 0 张：无
- 所有图片均由 `scripts/crop.py` 从课件页面按区域裁剪（240dpi），保留标注、箭头、坐标轴与图例，并在图注中标明课件文件与 PDF 页码。

## 5. 材料冲突与不确定内容

- **页码约定**：课件页脚印刷页码与 PDF 页码不一致（同一份课件内存在 0/1/3/-35 的偏移），本讲义统一使用 PDF 页码，即 `work/text/*_pdf.txt` 中 `===== PAGE n =====` 的 n。
- **符号约定冲突**：18-simulation p.16 用 $x_{ij}=x_j-x_i$，附录 p.36 用 $x_{01}=x_0-x_1$，两处物理一致但下标方向相反；第 2 章已在易错点中说明。
- **课件公式错误**：18-simulation p.26 与 p.37 把 $f^{int}$ 写成 $\mathrm{d}E/\mathrm{d}x$（漏负号），p.37 的 $\nabla g$ 一行排版错乱；第 2 章已按正确形式给出并标注。
- **25-1 课件隐藏页**：PPTX 第 1、10、21、34、39、40、43、44 页为隐藏页（导出 PDF 时被跳过），内容已纳入第 12 章，并在正文中标注"隐藏页"与 PPTX 页码。
- **26 课件 p.38–47（可用性评估）没有对应课堂讲稿**（12-15 的课未录制），该部分只能依据课件本身，缺少教师口头解释。
- 讲稿为 Whisper 自动转写，存在术语误写（如"力算化"=离散化、"堂皇支点"=弹簧质点）。所有引用均按课件术语校正；讲稿时间戳为近似位置。

## 6. 已完成的质量检查

- **构建校验**：`scripts/build.py` 检查重复知识点 ID、知识点锚点是否存在于正文、图片文件是否存在。
- **流水线自检**：`scripts/selftest.py` 13 项全部通过（行内/独立公式、标注框、表格、图片、代码、锚点）。
- **公式渲染校验**：`scripts/lint.py` 抽取全部行内与独立公式，交给本地 KaTeX 逐条 `renderToString` （`throwOnError`），并检查交叉引用。最新一次运行结果：全部通过。
- **浏览器验证**：使用无头 Edge 实际打开页面，确认 KaTeX 渲染、目录、表格、代码块、标注框、图注、搜索面板均正常；知识清单的勾选、进度统计、S/A 进度、等级/掌握要求/未完成筛选、关键词搜索、导入导出 JSON、localStorage 持久化均已实际执行并通过。
- **打印样式**：把 `@media print` 规则临时注入页面后读取计算样式，确认导航栏/搜索面板/灯箱被隐藏、正文占满版心、字号切到 11pt 基准、图表与标注框带 `break-inside: avoid`、插图限高 8cm。检查中发现标题旁的 `#` 锚点在纸面上仍以浅灰保留，已在打印规则里隐藏。
- **数值验证**：第 2 章的例题与 Hessian 闭式由 `work/ch02_example.py` 用 numpy 复算（梯度、Hessian、组装、能量放大因子均与解析值吻合）。
- **教师引文核查**：`scripts/verify_quotes.py` 把每条 `::: teacher` 引文按引用边界切分，与讲稿在所标注时间段（前后各放宽 5 秒）内的文本做汉字二元组重合度比对，低于阈值的逐条打印。最新一次运行结果：共核对 197 条引用，标记 26 条。
- **引文核查中实际发现并修正的问题**：① 第 4 章有两处 `::: teacher` 框的引文与讲稿不符——一处把课件 p.81 的板书内容误记为教师口述，一处把边界条件的多解性说明错标到 11-23 讲稿；两处均已按讲稿原文重写并改用正确时间戳。② 多处时间戳过窄导致引用窗口取不到讲稿，已放宽。③ 第 2 章 §2.12 的引文原先没有标注时间戳（核查脚本会直接漏掉），已补上；同一处"代价是收敛变慢"在讲稿里没有对应表述，已改写为讲义补充说明。④ 第 4 章 §4.5.2 的"约 10000 kg/cm²"与 §4.6 的"（指单侧差分）"在课件与讲稿里都找不到出处，已删去。
- **被标记条目的复核结论**：剩余 26 条经逐条对照讲稿原文确认，**全部为误报**，成因有两类：一是 Whisper 同音误写（如"力算化"=离散化、"堂皇支点"=弹簧质点、"肉铃"=密度 ρ、"影视欧拉"=隐式欧拉），二是讲义把口语转写压缩成了书面表述。讲义正文用的术语是对的。逐条复核表与完整的同音误写对照表见 `work/quote-audit.md`。
- **材料清单**：`scripts/sources.py` 依据正文实际引用生成 `data/sources.json`，记录每份课件与讲稿被哪些章节使用，以及范围外的三份讲稿为何不用。
- **插图来源页核对**：`work/verify_crops_all.py` 把全部裁剪图按 `150/240` 缩放回页面分辨率，在图注所引的 PDF 页面上做 `cv2.matchTemplate(TM_CCOEFF_NORMED)` 全分辨率匹配；引用页得分低于 0.95 时再全库粗筛 + 全分辨率复比，找出真正的来源页。最新一次运行结果：共 274 张：页码不符 0，得分偏低 0，并列页 0。这项核对只回答"图注写的页码上有没有这张图"，不能回答"图注对画面的文字描述对不对"——第 12 章的三处图注描述错误（左右关系相反、把椅子写成沙发、把手指下方写成图标目标）是逐张打开图片看才发现的，已修正。

## 7. 尚未验证的内容

- 内嵌浏览器不提供可见视口，无法截图，因此**响应式窄屏布局未做视觉验证**，打印样式也只验证到计算样式层面，分页效果未验证。
- 各章数值例题除第 2 章外，未逐一用代码复算。
- 课件页面覆盖率中的"未覆盖页"需要逐页人工确认分类（行政页/装饰页/重复页）；各章的判定结果写在 `work/chapter-report-<NN>.md` 中，但这些判定由章节作者给出，未做二次复核。
- 教师引文的重合度阈值是经验值（0.35），只能发现"引文完全对不上讲稿"的错误，不能证明引文在语义上忠实于教师原意；被标记条目仍需人工判断。

