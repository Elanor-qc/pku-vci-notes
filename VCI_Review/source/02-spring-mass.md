# 第 2 章 弹簧质点系统与时间积分

上一章把物理仿真拆成"空间离散化 + 时间离散化 + 数值求解器"三块。本章用弹簧质点系统（Spring-Mass System）把这三块完整走一遍：它是课程里第一个能真正跑起来的仿真器，也是布料、软体、有限元（第 3 章）共同的时间积分骨架。本章末尾的 Hessian 组装是 Lab 4 的直接内容。

## 2.1 空间离散化：把连续物体变成粒子和弹簧 {#spring-spatial-discretization}

真实的布料或软体是连续介质：每一处都有质量、速度、受力，状态是一个无限维的函数，既存不下也算不动。弹簧质点系统的做法是只在有限个采样点上存状态，再用连接采样点的"弹簧"去近似材料内部的弹性。

每个粒子（particle）是一个四元组：

| 符号 | 含义 | 维度 |
|---|---|---|
| $\mathbf{x}$ | 位置（position） | $\mathbb{R}^3$ |
| $\mathbf{v}$ | 速度（velocity） | $\mathbb{R}^3$ |
| $\mathbf{f}$ | 力（force calculator） | $\mathbb{R}^3$ |
| $m$ | 质量（mass） | 标量 $>0$ |

$n$ 个粒子拼成整个系统：位置、速度、力各自堆成 $\mathbf{x},\mathbf{v},\mathbf{f}\in\mathbb{R}^{3n}$，质量写成对角矩阵

$$M=\operatorname{diag}(m_1I_3,\;m_2I_3,\;\dots,\;m_nI_3)\in\mathbb{R}^{3n\times 3n}$$

之所以叫**空间离散化**（spatial discretization），是因为连续分布的质量被"集中"（lumped）到 $n$ 个点上，连续分布的弹性势能被"集中"到若干根弹簧上；原本无限维的场 $\mathbf{x}(\cdot,t)$ 变成了一个 $3n$ 维向量。离散化的好坏（用多少点、弹簧怎么连、能量公式怎么写）直接决定了仿真"像不像"真实材料，这部分在第 3 章讲有限元（FEM）时会被替换成更物理的版本。

![粒子结构与粒子系统：每个粒子存位置 x、速度 v、力 f、质量 m；n 个粒子按时间步排列成系统状态。课件 18-simulation.pdf p.15](../../assets/images/ch02-particle-system.png)

::: teacher
【教师强调】弹簧质点是最简单的仿真器：质量离散在粒子上，势能离散在弹簧上。老师特别指出，"胡克定律本身已经保证了 $F_{ij}$ 与 $F_{ji}$ 一定大小相等方向相反，从而保证动量守恒——并不是所有的空间离散化都能保证这一点"。（2026-11-16 讲稿 00:46–00:54）
:::

## 2.2 弹簧势能与胡克定律 {#spring-energy-hooke}

记粒子 $i$ 与 $j$ 之间的相对位置向量为

$$\mathbf{x}_{ij}=\mathbf{x}_j-\mathbf{x}_i,\qquad d_{ij}=\left\|\mathbf{x}_{ij}\right\|$$

$\mathbf{x}_{ij}$ 从 $i$ 指向 $j$，$d_{ij}$ 是弹簧当前长度。弹簧的弹性势能（elastic energy）取胡克定律（Hooke's law）的二次型：

$$E_{ij}=\frac{1}{2}k\left(\left\|\mathbf{x}_{ij}\right\|-l_0\right)^2$$

- $k>0$ 是劲度系数 / 刚度（stiffness），由用户指定，代表材料"硬不硬"；
- $l_0$ 是原长 / 自然长度（rest length），弹簧处于该长度时能量为 0；
- 无论拉伸（$d_{ij}>l_0$）还是压缩（$d_{ij}<l_0$），能量都为正——势能是形变量的抛物线，这正是"弹性"的数学表达。

弹簧力由势能取负梯度得到。对 $\mathbf{x}_i$ 求导，注意 $\mathbf{x}_{ij}$ 中含 $-\mathbf{x}_i$，且 $\dfrac{\partial\left\|\mathbf{x}\right\|}{\partial\mathbf{x}}=\dfrac{\mathbf{x}^\top}{\left\|\mathbf{x}\right\|}$（推导见 2.11.1），于是

$$\nabla_{\mathbf{x}_i}E_{ij}=k\left(\left\|\mathbf{x}_{ij}\right\|-l_0\right)\frac{-\mathbf{x}_{ij}^\top}{\left\|\mathbf{x}_{ij}\right\|}$$

$$\mathbf{f}_{ij}=-\nabla_{\mathbf{x}_i}E_{ij}=k\left(\left\|\mathbf{x}_{ij}\right\|-l_0\right)\frac{\mathbf{x}_{ij}}{\left\|\mathbf{x}_{ij}\right\|}=-\mathbf{f}_{ji}$$

这是 $j$ 作用在 $i$ 上的力。读这个式子要分清两件事：

- **方向**：$\dfrac{\mathbf{x}_{ij}}{\left\|\mathbf{x}_{ij}\right\|}$ 是单位向量，保证力永远沿弹簧轴向。因为能量只依赖长度 $d_{ij}$，而长度对 $\mathbf{x}_i$ 的梯度天然沿 $\mathbf{x}_{ij}$ 方向，所以"力沿弹簧方向"不是人为规定的，而是"能量只依赖长度"的必然结果。
- **大小与正负**：标量 $k(d_{ij}-l_0)$ 给出大小与方向。拉伸时为正，力把 $i$ 拉向 $j$；压缩时为负，力把 $i$ 推离 $j$。两种情况都是把系统推回 $d_{ij}=l_0$，即势能最低点。

**作用力与反作用力**：$\mathbf{f}_{ji}=-\mathbf{f}_{ij}$ 来自同一个能量项——$E_{ij}$ 对 $\mathbf{x}_i$、$\mathbf{x}_j$ 的梯度互为相反数。于是所有内部力之和恒为零：

$$\sum_{i}\mathbf{f}_i^{\text{int}}=\sum_{\{i,j\}}\left(\mathbf{f}_{ij}+\mathbf{f}_{ji}\right)=\mathbf{0}$$

这正是动量守恒的来源：没有外力时系统总动量不变。这也是弹簧质点相对某些"手工指定力"的离散化方案的重要优势。

{#spring-momentum}
粒子 $i$ 受到的合力是所有相连弹簧的力加上外力：

$$\mathbf{f}_i=\sum_{j\in N(i)}\mathbf{f}_{ij}+\mathbf{f}_i^{\text{ext}}$$

$N(i)$ 是与 $i$ 相连的邻居集合，$\mathbf{f}_i^{\text{ext}}$ 是外力（重力 $m_i\mathbf{g}$、碰撞力、用户拖拽力等）。写成整体形式：$\mathbf{f}(\mathbf{x})=\mathbf{f}^{\text{ext}}+\mathbf{f}^{\text{int}}(\mathbf{x})$，其中 $\mathbf{f}^{\text{int}}(\mathbf{x})=-\dfrac{\mathrm{d}E(\mathbf{x})}{\mathrm{d}\mathbf{x}}$。

![弹簧网络与相对位置向量 $\mathbf{x}_{ij}$：弹簧连接粒子 i、j，$x_{ij}=x_j-x_i$ 从 i 指向 j。课件 18-simulation.pdf p.16](../../assets/images/ch02-spring-ij.png)

::: pitfall
【易错点】$\mathbf{x}_{ij}=\mathbf{x}_j-\mathbf{x}_i$ 是**从 $i$ 指向 $j$**，所以 $\mathbf{f}_{ij}$ 是 $j$ 拉/推 $i$ 的力。如果把下标顺序写反（写成 $\mathbf{x}_i-\mathbf{x}_j$），力的大小不变但方向整体反号，仿真会"炸"或者直接散架。课件 p.16 用的是 $\mathbf{x}_{ij}=\mathbf{x}_j-\mathbf{x}_i$，而附录 p.36 用的是 $\mathbf{x}_{01}=\mathbf{x}_0-\mathbf{x}_1$（此时 $\mathbf{f}_e$ 是粒子 0 受到的力）——两处约定不同但物理一致，做题时一定要先确认自己用的是哪一套。
:::

## 2.3 时间离散化：把积分变成代数更新 {#spring-temporal-discretization}

空间离散之后，剩下的是一组常微分方程：$\dot{\mathbf{x}}_p=\mathbf{v}_p$，$m_p\dot{\mathbf{v}}_p=\mathbf{f}(\mathbf{x}_p,t)$。课件把它写成两个积分（p.17）：

$$\mathbf{x}_p(t_n)-\mathbf{x}_p(t_{n-1})=\int_{t_{n-1}}^{t_n}\mathbf{v}_p(t)\,\mathrm{d}t,\qquad \mathbf{v}_p(t_n)-\mathbf{v}_p(t_{n-1})=\frac{1}{m}\int_{t_{n-1}}^{t_n}\mathbf{f}(\mathbf{x}_p,t)\,\mathrm{d}t$$

我们不想真的算积分。几何上，$\int v\,\mathrm{d}t$ 就是 $v(t)$ 曲线下的面积；用"宽 $\Delta t$ × 高 $v(\text{某个时刻})$"的矩形去近似它，就得到一阶格式。**取哪个时刻的 $v$ 作矩形的高，正是显式欧拉与隐式欧拉的全部区别**：

| 矩形取法 | 高 | 得到的方法 | 特点 |
|---|---|---|---|
| 左端点 | $v(t_n)$ | 显式欧拉（explicit / forward Euler） | 右端全是已知量，直接算 |
| 右端点 | $v(t_{n+1})$ | 隐式欧拉（implicit / backward Euler） | 右端含未知量，需要解方程 |

![显式欧拉的矩形近似：用左端点高度 $v(t_{n-1})\Delta t$ 代替曲线下面积。课件 18-simulation.pdf p.18](../../assets/images/ch02-explicit-rect.png)

::: convention
【课程约定】课件 p.18 的图用 $t_{n-1}\to t_n$ 标注，p.19 的算法与 p.23 的隐式欧拉用 $t_n\to t_{n+1}$。两种下标只是记号，本章统一用 $t_n\to t_{n+1}$，并记 $h=\Delta t$。
:::

## 2.4 显式欧拉 {#spring-explicit-euler}

显式欧拉在 $t_n\to t_{n+1}$ 这一步里，全部使用 $t_n$ 时刻的已知量：

$$\mathbf{x}^{n+1}=\mathbf{x}^{n}+h\,\mathbf{v}^{n},\qquad \mathbf{v}^{n+1}=\mathbf{v}^{n}+\frac{h}{m}\mathbf{f}^{n}$$

整体形式（用质量矩阵 $M$ 统一所有粒子）：

$$\mathbf{x}^{n+1}=\mathbf{x}^{n}+h\,\mathbf{v}^{n},\qquad \mathbf{v}^{n+1}=\mathbf{v}^{n}+h\,M^{-1}\mathbf{f}\left(\mathbf{x}^{n}\right)$$

注意 $\mathbf{f}^n=\mathbf{f}(\mathbf{x}^n)$ 是**当前位置**算出来的力，"显式"（explicit）正是指右端不含任何待求量。完整的仿真循环（课件 p.19）：

```text
for 每个时间步 n -> n+1:
    for 每个粒子 i:
        f_i = 0
        for 每根与 i 相连的弹簧 (i, j):
            x_ij = x_j - x_i
            f_i += k * (|x_ij| - l0) * x_ij / |x_ij|      # 用当前位置算力
        f_i += f_i^ext                                    # 重力、碰撞等
        x_i <- x_i + v_i * dt                             # 先更新位置（用旧速度）
        v_i <- v_i + (f_i / m_i) * dt                     # 再更新速度（用刚算出的力）
```

**必须先算力、再更新**：位置和速度都要用 $t_n$ 的旧值。如果先更新位置再用新位置算力、再用新算的力更新速度，就变成了辛欧拉（symplectic Euler），数值行为完全不同（它在一阶精度下能量有界，不会像显式欧拉那样单调爆炸）。

代价极低是显式欧拉的最大优点：每步只有 $O(\text{弹簧数})$ 次运算，没有矩阵、没有迭代。但它有一个致命缺陷。

![显式欧拉的运行结果：钉住 4 个点的布料仍然被甩出尖刺、整体飞走。课件 18-simulation.pdf p.20](../../assets/images/ch02-explicit-result.png)

## 2.5 显式欧拉为什么会"爆炸" {#spring-explicit-instability}

### 2.5.1 力学直觉：力平衡被打破

考虑一根挂在固定点下方、末端挂质量 $m$ 的弹簧。真实运动中，粒子会稳定在"重力与弹簧力平衡"的位置：

$$mg=f_k=k\left(d-l_0\right)$$

显式欧拉的问题在于**位置更新用的是旧速度**。粒子到达平衡位置时速度并不为零（它是被重力加速下来的），于是这一步它会"冲过"平衡位置；冲过去之后弹簧被拉得更长，$f_k$ 变大；下一步 $f_k$ 又把速度改得更大，粒子冲得更远。每一步的误差都被弹簧**放大**而不是衰减，弹簧越来越长，粒子越甩越远，直到数值溢出。这就是课件 p.21 标注的 "Explode!"。

![Δt 过大时弹簧质点"爆炸"：粒子从原长位置（左）被重力拉下，经过力平衡位置 $mg=f_k$（中，蓝色虚线）后继续冲过头（右），弹簧越拉越长、能量不断增长。课件 18-simulation.pdf p.21](../../assets/images/ch02-explode.png)

### 2.5.2 定量分析：每步能量被精确放大 $(1+h^2\omega^2)$

把弹簧在平衡位置附近线性化，得到一维谐振子 $q''=-\omega^2q$，其中 $\omega=\sqrt{k/m}$ 是固有角频率。显式欧拉写成

$$q^{n+1}=q^{n}+h\,p^{n},\qquad p^{n+1}=p^{n}-h\omega^{2}q^{n}$$

其中 $p=\dot q$。定义"振动能量" $Q=p^2+\omega^2q^2$（动能 + 势能的两倍），直接展开：

$$
\begin{aligned}
Q^{n+1}
&=\left(p^{n}-h\omega^{2}q^{n}\right)^2+\omega^{2}\left(q^{n}+h p^{n}\right)^2\\
&=\left(p^{n}\right)^2-2h\omega^{2}p^{n}q^{n}+h^{2}\omega^{4}\left(q^{n}\right)^2
 +\omega^{2}\left(q^{n}\right)^2+2h\omega^{2}p^{n}q^{n}+h^{2}\omega^{2}\left(p^{n}\right)^2\\
&=\left(1+h^{2}\omega^{2}\right)\left[\left(p^{n}\right)^2+\omega^{2}\left(q^{n}\right)^2\right]
=\left(1+h^{2}\omega^{2}\right)Q^{n}
\end{aligned}
$$

交叉项 $-2h\omega^2pq$ 与 $+2h\omega^2pq$ 恰好抵消，剩下的两项同号相加。也就是说**每一步能量都被乘上 $1+h^2\omega^2>1$**。等价的说法是：更新矩阵

$$A=\begin{pmatrix}1 & h\\ -h\omega^{2} & 1\end{pmatrix}$$

的特征值为 $\lambda=1\pm \mathrm{i}h\omega$，模长 $|\lambda|=\sqrt{1+h^2\omega^2}>1$ 对**任何** $h>0$ 都成立。

结论有三条，都很重要：

1. **无条件不稳定**：对无阻尼弹簧振子，不存在"安全"的 $h$。常见说法"$h<2/\omega$ 才稳定"只对有阻尼或一阶衰减模态成立，对无阻尼振子是错的。
2. **$h$ 越小，增长越慢**：走固定时长 $T$ 需要 $T/h$ 步，总放大因子
   $$\left(1+h^{2}\omega^{2}\right)^{T/h}\approx \mathrm{e}^{h\omega^{2}T}\xrightarrow{h\to 0}1$$
   所以 $h\to0$ 时误差确实趋于 0（收敛），但任何有限 $h$ 都不守恒。
3. **$h$ 越大，越快看到"爆炸"**：$h$ 大时每步放大因子本身就大，$h=1$、$\omega=3.16$ 时每步放大 $11$ 倍，几步之内就溢出。

用纯线性振子（$\omega=3$）做精确验证，$Q^{n+1}/Q^n$ 与理论值完全吻合：

| $h$ | 理论每步因子 $1+h^2\omega^2$ | 实测 $Q^{n+1}/Q^n$ |
|---|---|---|
| 0.01 | 1.00090000 | 1.00090000 |
| 0.05 | 1.02250000 | 1.02250000 |
| 0.10 | 1.09000000 | 1.09000000 |
| 0.30 | 1.81000000 | 1.81000000 |

再用 2.10 节的两粒子算例（$k=10,m=1$，$\omega=3.1623$，平衡位置总机械能 $-15$）跑 50 步，看总机械能：

| $h$ | 显式欧拉 50 步后总机械能 | 隐式欧拉 50 步后总机械能 |
|---|---|---|
| 0.05 | $+2.19$ | $-13.55$ |
| 0.10 | $+166.4$ | $-14.96$ |
| 0.30 | $+3.3\times10^{14}$ | $-15.00$ |
| 0.60 | $+6.4\times10^{33}$ | $-15.00$ |
| 1.00 | $+5.8\times10^{61}$ | $-15.00$ |

显式欧拉从 $-10$ 起步一路增长，$h$ 越大涨得越快；隐式欧拉单调下降到平衡值 $-15$，$h$ 越大数值阻尼越强，但始终不会爆炸。

::: teacher
【教师强调】"显式欧拉它其实能量并不守恒……弹簧质点是一个无条件不守恒、无条件爆炸的仿真显示积分器，哪怕 $\Delta t$ 非常趋近于零，它必然能量爆炸。"（2026-11-16 讲稿 01:07–01:14）

老师还给出过一个很实用的直觉：**显式欧拉固定的是"当前"的势能，把它全部转换成动能，所以机械能爆炸；隐式欧拉固定的是"未来"（步末）的势能，动能攒得越多，步末的势能就被压得越低，所以机械能守恒之后只会减少。**（2026-11-16 讲稿 01:47–01:49）
:::

::: pitfall
【易错点】"把 $h$ 调小就能让显式欧拉稳定"是错的。$h$ 小只是让爆炸变慢；同时步数 $T/h$ 变多，累积的总误差 $\approx \mathrm{e}^{h\omega^2T}$ 仍然大于 1。要真正稳定，必须换积分器（隐式欧拉），或者改用保结构格式（如辛欧拉 / symplectic Euler，课程只在讲稿中一带而过）。
:::

## 2.6 如何评价一个离散与积分方案 {#spring-error-evaluation}

课件 p.22 给出的评价框架（考试常以简答形式出现）：

**离散化带来截断误差（truncation error）**。用 $n$ 阶近似替代原方程时，每一步引入 $O(h^{n+1})$ 的截断误差。显式欧拉与隐式欧拉都是**一阶**精度。

**积分让误差累积**。单步误差小不代表整体对，必须回答三个问题：

| 指标 | 问题 | 弹簧质点 + 显式欧拉的表现 |
|---|---|---|
| 稳定性（stability） | 误差会不会累积？有没有上界？（误差传播、能量保持） | 差：能量单调增长，无上界 |
| 收敛性 / 相容性（convergence / consistency） | $h\to0$ 时误差是否 $\to0$？ | 时间上收敛；但**空间上不收敛** |
| 精度（accuracy） | 几阶？误差以多快的速度下降？ | 一阶，$O(h^2)$ 单步误差 |

::: teacher
【教师强调】弹簧质点在**空间**意义上没有收敛性：把弹簧加密、网格变细，能量公式本身就变了（弹簧越短越硬），并不是"越来越接近真实"。所以弹簧质点只是"看起来像"的近似，不物理——这正是第 3 章引入有限元（FEM）的动机。（2026-11-16 讲稿 01:14–01:19）
:::

## 2.7 隐式欧拉 {#spring-implicit-euler}

既然左端点矩形不稳定，最自然的改法就是把矩形的高换成右端点的值：

$$\mathbf{x}^{n+1}=\mathbf{x}^{n}+h\,\mathbf{v}^{n+1},\qquad \mathbf{v}^{n+1}=\mathbf{v}^{n}+\frac{h}{m}\mathbf{f}^{n+1}$$

$$\mathbf{x}^{n+1}=\mathbf{x}^{n}+h\,\mathbf{v}^{n+1},\qquad \mathbf{v}^{n+1}=\mathbf{v}^{n}+h\,M^{-1}\mathbf{f}\left(\mathbf{x}^{n+1}\right)$$

右端出现了待求的 $\mathbf{x}^{n+1}$，所以叫**隐式**（implicit）：不能直接算，必须先解一个方程。好处是它用"步末"的力来决定这一步走多远，天然带阻尼。

![隐式欧拉的矩形近似：改用右端点高度 $v(t_{n+1})\Delta t$ 代替曲线下面积。课件 18-simulation.pdf p.23](../../assets/images/ch02-implicit-rect.png)

### 2.7.1 推导：消去速度，得到只含 $\mathbf{x}^{n+1}$ 的方程 {#spring-implicit-derivation}

把速度方程代入位置方程：

$$\mathbf{x}^{n+1}=\mathbf{x}^{n}+h\left(\mathbf{v}^{n}+hM^{-1}\mathbf{f}\left(\mathbf{x}^{n+1}\right)\right)=\mathbf{x}^{n}+h\mathbf{v}^{n}+h^{2}M^{-1}\mathbf{f}\left(\mathbf{x}^{n+1}\right)$$

再把力拆成外力与内部力 $\mathbf{f}=\mathbf{f}^{\text{ext}}+\mathbf{f}^{\text{int}}$：

$$\mathbf{x}^{n+1}=\underbrace{\mathbf{x}^{n}+h\left(\mathbf{v}^{n}+hM^{-1}\mathbf{f}^{\text{ext}}\right)}_{\text{与 }\mathbf{x}^{n+1}\text{ 无关，已知}}\;+\;\underbrace{h^{2}M^{-1}\mathbf{f}^{\text{int}}\left(\mathbf{x}^{n+1}\right)}_{\text{是 }\mathbf{x}^{n+1}\text{ 的函数}}$$

课件把第一项记为 $\mathbf{y}$：

$$\boxed{\;\mathbf{y}=\mathbf{x}^{n}+h\mathbf{v}^{n}+h^{2}M^{-1}\mathbf{f}^{\text{ext}}\;}$$

$$\boxed{\;\mathbf{x}^{n+1}=\mathbf{y}+h^{2}M^{-1}\mathbf{f}^{\text{int}}\left(\mathbf{x}^{n+1}\right)\;}$$

**$\mathbf{y}$ 逐符号怎么读**：

- $\mathbf{x}^{n}$：当前时刻所有粒子的位置；
- $h\mathbf{v}^{n}$：如果不受任何力，粒子按当前速度"滑行" $h$ 时间会走到的位置——**惯性**的贡献；
- $h^{2}M^{-1}\mathbf{f}^{\text{ext}}$：**外力**在这一步内造成的位移。注意它带 $h^2$：外力先改变速度（$\propto h$），改变后的速度再改变位置（又 $\propto h$），所以是 $h^2$ 量级；
- 所以 $\mathbf{y}$ 是"**假如弹簧不存在**，粒子在这一步结束时会在的位置"，也叫惯性预测位置（inertial prediction）。

$\mathbf{y}$ 完全由 $t_n$ 的已知量算出，可以在牛顿迭代开始前一次性算好并缓存；真正需要迭代求解的只有含 $\mathbf{f}^{\text{int}}$ 的那一项。这也是为什么牛顿法的初值常取 $\mathbf{x}^{(1)}:=\mathbf{y}$（见 2.9.2 的 Algorithm 2）。

::: teacher
【教师强调】"$\mathbf{y}$ 就是显式欧拉积分再加上外力在这一段时间内的作用——近似于粒子在不考虑内部力的情况下想要去的位置。"（2026-11-16 讲稿 01:20–01:26）
:::

## 2.8 隐式欧拉 = 能量最小化 {#spring-energy-minimization}

这是本章最重要的一个洞察：**隐式欧拉不是"另一种近似积分"，而是每一步解一个能量最小化问题。**

### 2.8.1 构造目标函数

$$g(\mathbf{x})=\frac{1}{2h^{2}}\left\|\mathbf{x}-\mathbf{y}\right\|_{M}^{2}+E(\mathbf{x}),\qquad \left\|\mathbf{x}\right\|_{M}^{2}=\mathbf{x}^{\top}M\mathbf{x}$$

其中 $E(\mathbf{x})=\sum_{\{i,j\}}E_{ij}$ 是所有弹簧势能之和。

- **第一项是惯性项（inertia）**：$\tfrac{1}{2h^2}\|\mathbf{x}-\mathbf{y}\|_M^2$ 度量"最终位置 $\mathbf{x}$ 偏离惯性预测位置 $\mathbf{y}$ 有多远"，并按质量加权（质量大的粒子更"不愿意"偏离）。$1/h^2$ 是量纲上的必要因子：$h$ 越小，惯性项越重，$\mathbf{x}$ 被钉在 $\mathbf{y}$ 附近（时间步越小越接近显式欧拉）。
- **第二项是弹性项（elasticity）**：弹簧势能，$\mathbf{x}$ 越偏离原长越大。

### 2.8.2 为什么 $\arg\min g$ 就是隐式欧拉

对 $g$ 求梯度，用到 $\mathbf{f}^{\text{int}}(\mathbf{x})=-\dfrac{\mathrm{d}E}{\mathrm{d}\mathbf{x}}$：

$$\nabla g(\mathbf{x})=\frac{1}{h^{2}}M\left(\mathbf{x}-\mathbf{y}\right)-\mathbf{f}^{\text{int}}(\mathbf{x})$$

令 $\nabla g(\mathbf{x})=\mathbf{0}$：

$$\frac{1}{h^{2}}M\left(\mathbf{x}-\mathbf{y}\right)=\mathbf{f}^{\text{int}}(\mathbf{x})
\;\Longleftrightarrow\;
\mathbf{x}-\mathbf{y}-h^{2}M^{-1}\mathbf{f}^{\text{int}}(\mathbf{x})=\mathbf{0}
\;\Longleftrightarrow\;
\mathbf{x}=\mathbf{y}+h^{2}M^{-1}\mathbf{f}^{\text{int}}(\mathbf{x})$$

最后一式正是 2.7 推导出的隐式欧拉方程。因此

$$\boxed{\;\mathbf{x}^{n+1}=\arg\min_{\mathbf{x}}g(\mathbf{x})=\arg\min_{\mathbf{x}}\left[\frac{1}{2h^{2}}\left\|\mathbf{x}-\mathbf{y}\right\|_{M}^{2}+E(\mathbf{x})\right]\;}$$

"令梯度为零"与"求极小"等价，前提是 $g$ 在该点附近是凸的——这一点在 2.11.3 讨论 Hessian 时会再回到。

::: pitfall
【易错点】课件 p.26 与 p.37 把 $\mathbf{f}^{\text{int}}$ 写成了 $\dfrac{\mathrm{d}E}{\mathrm{d}x}$，**漏了负号**。正确关系是 $\mathbf{f}^{\text{int}}=-\dfrac{\mathrm{d}E}{\mathrm{d}x}$。做题时若照抄正号，$\nabla g$ 的第二项会变成 $+\mathbf{f}^{\text{int}}$，整个方程反号。课件 p.37 的 $\nabla g$ 一行排版也有错乱（印成了 $\tfrac{1}{h^2}M-\left(\mathbf{x}^{(k)}-\mathbf{y}\right)\mathbf{f}(\mathbf{x}^{(k)})$），正确形式是 $\tfrac{1}{h^2}M\left(\mathbf{x}^{(k)}-\mathbf{y}\right)-\mathbf{f}^{\text{int}}\left(\mathbf{x}^{(k)}\right)$。
:::

### 2.8.3 为什么这解释了"任意时间步都稳定"

$g$ 的两项都是**非负**的（$\|\cdot\|_M^2\ge0$，$E\ge0$），所以 $g$ 有下界 $0$，最小值一定存在。课件 p.26 因此直接给出结论：**Stable under any timestep size（任意时间步长下都稳定）**。$h$ 大只会让惯性项变轻、解更偏向"让弹簧松弛"，而不会让能量无限增长。

更严格地说，隐式欧拉每一步都在**消耗**机械能。对凸势能 $U$ 可以证明（记 $\mathbf{f}_{n+1}=\mathbf{f}(\mathbf{x}^{n+1})$，$\mathbf{v}^{n}=\mathbf{v}^{n+1}-hM^{-1}\mathbf{f}_{n+1}$）：

$$
\begin{aligned}
E^{n+1}-E^{n}
&=\tfrac12\left\|\mathbf{v}^{n+1}\right\|_M^2-\tfrac12\left\|\mathbf{v}^{n}\right\|_M^2+U(\mathbf{x}^{n+1})-U(\mathbf{x}^{n})\\
&\le \Big[h\left(\mathbf{v}^{n+1}\right)^{\top}\mathbf{f}_{n+1}-\tfrac12h^{2}\mathbf{f}_{n+1}^{\top}M^{-1}\mathbf{f}_{n+1}\Big]
   +\Big[-h\,\mathbf{f}_{n+1}^{\top}\mathbf{v}^{n+1}\Big]\\
&=-\tfrac12h^{2}\mathbf{f}_{n+1}^{\top}M^{-1}\mathbf{f}_{n+1}\le 0
\end{aligned}
$$

第一个括号来自展开 $\mathbf{v}^n$ 的动能项，第二个括号来自凸性 $U(\mathbf{x}^n)\ge U(\mathbf{x}^{n+1})+\nabla U(\mathbf{x}^{n+1})^\top(\mathbf{x}^n-\mathbf{x}^{n+1})$。所以机械能单调不增，耗散量恰好是 $\tfrac12h^2\|\mathbf{f}\|_{M^{-1}}^2$：$h$ 越大，每步耗散越多——隐式欧拉是一个"数值阻尼"。

（弹簧势能 $\tfrac12k(\|\mathbf{x}_{ij}\|-l_0)^2$ 在压缩时并非凸函数，所以上式是"凸势能下严格成立、弹簧质点情形数值上观察到单调下降"，见 2.5 的验证表。）

::: teacher
【教师强调】"隐式欧拉是无条件稳定的，机械能一定不会增加，一定是减少。"（2026-11-16 讲稿 01:26–01:32）

"现在整体软体都是倾向于用隐式欧拉方法去做，这适用于我们后续软体方向的比如说 FEM……其他跟碰撞相关的一些势能的方法。"（2026-11-24 讲稿 00:39–00:41）

老师还强调这个构造"适用于任何系统，不只是弹簧质点"——只要能写出能量 $E(\mathbf{x})$，就能用同一套隐式欧拉框架。（2026-11-16 讲稿 01:26–01:32）
:::

::: exam
【可能考法】给出一个两粒子一弹簧系统，写出 $g(\mathbf{x})$，求 $\nabla g$ 并验证 $\nabla g=\mathbf{0}$ 等价于隐式欧拉方程；或解释 $g$ 的两项各代表什么、为什么隐式欧拉无条件稳定。
:::

## 2.9 数值求解器 {#spring-numerical-solver}

$g$ 是 $3n$ 维的非线性函数，$\arg\min$ 没有闭式解，必须迭代。

### 2.9.1 牛顿法 {#spring-newton}

从初值 $\mathbf{x}^{(1)}$ 出发，反复做

$$\mathbf{x}^{(k+1)}=\mathbf{x}^{(k)}-H(g)^{-1}\nabla g\left(\mathbf{x}^{(k)}\right),\qquad H(g)=\nabla^{2}g$$

直到收敛。一维图像是：令 $f(x)=\dfrac{\mathrm{d}g}{\mathrm{d}x}=\nabla g$，我们要找 $f(x)=0$ 的根；牛顿法用当前点的**切线**与 $x$ 轴的交点作为下一个猜测。

![牛顿法的几何解释：$f(x)=\mathrm{d}g/\mathrm{d}x=\nabla g$ 的曲线与横轴的交点就是极小点，牛顿法用切线逼近该交点。课件 18-simulation.pdf p.27](../../assets/images/ch02-newton.png)

$H(g)^{-1}\nabla g$ 的含义是"把梯度按各方向的曲率重新缩放"：曲率大的方向（势能很"陡"）走一小步，曲率小的方向走一大步。对比梯度下降 $\mathbf{x}^{(k+1)}=\mathbf{x}^{(k)}-\alpha\nabla g$，步长 $\alpha$ 要人工调，3n 维问题里常需要上百次迭代；牛顿法用 Hessian 自动给出各方向该走多远，通常几次迭代就收敛。

::: teacher
【教师强调】"梯度下降可能需要一百次迭代才能收敛，牛顿法用 Hessian 当步长……Lab 要求大家自己把 Hessian 组装出来，框架已经提供了矩阵求解器/求逆，大家主要就是构造这个 $3n\times3n$ 的 Hessian。"（2026-11-16 讲稿 01:32–01:40）
:::

### 2.9.2 牛顿法的三笔代价 {#spring-newton-bottleneck}

| 代价 | 内容 | 为什么贵 |
|---|---|---|
| 算 Hessian | 每一步（每个牛顿迭代）都要算 $H(g)\in\mathbb{R}^{3n\times3n}$ | 维度随粒子数**平方**增长；每根弹簧贡献 4 个 $3\times3$ 块 |
| 解矩阵方程 | 每一步都要解 $H(g)\,\delta\mathbf{x}=-\nabla g$ | 课件原文：Solve Matrix equation at every step (**main bottleneck**) |
| 线搜索 | 沿牛顿方向做回溯线搜索，防止过冲 | 牛顿方向只是局部近似，跨步太大会让 $g$ 反而变大 |

完整的带线搜索牛顿求解器（课件 p.28 的 Algorithm 2）：

![Algorithm 2：带回溯线搜索的牛顿求解器。课件 18-simulation.pdf p.28](../../assets/images/ch02-newton-alg.png)

```text
x^(1) := y                                  # 用惯性预测位置作初值
g(x^(1)) := evalObjective(x^(1))
for k = 1, ..., numIterations:
    grad  := evalGradient(x^(k))            # (1/h^2) M (x^(k) - y) - f_int(x^(k))
    H     := evalHessian(x^(k))             # (1/h^2) M + H_E(x^(k))
    dx    := -H^{-1} grad                   # 解线性方程组，实际中用 CG 等迭代法
    alpha := 1 / beta
    repeat                                # 回溯线搜索
        alpha  := beta * alpha
        x^(k+1) := x^(k) + alpha * dx
        g(x^(k+1)) := evalObjective(x^(k+1))
    until g(x^(k+1)) <= g(x^(k)) + gamma * alpha * grad^T dx
```

线搜索的判据 $g(\mathbf{x}^{(k+1)})\le g(\mathbf{x}^{(k)})+\gamma\alpha\nabla g^\top\delta\mathbf{x}$ 是 Armijo 充分下降条件：要求新点的函数值至少下降到"沿方向线性外推"的程度。$\beta\in(0,1)$ 是回溯因子（每次把步长乘 $\beta$），$\gamma\in(0,1)$（常取 $10^{-4}$）控制"要求下降多少"。

### 2.9.3 其他求解器 {#spring-linear-solvers}

课件 p.29 把求解器分成两类：

| 求解对象 | 方法 | 说明 |
|---|---|---|
| 非线性方程组 | 牛顿法（Newton's methods） | 二阶收敛，但要算 Hessian 并解方程 |
| | 拟牛顿法（Quasi-Newton）、BFGS | 不显式构造 Hessian，用梯度差分逐步近似，省内存 |
| 矩阵方程（线性 / 二次方程组） | Jacobi / Gauss-Seidel 迭代 | 逐元素更新，实现简单，并行性好（Jacobi） |
| | 共轭梯度（Conjugate Gradient, CG） | 只需矩阵-向量乘，适合稀疏对称正定系统 |
| | 多重网格（Multigrid） | 粗细网格交替，快速消除低频误差 |

结论一句话：**No one general optimal solver for all problems**（不存在对所有问题都最优的通用求解器）。实际工程中常见组合是"牛顿法做外层非线性迭代 + CG 做内层线性求解"。

::: teacher
【教师强调】"数值仿真在这个方向上发展出了无数多 solver……Lab 里直接调用 Eigen 的 CG 迭代器，Taichi 里也有很多 CG 实现。"（2026-11-16 讲稿 01:38–01:40）
:::

### 2.9.4 隐式欧拉的效果 {#spring-implicit-results}

![隐式欧拉的结果：布料（cloth）与弹性杆（rod）都能稳定下垂、不再飞走。课件 18-simulation.pdf p.30](../../assets/images/ch02-implicit-result.png)

![弹簧质点系统在大规模布料仿真中的效果（Huamin Wang, SIGGRAPH 2021，GPU 上实现亚毫米级布料褶皱）。课件 18-simulation.pdf p.31](../../assets/images/ch02-cloth-wrinkles.png)

课件还指出游戏 BeamNG 的车辆软体也基于弹簧质点（p.32，纯效果展示，不作考点）。

## 2.10 自拟示例：两粒子一弹簧的显式欧拉手算 {#spring-worked-example}

::: convention
【自拟示例】本例为讲义自拟，用于练习手算；课件未提供对应的数值算例。全部数值由 `VCI_Review/work/ch02_example.py` 用 numpy 复算验证。
:::

**设置**：两个粒子，一根弹簧；$y$ 轴向上。

| 量 | 取值 |
|---|---|
| 粒子 0 | 钉死在原点 $\mathbf{x}_0=(0,0,0)$，不运动、不受力 |
| 粒子 1 | 初始 $\mathbf{x}_1=(0,-1,0)$，$\mathbf{v}_1=\mathbf{0}$，$m=1$ |
| 弹簧 | 原长 $l_0=1$（所以初始恰为原长，弹簧力为 0），劲度系数 $k=10$ |
| 重力 | $\mathbf{g}=(0,-10,0)$，故 $\mathbf{f}^{\text{ext}}=m\mathbf{g}=(0,-10,0)$ |
| 时间步 | $h=\Delta t=0.1$ |

**每一步要做的事**（显式欧拉）：

1. 用**当前**位置算弹簧力：$\mathbf{x}_{10}=\mathbf{x}_0-\mathbf{x}_1=(0,-y_1,0)$，$d=\|\mathbf{x}_{10}\|$，$\mathbf{f}_{10}=k(d-l_0)\dfrac{\mathbf{x}_{10}}{d}$；
2. 合力 $\mathbf{f}=\mathbf{f}_{10}+m\mathbf{g}$；
3. 位置用**旧速度**更新：$y_1\leftarrow y_1+h\,v_1$；
4. 速度用刚算出的合力更新：$v_1\leftarrow v_1+h\,f_y/m$。

**逐步结果**（第 $n$ 行列出 $t_n$ 时刻的状态，以及此刻算出的力；第 4 行是走完 4 步后的状态）：

| 步 $n$ | $y_1$ | $v_1$ | $\|\mathbf{x}_{10}\|$ | 弹簧力 $f_y$ | 合力 $f_y$ | 总机械能 $E$ |
|---|---|---|---|---|---|---|
| 0 | $-1.0000$ | $0.0000$ | $1.0000$ | $0.0000$ | $-10.0000$ | $-10.0000$ |
| 1 | $-1.0000$ | $-1.0000$ | $1.0000$ | $0.0000$ | $-10.0000$ | $-9.5000$ |
| 2 | $-1.1000$ | $-2.0000$ | $1.1000$ | $+1.0000$ | $-9.0000$ | $-8.9500$ |
| 3 | $-1.3000$ | $-2.9000$ | $1.3000$ | $+3.0000$ | $-7.0000$ | $-8.3450$ |
| 4 | $-1.5900$ | $-3.6000$ | $1.5900$ | — | — | $-7.6795$ |

逐步核对（以第 1 步为例）：

- $n=0$：$\mathbf{x}_{10}=(0,1,0)$，$d=1=l_0$，弹簧力为 0；合力 $=0+(-10)=-10$；
- 位置：$y_1=-1+0.1\times 0=-1.0000$（**旧速度为 0，所以这一步位置没动**）；
- 速度：$v_1=0+0.1\times(-10)/1=-1.0000$；
- 能量：$E=\tfrac12mv^2+\tfrac12k(d-l_0)^2-m\mathbf{g}\cdot\mathbf{x}_1=0+0+(-10)=-10$。
- $n=1$：位置仍为 $-1$，弹簧力仍为 0，合力仍为 $-10$；位置 $-1+0.1\times(-1)=-1.1$；速度 $-1+0.1\times(-10)=-2.0$。此时 $d=1.1$，弹簧力 $=10\times0.1=+1.0$（向上拉），合力 $=1-10=-9$。

能量从 $-10$ 一路升到 $-7.68$，单调增长——这就是 2.5 节结论的直接体现。平衡位置在 $y=-2$（$k(d-l_0)=mg\Rightarrow d=2$），此时总机械能 $E=-15$。

**同一个系统走隐式欧拉第一步**（单自由度，有闭式解）：惯性预测位置

$$\mathbf{y}=\mathbf{x}^{0}+h\mathbf{v}^{0}+h^{2}\mathbf{g}=(0,-1.1,0)$$

设 $s=y_1^{1}<0$，则 $E=\tfrac12k(-s-l_0)^2$，$g(s)=\tfrac{m}{2h^2}(s-y_s)^2+\tfrac12k(-s-l_0)^2$，令 $\mathrm{d}g/\mathrm{d}s=0$：

$$\frac{m}{h^{2}}(s-y_s)+k(s+l_0)=0\;\Longrightarrow\; s=\frac{\dfrac{m}{h^{2}}y_s-k l_0}{\dfrac{m}{h^{2}}+k}=\frac{100\times(-1.1)-10}{100+10}=-1.090909$$

$$\mathbf{v}^{1}=\frac{\mathbf{x}^{1}-\mathbf{x}^{0}}{h}=(0,-0.909091,0)$$

对比显式欧拉同一步的 $y_1=-1.0000$、$v_1=-1.0000$：隐式欧拉**走得更少、更保守**，因为它已经预见到步末弹簧会被拉长、要往回拉。

**隐式欧拉能量验证**（同一系统跑 50 步，见 2.5 的表）：$h=0.05$ 时能量从 $-10$ 降到 $-13.55$，$h=0.1$ 时降到 $-14.96$，$h\ge0.3$ 时直接到 $-15.00$（平衡值）——步长越大数值阻尼越强，但**始终不会爆炸**。

::: pitfall
【易错点】手算这类题最容易犯的四个错：

1. **弹簧力方向**：$\mathbf{x}_{ij}=\mathbf{x}_j-\mathbf{x}_i$。本例中 $\mathbf{x}_{10}=\mathbf{x}_0-\mathbf{x}_1=(0,+1,0)$ 方向向上，粒子 1 在原点下方，所以弹簧被拉伸时 $\mathbf{f}_{10}$ 向上（$+y$）。若误写成 $\mathbf{x}_1-\mathbf{x}_0$ 就会得到向下的力，符号全反。
2. **除以质量**：速度更新是 $v\leftarrow v+h f/m$。本例 $m=1$ 才看起来"不用除"，换成 $m=2$ 或 $m=0.5$ 时漏除会让结果整体错 $2$ 倍。
3. **更新顺序**：位置更新必须用**旧**速度 $v^n$，不能用刚算出的新速度。用新速度就变成了辛欧拉，数值行为完全不同。
4. **$\Delta t$ 的影响**：$h$ 翻倍，位移项 $\propto h$、速度项 $\propto h$、而"力→位移"的耦合项 $\propto h^2$。所以 $h$ 越大，位置与力之间的滞后越严重，越容易看到 2.5 节的爆炸。
:::

::: mastery
【掌握要求】需要：记忆（显式/隐式欧拉公式、$g$ 的两项）、计算（两粒子一弹簧的逐步手算、$\mathbf{y}$ 的计算）、推导（$\nabla g=\mathbf{0}$ 等价于隐式欧拉）、辨析（显式 vs 隐式的稳定性与代价）。
:::

## 2.11 导数附录：梯度、Jacobian、Hessian {#spring-derivatives}

课件第 35–37 页是附录，但 Hessian 的组装是 Lab 4 的核心，必须掌握。

### 2.11.1 梯度 {#spring-gradient}

对标量函数 $f(\mathbf{x})\in\mathbb{R}$，$\mathbf{x}=(x,y,z)^\top$：

$$\mathrm{d}f=\frac{\partial f}{\partial x}\mathrm{d}x+\frac{\partial f}{\partial y}\mathrm{d}y+\frac{\partial f}{\partial z}\mathrm{d}z=\nabla f(\mathbf{x})^\top\mathrm{d}\mathbf{x},
\qquad
\nabla f(\mathbf{x})=\left[\frac{\partial f}{\partial x},\ \frac{\partial f}{\partial y},\ \frac{\partial f}{\partial z}\right]^\top$$

梯度是 $f$ **增长最快**的方向，并且**垂直于等值面**（isosurface，$f(\mathbf{x})=c$ 的点集）。原因：沿等值面移动时 $\mathrm{d}f=0$，即 $\nabla f^\top\mathrm{d}\mathbf{x}=0$ 对任意切向位移成立，所以 $\nabla f$ 沿法向。

![梯度与等值面：$f=0,1,2,3,4$ 的等值面（曲线）与梯度向量 $\nabla f$，梯度垂直于等值面、指向 $f$ 增长最快的方向。课件 18-simulation.pdf p.35](../../assets/images/ch02-gradient.png)

本课程反复用到的一个具体导数：

$$\frac{\partial\left\|\mathbf{x}\right\|}{\partial\mathbf{x}}
=\frac{\partial\left(\mathbf{x}^\top\mathbf{x}\right)^{1/2}}{\partial\mathbf{x}}
=\frac{1}{2}\left(\mathbf{x}^\top\mathbf{x}\right)^{-1/2}\frac{\partial\mathbf{x}^\top\mathbf{x}}{\partial\mathbf{x}}
=\frac{1}{2}\cdot\frac{2\mathbf{x}^\top}{\left\|\mathbf{x}\right\|}
=\frac{\mathbf{x}^\top}{\left\|\mathbf{x}\right\|}$$

注意结果是一个**行向量**（$1\times3$），这正是 2.2 节 $\mathbf{f}_{ij}$ 里方向归一化因子的来源。

### 2.11.2 Jacobian 与 Hessian {#spring-jacobian-hessian}

对向量函数 $\mathbf{f}(\mathbf{x})=[f,g,h]^\top\in\mathbb{R}^3$，**Jacobian** 是它的"导数"：

$$J(\mathbf{x})=\frac{\partial\mathbf{f}}{\partial\mathbf{x}}=
\begin{bmatrix}
\partial f/\partial x & \partial f/\partial y & \partial f/\partial z\\
\partial g/\partial x & \partial g/\partial y & \partial g/\partial z\\
\partial h/\partial x & \partial h/\partial y & \partial h/\partial z
\end{bmatrix}$$

（一般情形下 $\mathbf{f}:\mathbb{R}^n\to\mathbb{R}^m$ 的 Jacobian 是 $m\times n$ 矩阵。）

**Hessian** 是标量函数梯度的 Jacobian，即二阶导数矩阵：

$$H=J\left(\nabla f(\mathbf{x})\right)=
\begin{bmatrix}
\partial^{2}f/\partial x^{2} & \partial^{2}f/\partial x\partial y & \partial^{2}f/\partial x\partial z\\
\partial^{2}f/\partial x\partial y & \partial^{2}f/\partial y^{2} & \partial^{2}f/\partial y\partial z\\
\partial^{2}f/\partial x\partial z & \partial^{2}f/\partial y\partial z & \partial^{2}f/\partial z^{2}
\end{bmatrix}$$

在仿真里：$\nabla g$ 的 Jacobian 就是 $H(g)=\nabla^2g=\tfrac{1}{h^2}M+H_E$，其中

$$H_E(\mathbf{x})=\frac{\partial^{2}E}{\partial\mathbf{x}^{2}}=\sum_{\{i,j\}}\begin{bmatrix}\dfrac{\partial^{2}E}{\partial\mathbf{x}_i^{2}} & \dfrac{\partial^{2}E}{\partial\mathbf{x}_i\partial\mathbf{x}_j}\\[2mm] \dfrac{\partial^{2}E}{\partial\mathbf{x}_i\partial\mathbf{x}_j} & \dfrac{\partial^{2}E}{\partial\mathbf{x}_j^{2}}\end{bmatrix}$$

（课件 p.37 写成 $\dfrac{\partial^{2}g}{\partial\mathbf{x}^{2}}=\dfrac{1}{h^{2}}M+H(\mathbf{x})$。）

### 2.11.3 单个弹簧的 Hessian {#spring-hessian-single}

取一根弹簧，$\mathbf{x}_{01}=\mathbf{x}_0-\mathbf{x}_1$，$d=\|\mathbf{x}_{01}\|$，$E=\tfrac{k}{2}(d-L)^2$。课件 p.36 给出（注意这里用 $L$ 表示原长，$\mathbf{f}_e$ 是粒子 0 受到的力）：

$$\mathbf{f}(\mathbf{x})=-\nabla E(\mathbf{x})=
\begin{bmatrix}-\nabla_0E\\ -\nabla_1E\end{bmatrix}
=\begin{bmatrix}\mathbf{f}_e\\ -\mathbf{f}_e\end{bmatrix},
\qquad
\mathbf{f}_e=-k\left(d-L\right)\frac{\mathbf{x}_{01}}{d}$$

$$\frac{\partial^{2}E}{\partial\mathbf{x}^{2}}=
\begin{bmatrix}
\dfrac{\partial^{2}E}{\partial\mathbf{x}_0^{2}} & \dfrac{\partial^{2}E}{\partial\mathbf{x}_0\partial\mathbf{x}_1}\\[2mm]
\dfrac{\partial^{2}E}{\partial\mathbf{x}_0\partial\mathbf{x}_1} & \dfrac{\partial^{2}E}{\partial\mathbf{x}_1^{2}}
\end{bmatrix}
=
\begin{bmatrix}H_e & -H_e\\ -H_e & H_e\end{bmatrix}$$

$$H_e=k\frac{\mathbf{x}_{01}\mathbf{x}_{01}^\top}{d^{2}}+k\left(1-\frac{L}{d}\right)\left(\mathbf{I}-\frac{\mathbf{x}_{01}\mathbf{x}_{01}^\top}{d^{2}}\right)$$

![单个弹簧的能量、力与切向刚度（Tangent stiffness）Hessian 的推导框。课件 18-simulation.pdf p.36](../../assets/images/ch02-spring-deriv.png)

**闭式怎么来的**：令 $\mathbf{n}=\mathbf{x}_{01}/d$。$\nabla_{\mathbf{x}_{01}}E=k(d-L)\mathbf{n}$，再对 $\mathbf{x}_{01}$ 求导，$\partial\mathbf{n}/\partial\mathbf{x}_{01}=\tfrac{1}{d}(\mathbf{I}-\mathbf{n}\mathbf{n}^\top)$，于是

$$\frac{\partial^{2}E}{\partial\mathbf{x}_{01}^{2}}
=k\,\mathbf{n}\mathbf{n}^\top+k(d-L)\frac{1}{d}\left(\mathbf{I}-\mathbf{n}\mathbf{n}^\top\right)
=k\,\mathbf{n}\mathbf{n}^\top+k\left(1-\frac{L}{d}\right)\left(\mathbf{I}-\mathbf{n}\mathbf{n}^\top\right)$$

因为 $\mathbf{x}_{01}$ 对 $\mathbf{x}_0$ 的导数是 $+I$、对 $\mathbf{x}_1$ 的导数是 $-I$，所以 $\partial^2E/\partial\mathbf{x}_0^2=\partial^2E/\partial\mathbf{x}_1^2=H_e$，$\partial^2E/\partial\mathbf{x}_0\partial\mathbf{x}_1=-H_e$。

**$H_e$ 两项的物理含义**（很容易被问到）：

| 项 | 形式 | 含义 |
|---|---|---|
| 拉伸/压缩刚度 | $k\,\mathbf{n}\mathbf{n}^\top$（秩 1） | 沿弹簧轴向的刚度，只在 $\mathbf{n}$ 方向起作用 |
| 几何刚度 | $k(1-L/d)(\mathbf{I}-\mathbf{n}\mathbf{n}^\top)$ | 垂直于弹簧方向、把粒子"拉回轴线"的刚度 |

- 拉伸（$d>L$）：系数为正，$H_e$ 半正定，$g$ 局部凸，牛顿法表现好；
- 压缩（$d<L$）：系数为负，$H_e$ **不定**（负特征值），$g$ 非凸，牛顿法可能收敛到鞍点或直接发散——这是实际布料仿真里需要线搜索（2.9.2）的主要原因之一；
- $d=L$（原长）：几何刚度为 0，$H_e$ 退化为秩 1 矩阵，$H(g)$ 接近奇异，解方程会变困难。

数值验证（`ch02_example.py` 第 4 项，$k=7$、$L=1.3$、随机取 $\mathbf{x}_i,\mathbf{x}_j$）：闭式 $H_e$ 与中心差分得到的数值 Hessian 最大误差 $2.5\times10^{-7}$；解析梯度与数值梯度误差 $2.2\times10^{-11}$；$\mathbf{f}_{ij}=-\nabla_{\mathbf{x}_i}E_{ij}$ 误差为 0。

### 2.11.4 多弹簧 Hessian 的组装 {#spring-hessian-assembly}

系统有 $n$ 个粒子、若干弹簧时，$H_E\in\mathbb{R}^{3n\times3n}$ 是所有弹簧 Hessian 的**累加**：

$$H_E(\mathbf{x})=\sum_{e=\{i,j\}}
\begin{bmatrix}
\dfrac{\partial^{2}E_e}{\partial\mathbf{x}_i^{2}} & \dfrac{\partial^{2}E_e}{\partial\mathbf{x}_i\partial\mathbf{x}_j}\\[2mm]
\dfrac{\partial^{2}E_e}{\partial\mathbf{x}_i\partial\mathbf{x}_j} & \dfrac{\partial^{2}E_e}{\partial\mathbf{x}_j^{2}}
\end{bmatrix}
=\sum_{e=\{i,j\}}\begin{bmatrix}H_e & -H_e\\ -H_e & H_e\end{bmatrix}$$

![多弹簧 Hessian 的组装：每根弹簧贡献 $[H_e,-H_e;-H_e,H_e]$ 四个 $3\times3$ 块，累加到 $3n\times3n$ 矩阵的对应位置。课件 18-simulation.pdf p.37](../../assets/images/ch02-hessian-assemble.png)

**关键实现逻辑**（Lab 4 的核心）：对每根弹簧 $e=(i,j)$，算出 $3\times3$ 的 $H_e$，然后**加**到全局矩阵的四个位置：

```text
for 每根弹簧 e = (i, j):
    He = k * (x_ij x_ij^T)/|x_ij|^2 + k*(1 - L/|x_ij|) * (I - (x_ij x_ij^T)/|x_ij|^2)
    H[3i:3i+3, 3i:3i+3] +=  He        # 粒子 i 的对角块
    H[3j:3j+3, 3j:3j+3] +=  He        # 粒子 j 的对角块
    H[3i:3i+3, 3j:3j+3] -=  He        # (i, j) 交叉块
    H[3j:3j+3, 3i:3i+3] -=  He        # (j, i) 交叉块
```

注意"**加**"而不是"赋值"：一个粒子可能连着多根弹簧，它的对角块要累加所有相连弹簧的 $H_e$。数值验证（3 粒子、2 根弹簧）：组装结果与数值 Hessian 最大误差 $1.3\times10^{-6}$，块稀疏结构为

```text
# # .
# # #
. # #
```

即粒子 1 的对角块被弹簧 (0,1) 与 (1,2) 各贡献一次，交叉块只在有弹簧直接相连的粒子之间非零。

::: teacher
【教师强调】"单个弹簧的 Hessian 是 $[H_e,-H_e;-H_e,H_e]$ 这样一个 $2\times2$ 块结构；很多弹簧的时候，就把每个弹簧的 Hessian 累加到 $\mathbf{x}_i$、$\mathbf{x}_j$ 对应的对角位置上。"（2026-11-16 讲稿 01:51–01:54）
:::

## 2.12 Lab 4：隐式欧拉 + Hessian 组装的实现 {#spring-lab4}

Lab 4 的物理仿真部分要求：实现弹簧质点系统的隐式欧拉求解，组装并求解 Hessian，最终得到一个布料仿真（cloth simulation）。框架已经提供矩阵求解器，需要自己写的是能量、梯度、Hessian 的计算与组装。

一个时间步的完整流程：

```python
def implicit_euler_step(x, v, h, M, edges, k, l0, f_ext):
    # 1) 惯性预测位置：y = x + h v + h^2 M^{-1} f_ext
    y = x + h * v + h * h * np.linalg.solve(M, f_ext)

    # 2) 牛顿迭代求 argmin g(x) = (1/2h^2)||x-y||_M^2 + E(x)
    xk = y.copy()
    for it in range(max_iters):
        E, grad_E = energy_and_gradient(xk, edges, k, l0)   # grad_E = dE/dx = -f_int
        grad = (M @ (xk - y)) / (h * h) + grad_E             # nabla g = (1/h^2)M(x-y) - f_int
        if np.linalg.norm(grad) < tol:
            break
        H = np.zeros((3 * n, 3 * n))
        H += M / (h * h)                                     # 惯性项的 Hessian
        for (i, j) in edges:                                 # 逐弹簧累加
            He = spring_hessian_block(xk[i], xk[j], k, l0)
            si, sj = slice(3*i, 3*i+3), slice(3*j, 3*j+3)
            H[si, si] += He;  H[sj, sj] += He
            H[si, sj] -= He;  H[sj, si] -= He
        dx = solve(H, -grad)                                 # 用框架提供的 CG / 稠密求解器
        g_k = 0.5 * (xk - y) @ M @ (xk - y) / (h * h) + E    # 当前目标函数值
        alpha = 1.0
        while objective(xk + alpha * dx, y, h, M, edges, k, l0) > g_k + 1e-4 * alpha * grad @ dx:
            alpha *= 0.5                                     # 回溯线搜索
        xk = xk + alpha * dx

    # 3) 由位置反推速度（隐式欧拉的位置方程）
    v = (xk - x) / h
    return xk, v
```

几个实现要点：

- **固定点（pinned particles）**：布料被钉住的顶点不参与优化。做法是把它们的 3 个自由度从 $\mathbf{x}$、$\nabla g$、$H$ 中剔除（只保留自由粒子），或把对应行/列置为单位行、梯度置 0。
- **不要显式求逆**：$H^{-1}\nabla g$ 要写成"解 $H\,\delta\mathbf{x}=-\nabla g$"。$H$ 规模 $3n\times3n$，$n=10^4$ 时是 $3\times10^4$ 阶矩阵，稠密求逆完全不可行，必须用 CG 之类的迭代法并利用稀疏性。
- **$H$ 对称**：$H_e$ 对称，$M$ 对角，所以 $H$ 对称；对称性是 CG 成立的前提，也可以只存上三角。
- **牛顿法初值**：取 $\mathbf{x}^{(1)}=\mathbf{y}$（课件 Algorithm 2 就是这么写的），因为 $h$ 不大时 $\mathbf{y}$ 已经很接近解。

::: teacher
【教师强调】"Lab 4 要实现我们弹簧质点算法它的 Hessian——就是一个隐式欧拉的一个求解，组装一下它的 Hessian，能够得到一个比较好的一个布料仿真。"（2026-12-07 讲稿 00:05–00:16）

老师还提到一个加速思路：有人（如刘天天老师的工作）用**固定的 Hessian**（不每步重算）来加速隐式欧拉。（2026-12-07 讲稿 00:15:14–00:16:13）

"代价是收敛变慢但省掉每步的组装开销"这一句是讲义的补充说明，讲稿只说了"算一个固定的海神而不是每一步就根据它的这个情况去改一下海神……来去加速我们的隐式欧拉"，没有讨论代价。
:::

## 2.13 与第 3 章的衔接 {#spring-fem-bridge}

弹簧质点的"空间离散化"很粗糙：能量被写成"弹簧长度偏离原长的平方"，而真实材料的能量来自**形变梯度**（deformation gradient）$\mathbf{F}$。有限元方法（Finite Element Method, FEM）换掉的就是这一块：

- 能量来自形变：$\Psi(\mathbf{F})=\mu\mathbf{F}:\mathbf{F}+\dfrac{\lambda}{2}\operatorname{tr}^2\mathbf{F}$（StVK、Neo-Hookean 等本构模型）；
- 力来自应力张量：$\rho\ddot{\mathbf{x}}=\nabla\cdot\boldsymbol{\sigma}+\mathbf{f}^{\text{ext}}$；
- 空间离散单元：一维用区间、二维用三角形/四边形、三维用四面体/立方体。

**时间离散化与数值求解器完全不变**——仍然是显式欧拉或隐式欧拉，仍然是"$\arg\min g$ + 牛顿法 + 解矩阵方程"。课件 p.34 的总结也是这三块：spatial discretization、temporal discretization、numerical solver。

::: teacher
【教师强调】"FEM 跟弹簧质点的区别只在空间离散化这一块……所有的仿真系统时间积分上都只用显式欧拉、隐式欧拉（以及辛欧拉），隐式欧拉是软体主流；流体甚至不需要隐式欧拉。"（2026-11-16 讲稿 01:49–01:50）
:::
