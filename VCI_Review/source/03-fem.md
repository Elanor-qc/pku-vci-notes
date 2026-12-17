# 第 3 章 连续介质力学与有限元方法简介

第 2 章的弹簧质点系统能跑、够快、也足够稳定，但它把物体的内力限制在"弹簧的连线上"，这与物体作为连续介质的本质相违背。本章把空间离散这一步换成有限元（Finite Element Method, FEM）：能量改由形变给出，内力改由应力张量给出，离散单元改用三角形/四面体。时间离散与数值求解器完全沿用第 2 章，本章不重复。

::: convention
【课程约定】本章对应的课件只有两页（p.33–34），讲稿也只有几分钟，因此只搭骨架。边界如下：

- 课件只写了 "discretization of elastic energy: (e.g. StVK, Neo-Hookean, ……)" 一行，**没有**给出这两种本构的具体表达式；
- 课件**没有**定义 $\mathbf{F}$、$\mu$、$\lambda$，也没给出 $\boldsymbol{\sigma}$ 与 $\Psi$ 的关系式，本章按通行定义补充并在原地标明；
- 基函数表达式、单元刚度矩阵的组装、能量积分的求积方式，课件均未展开；
- 课件 p.35–37 的导数附录属第 2 章内容；累加思想如何迁移到有限元，见 3.9 节。
:::

## 3.1 弹簧质点为什么"不够物理" {#fem-why-spring-insufficient}

第 2 章的弹簧力只沿弹簧方向：设 $\mathbf{x}_{ij}=\mathbf{x}_j-\mathbf{x}_i$，则

$$\mathbf{f}_{ij}=-k\left(\|\mathbf{x}_{ij}\|-L\right)\frac{\mathbf{x}_{ij}}{\|\mathbf{x}_{ij}\|}$$

这意味着一个粒子受到的内力，只能是它周围那几根边上的力的叠加——内力的方向被网格的边"钉死"了。

而真实的连续介质不是这样：物体内部任意一小块都处在一个应力状态里，周围介质通过这个应力状态对它施力，这个力**可以指向任意方向**，方向与大小由该处的形变决定，而不是由"哪根边连着它"决定。用弹簧去逼近连续介质，等于人为规定"内力只能沿着我连的这些边走"。

::: teacher
【教师强调】弹簧质点模型认为物体只出现沿弹簧方向的内力，这与物体本身作为一个连续介质的本质相违背；更物理准确的方法要回到物体的连续介质本质，这就是有限元方法。（2026-11-16 讲稿 01:43:27–01:43:56）
:::

需要说清楚的是："不够物理"不等于"不能用"——它实现简单、并行性好，最前沿的图形学论文里仍在使用（第 2 章 2.9.4 展示的 SIGGRAPH 2021 布料工作即是一例）。它的问题在于**准确性没有保证**：第 1 章 1.6.3 说过，弹簧质点不具备收敛性，网格加密时能量形式本身就变了。

## 3.2 连续介质力学的出发点 {#fem-continuum-start}

课件 p.33 的标题就是 "A More physical Way"，第一条写的是 "Based on continuum mechanics"，给出两条式子：

$$\Psi(\mathbf{F})=\mu\,\mathbf{F}:\mathbf{F}+\frac{\lambda}{2}\operatorname{tr}^{2}(\mathbf{F})
\qquad\text{（Energy from deformation）}$$

$$\rho\ddot{\mathbf{x}}=\nabla\cdot\boldsymbol{\sigma}+\mathbf{f}_{\text{ext}}
\qquad\text{（Force from stress tensor）}$$

这两条式子串起来就是连续介质力学的完整链条：

$$\text{形变 }\mathbf{F}\ \longrightarrow\ \text{能量 }\Psi(\mathbf{F})\ \longrightarrow\ \text{应力 }\boldsymbol{\sigma}\ \longrightarrow\ \text{力}\ \longrightarrow\ \text{运动}$$

对比第 2 章：弹簧质点是"先有弹簧、再有能量"，能量只描述长度变化；连续介质是"先有形变、再有能量"，而形变是一个 3×3 矩阵，比一个标量长度携带的信息多得多——这正是"内力可以沿任意方向"的来源。

### 3.2.1 形变梯度 {#fem-deformation-gradient}

课件没有定义 $\mathbf{F}$。按通行定义：设参考构形（无形变时的形状）中的物质点为 $\mathbf{X}$，当前构形中的位置为 $\mathbf{x}=\phi(\mathbf{X})$，则**形变梯度（Deformation Gradient）**

$$\mathbf{F}=\frac{\partial\mathbf{x}}{\partial\mathbf{X}}\in\mathbb{R}^{3\times 3}$$

它的含义是：参考构形里的一小段向量 $\mathrm{d}\mathbf{X}$，形变后变成 $\mathrm{d}\mathbf{x}=\mathbf{F}\,\mathrm{d}\mathbf{X}$。$\mathbf{F}=\mathbf{I}$ 表示没有形变（纯平移也满足 $\mathbf{F}=\mathbf{I}$），$\mathbf{F}=\mathbf{R}$（正交阵）表示只有旋转。

真实的本构模型会把能量写成 $\mathbf{F}$ 的旋转不变量（例如 $\mathbf{F}^\top\mathbf{F}$ 的不变量）的组合，这样物体整体转动时能量不变。课件给出的那一行把能量写成 $\mathbf{F}:\mathbf{F}$（即 $\operatorname{tr}(\mathbf{F}^\top\mathbf{F})$）与 $\operatorname{tr}^2(\mathbf{F})$ 的组合。

::: pitfall
【易错点】不要把课件这一行当成完整的本构模型。它是简写：$\mathbf{F}=\mathbf{I}$ 时该式并不取极小值（对 $\mathbf{F}$ 求导在 $\mathbf{F}=\mathbf{I}$ 处不为零），完整的弹性本构需要相应的一次项与常数项来保证"无形变时能量最小"。考试不会要求写出 StVK 或 Neo-Hookean 的具体形式——课件只点名了它们。
:::

### 3.2.2 应力张量与运动方程 {#fem-stress-equilibrium}

第二条式子是连续介质版本的牛顿第二定律。逐项看：

- $\rho\ddot{\mathbf{x}}$：单位体积的质量乘以加速度（$\rho$ 为密度，$\ddot{\mathbf{x}}$ 为物质点的加速度）；
- $\nabla\cdot\boldsymbol{\sigma}$：应力张量（Stress Tensor）$\boldsymbol{\sigma}\in\mathbb{R}^{3\times3}$ 的散度，表示周围介质通过应力作用在这块物质上的**单位体积合力**；
- $\mathbf{f}_{\text{ext}}$：单位体积的外力（重力、风力等）。

量纲可以自检：$\boldsymbol{\sigma}$ 的单位是 Pa（$\mathrm{N/m^2}$），散度是 $\mathrm{N/m^3}$；$\rho\ddot{\mathbf{x}}$ 是 $\mathrm{kg/m^3}\cdot\mathrm{m/s^2}=\mathrm{N/m^3}$，两边一致。

::: convention
【课程约定】课件只写了"Force from stress tensor"，没有给出 $\boldsymbol{\sigma}$ 与 $\Psi$ 的关系式。通行做法是：先对 $\mathbf{F}$ 求导得到第一 Piola–Kirchhoff 应力 $\mathbf{P}=\partial\Psi/\partial\mathbf{F}$，再由它推出柯西应力 $\boldsymbol{\sigma}=\tfrac{1}{J}\mathbf{P}\mathbf{F}^\top$（$J=\det\mathbf{F}$ 为体积比）。这一关系属于补充内容，课程不要求推导。
:::

## 3.3 空间离散：把连续体切成单元 {#fem-element-discretization}

课件 p.33 给出的离散方案按维度列出：

| 维度 | 单元（Element） |
|---|---|
| 1D | 区间（intervals） |
| 2D | 三角形、正方形（triangles, squares, ……） |
| 3D | 四面体、立方体（tetrahedra, cubes, ……） |

![把一块软体切成四面体单元，右侧放大显示其中一个四面体：能量与内力都在单元上计算，再组装到节点（课件 18-simulation.pdf p.33）](../assets/images/ch03-tet-mesh.png)

自由度落在**节点（Node）**上：三维情形每个节点 3 个位移分量，$n$ 个节点共 $3n$ 个自由度，与第 2 章的 $\mathbf{x}\in\mathbb{R}^{3n}$ 一致。讲稿强调的是"把物体离散成很多四面体"，二维则是三角形；离散方式并不唯一，但都遵循"单元 + 节点 + 节点上的未知量"这套结构。

### 3.3.1 基函数与插值 {#fem-basis-functions}

离散之后必须回答第 1 章 1.5.1 提出的问题：**在离散表达上如何插值出任意点的量**。课件用三步图给出答案：

![有限元的插值：(1) 每个节点一个基函数 $\Phi_i$，只在相邻节点之间非零；(2) 乘上该节点的位移 $u_i$；(3) 求和得到分段线性函数（课件 18-simulation.pdf p.33）](../assets/images/ch03-basis-functions.png)

即任意点的位移由节点位移线性组合得到：

$$u(\mathbf{x})=\sum_{i}u_i\,\Phi_i(\mathbf{x})$$

图中的 $\Phi_i$ 是"帽函数"：在第 $i$ 个节点处取 1，在相邻节点处取 0，中间线性过渡。三个步骤分别是"基函数 → 按节点位移缩放 → 求和"，求和结果是一条分段线性曲线。课件没有给出 $\Phi_i$ 的解析表达式，也没有展开单元刚度矩阵的组装。

## 3.4 弹性能量的离散 {#fem-energy-discretization}

课件 p.33 的最后一行是 "discretization of elastic energy: (e.g. StVK, Neo-Hookean, ……)"。它对应的工作是：把连续的能量密度 $\Psi(\mathbf{F})$ 在每个单元上积分并求和，得到离散总能量

$$E(\mathbf{x})=\sum_{e}\int_{\Omega_e}\Psi(\mathbf{F})\,\mathrm{d}V$$

再由能量求梯度得到内力。讲稿的表述是：物体离散成四面体之后，在这个体空间内存在可以朝任何方向的、由弹性势能带来的内力，这个内力可以写成弹性势能的梯度（$\mathbf{f}_{\text{int}}=-\nabla E$）。

这一步是 FEM 与弹簧质点最实质的差别：弹簧质点的能量项是"一根边的长度偏离原长的平方"，FEM 的能量项是"一个单元的形变梯度代入本构模型后的积分"。**StVK（Saint Venant–Kirchhoff）与 Neo-Hookean 只是两种本构模型的名字，课件没有展开它们的表达式。**

### 3.4.1 材料参数可以由实验测得 {#fem-material-params}

讲稿给出的另一个"更物理"的论据是参数的可测性：弹性势能与**拉伸**和**体积压缩**都有关，而各种材质的拉伸与体积变化可以在实验中测得，于是实验里与材质相关的物理量（讲稿称为拉梅参数）可以直接拿来当作仿真的超参。

按通行定义补充（课件未定义）：$\mu$ 是剪切模量，$\lambda$ 与体积模量 $K=\lambda+\tfrac{2}{3}\mu$ 相关，二者合称拉梅参数（Lamé Parameters），都可以由杨氏模量与泊松比换算。对比之下，弹簧质点里的刚度 $k$ 是一个人为设定的超参，不直接对应某个可测量的材料属性。

## 3.5 有限元的输入与输出 {#fem-io}

把 p.33 的公式与第 2 章的仿真流程合起来，有限元求解器的输入输出可以列成一张表（下表为按课件公式与第 2 章流程整理，课件本身没有给这份清单）：

| | 内容 |
|---|---|
| 输入 | 网格（节点坐标 + 单元连接关系）；材料参数 $\mu,\lambda$；初始位置与速度；边界条件（被固定的节点）；外力（重力等）；时间步长 $h$ |
| 中间量 | 每个单元的形变梯度 $\mathbf{F}$、单元能量、节点内力 $-\nabla E$、全局 Hessian $H=\partial^2E/\partial\mathbf{x}^2$ |
| 输出 | 每个时间步各节点的位置 $\mathbf{x}(t)$ 与速度 $\mathbf{v}(t)$，即形变后的网格；需要时还可输出应力场 $\boldsymbol{\sigma}$ |

注意输出与第 2 章完全一样：都是"节点的位置与速度"。差别只在中间量怎么算。

## 3.6 FEM 与弹簧质点的关系 {#fem-vs-spring-mass}

| | 弹簧质点（第 2 章） | 有限元（本章） |
|---|---|---|
| 空间离散 | 粒子 + 弹簧（边） | 节点 + 单元（三角形/四面体/……） |
| 能量 | $E=\sum \tfrac{k}{2}(\|\mathbf{x}_{ij}\|-L)^2$ | $E=\sum_e\int_{\Omega_e}\Psi(\mathbf{F})\,\mathrm{d}V$ |
| 内力方向 | 只能沿弹簧方向 | 单元内任意方向，由应力张量决定 |
| 参数 | 刚度 $k$（人为设定） | 拉梅参数 $\mu,\lambda$（可实验测得） |
| 时间离散 | 显式欧拉 / 隐式欧拉 | 显式欧拉 / 隐式欧拉（隐式为主） |
| 数值求解器 | 隐式时：牛顿法 + Hessian | 隐式时：牛顿法 + Hessian |

结论只有一句：**FEM 与弹簧质点的差别集中在空间离散化这一块，时间积分与数值求解器原封不动。**课件 p.34 的总结页也是这个结构——三大支柱（spatial discretization / temporal discretization / numerical solver）加上"Spring Mass System: explicit Euler, implicit Euler (and a simple intro to FEM)"。

课件没有直接比较两者的收敛性。按第 1 章 1.6.3 的定义推断：FEM 的能量表达式来自连续介质力学，网格加密时逼近的是同一个连续问题，因此具备收敛性；弹簧质点不具备。

## 3.7 时间积分：隐式欧拉在 FEM 中的地位 {#fem-implicit-euler}

讲稿的结论非常直接：图形学里已知的物理仿真系统，时间积分上都只用显式欧拉与隐式欧拉（讲稿在此处还提到第三种，转写不清）；FEM 用的同样是隐式欧拉——显式欧拉会爆炸，隐式欧拉稳定甚至能量减少。

::: teacher
【教师强调】隐式欧拉已经是图形学物理仿真中最普遍、最重要、对软体最有效的时间求解方案，它同样适用于 FEM 以及与碰撞相关的其他势能方法；流体甚至不需要隐式欧拉，用显式欧拉本身就稳定。因此时间积分其实没有那么难，物理仿真现在的核心创新都在提出各种各样的空间离散方法。（2026-11-16 讲稿 01:49:37–01:50:48；2026-11-24 讲稿 00:40:07–00:40:36）
:::

落到实现上，第 2 章 2.8 的目标函数原封不动：

$$g(\mathbf{x})=\frac{1}{2h^{2}}\|\mathbf{x}-\mathbf{y}\|_{M}^{2}+E(\mathbf{x}),\qquad \mathbf{y}=\mathbf{x}^{n}+h\mathbf{v}^{n}+h^{2}M^{-1}\mathbf{f}_{\text{ext}}$$

牛顿法需要的 $\nabla E$ 与 $H=\partial^{2}E/\partial\mathbf{x}^{2}$ 照旧，只是 $E$ 换成 3.4 的单元能量之和。Lab 4 只要求实现弹簧质点版本；换成 FEM 只需要替换"能量、梯度、Hessian"这三个函数。

## 3.8 线性有限元与高阶有限元 {#fem-linear-fem}

讲稿提到：有限元是目前软体仿真中最普遍的一系列方法；入门推荐 GAMES103 后面讲的最简单的**线性有限元**；所谓线性有限元，就是像显式欧拉一样只展开到一阶、只做到一阶精度；当然也可以做二阶精度，但更高阶的有限元更复杂。课件没有展开线性有限元的具体推导。

## 3.9 附录：Hessian 的累加思想如何迁移到有限元 {#fem-hessian-assembly}

课件 p.35–37 是导数附录：p.35 给出梯度与 Jacobian，p.36 给出 Hessian 并以单根弹簧为例推出切向刚度 $H_e$，p.37 给出多弹簧系统的累加

$$H(\mathbf{x})=\sum_{e=\{i,j\}}\begin{bmatrix}H_e & -H_e\\ -H_e & H_e\end{bmatrix},
\qquad
\nabla g=\frac{1}{h^{2}}M(\mathbf{x}-\mathbf{y})-\mathbf{f}(\mathbf{x}),
\qquad
\frac{\partial^{2}g}{\partial\mathbf{x}^{2}}=\frac{1}{h^{2}}M+H(\mathbf{x})$$

这些内容在第 2 章 2.11、2.12 已经完整推导并配了 Lab 4 的实现要点，本章不重复。迁移到 FEM 时变的只有一处：**局部块不再来自"一根弹簧"，而来自"一个单元"**——对每个单元算出它对所属节点的 Hessian 块，累加到全局 $3n\times3n$ 矩阵的对应位置。累加（而不是赋值）这个原则不变，因为一个节点被多个单元共享。
