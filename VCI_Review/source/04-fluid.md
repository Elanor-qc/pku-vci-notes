# 第 4 章 流体仿真

流体是物理仿真里数学上最"重"的一类对象：它的控制方程是偏微分方程组，没有通用解析解，只能靠数值离散求解。本章先从纳维–斯托克斯方程出发，说明每一项的物理含义；再给出描述同一份流体的两种视角（拉格朗日与欧拉），并指出这个选择如何决定整个算法的形态；随后分别讲两条主线——基于粒子的光滑粒子流体动力学（Smoothed Particle Hydrodynamics，SPH）与基于网格的欧拉方法——其中欧拉方法会完整走一遍"空间离散 → 时间分裂 → 压力求解"的全流程，这是本章的重点；最后讨论自由表面追踪、烟雾与染料，以及把两种视角混合起来以降低数值误差的思路。

## 4.1 纳维–斯托克斯方程 {#fluid-ns-equation}

### 4.1.1 连续介质假设

流体在宏观上表现为连续分布的介质：任取一个足够大的小体积元，里面都有确定的质量、速度与压强。这个前提叫**连续介质假设**（continuum assumption）。它在图形学关心的尺度（厘米到米）上是成立的，因为此时一个小体积元里仍然含有天文数字的分子，统计平均后的物理量足够稳定；到了分子、原子尺度，物质本身就是离散的，假设失效，后面整套方程也就不再适用。

### 4.1.2 方程的各项与物理含义

不可压牛顿流体（Newtonian fluid，即应力与应变率成正比的流体）的运动由**纳维–斯托克斯方程**（Navier–Stokes equations，简称 NS 方程）控制：

$$\rho\frac{D\mathbf{v}}{Dt}=-\nabla p+\rho\mathbf{g}+\mu\nabla^{2}\mathbf{v}$$

这个方程就是牛顿第二定律 $ma=F$ 的"单位体积版本"：两边都是**单位体积上的力**，量纲为 $\mathrm{kg}/(\mathrm{m}^{2}\cdot\mathrm{s}^{2})=\mathrm{N}/\mathrm{m}^{3}$。逐项看：

| 项 | 含义 | 量纲 | 说明 |
|---|---|---|---|
| $\rho\dfrac{D\mathbf{v}}{Dt}$ | 质量密度 × 加速度 | $\mathrm{kg}/(\mathrm{m}^{2}\mathrm{s}^{2})$ | $D\mathbf{v}/Dt$ 是**物质导数**（material derivative），即"跟着这一小块物质"看到的速度变化率，单位 $\mathrm{m/s^{2}}$ |
| $-\nabla p$ | 压强梯度力 | $\mathrm{Pa/m}$ | 压强 $p$（单位 $\mathrm{Pa}=\mathrm{kg}/(\mathrm{m\cdot s^{2}})$）是标量场；负号表示力**从高压指向低压** |
| $\rho\mathbf{g}$ | 重力 | $\mathrm{kg}/(\mathrm{m}^{2}\mathrm{s}^{2})$ | $\mathbf{g}$ 为重力加速度向量（$\mathbb{R}^{3}$，约 $9.8\,\mathrm{m/s^{2}}$，方向向下） |
| $\mu\nabla^{2}\mathbf{v}$ | 粘性力 | $\mathrm{kg}/(\mathrm{m}^{2}\mathrm{s}^{2})$ | $\mu>0$ 是动力粘度（$\mathrm{Pa\cdot s}$），$\nabla^{2}$ 是拉普拉斯算子，对向量场逐分量作用 |

其中 $\rho$ 为密度（标量，不可压时为常数），$\mathbf{v}(\mathbf{x},t)$ 为速度场（$\mathbb{R}^{3}\to\mathbb{R}^{3}$）。

粘性项的物理意义是"抹平速度差异"。$\nabla^{2}\mathbf{v}$ 在某点处等于该点速度与周围平均速度之差的度量，所以粘性力总是把速度往邻域平均值拉，宏观表现为相邻流层之间的摩擦。蜂蜜流动慢是因为 $\mu$ 大；水流动快是因为 $\mu$ 小。

::: teacher
【教师强调】图形学里粘性项通常直接丢掉。理由是数值离散本身会引入误差，这些误差的表现形式与粘性项高度相似（都是让速度场被平滑、让动能损失），既然躲不掉，就不必再额外加一个真的粘性项。牛顿流体与非牛顿流体（血液、泥浆等）的区别不在本课程范围内。（2026-11-23 讲稿 00:17–00:20）
:::

### 4.1.3 左边是拉格朗日、右边是欧拉

NS 方程最容易被忽略、却决定了整个课程走向的一点是：**它的左端和右端用的是两套不同的描述语言。**

左端 $D\mathbf{v}/Dt$ 问的是"跟着这一小块物质，它的速度怎么变"——这是**拉格朗日视角**（Lagrangian perspective）。右端的 $\nabla p$、$\nabla^{2}\mathbf{v}$ 问的是"在空间这个固定位置上，场的变化率是多少"——这是**欧拉视角**（Eulerian perspective）。同一个方程里同时出现了两种视角，这正是下一节要处理的问题。

## 4.2 两种视角：拉格朗日与欧拉 {#fluid-lagrangian-eulerian}

描述同一个流体运动，有两种完全不同的取样方式。

**拉格朗日视角**跟着物质一起走。想象一只纸船顺流漂下，观察者坐在船上，记下"我"每一时刻的速度与受力。它关心的是"这一小块物质的状态怎么变"。离散化的自然结果是**粒子系统**：每个粒子存自己的质量、速度、位置，状态随粒子一起移动。

**欧拉视角**固定在空间某一点。想象河中间打了一根木桩，木桩上装着流速计，观察者站在原地，记下"流过我面前的速度是多少"。它关心的是"这个固定位置上的场怎么变"。离散化的自然结果是**网格**：每个格点存该处的密度、压强、速度，状态留在原地，物质流过它。

![左：纸船随水流漂走，船上的人记录自己的速度——拉格朗日视角；右：木桩固定在水中，桩上的传感器记录流过该点的速度——欧拉视角。课件 18-simulation.pdf p.41](../../assets/images/ch04-lagrangian-eulerian.png)

两种视角在数学上是等价的：同一个物理过程，换一种方式取样而已。但在计算机里实现时，两者的数据结构、离散格式、擅长与不擅长的东西完全不同。课程里把它们并列称为"两个视角"（two viewpoints），并明确指出：

| | 拉格朗日（Lagrangian） | 欧拉（Eulerian） |
|---|---|---|
| 存什么 | 每个粒子的质量、速度、位置 | 每个格点上的场值（标量或向量） |
| 状态随什么移动 | 随物质移动 | 留在空间固定位置 |
| 时间导数 | 物质导数 $Dq/Dt$ | 偏导数 $\partial q/\partial t$ |
| 典型方法 | SPH、质点法 | 有限差分网格法 |
| 优点 | 质量守恒天然成立；容易处理自由表面与大变形 | 误差可分析；求解压强（线性系统）方便 |
| 缺点 | 压强难求（需要状态方程近似） | 数值扩散严重；自由表面需额外追踪 |

::: teacher
【教师强调】老师明确说"左边是拉格朗日视角，右边是欧拉视角"，并强调两个视角是等价的；但也指出，"左拉格朗日、右欧拉"这一结构导致空间离散格式完全不同，这是图形学流体方向最重要的分歧点，也是后来出现混合方法的根源。（2026-11-23 讲稿 00:19–00:31）
:::

## 4.3 物质导数 {#fluid-material-derivative}

### 4.3.1 定义与推导

欧拉视角存的是场 $q(\mathbf{x},t)$——可以是速度、密度、温度、浓度等任意被流体携带的物理量。但牛顿第二定律说的是"跟着一小块物质，它的动量怎么变"，所以必须把"跟着物质看"的变化率用"在固定点看"的变化率表达出来。这个量叫**物质导数**（material derivative），也叫**拉格朗日导数**（Lagrangian derivative）。

先在一维里做。设速度为 $v(x,t)$，一小块物质在时间 $Dt$ 内从 $x$ 移动到 $x+Dx$。它的速度变化既来自"它自己所在位置的场随时间变化"，也来自"它跑到了一个新的位置、而新位置的场值不同"。把这两部分加起来再除以 $Dt$：

$$\frac{Dv}{Dt}=\frac{\dfrac{\partial v}{\partial x}Dx+\dfrac{\partial v}{\partial t}Dt}{Dt}=\frac{\partial v}{\partial x}\frac{Dx}{Dt}+\frac{\partial v}{\partial t}=\frac{\partial v}{\partial t}+v\frac{\partial v}{\partial x}$$

其中 $Dx/Dt=v$ 就是这块物质自己的速度。推广到三维、并把 $v$ 换成任意被物质携带的标量或向量场 $q$，得到**物质导数公式**：

$$\boxed{\frac{Dq}{Dt}=\frac{\partial q}{\partial t}+\mathbf{v}\cdot\nabla q}$$

- $\partial q/\partial t$：**欧拉导数**（Eulerian derivative），固定位置上的场随时间的变化率；
- $\mathbf{v}\cdot\nabla q$：**对流项**（advection term / convection term），物质被速度场搬运到别处、而那里的 $q$ 值不同所造成的变化率。

这个公式是本章后续所有内容的枢纽：NS 方程左端的 $D\mathbf{v}/Dt$ 展开后就会多出一个非线性对流项 $(\mathbf{v}\cdot\nabla)\mathbf{v}$，而正是这一项在欧拉网格上最难处理。

![同一股流动在 $t_n$ 与 $t_{n+1}$ 两个时刻的快照。绿色点固定在空间中（欧拉视角：它看到的速度箭头随时在变）；橙色点随流体移动（拉格朗日视角：它始终是同一块物质）。课件 18-simulation.pdf p.43](../../assets/images/ch04-material-derivative.png)

### 4.3.2 适用范围

公式 $Dq/Dt=\partial q/\partial t+\mathbf{v}\cdot\nabla q$ 对**任何被流体携带的物理量**都成立，不限于速度。密度、温度、染料浓度、涡量都可以。课程里明确点出这一点，是因为后面烟雾与染料一节会直接把它用在浓度场 $c$ 上。

需要注意的是，$\mathbf{v}\cdot\nabla q$ 这一项只在"场是固定在空间里的函数"这一前提下才有意义；如果本来就是按粒子存储的（拉格朗日），$q$ 跟着粒子走，$Dq/Dt$ 就是它的普通时间导数，对流项自动消失。

::: exam
【可能考法】给出一个具体的场（如 $q(x,y,t)=x^{2}+t$、$\mathbf{v}=(1,0)$），要求算出 $Dq/Dt$；或者给定一维速度场，要求写出对流项并说明它为什么是"邻居速度场变化"的来源。
:::

## 4.4 拉格朗日方法：光滑粒子流体动力学 {#fluid-sph-kernel}

### 4.4.1 从粒子到连续场：核函数

既然选拉格朗日视角，最直接的做法就是存一堆粒子，每个粒子存质量、速度、位置。但这样立刻遇到一个问题：**连续场在哪里？** 密度场、压强场都是连续函数，粒子系统里却只有一堆离散的点。

**光滑粒子流体动力学**（SPH）的回答是：用一个**核函数**（kernel function，也叫权重函数 weight function）把离散粒子的贡献"抹开"成连续场。核函数 $w$ 手工设计，需要满足三条性质：

1. **近处权重大、远处权重小**：离得越近的粒子对当前点的场值影响越大；
2. **全域积分为 1**：$\int w(\mathbf{x})\,d\mathbf{x}=1$，保证加权平均不会凭空放大或缩小总量（归一化条件）；
3. **有有限支撑半径**（clamped radius / compact support）：超过某个半径后权重严格为 0，这样求和只需在固定大小的邻域内进行，计算量可控。

![核函数 $W(|\mathbf{r}_i-\mathbf{r}_j|,h)$ 的形状：以粒子 $i$ 为中心的一个钟形曲面，支撑半径为 $s\cdot h$；落在支撑半径内的粒子 $j$（蓝色）才会被计入求和。课件 18-simulation.pdf p.46](../../assets/images/ch04-kernel-support.png)

课程给出的例子是多项式核（poly6 核）：

$$W_{\text{poly6}}(r)=\frac{315}{64\pi d^{9}}\begin{cases}(d^{2}-r^{2})^{3}, & 0\le r\le d\\[2pt] 0, & \text{otherwise}\end{cases}$$

其中 $r=|\mathbf{x}_j-\mathbf{x}_i|$ 是两个粒子之间的距离，$d$ 是支撑半径（单位与长度相同）。常数 $315/(64\pi d^{9})$ 就是归一化系数：它保证 $\int W_{\text{poly6}}=1$。

::: teacher
【教师强调】老师强调选高次多项式（poly6）而不是更简单的形式，是为了让核函数的一阶导数（梯度）和二阶导数（拉普拉斯）都存在且连续——后面所有场的微分都要靠对核函数求导得到。（2026-11-23 讲稿 00:34–00:43）
:::

### 4.4.2 密度场、压强场与它们的梯度 {#fluid-sph-fields}

有了核函数，密度场就是**邻域内粒子质量按核函数加权求和**：

$$\rho(\mathbf{x})=\sum_i m_i\,w\big(|\mathbf{x}-\mathbf{x}_i|\big)$$

- $m_i$ 是粒子 $i$ 的质量（kg），$w$ 是核函数（$\mathrm{m^{-3}}$，因为要满足 $\int w\,d\mathbf{x}=1$），因此 $\rho$ 的量纲是 $\mathrm{kg/m^{3}}$；
- 求和只需遍历支撑半径内的邻居，这正是核函数第 3 条性质带来的效率。

压强场用同样的思路，但要**按体积贡献加权**。粒子 $i$ 占据的体积是 $m_i/\rho_i$，所以它对压强场的贡献是 $p_i\cdot(m_i/\rho_i)$：

$$p(\mathbf{x})=\sum_i p_i\frac{m_i}{\rho_i}\,w\big(|\mathbf{x}-\mathbf{x}_i|\big)$$

压强梯度把求和号移进去即可，因为求和里只有核函数依赖位置 $\mathbf{x}$：

$$\nabla p(\mathbf{x})=\sum_i p_i\frac{m_i}{\rho_i}\,\nabla w\big(|\mathbf{x}-\mathbf{x}_i|\big)$$

**这是 SPH 最关键的设计**：一旦核函数可微，任意场的微分量（梯度、拉普拉斯）都能通过"对核函数求导"直接得到，不需要任何额外的差分格式。

![核函数（红）、它的一阶导数（绿）与二阶导数（蓝）随归一化距离 $r/h$ 的变化曲线，横轴范围 $[-1,1]$。课件 18-simulation.pdf p.47](../../assets/images/ch04-kernel-derivatives.png)

### 4.4.3 压强从哪来：状态方程与弱可压 {#fluid-sph-eos}

压强场 $p(\mathbf{x})$ 里的 $p_i$ 是每个粒子自己的压强，还需要一个公式把压强和密度联系起来。真实的水是不可压的，但在拉格朗日视角下很难直接求解不可压约束，所以 SPH 采用一个**经验的状态方程**（equation of state）：

$$p_i=k(\rho_i-\rho_0)^{\gamma}$$

- $\rho_0$ 是流体的静止密度（rest density）；
- $k>0$ 是刚度系数，决定"密度偏离一点、压强涨多少"；
- $\gamma$ 是绝热指数，形式上取自理想气体的绝热过程 $pV^{\gamma}=\text{const}$。

这个式子允许密度在 $\rho_0$ 附近小幅波动：密度被压缩得越厉害，压强越大，压强又把粒子推开，于是系统自动回到 $\rho_0$ 附近。这种"稍微可压一点"的近似叫**弱可压**（weakly compressible）。

::: teacher
【教师强调】老师指出，真实的压强分为两部分：与重力平衡的静态压强（$\rho g h$）和与不可压性平衡的动态压强。在拉格朗日视角下难解的是后者，于是用绝热方程 $pV^{\gamma}=\text{const}$ 导出的经验式近似它。**弱可压是拉格朗日方法最大的不足**：仿真里水会表现出轻微的体积涨缩。（2026-11-23 讲稿 00:43–00:50）
:::

### 4.4.4 压强力与动量守恒形式 {#fluid-sph-momentum}

把压强梯度代入，粒子 $i$ 受到的压强力最直接的写法是

$$f_i=-\frac{m_i}{\rho_i}\sum_j p_j\frac{m_j}{\rho_j}\,\nabla_i w\big(|x_j-x_i|\big)$$

（$\nabla_i$ 表示对粒子 $i$ 的位置求梯度。）这个式子直接来自 $-V_i\nabla p$（体积 $V_i=m_i/\rho_i$ 乘以压强梯度）。它**不保证动量守恒**：$i$ 对 $j$ 的力与 $j$ 对 $i$ 的力里分别出现了 $\rho_i$ 和 $\rho_j$，而弱可压下 $\rho_i\neq\rho_j$，所以这两个力并不严格大小相等、方向相反，内力之和不为零——动量会凭空增加，能量随之爆炸。

正确的做法是把 $p_j/\rho_j$ 换成 $i$、$j$ 对称的组合，得到**动量守恒形式**：

$$f_i=-m_i\sum_j m_j\left(\frac{p_j}{\rho_j^{2}}+\frac{p_i}{\rho_i^{2}}\right)\nabla_i w\big(|x_j-x_i|\big)$$

![动量守恒形式的压强力公式：括号里 $p_j/\rho_j^2$ 与 $p_i/\rho_i^2$ 对 $i$、$j$ 对称，这正是它能保证内力之和为零的原因。课件 18-simulation.pdf p.48](../../assets/images/ch04-sph-momentum.png)

::: pitfall
【易错点】两个公式长得像，但只有第二个保证动量守恒。判断标准是：把 $i$、$j$ 互换后，$f_{ij}$ 是否严格变号。第一个式子里 $\rho_i$ 只出现在 $i$ 一侧，$\rho_j$ 只出现在 $j$ 一侧，交换后不对称；第二个式子里括号内是对称的，交换后整体变号。
:::

### 4.4.5 SPH 的每一步 {#fluid-sph-loop}

SPH 的一个时间步如下：

```text
1. 用重力更新所有粒子的位置与速度
2. 计算每个粒子的密度：  ρ(x_i) = Σ_j m_j w(|x_j − x_i|)
3. 计算每个粒子的压强：  p_i = k (ρ_i − ρ_0)^γ
4. 计算每个粒子的压强力：f_i = −m_i Σ_j m_j (p_j/ρ_j² + p_i/ρ_i²) ∇_i w(|x_j − x_i|)
5. 用压强力更新所有粒子的位置与速度
```

注意第 1 步和第 5 步是两次独立的状态更新：先让重力作用，再让压强力作用。这与第 2 章弹簧质点系统里"先合力、再更新"的结构一致，只是这里的力需要先由核函数求和得到。

SPH 的优点是**实现简单、天然并行**（每个粒子的求和互不依赖），邻居搜索可以用哈希表等空间加速结构，二维场景可以做到实时。缺点是压强靠经验公式近似、弱可压导致体积不严格守恒，而且密度和压强在粒子稀疏处会出现噪声。

::: teacher
【教师强调】老师指出，游戏里的实时流体大多用 SPH，正是因为粒子法容易并行；也正因拉格朗日视角下压强难求，才需要转向欧拉视角。（2026-11-23 讲稿 01:04–01:08）
:::

## 4.5 欧拉方法：质量守恒与不可压

### 4.5.1 连续性方程 {#fluid-continuity}

欧拉方法把状态存成固定位置上的场。质量守恒必须被显式地表达出来，这就是**连续性方程**（continuity equation）。

取空间中任意一个固定区域 $\Omega$，其边界为 $\partial\Omega$，外法向为 $\mathbf{n}$。区域内的总质量随时间的变化率，等于流过边界进入区域的净质量：

$$\frac{d}{dt}\int_{\Omega}\rho\,dV=-\oint_{\partial\Omega}\rho\mathbf{v}\cdot\mathbf{n}\,dS$$

右边是面积分，$\rho\mathbf{v}$ 是质量通量（$\mathrm{kg}/(\mathrm{m}^{2}\mathrm{s})$），$\mathbf{n}$ 是无量纲外法向，$dS$ 是面积元。由高斯散度定理（Gauss divergence theorem）把面积分转成体积分：

$$=-\int_{\Omega}\nabla\cdot(\rho\mathbf{v})\,dV$$

于是

$$\int_{\Omega}\left[\frac{\partial\rho}{\partial t}+\nabla\cdot(\rho\mathbf{v})\right]dV=0$$

这个等式对**任意**区域 $\Omega$ 都成立，因此被积函数必须处处为零（否则取一个使被积函数为正的小区域就矛盾了），得到**连续性方程**：

$$\boxed{\frac{\partial\rho}{\partial t}=-\nabla\cdot(\rho\mathbf{v})}$$

其中散度的定义是 $\nabla\cdot\mathbf{f}=\dfrac{\partial f}{\partial x}+\dfrac{\partial g}{\partial y}+\dfrac{\partial h}{\partial z}$，对向量场 $\mathbf{f}=(f,g,h)\in\mathbb{R}^{3}$ 作用后得到一个**标量**（$\in\mathbb{R}$）。

课程中特别强调：只有速度场的散度才是标量；$\nabla\times$（旋度）把向量场变成另一个向量场，两者不要混淆。

### 4.5.2 不可压条件 {#fluid-incompressibility}

把连续性方程右端展开：

$$\frac{\partial\rho}{\partial t}=-\rho\nabla\cdot\mathbf{v}-\mathbf{v}\cdot\nabla\rho$$

与物质导数公式对比可以发现，右端两项之和正好是 $-D\rho/Dt$。也就是说，连续性方程等价于 $D\rho/Dt=0$：**跟着一小块物质走，它的密度不变**。

**不可压**（incompressible）的定义正是 $D\rho/Dt=0$。把它代回去，$\partial\rho/\partial t$ 与 $\mathbf{v}\cdot\nabla\rho$ 两项相消，得到：

$$\boxed{\nabla\cdot\mathbf{v}=0}$$

也就是说，不可压流体的速度场处处无散。这个结论是欧拉方法的命脉：后面整个压力投影步（4.11 节）就是为了让速度场满足它。

::: teacher
【教师强调】老师用"在小试管里的水上压一辆卡车"这个例子说明"不可压"是一个尺度上的近似：这么极端的压缩也只有约 3% 的体积变化，所以在正常条件下可以认为水不可压。另一条论证是：流体必须可压才能传播声波（纵波），而图形学仿真里的流速远小于声速（常见的是 0.1 马赫左右），此时不可压近似成立。（2026-11-23 讲稿 01:18–01:28）

（讲稿只给了"卡车"与"3%"，没有给出具体压强数值；课件上也没有。）
:::

### 4.5.3 三类边界条件 {#fluid-bc-types}

偏微分方程本身有无穷多解，边界条件（boundary condition）用来挑出物理上合理的那一个。课程给出三类标准形式，设 $\partial\Omega$ 是计算域边界，$\mathbf{n}$ 是边界外法向，$f_{\partial\Omega}$ 是待求量在边界上的取值：

| 类型 | 形式 | 含义 | 例子 |
|---|---|---|---|
| 狄利克雷（Dirichlet） | $f_{\partial\Omega}(\mathbf{x},t)=C_{\text{Dirichlet}}(\mathbf{x},t)$ | 直接给定边界上的**函数值** | 自由表面上压强取常数 |
| 诺伊曼（Neumann） | $\dfrac{\partial f_{\partial\Omega}}{\partial n}=\mathbf{n}\cdot\nabla f_{\partial\Omega}=C_{\text{Neumann}}(\mathbf{x},t)$ | 给定边界上的**法向导数** | 固体壁面法向压强梯度由速度条件决定 |
| 罗宾（Robin） | $a\,f_{\partial\Omega}+b\dfrac{\partial f_{\partial\Omega}}{\partial n}=C_{\text{Robin}}(\mathbf{x},t)$ | 值与法向导数的**线性组合** | 牛顿冷却定律型的对流换热边界 |

其中 $a$、$b$ 是常数；Robin 条件是前两者的推广——$b=0$ 退化为 Dirichlet，$a=0$ 退化为 Neumann。

## 4.6 网格表示与有限差分

### 4.6.1 规则网格与中心差分 {#fluid-central-difference}

欧拉方法把空间切成均匀的规则网格（regular grid），格距为 $h$。每个格点上可以存：

- **标量**：密度/颜色、压强、温度；
- **向量**：速度（分量数与空间维数相同）。

要在这个网格上求解偏微分方程，需要把导数换成差分。最基本的是**中心差分**（central differencing）：用函数在 $t_0$ 两侧等距两点的值之差，除以 $2\Delta t$：

$$\frac{f(t_0+\Delta t)-f(t_0-\Delta t)}{2\Delta t}\approx\frac{df(t_0)}{dt}+O(\Delta t^{2})$$

误差项是 $O(\Delta t^{2})$，所以中心差分是**二阶精度**（second order of accuracy）：步长减半，误差减到四分之一。相比之下，用单侧差分 $(f(t_0+\Delta t)-f(t_0))/\Delta t$ 只有一阶精度 $O(\Delta t)$。

::: teacher
【教师强调】老师提醒，课程里用的有限差分近似只能达到一阶精度 $O(h)$，而专门为 NS 方程设计的数值算法可以做到五阶；图形学对精度要求不高，加上差分实现简单，所以课程采用有限差分。（2026-11-24 讲稿 00:09–00:12）

（讲稿只说"有限差分只有一阶精度"，没有区分单侧与中心；上面正文里"单侧差分一阶、中心差分二阶"的对比是讲义补充的。）
:::

在网格上，沿 $x$ 方向的一阶偏导数有两种写法，分别落在格点之间：

$$\frac{\partial f_{i+0.5,j}}{\partial x}\approx\frac{f_{i+1,j}-f_{i,j}}{h},\qquad \frac{\partial f_{i-0.5,j}}{\partial x}\approx\frac{f_{i,j}-f_{i-1,j}}{h}$$

这里的 $f_{i,j}$ 表示 $f$ 在格点 $(i,j)$ 处的采样值，$h$ 是格距。这两个式子都是**一阶导数的二阶精度近似**，但它们给出的是**格点中间位置** $(i\pm0.5,j)$ 上的导数值，而不是格点本身上的导数值——这一点在 4.6.5 节会变成一个必须解决的问题。

### 4.6.2 离散拉普拉斯 {#fluid-discrete-laplacian}

二阶导数可以对一阶导数再差分一次得到：

$$\frac{\partial^{2}f_{i,j}}{\partial x^{2}}\approx\frac{\dfrac{\partial f_{i+0.5,j}}{\partial x}-\dfrac{\partial f_{i-0.5,j}}{\partial x}}{h}\approx\frac{f_{i-1,j}+f_{i+1,j}-2f_{i,j}}{h^{2}}$$

$y$ 方向同理。把两个方向加起来，就得到二维**离散拉普拉斯算子**（discretized Laplacian）：

$$\boxed{\Delta f_{i,j}=\frac{\partial^{2}f_{i,j}}{\partial x^{2}}+\frac{\partial^{2}f_{i,j}}{\partial y^{2}}\approx\frac{f_{i-1,j}+f_{i+1,j}+f_{i,j-1}+f_{i,j+1}-4f_{i,j}}{h^{2}}}$$

![离散拉普拉斯的五点模板：中心格点 $f_{i,j}$ 与上下左右四个邻居；橙色圈是 $x$ 方向差分用到的点，绿色圈是 $y$ 方向差分用到的点。课件 18-simulation.pdf p.63](../../assets/images/ch04-laplacian-stencil.png)

这个模板的含义很清楚：$\Delta f_{i,j}$ 正比于"周围四点的平均值减去中心点的值"。所以拉普拉斯为正意味着中心点比邻居低，扩散会把中心点抬起来。离散拉普拉斯是一个**稀疏矩阵算子**：每一行只有 5 个非零元（$-4$ 在对角线上，$+1$ 在四个邻居对应的列上），除以 $h^{2}$。

### 4.6.3 边界条件落到网格上 {#fluid-bc-on-grid}

在计算域内部的格点上，模板里的四个邻居都在域内；但在靠近边界的格点上，某个邻居（例如 $f_{i-1,j}$）落在域外，它必须由**边界条件**给出。

- **Dirichlet**：$f_{i-1,j}=C$（已知常数）。代进模板：

  $$\Delta f_{i,j}\approx\frac{C+f_{i+1,j}+f_{i,j-1}+f_{i,j+1}-4f_{i,j}}{h^{2}}$$

  已知值 $C$ 在方程里是一个**已知常数项**，所以它最终会被移到方程右端。

- **Neumann**：法向导数为零意味着边界两侧的函数值相等，即 $f_{i-1,j}=f_{i,j}$。代进模板，$-f_{i,j}$ 与 $4f_{i,j}$ 合并成 $-3f_{i,j}$：

  $$\Delta f_{i,j}\approx\frac{f_{i+1,j}+f_{i,j-1}+f_{i,j+1}-3f_{i,j}}{h^{2}}$$

  注意这里**对角元从 4 变成 3**。这个"系数少 1"的现象会在 4.11.4 节再次出现。

![边界条件在网格上的落点：左列灰色格点在计算域外，边界条件给出 $f_{i-1,j}$ 的取值。Dirichlet 给一个常数 $C$，Neumann 给 $f_{i-1,j}=f_{i,j}$（相当于把中心值"镜像"过去）。课件 18-simulation.pdf p.64](../../assets/images/ch04-bc-grid.png)

::: pitfall
【易错点】Neumann 边界条件的作用是**减少一个未知量**（用中心值代替域外值），所以对角元要减 1；Dirichlet 边界条件的作用是**把已知值挪到右端**，对角元不变。这两种处理在矩阵结构上完全不同。
:::

### 4.6.4 拉普拉斯方程与雅可比迭代 {#fluid-laplace-jacobi}

把离散拉普拉斯代入拉普拉斯方程 $\Delta f=0$，得到每个内部格点上的线性方程：

$$f_{i-1,j}+f_{i+1,j}+f_{i,j-1}+f_{i,j+1}-4f_{i,j}=0$$

带上边界条件后，三种格点的方程分别是：

| 格点类型 | 方程 |
|---|---|
| 内部格点 | $f_{i-1,j}+f_{i+1,j}+f_{i,j-1}+f_{i,j+1}-4f_{i,j}=0$ |
| Neumann 边界格点 | $f_{i-1,j}+f_{i+1,j}+f_{i,j-1}-3f_{i,j}=0$ |
| Dirichlet 边界格点 | $f_{i-1,j}+f_{i,j-1}-4f_{i,j}=-b_{i,j}$ |

把所有格点的方程堆起来，就得到一个大型**稀疏线性系统**：

$$L_{\Delta}\mathbf{f}=\mathbf{b}$$

其中 $L_{\Delta}$ 是拉普拉斯矩阵（Laplacian matrix），$\mathbf{f}$ 是所有格点上的未知值排成的向量，$\mathbf{b}$ 是由 Dirichlet 已知值构成的右端项。

::: teacher
【教师强调】老师指出：如果完全不给边界值，这个线性系统会**有多解**——因为我们只需要压强的梯度来修正散度，压强整体大一些或小一些都等价。所以必须用边界条件把基准值固定下来，流体与空气的界面通常直接取压强为 0（Dirichlet）。（2026-11-24 讲稿 00:17:43–00:19:37）
:::

求解这种大型稀疏系统，最简单的迭代法是**雅可比迭代**（Jacobi method）：

```text
初始化 f
For k = 0 ... K
    For i, j
        f_ij^new ← f_ij + α (4 f_ij − f_{i−1,j} − f_{i+1,j} − f_{i,j−1} − f_{i,j+1})
    For i, j
        f_ij ← f_ij^new
```

其中 $\alpha$ 是松弛因子（步长），括号里的部分正是 $-\Delta f_{i,j}$ 的分子部分（符号相反，所以是"减去残差"）。迭代的每一步都在把当前值往邻居的平均值方向调整，因此雅可比迭代在图形学里也常被直接叫做**拉普拉斯平滑**（Laplacian smoothing）。

::: pitfall
【易错点】雅可比迭代里必须用**上一轮的值** $f^{\text{old}}$ 计算所有 $f^{\text{new}}$，全部算完再整体替换——这就是代码里两个独立的 `For i, j` 循环的原因。如果边算边替换，就变成了高斯–赛德尔（Gauss–Seidel）迭代，行为不同。
:::

### 4.6.5 交错网格 {#fluid-staggered-grid}

回到 4.6.1 节留下的隐患。中心差分

$$\frac{\partial f_{i+0.5,j}}{\partial x}\approx\frac{f_{i+1,j}-f_{i,j}}{h}$$

给出的是**格点正中间** $(i+0.5,j)$ 处的导数，但那里并没有存储任何数据。要得到格点 $(i,j)$ 本身上的导数，就必须用到跨度为 $2h$ 的差分 $(f_{i+1,j}-f_{i-1,j})/(2h)$，而这个差分的截断误差比存储数据的间距 $h$ 更大，精度因此下降。

**交错网格**（staggered grid，也叫 MAC 网格）把这个矛盾化解掉：把标量（压强、密度）存在格子**中心**，而把速度的 $x$ 分量存在格子的**竖直面上**、速度的 $y$ 分量存在格子的**水平面上**。

![交错网格：压强等标量在格心（圆点），速度 $x$ 分量 $u$ 在竖直面（蓝色箭头），速度 $y$ 分量 $v$ 在水平面（绿色箭头）。存储的自由度总数与普通网格相同。课件 18-simulation.pdf p.68](../../assets/images/ch04-staggered-grid.png)

这样做的直接好处是：格心处的压强差分 $(p_{i,j}-p_{i-1,j})/h$ 恰好落在竖直面上——也就是 $u_{i,j}$ 存储的位置；$u$ 的差分 $(u_{i+1,j}-u_{i,j})/h$ 又恰好落在格心。**所有差分都在数据存在的位置上完成，跨度都是 $h$ 而不是 $2h$**，存储的自由度总数却与普通网格相同。

在交错网格上，不可压条件 $\nabla\cdot\mathbf{u}=0$ 写成

$$\nabla\cdot\mathbf{u}_{i,j}=\frac{\partial u_{i,j}}{\partial x}+\frac{\partial v_{i,j}}{\partial y}\approx\frac{u_{i+1,j}-u_{i,j}}{h}+\frac{v_{i,j+1}-v_{i,j}}{h}=0$$

也就是课程里口诀式的"右减左、上减下"：

$$\boxed{u_{i+1,j}+v_{i,j+1}-u_{i,j}-v_{i,j}=0}$$

这个式子的含义是：**流出格子右边和上边的流量之和，等于从左边和下边流入的流量之和**，即格子里没有净质量堆积。

::: teacher
【教师强调】老师强调交错网格是"存储自由度与原来相同、但精度提升"的关键技巧，并指出它让散度的写法变成"左 + 上 − 右 − 下 = 0"。（2026-11-23 讲稿 01:34–01:38）
:::

### 4.6.6 双线性插值 {#fluid-bilinear}

平流计算需要"网格点之间的位置上的速度是多少"，这需要插值。二维用**双线性插值**（bilinear interpolation，三维对应三线性插值）。

设要在位置 $\mathbf{x}=(x,y)$ 处取值（$x,y$ 以格距为单位），先取整定位到所在格子：

$$i\leftarrow\lfloor x\rfloor,\qquad j\leftarrow\lfloor y\rfloor$$

然后用四个角点的值做加权平均，权重就是查询点到四个角点的**归一化距离**：

$$f(\mathbf{x})\leftarrow(i+1-x)(j+1-y)f_{i,j}+(x-i)(j+1-y)f_{i+1,j}+(i+1-x)(y-j)f_{i,j+1}+(x-i)(y-j)f_{i+1,j+1}$$

四个权重之和恒为 1（因为 $(i+1-x)+(x-i)=1$、$(j+1-y)+(y-j)=1$），所以插值不会放大数值；权重全部非负，所以插值结果一定落在四个角点值的**最小值与最大值之间**——这一点是 4.8 节"半拉格朗日法无条件稳定"的根本原因。

![双线性插值：查询点 $f(\mathbf{x})$ 落在由 $f_{i,j}$、$f_{i+1,j}$、$f_{i,j+1}$、$f_{i+1,j+1}$ 围成的格子里，四个权重由查询点到四个角点的距离决定。课件 18-simulation.pdf p.69](../../assets/images/ch04-bilinear.png)

对**交错网格上的速度**做插值时，只需先把查询坐标平移半格，再套用同一个公式：

$$x\leftarrow x-0.5,\qquad i\leftarrow\lfloor x\rfloor,\qquad j\leftarrow\lfloor y\rfloor$$

然后用同样的四权重公式对 $u_{i,j}$ 等量做加权。之所以只平移 $x$：因为 $u$ 存在竖直面上，它相对于格心在 $x$ 方向偏移了半格，在 $y$ 方向没有偏移；$v$ 则相反，只需 $y\leftarrow y-0.5$。

## 4.7 分裂法：把一个偏微分方程拆成四步

### 4.7.1 欧拉形式的动量方程与四步分裂 {#fluid-splitting}

把物质导数展开，NS 方程的动量部分写成欧拉形式（这里用 $\mathbf{u}$ 表示速度场，$\Delta$ 表示拉普拉斯算子）：

$$\frac{\partial\mathbf{u}}{\partial t}=-(\mathbf{u}\cdot\nabla)\mathbf{u}+\mathbf{g}+\frac{\mu}{\rho}\Delta\mathbf{u}-\frac{1}{\rho}\nabla p$$

四个右端项依次是**平流**（advection）、**外力加速度**（external acceleration）、**（拉普拉斯）扩散/粘性**、**内部压强**。同时还要满足不可压约束 $\nabla\cdot\mathbf{u}=0$。

一次性求解这个"一个方程、两个未知量（速度与压强）"的耦合系统很困难。课程采用的办法叫**特征线法**（Method of Characteristics），也常叫**分裂法**（operator splitting）：把一个长偏微分方程拆成若干步，每一步只处理一项，各自向前推进一步时间 $\Delta t$：

| 步骤 | 要解的方程 | 作用 |
|---|---|---|
| ① 平流 | $\dfrac{\partial\mathbf{u}}{\partial t}=-(\mathbf{u}\cdot\nabla)\mathbf{u}$ | 让速度场被自己搬运 |
| ② 外力 | $\dfrac{\partial\mathbf{u}}{\partial t}=\mathbf{g}$ | 加重力等外力 |
| ③ 粘性扩散 | $\dfrac{\partial\mathbf{u}}{\partial t}=\dfrac{\mu}{\rho}\Delta\mathbf{u}$ | 平滑速度差异 |
| ④ 压力投影 | $\dfrac{\partial\mathbf{u}}{\partial t}=-\dfrac{1}{\rho}\nabla p$，并使 $\nabla\cdot\mathbf{u}=0$ | 求压强，把速度场修正回无散 |

第 ④ 步有速度和压强两个未知量，所以必须额外引入 $\nabla\cdot\mathbf{u}=0$ 与它联立——这正是 4.11 节要做的事。

### 4.7.2 为什么第一步必须是平流、第四步必须是压力投影 {#fluid-splitting-order}

四步的顺序不是随意排的：**第 ① 步和第 ④ 步的位置不能动，只有第 ②、③ 步可以互换。**

**第 ① 步必须在最前面**，因为平流项 $(\mathbf{u}\cdot\nabla)\mathbf{u}$ 是唯一一个把"邻居处的速度"搬到"我这里"来的项。后面第 ③ 步的粘性扩散要取邻居的平均值，第 ④ 步的压强求解也要用到邻居的速度与散度——如果这些邻居速度还是上一个时刻的、没有被搬运过的，那么后续计算用的就是**错误的邻居速度场**。所以必须先把速度场按自身搬运一遍，后面的步骤才能基于正确的邻居关系工作。

**第 ④ 步必须在最后面**，因为它是唯一保证 $\nabla\cdot\mathbf{u}=0$ 的一步。这个约束是对**最终速度场**的硬性要求：如果把压力投影放到中间，后面再加上外力或粘性扩散，速度场就不再满足无散条件，整个时间步的结果就非法了。

第 ② 步（加外力）和第 ③ 步（粘性扩散）都是"在当前速度上叠加一个增量"，谁先谁后影响很小，所以可以互换。

::: teacher
【教师强调】老师明确说"第一步和第四步位置不能动，只有二三步可互换"，并给出理由：第一步必须是平流，因为对流决定了邻居速度场的主要变化，只有先算平流，后面的粘性与压强才基于正确的邻居；第四步必须在最后，因为最终速度场必须满足散度为零。（2026-11-23 讲稿 01:42–01:45）
:::

::: exam
【可能考法】给出四步的方程，要求说明每一步各解决什么物理效应；或者问"为什么不能把压力投影放在第一步"，要求从"最终速度场必须无散"这一点作答。
:::

## 4.8 第一步：平流

### 4.8.1 直接用欧拉格式求解：无条件不稳定 {#fluid-advection-unstable}

平流（advection）的含义是"物理量被速度场搬运"。在二维下，$(\mathbf{u}\cdot\nabla)\mathbf{u}$ 展开为

$$(\mathbf{u}\cdot\nabla)\mathbf{u}=\begin{bmatrix}u\dfrac{\partial u}{\partial x}+v\dfrac{\partial u}{\partial y}\\[6pt] u\dfrac{\partial v}{\partial x}+v\dfrac{\partial v}{\partial y}\end{bmatrix}$$

看起来只是把速度自己乘上去，但直接用欧拉差分格式求解 $\partial\mathbf{u}/\partial t=-(\mathbf{u}\cdot\nabla)\mathbf{u}$ 是**无条件不稳定**（unconditionally unstable）的：无论时间步 $\Delta t$ 取多小，误差都会不断放大直到发散。原因在于对流项把速度误差直接放大了——$\partial u/\partial x$ 的截断误差被乘上 $u$、$v$ 之后会迅速增长，系统动能不守恒，最终数值爆炸。

![平流示意：$t$ 时刻位于 $x_0$ 的物理量 $u(x_0)$ 被速度场搬运到 $x_1$。平流就是"把值按速度搬过去"。课件 18-simulation.pdf p.73](../../assets/images/ch04-advection-flow.png)

### 4.8.2 半拉格朗日方法 {#fluid-semi-lagrangian}

既然"向前推"不稳定，就改成"向后追"。**半拉格朗日方法**（semi-Lagrangian method）的思路是：对网格上的每个点，假想它上面有一个虚拟粒子，问"在上一时刻这个粒子在哪里"，然后把那个位置上的值取过来。

以速度的 $x$ 分量 $u$ 为例（交错网格上 $u_{i,j}$ 位于 $(i-0.5,j)$）：

```text
1. 定义起点         x_0 ← (i − 0.5, j)
2. 取起点处的速度   u(x_0)        （双线性插值）
3. 沿速度反向回溯   x_1 ← x_0 − Δt · u(x_0)
4. 取回溯点的速度   u(x_1)        （双线性插值）
5. 更新             u_ij^new ← u(x_1)
```

![半拉格朗日平流：从格点 $x_0$ 出发，用当前速度 $u(x_0)$ 反向回溯 $\Delta t$ 到达 $x_1$，再把 $x_1$ 处的速度插值过来作为新值。课件 18-simulation.pdf p.74](../../assets/images/ch04-semi-lagrangian.png)

速度的 $y$ 分量同理，只是起点换成 $x_0\leftarrow(i,j-0.5)$，最后 $v_{i,j}^{\text{new}}\leftarrow v(x_1)$。因为速度是交错存储的，插值必须用 4.6.6 节的**交错双线性插值**。

**为什么无条件稳定**：新值 $u(x_1)$ 是由双线性插值得到的，而插值权重非负且和为 1，所以新值一定落在参与插值的四个格点值的最小值与最大值之间。每一步都在"把值往已有的值域里拉"，速度的量级不可能凭空增长，因此无论 $\Delta t$ 取多大都不会爆炸。

**分步回溯**。一次回溯一大步时，$u(x_0)$ 在整个 $\Delta t$ 内被当作常数，误差较大。可以把 $\Delta t$ 拆成若干小步逐步回溯，每一步都用上一步落点处的速度重新定向：

```text
x_0 ← (i − 0.5, j)
u(x_0) → x_1 ← x_0 − (Δt/3) u(x_0)
u(x_1) → x_2 ← x_1 − (Δt/3) u(x_1)
u(x_2) → x_3 ← x_2 − (Δt/3) u(x_2)
u_ij^new ← u(x_3)
```

![分步回溯：把 $\Delta t$ 拆成 3 小步，每一步都用当前落点的速度重新定向，比一步回溯更准确地贴合流线。课件 18-simulation.pdf p.76](../../assets/images/ch04-semi-lagrangian-substeps.png)

### 4.8.3 回溯点不在流体里怎么办 {#fluid-advection-extrapolation}

半拉格朗日方法有一个必须处理的情况：回溯出来的点 $x^{\text{old}}$ 可能不在流体内部。这有两种成因：

1. **确实有流体从计算域外流进来**——此时该位置的速度应该由**边界条件**给出，直接取已知的边界值；
2. **数值误差**导致回溯点略微偏出流体区域——此时用**流体中最近一点的值外推**（extrapolate）过去。

课程给出的工程做法是：在做平流之前，先把域内所有非流体格点上的速度都用邻近流体格点的值外推好，这样平流时任何位置都能取到值。另外还有一个配套要求：如果流体可能流到某个原本不是流体的格点上，那么这个格点上也必须做半拉格朗日平流（用外推得到的速度）。

::: teacher
【教师强调】老师把无条件稳定的理由讲得很直接：每一步速度都由插值得到，必然落在已有速度的范围内，不可能变大。（2026-11-23 讲稿 01:49–01:51）
:::

## 4.9 数值粘性与 CFL 条件

### 4.9.1 一维常速平流的误差推导 {#fluid-numerical-viscosity}

半拉格朗日方法虽然稳定，但它是**有偏**的：误差的形式恰好和粘性项一样。下面用最简单的一维常速平流把它算出来。

设速度为常数 $u>0$，被搬运的量 $q$ 满足

$$\frac{Dq}{Dt}=\frac{\partial q}{\partial t}+u\frac{\partial q}{\partial x}=0$$

即 $q$ 沿 $x$ 轴以速度 $u$ 平移。假设 $\Delta t<\Delta x/u$（回溯点落在相邻两格之间），半拉格朗日格式给出的更新是

$$q_i^{n+1}=\frac{\Delta t\,u}{\Delta x}\,q_{i-1}^{n}+\left(1-\frac{\Delta t\,u}{\Delta x}\right)q_i^{n}$$

这是 $q_{i-1}^{n}$ 与 $q_i^{n}$ 的线性插值，插值点在 $x_i-\Delta t\,u$ 处。改写成差分形式：

$$q_i^{n+1}=q_i^{n}-\Delta t\,u\,\frac{q_i^{n}-q_{i-1}^{n}}{\Delta x}$$

![一维常速平流：$q_i$ 在位置 $x_i$，回溯点（虚线圆）落在 $x_{i-1}$ 与 $x_i$ 之间，距离 $q_i$ 为 $|u\Delta t|$。课件 18-simulation.pdf p.78](../../assets/images/ch04-numerical-viscosity-1d.png)

关键在于，这个差分式用的是**单侧差分** $(q_i^{n}-q_{i-1}^{n})/\Delta x$，它只是真实导数 $\partial q/\partial x$ 的一阶近似，所以离散化误差必然出现。把 $q_{i-1}^{n}$ 在 $x_i$ 处做泰勒展开：

$$q_{i-1}^{n}=q_i^{n}-\frac{\partial q}{\partial x}\Delta x+\frac{\partial^{2}q}{\partial x^{2}}\frac{\Delta x^{2}}{2}+O(\Delta x^{3})$$

代入得

$$q_i^{n+1}=q_i^{n}-\Delta t\,u\frac{\partial q}{\partial x}+\Delta t\,u\frac{\partial^{2}q}{\partial x^{2}}\frac{\Delta x}{2}+O(\Delta x^{2})$$

两边除以 $\Delta t$，左边近似为 $\partial q/\partial t$，移项后得到**修正后的方程**：

$$\boxed{\frac{\partial q}{\partial t}+u\frac{\partial q}{\partial x}=u\frac{\Delta x}{2}\frac{\partial^{2}q}{\partial x^{2}}}$$

也就是说，半拉格朗日格式实际求解的不是原来的平流方程，而是在右端多了一个扩散项 $u(\Delta x/2)\,\partial^{2}q/\partial x^{2}$。这个多出来的项就叫**数值误差**（numerical error）、**数值扩散**（numerical diffusion）或**数值粘性**（numerical viscosity）。它的等效扩散系数是

$$\nu_{\text{num}}=u\frac{\Delta x}{2}$$

与真实粘性项 $\nu\partial^{2}q/\partial x^{2}$（$\nu=\mu/\rho$）形式完全相同，所以数值粘性就是"凭空多出来的粘性"。它正比于格距 $\Delta x$（网格越细、扩散越小）和速度 $u$。

::: teacher
【教师强调】老师指出，数值粘性是"图形学常忽略粘性项的核心原因"——既然离散误差已经等价于一个粘性项，再加真的粘性项就是多余的；同时它也解释了为什么半拉格朗日仿真出来的水看起来像蜂蜜。（2026-11-23 讲稿 01:52–01:54；00:17–00:20）
:::

### 4.9.2 CFL 条件 {#fluid-cfl}

推导里假设了 $\Delta t<\Delta x/u$，即回溯点不会越过上一个格点。推广到速度不均匀的一般情形，这个要求变成**CFL 条件**（Courant–Friedrichs–Lewy condition）：

$$\boxed{\Delta t\le C\frac{\Delta x}{|u_{\max}|}}$$

- $|u_{\max}|$ 是全场速度的最大值（单位 $\mathrm{m/s}$）；
- $\Delta x$ 是格距（单位 $\mathrm{m}$），所以 $\Delta x/|u_{\max}|$ 的量纲是秒；
- $C$ 是无量纲的 CFL 数（Courant number），通常取 $\le 1$。

CFL 条件是数值格式**收敛的必要条件**：它的物理含义是"在一个时间步内，信息不能传播超过一个格距"，否则格式的依赖域（stencil）覆盖不到真实解的依赖域，数值解就不可能收敛到真解。

需要注意：半拉格朗日方法**本身是稳定的**，所以即使违反 CFL 条件也不会爆炸——它只是会变得更不准、数值粘性更大。CFL 条件在这里主要影响精度。

::: pitfall
【易错点】"无条件稳定"和"不需要满足 CFL"是两回事。无条件稳定说的是不会发散；CFL 条件保证的是收敛与精度。半拉格朗日法违反 CFL 不会崩溃，但会明显变糊。
:::

## 4.10 第二步与第三步：外力与粘性扩散 {#fluid-force-viscosity}

**第 ② 步（外力）**最简单，直接在速度上叠加一个增量：

$$\mathbf{v}_{i,j}^{\text{new}}\leftarrow\mathbf{v}_{i,j}+\Delta t\,\mathbf{g}$$

在重力竖直向下的二维场景里，这一步实际上只改变竖直分量 $v$。$\mathbf{g}$ 是重力加速度，$\Delta t$ 是时间步。

**第 ③ 步（粘性扩散）**用 4.6.2 节的离散拉普拉斯显式更新：

$$u_{i,j}^{\text{new}}\leftarrow u_{i,j}+\frac{\mu}{\rho}\Delta t\,\frac{u_{i-1,j}+u_{i+1,j}+u_{i,j-1}+u_{i,j+1}-4u_{i,j}}{h^{2}}$$

$v$ 同理。括号里是五点模板，所以这一步在做的就是"把每个格点的速度往邻居平均值拉"，正是粘性的物理含义。

但显式扩散格式有稳定性限制：扩散系数乘时间步与格距平方之比不能太大，否则会不稳定。课程给出的解决办法是**拆成若干小步**：

```text
u^temp ← u + (μ/ρ)(Δt/2) · Δu
u^new  ← u^temp + (μ/ρ)(Δt/2) · Δu^temp
```

每半步的扩散系数减半，稳定范围相应扩大。课件还指出可以继续拆成更多更小的子步（课件 18-simulation.pdf p.81）。

::: teacher
【教师强调】老师指出，第 ② 步加外力与第 ③ 步加粘性项都非常简单：直接按公式给速度场叠加重力乘以时间、叠加当前速度场的拉普拉斯乘以相应参数再乘以时间就够了。（2026-11-24 讲稿 00:11:27–00:11:56）
:::

## 4.11 第四步：压力投影

### 4.11.1 从速度修正到泊松方程 {#fluid-pressure-poisson}

第 ④ 步要解的是

$$\frac{\partial\mathbf{u}}{\partial t}=-\frac{1}{\rho}\nabla p,\qquad \text{并使 }\nabla\cdot\mathbf{u}=0$$

用一步时间离散写成增量形式：设 $\mathbf{u}^{*}$ 是前三步之后的速度（称为"中间速度"），$\mathbf{u}^{\text{new}}$ 是修正后的速度，则

$$\mathbf{u}^{\text{new}}-\mathbf{u}^{*}=-\frac{\Delta t}{\rho}\nabla p,\qquad \nabla\cdot\mathbf{u}^{\text{new}}=0$$

把前式代入后式：

$$\nabla\cdot\left(\mathbf{u}^{*}-\frac{\Delta t}{\rho}\nabla p\right)=0\quad\Longrightarrow\quad \boxed{\nabla\cdot\nabla p=\frac{\rho}{\Delta t}\nabla\cdot\mathbf{u}^{*}}$$

这就是**泊松方程**（Poisson equation）。它的物理含义很直白：**速度场的散度就是压强应该去修正的那部分**——哪里有净流出（散度为正），那里的压强就该升高，把流体推回来。

在交错网格上离散（压强在格心，速度在面上），对流体格点 $(i,j)$ 有

$$4p_{i,j}-p_{i-1,j}-p_{i+1,j}-p_{i,j-1}-p_{i,j+1}=\frac{\rho h}{\Delta t}\left(-u_{i+1,j}-v_{i,j+1}+u_{i,j}+v_{i,j}\right)$$

左边是**负的**离散拉普拉斯（对角元为 4、邻居为 $-1$），右边是由中间速度的散度算出的已知量。所有流体格点的方程联立，得到一个大型稀疏线性系统：

$$A\mathbf{p}=\mathbf{b}$$

其中 $A$ 是系数矩阵，$\mathbf{p}$ 是所有流体格心上的压强，$\mathbf{b}$ 是右端项。

![压力投影的离散布局：压强 $p$ 在格心（圆点），速度分量 $u$、$v$ 在格子的竖直面与水平面上（箭头）。泊松方程的每一行对应一个流体格心。课件 18-simulation.pdf p.82](../../assets/images/ch04-pressure-grid.png)

求出 $\mathbf{p}$ 之后，用压强梯度更新速度：

$$\mathbf{u}^{\text{new}}=\mathbf{u}^{*}-\frac{\Delta t}{\rho}\nabla p$$

在交错网格上，标量压强的梯度要按分量拆开，分别落到 $u$、$v$ 所在的面：

$$u_{i,j}^{\text{new}}\leftarrow u_{i,j}-\frac{\Delta t}{\rho h}\left(p_{i,j}-p_{i-1,j}\right),\qquad v_{i,j}^{\text{new}}\leftarrow v_{i,j}-\frac{\Delta t}{\rho h}\left(p_{i,j}-p_{i,j-1}\right)$$

这两式正好把梯度放到了速度存储的位置上——交错网格的设计在此处得到回报。

::: teacher
【教师强调】老师强调第四步"两个未知量"的处理方式：把速度修正式代入不可压约束，消去速度，得到只含压强的泊松方程；并指出"速度场散度就是压强应修正的部分"这一物理直觉。（2026-11-24 讲稿 00:12–00:16）
:::

### 4.11.2 自由表面：Dirichlet 边界 {#fluid-bc-free-surface}

泊松方程必须带边界条件才能求解。在有自由表面的水体仿真里，格点被分成三类：

- **F**（Fluid）：流体格点，需要求解其压强；
- **E**（Empty）：空气格点，不参与求解；
- **S**（Solid）：固体格点，不参与求解。

![E/F/S 三类格点：F 是流体（需要求压强），E 是空气，S 是固体。流体团周围被空气和固体包围。课件 18-simulation.pdf p.84](../../assets/images/ch04-efs-grid.png)

**自由表面**（free surface）指的是流体与"什么都没有"相邻的地方。水的密度远大于空气，所以可以近似认为空气对水没有作用。既然空气压强是常数，而方程里只出现压强梯度，常数压强可以任选——课程里直接取**零**：

$$p_{i-1,j}=0$$

这正是一个 **Dirichlet 边界条件**（开边界/自由表面）。物理含义是"流体内部压强与空气压强一致"，而压强本来就是一个相对量，取 0 只是选定了基准。

如果考虑**表面张力**（surface tension），自由表面上的压强就不再是常数，而与表面的**平均曲率**（mean curvature）有关。

### 4.11.3 固体壁面：Neumann 边界 {#fluid-bc-solid-wall}

固体壁面（solid wall）给出的是速度约束，有两种：

$$\begin{cases}\mathbf{u}\cdot\mathbf{n}=\mathbf{u}_{\text{solid}}\cdot\mathbf{n} & \text{（no-stick，无粘流体的光滑表面）}\\[3pt] \mathbf{u}=\mathbf{u}_{\text{solid}} & \text{（no-slip，粘性流体）}\end{cases}$$

- **no-stick**（不粘）：只要求**法向**速度与固体一致，即流体不能穿进或流出固体壁面；切向速度不受约束。
- **no-slip**（不滑）：要求**法向和切向**速度都与固体一致，即紧贴壁面的流体"跟着壁面走"。

课程指出，**沿法向，任何流体都不能进入或离开固体壁面**——这是无论哪种条件都必须满足的。

速度条件要转成压强的边界条件。把 $\mathbf{u}^{\text{new}}=\mathbf{u}^{*}-\frac{\Delta t}{\rho}\nabla p$ 代入，得到 **Neumann 边界条件**（闭边界/固体壁面）：

$$\begin{cases}\text{no-stick:}\quad \dfrac{\Delta t\,\nabla p\cdot\mathbf{n}}{\rho}=(\mathbf{u}^{*}-\mathbf{u}_{\text{solid}})\cdot\mathbf{n}\\[6pt] \text{no-slip:}\quad \dfrac{\Delta t\,\nabla p}{\rho}=\mathbf{u}^{*}-\mathbf{u}_{\text{solid}}\end{cases}$$

::: teacher
【教师强调】老师补充了一个实现上的关键简化：假设固体边界与体素网格对齐，于是壁面法向只有水平和竖直两个选择，Neumann 条件就退化为"只约束压强梯度的某一个分量"，实现起来非常直接。（2026-11-24 讲稿 00:23–00:26）
:::

### 4.11.4 简化处理与 PCG 求解 {#fluid-pressure-solve}

把边界条件代进泊松方程的离散形式，实际操作非常机械：

1. **空气邻居**：该邻居的压强是 Dirichlet 值 0，直接把这一项从方程里**丢掉**（对角元不变）；
2. **固体邻居**：例如 $(i-1,j)$ 是固体，把 $p_{i-1,j}$ 这一项**丢掉，并把 $p_{i,j}$ 的系数减 1**（从 4 变成 3）——这正是 4.6.3 节 Neumann 边界在网格上的落法；
3. **no-stick**：只把右端项里的**法向**速度分量（如 $u_{i,j}$）替换成 $\mathbf{u}_{\text{solid}}$；
4. **no-slip**：把右端项里的法向分量和**切向**分量（如 $v_{i,j}$）都替换成 $\mathbf{v}_{\text{solid}}$。

处理完后系统变成

$$A\mathbf{p}=\mathbf{b}$$

其中 $A$ **对称正定**（symmetric positive definite；若边界全是 Neumann 则是半正定）。这一结构使得**预条件共轭梯度法**（Preconditioned Conjugate Gradient，PCG）成为主流选择，并配合**不完全 Cholesky 分解**（incomplete Cholesky）作为预条件子。

::: teacher
【教师强调】老师指出，物理仿真最后往往都归结为"解一个大型线性系统"；流体里的压强求解主流用 PCG，Eigen、Taichi、Genesis 等库都内置了对应实现。（2026-11-24 讲稿 00:25–00:31）
:::

### 4.11.5 投影法的几何类比与分裂误差 {#fluid-projection-error}

分裂法本身也会带来误差。为了看清这一点，考虑一个最简单的受约束系统：一个粒子必须留在半径为 $r$ 的圆上。它在 $t_0$ 时刻位于 $\mathbf{x}_0$、速度为 $\mathbf{v}_0$，求 $\Delta t$ 之后的位置 $\mathbf{x}_1$。

投影法分三步走：

```text
1. x*  = x_0 + v_0 Δt                  （按导数推进，得到"部分解"：沿切线直走，违反约束）
2. Δx  = r · x*/|x*| − x*             （用几何/运动学规则算出修正量）
3. x_1 = x* + Δx                      （加上修正，得到合法的最终解）
```

![圆周约束下的投影法：粒子先沿切线直走到圆外的 $x^*$，再沿半径方向拉回圆上最近的点 $x_1$。右图对照给出"沿圆弧走 $|v_0|\Delta t$"的正确位置 $x_{\text{ref}}$。课件 18-simulation.pdf p.87](../../assets/images/ch04-projection-circle.png)

对比右图可以看清误差来源：真实运动是沿圆弧走弧长 $|\mathbf{v}_0|\Delta t$ 到达 $x_{\text{ref}}$，而投影法给出的 $x_1$ 对应的弧长**更短**。原因有两层：

1. 第一步把圆弧近似成了切线，切线段长度 $|\mathbf{v}_0|\Delta t$ 大于对应弧长；
2. 第二步把速度投影回圆周后，速度的模也变小了。

两者合起来表现为**能量损失**：粒子每一步都"少走一点"。真实物理中"推进"和"约束"是同时发生的，而分裂法把它们拆成了先后两步，只有当 $\Delta t\to0$ 时误差才趋于零。

流体仿真里完全一样：平流（推进）与压力投影（约束）被拆开，于是每次投影都会损失一点能量。这个误差与半拉格朗日插值带来的数值粘性，是欧拉方法**两大误差来源**。

::: teacher
【教师强调】老师用这个圆周例子讲清了分裂误差的两个来源（弧长变短、速度投影后变小），并指出"真实物理中两步同时发生，只有 $\Delta t\to0$ 误差才趋于 0"；图形学流体仿真十几年来的研究都在降低这两类误差。（2026-11-24 讲稿 00:26–00:33）
:::

## 4.12 烟雾与染料 {#fluid-smoke-dye}

烟、墨汁这类流体的特点是：温度或染料浓度引起的**密度变化非常小**。真实地按变密度求解会引入巨大的数值难度，却换不来可见的效果。于是课程采用一个近似：**把密度固定为常数，同时把重力替换成一个浮力（buoyancy force）**。

修改后的动量方程是

$$\frac{\partial\mathbf{u}}{\partial t}=-(\mathbf{u}\cdot\nabla)\mathbf{u}+\mathbf{g}+\mathbf{f}_{\text{buoyancy}}+\frac{\mu}{\rho}\Delta\mathbf{u}-\frac{1}{\rho}\nabla p$$

浮力项的常见形式是

$$\mathbf{f}_{b}=-\alpha\,c+\beta\,(T-T_{\text{amb}})$$

- $c$ 是**可见浓度**（染料/烟雾浓度），无量纲，通常归一化到 $[0,1]$；
- $T$ 是温度，$T_{\text{amb}}$ 是环境温度（ambient temperature），单位 $\mathrm{K}$；
- $\alpha>0$ 是浓度对浮力的贡献系数：浓度越大（墨汁越多）越重，$\mathbf{f}_b$ 的这一项向下；
- $\beta>0$ 是温度对浮力的贡献系数：比环境热则更轻，向上。

注意 $\mathbf{f}_b$ 里的两个符号相反：浓度高则下沉、温度高则上升，这正好对应"墨汁下沉、热烟上升"。

浓度场本身是一个**被动输运**（passive transport）的量，它只是被速度场搬运，不反过来影响流动（除了通过浮力项）：

$$\frac{\partial c}{\partial t}=-(\mathbf{u}\cdot\nabla)c$$

这正是 4.3 节物质导数公式的直接应用：$Dc/Dt=0$ 展开后就是这个式子。数值上同样用半拉格朗日法平流；初始条件通常是每一步在若干格点上把 $c$ 设成 1.0（相当于持续注入烟雾）。

另外还要处理重力的"静压"部分。因为密度被当作常数，重力在方程里只剩下一个与深度有关的静压分量，这部分可以解析地写出来，于是把压强拆成两部分：

$$p=p'+\rho g H$$

其中 $H$ 是该格点到流体顶部的深度（对格点 $(i,j,k)$，$H=(n-j)h$，$n$ 是网格在 $y$ 方向的格数，$h$ 是格距），$p'$ 是需要数值求解的**动压部分**。压强梯度项相应地改成 $-\frac{1}{\rho}\nabla p'$。

![烟雾与染料仿真的效果：左为烟雾，右为染料。两者的运动由同一个速度场驱动，区别只在浮力项的参数与初始浓度分布。课件 18-simulation.pdf p.91](../../assets/images/ch04-smoke-dye.png)

::: teacher
【教师强调】老师强调"可见浓度 $c$"与"空气密度 $\rho$"是**两个不同的物理量**：烟雾仿真里全空间空气密度是恒定的，$c$ 只是标出来哪些地方有可见的烟。浮力是把真实密度差异用一个虚拟外力代替的近似。（2026-11-23 讲稿 01:12:50–01:13:31）
:::

## 4.13 自由表面追踪

### 4.13.1 标记粒子 {#fluid-marker-particles}

水可以建模成"带有自由表面的流体"。欧拉网格本身只存格心上的量，**不知道水面在哪里**，所以必须额外追踪自由表面。两种最基本的表示方式对应两个不同的问题：

- **体素化（voxelized）的问题**："哪些格子是流体、哪些是空气？"——回答是**标记粒子**（marker particles）；
- **更精细的问题**："空气/水界面在哪里切过网格线？"——回答是**水平集**（level sets）。

标记粒子法（marker particle method）是最简单的做法：

1. 用一批粒子 $\{\mathbf{x}_p\}$ 采样流体体积；
2. 每个时间步，把**包含任意标记粒子的格子**标记为 Fluid（F），其余标记为 Empty（E）或 Solid（S）；
3. 让粒子在**已经不可压的网格速度场**中移动（需要时插值取速度）：
   $$\frac{d\mathbf{x}_p}{dt}=\mathbf{u}(\mathbf{x}_p)$$
   更新可以用显式欧拉，也可以用二阶龙格–库塔（Runge–Kutta 2）提高精度；
4. 下一帧根据新的粒子位置重新生成 F/E/S 标记。

这就是 4.11 节那张 E/F/S 图的来源：标记粒子负责回答"哪些格子是流体"。

::: teacher
【教师强调】老师明确说**课上只讲标记法，水平集不多讲**，并说明标记法的流程是"初始在水域撒粒子 → 粒子所在格标为流体、其余标为固体/空气 → 粒子随速度场移动 → 每帧重建标记"。提取自由表面是为了得到更好的法向，从而支持反射、折射等渲染效果；推荐参考 Bridson 等人的《Fluid Simulation for Computer Graphics》（2015 年第二版，已有第三版）。（2026-11-24 讲稿 00:33–00:36）
:::

### 4.13.2 水平集 {#fluid-level-set}

水平集方法不再用粒子，而是直接在网格上采样一个**隐式表面函数**（implicit surface function）$\phi(\mathbf{x})$。表现最好的一类是**有符号距离**（signed distance）：

| 取值 | 含义 |
|---|---|
| $\phi(\mathbf{x})>0$ | 在表面**外部**（空气一侧） |
| $\phi(\mathbf{x})=0$ | 恰在**表面上** |
| $\phi(\mathbf{x})<0$ | 在表面**内部**（水一侧） |

有符号距离函数还有一个很好的性质：它的梯度模长恒为 1，即 $\|\nabla\phi(\mathbf{x})\|=1$，所以 $\nabla\phi$ 直接就是表面的单位法向。

![水平集：曲面是 $\phi=0$ 的等值面，外部 $\phi>0$、内部 $\phi<0$，且处处满足 $\|\nabla\phi\|=1$。课件 18-simulation.pdf p.96](../../assets/images/ch04-level-set.png)

水平集方法需要三步维护：

1. **初始化** $\phi(\mathbf{x})$：已知初始形状后求有符号距离场，常用**快速扫描法**（Fast Sweeping Method，Zhao H 2005，*A fast sweeping method for eikonal equations*）；
2. **平流**（advection）：让 $\phi$ 跟着速度场走，
   $$\frac{\partial\phi}{\partial t}=-(\mathbf{u}\cdot\nabla)\phi$$
   同样用半拉格朗日法或迎风格式离散；
3. **重新初始化**（reinitialization）：平流会破坏"梯度模长为 1"这一性质，所以每一步之后要重新求解 $\|\nabla\phi(\mathbf{x})\|=1$，把 $\phi$ 拉回有符号距离函数。

::: pitfall
【易错点】水平集的平流**对数值扩散极其敏感**。随着时间推移，尖锐特征会被逐渐抹平甚至消失：小孔会被填上，薄的结构会整个消失。这是水平集法最主要的实践困难，也是它与标记粒子法各有取舍的原因。
:::

## 4.14 混合方法与降低数值扩散

### 4.14.1 粒子–网格混合方法（PIC/FLIP） {#fluid-pic-flip}

4.9 节和 4.11.5 节说明，欧拉方法有两大误差来源：半拉格朗日插值带来的数值粘性，以及分裂法本身的投影误差。降低这两类误差是图形学流体仿真长期的研究方向，其中最重要的一类是**混合方法**（hybrid methods）——同时使用粒子与网格，兼取两者之长。

核心机制是**粒子与网格之间的数据传递**（particle & grid data transfer）：

![混合方法的流程：粒子只负责按速度移动；每一步把粒子速度传到网格（Particle2Grid），在网格上做压力求解使速度场不可压，再把网格速度传回粒子（Grid2Particle）。橙色区域是网格域，灰色区域是粒子域。课件 18-simulation.pdf p.100](../../assets/images/ch04-hybrid-flowchart.png)

一个时间步的循环是：

```text
1. Simulate Particles  —— 粒子只是按自己的速度移动
2. Particle2Grid (P2G) —— 把粒子上的速度散射（splat）到网格
3. Pressure Solve      —— 在网格上让速度场不可压（仍然解 Ap = b）
4. Grid2Particle (G2P) —— 把网格上的速度插值回粒子
```

关键点在于：**四个偏微分方程步骤（平流、外力、粘性、压力投影）都在网格上完成**，因为网格在求解线性系统、估计误差方面有优势；而**粒子只负责"按速度移动"**这一件事——平流由粒子的移动自然完成，不再需要反复插值，这正是降低数值扩散的来源。

速度在粒子与网格之间来回传递的两步分别是：

- **P2G（Particle2Grid）**：把每个粒子的速度按权重累加到它周围的格点上（网格上的速度是邻近粒子速度的加权平均）；
- **G2P（Grid2Particle）**：把网格上的速度插值回粒子位置。不同的做法（完全用插值后的值，还是只取网格速度的**增量**）就区分出了 **PIC**（Particle-In-Cell）与 **FLIP**（Fluid-Implicit-Particle）这两个经典方法；更精细的传递格式还有 **APIC**（Affine Particle-In-Cell）等。

课程用一组对比图展示了不同方法的效果差异：同一场景下分别用 APIC、APIC .99、APIC .95、PIC/FLIP、FLIP .99、FLIP .95、PIC 仿真，差异主要体现在细节保留程度与数值扩散强弱上。

![不同混合方法在同一场景下的效果对比（Jiang 等，SIGGRAPH 2015）：从左到右依次是 APIC、APIC .99、APIC .95、PIC/FLIP、FLIP .99、FLIP .95、PIC。课件 18-simulation.pdf p.101](../../assets/images/ch04-apic-flip-glasses.png)

### 4.14.2 降低数值扩散的方向 {#fluid-reduce-diffusion}

课程在最后一节把"降低数值扩散"作为欧拉方法的收尾方向，列举了这一方向上出现过的一批方法名：SL（半拉格朗日）、BFECC、MC、FLIP、APIC、PolyPic、Mc+Ref、BiMocq²。它们大致可以归成三类思路：

| 思路 | 代表方法 | 基本想法 |
|---|---|---|
| 改进平流格式 | BFECC、MC、BiMocq² | 在半拉格朗日格式上做误差补偿（先正推再反推、多次修正），抵消插值带来的扩散 |
| 换用混合表示 | FLIP、APIC、PolyPic | 把平流交给粒子完成，速度在粒子与网格之间传递，避免反复插值 |
| 减少分裂误差 | Mc+Ref | 在压力投影之后做额外的修正，让"推进"与"约束"更接近同时发生 |

这些方法**只需要了解思路**（课程明确把它们放在"降低数值扩散"的收尾位置，不展开细节）。衡量它们好坏的标准测试是**泰勒涡**（Taylor vortices）：它有解析解（ground truth），可以直接量化误差。涡间距是一个敏感指标——两个涡靠得近时应该融合、超过某个阈值则应该分离；传统方法因为能量损失会让本应分离的两个涡过早融合，而数值扩散小的方法能保持清晰的涡边界。

::: teacher
【教师强调】老师用泰勒涡作为标准测试说明数值扩散的实际后果：半拉格朗日粘性较大，涡边界模糊；FLIP 等混合方法边界更清晰；减少平流与压力投影的分裂误差，可以把结果从"两个涡聚成一团"变成"两个涡清晰分离"。（2026-11-24 讲稿 00:36–00:40）
:::

::: mastery
【掌握要求】需要：理解 SPH 核函数条件与动量守恒形式；理解欧拉网格上的有限差分、交错网格与双线性插值；理解分裂法四步及其顺序约束；理解半拉格朗日平流与数值粘性的来源；理解压力投影为什么导出泊松方程、三类边界条件如何落到网格上；了解自由表面追踪的两种方式与混合方法的基本思路。能够：给定一维常速平流，推导数值粘性项；写出五点离散拉普拉斯与交错网格散度。
:::



