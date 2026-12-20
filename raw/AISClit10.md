* 2605.15399 NO 要解多少次才省时？数值法越难靠粗化提速，代理即使误差更大也可能更早回本
	* "Breakeven complexity: A new perspective on neural partial differential equation solvers", NeurIPS 2026 oral
		* Yijing Zhang; Nicholas Roberts; Tanya Marwah; Mikhail Khodak;
		* UW–Madison；Princeton；Google DeepMind
		> created on 2026-12-20 by Codex + GPT-6.3-Astra-medium
	* 方法全称：breakeven complexity
	* 重复求解—按模型达到的精度估算回本轨迹数（sec3，沿用文献 [21] 的摊销思路）
		* 数值基线单轨耗时 $S$，推理单轨耗时 $I$，造数和训练共耗时 $B$，部署需解 $N$ 条轨迹
		* 总耗时 $B+NI$ 与 $NS$ 持平于 $N^*=B/(S-I)$，超过才省时；$S\le I$ 时永不回本（式1）{_qckk0t}
		* 按每个模型、预算的实测误差选基线（式2）：同测试集、同参考解，取误差不大于模型的最快数值配置
			* 默认按测试均值匹配，单轨 nRMSE 按通道分别算时空相对 $L^2$ 误差再取通道平均（sec3.1）
			* 降成本（sec4.3）：粗化网格时按稳定性限制放大时间步；周期任务用 ETDRK，固定时间步只粗化空间
		* （AI 评）跨模型选型先筛任务容差，再按预计 $N$ 比总耗时；各自 $N^*$ 对应的精度、对手都可不同
		* 计时口径（sec4、6，附B）：同卡 L40S，$B$ 只算造数与选中的一次训练，不计扫参、共享预训练及初始化
			* $I$ 按单卡能装下的最大批量分摊，适合大量独立求解
			> 若计时不确定性覆盖 $I/S=1$，有限次回本与无法回本都有可能。（附E，原符号 $r=I/S$）
	* 何时更早回本？固定预算看单轨省多少，改变预算还得看节省能否赶上新增投入
		* 换任务—高保真求解贵还不够，得看降精度后还贵不贵（fig5）
			* 周期问题可大幅粗化才明显损失精度；BreakFlow 数值法仅提速约 10% 误差就陡增（sec6.3）
			* 最大预算下 FFNO 随 KS 升维、Gray–Scott 延长预测、BreakFlow 提高 Re，匹配基线变贵，单轨净省 $S-I$ 增大（fig8）
				* 平均误差升而 $N^*$ 降，均按各自误差匹配（table6–8，周期任务 64 ks，绕流 420 ks）
				* Gray–Scott 25 步延至 200 步，平均 nRMSE 0.0031 升至 0.0388，回本从 253 万条降至约 40 万条
			* 低预算反例（table6）：1 ks 时 KS 从二维升三维，FFNO 从约 53 万条变为永不回本
		* 加预算—二维 KS 上 FFNO 的平均误差持续降，回本轨迹数先降后升（table6）
			* $B$ 取 2、4、8 ks，平均 nRMSE 依次为 0.0674、0.0349、0.0137，$N^*$ 约 90、60、120 万
			* （AI 评）4、8 ks 的单轨净省 $B/N^*$ 均约 6.68 ms，误差减半也没多省时间
		* 换模型—BreakFlow 420 ks，FFNO 比 DPOT 更早回本（3068 对 3483 条），平均误差却更高（0.1121 对 0.0410，table5）
			* （AI 评）同组候选中 DPOT 更准，匹配的 $S$ 只会更高或持平；回本更晚说明推理多耗的时间超过基线差价
		* 换基模规模—同造数加微调耗时、不计预训练，Poseidon-L 平均误差在三项二维周期任务均高于 T，BreakFlow 则更低（各取最大预算，table2–5）
			* 按平均误差匹配，L 在这四项上都比 T 稍晚回本，BreakFlow 仅差一条（3484 对 3483，table5）
	* 关心最差轨迹—固定模型，双方按测试集平均、最大 nRMSE 各匹配一次，最大口径的回本点也可能更低（sec4.4）
		* 二维 NS（table2），从平均换到最大口径，8 ks 的 EddyFormer 从约 63 万条变为永不回本
			* 反向例子：64 ks 的 DISCO 从约 4525 万条降至 3699 万条
		* Gray–Scott 上 FFNO、Poseidon-T 两个回本点接近，文中解释为误差相对数值法更集中（fig6，8 ks）
			* （AI 评）若两口径选中同一档数值解，回本点必相同，哪怕模型误差有长尾；不能单凭两者接近判稳健
	* 训练随机性（附G）：四任务各预算固定测试集换三个种子，FFNO、Poseidon-T 误差波动未跨档，平均口径回本点不变
	* 给定 $B$ 造多少数据？逐模型、任务用小预算实验拟合平均误差，再约束造数与训练总耗时求极小（附C）
		* 训练轨迹数 $n$，优化秒数 $t$，拟合 $\hat L=L_\infty+a n^{-\alpha}+d t^{-\beta}$（式7）
		* 生成每轨耗时 $c$，取 $t=B-cn$，在 $0<n<B/c$ 内选使 $\hat L$ 最小的 $n$（式8–9）
		* 大预算按预测分配实训，平均与最差口径共用该模型；未验证全局最优（fig2，附C）
	* 复用基准注意公开版帧数、样本量差异—[数据](https://huggingface.co/datasets/yijingz/breakeven_complexity)
		* [生成程序](https://github.com/yijingz02/breakeven_complexity)
		* BreakFlow（附A）：PyFR 二维不可压绕流，随机矩形障碍关于中轴镜像，按 Re 分档，保留单轨耗时；{_qcki4q}
			* Gmsh 三角网格，另用 ParaView 转 $64^2$，存速度、压力、涡量，评估只用两速度分量与压力
			* $Re$ 分 $(10,40]$、$(40,90]$、$(90,160]$，每档训练 2000、测试 50，主实验混合三档
			* 下载版另有低两档训、高档测的 ood 划分（数据卡），还有非结构网格模拟文件
			* 下载版横向速度文件头：训练 41 帧、测试 201 帧，与附A 所述 40 帧有出入
		* APEBench 周期算例（附A、数据卡）：Exponax 重生成 NS、KS、Gray–Scott 轨迹，另列不同分辨率下的误差与耗时
			* 公开分片与文件头：三项二维任务各 2 万训练、1000 验证；附A 报告各生成 20 万训练、1000 测试
			* 一维、三维 KS 训练分别 2 万、1 万，验证分别 1000、100
	* [公众号报道](https://mp.weixin.qq.com/s/oGhs8__fV5kEhSIeBWq2bw)
* RNO-2405.17509 变几何 PDE：把邻近样本的解搬到目标域，只学剩余差值
	* "Reference Neural Operators: Learning the Smooth Dependence of Solutions of PDEs on Geometric Deformations", ICML 2024
		* Ze Cheng; Zhongkai Hao; Xiaoqiang Wang; Jianing Huang; Youjia Wu; Xudan Liu; Yiru Zhao; Songming Liu; Hang Su;
		* 博世中国；清华大学（清华–博世联合机器学习中心）
		> created on 2026-12-10 by Codex + GPT-6.2-Sol-high
	* 方法全称：Reference Neural Operators
	* 变几何求解算子：复用可配准的近邻解，再补搬运解释不了的响应
		* §3.1 参考解 $u_r$ 定义在 $\Omega_r$，形变 $\varphi:\Omega_r\to\Omega_q$ 对应查询域
		* §3.1 预测 $\hat u_q=u_r\circ\varphi^{-1}+\delta u$，以 $u_q-u_r\circ\varphi^{-1}$ 监督 $\delta u$；{_qcia22}
		* §3.3 网络输入：查询坐标、搬来的参考场、逆位移 $\varphi^{-1}(x_q)-x_q$、几何参数（编码取差）
		* 附录 D 取小形变 $\varphi=T_\varepsilon$：$u_q\circ\varphi-u_r=\varepsilon\dot u+o(\varepsilon)$
			* （AI 评）标签是有限增量，未除以 $\varepsilon$；没有证据说明网络学出了形状梯度
		* §4.5 给同样的参考信息，直接预测 $u_q$ 比预测残差误差高；附录 E 只搬运也更差
			* （AI 评）残差形式有收益；缺固定残差形式、只改变配准质量的对照
	* 让参考场和标签对应同一几何位置
		* §3.3 对查询点 $x_q$，在参考网格插值 $u_r(\varphi^{-1}(x_q))$
			* 附录 D 把参考解搬到查询域，保留目标标签原值；反过来需插值目标解
			* 附录 B Airfoil-Euler 网格同源，按点索引对应，省去估计形变和插值
		* §3.3 已知边界对应：取查询域最近边界点的逆位移，乘边界距离的高斯衰减和外壁截断
			* （AI 评）最近点切换可引起跳变；固定外壁仍不能保证离散形变不折叠
		* §3.1 配对要求可逆的光滑域变换；孔洞数可跨样本对变化，同对内不增减
	* 编码部件变化，调节空间交互范围
		* §3.2.1 逐几何部件共享编码器，再求和；部件的形变由配对前后的参数差给出
		* §3.2.2 各层重用参考场和逆位移；各输入场在查询网格上共享注意力核
		* §3.2.2 DACA：内容注意力乘 $e^{-\|x-y\|^2/\gamma^2}$ 后再归一，$x,y$ 取物理坐标
		* §4.4 增大 $\gamma$，NS2d 误差升、静磁 Inductor2d 降；后者设 $\gamma=\infty$
			* （AI 评）§4.5 删 DACA 是去整层，不能把该消融的收益都算给距离权重
		* 附录 C 免算点对：用随机傅里叶特征 $z$ 的内积近似欧氏高斯距离核；{_qcia6r}
			* 合并两种特征：$q(x)\otimes z(x)$、$k(y)\otimes z(y)$；先聚合键值，再逐查询收缩
			* $N$ 点、通道宽 $d$、$D$ 个随机频率：$O(Nd^2D)$ 计算，$O(d^2D)$ 聚合张量
			* 式(23)用点积内容核，收缩式未列归一化分母
			* （AI 评）有限随机傅里叶特征内积可为负；若补分母，得另外考虑数值稳定性
	* 训练怎样配对，测试从哪里拿参考解
		* 附录 A 随机几何各生成一个扰动伙伴，按对切分；四套自建数据用 COMSOL 6.0
		* 附录 B 建议仿真时在同一对内固定 BC、只变几何，BC 可跨对变化
			> 建议对内固定边界条件而改变几何，边界条件可跨对变化。（附录 B）
		* 附录 B 事后检索：用几何参数距离或对应点位移的范数找近邻
			* §4.3、附录 E 参数距离增大时误差多会上升；Inductor2d 是例外
			* 附录 B AirfRANS 同时匹配形状、工况，压力可能更看重来流速度和攻角
		* §4 测试时给定扰动伙伴的真解；附录 B 两套机翼数据都从训练集取最近参考解
			* （AI 评）测试对内需提供已知近邻解；算部署成本时要计入参考解来源
		* 附录 B 复用 Geo-FNO 的 Airfoil-Euler：裁至翼型邻域，改预测密度，用 200 训练样本
			* Geo-FNO §4.4：二维跨声速 Euler，NACA-0012 形变，结构网格上预测 Mach 数
			* （AI 评）裁剪同时改变学习域和评分区域，不能直接与全域误差比较
		* 附录 B AirfRANS 几何和工况都变；表 5 中只在压力上优于同样用参考的 R-GNOT
* IterCorr-2612.03113 解单个 PDE，从初猜逐轮累加网络给出的修正量，每轮用修正后解的物理残差训网络
	* "Iterative Physics-Informed Corrections for PDE Solving"
		* Jin Wu; Xinquan Huang; Paris Perdikaris;
		* UPenn、复旦
		> created on 2026-12-15 by Codex + GPT-6.3-Astra-medium
	* 方法全称：Iterative Physics-Informed Corrections
	* 求给定 PDE 的近似解，从初猜 $u_0$ 累加 $T$ 轮修正量，$u_T=u_0+\sum_{m=0}^{T-1}d_m$（式8，实验取 $\omega=1$）
	* 构造每轮修正量（固定网格，算法1），用网络 $D_\theta$ 从当前近似场 $u_m$ 预测增量 $d_m$，更新 $u_{m+1}=u_m+d_m$
	* 输出—各轮直接预测同一解 $u^*$ 可能忽略当前解 $u_m$，理想增量 $u^*-u_m$ 则随 $u_m$ 变（§3）
		* 表3、5 Darcy，FNO 等步数、5 种子平均相对 $L^2$ 误差（$\times10^{-4}$）：单阶段 9.15、退火迭代全场 9.38、无噪增量 1.72、退火增量 0.87；{_qcfd86}
			* （AI 评）表5 未区分收益来自累加旧解还是网络读入旧解，可保留累加、只喂坐标作对照
	* 输入—给当前解 $u_m=u_0+\sum_{j<m}d_j$ 加退火噪声，如 FNO 读入带噪场和坐标，输出增量场（附 C）
		* 为降低修正后物理残差对输入扰动的敏感性，只给网络读入的场加噪，累加仍用 $u_m$
		* 式5–6 取 $v_m=u_m+\sigma_m\epsilon_m$，$\epsilon_m\sim N(0,\Sigma)$，网络给出候选增量 $d=D_\theta(v_m)$
		* 为在后期放松正则、细调弱模态，逐轮减小 $\sigma_m$（§3 式15 后）
	* 训练—无解标签，将候选增量 $d$ 加到 $u_m$ 上，按 $u_m+d$ 满足原方程的程度训网络，$R$ 合并加权 PDE、初边值残差；{_qcff28}
		* 式7 兼顾物理残差和修正幅度，最小化 $\frac12\|R(u_m+d)\|^2+\lambda\|d\|^2$
			* 式10 线性化 $R$ 且放开 $d$ 的表征限制才得正则 Gauss–Newton 子问题
		* 算法1 每轮固定 $u_m,v_m$，只优化 $\theta$ 共 $K$ 步，以所得 $\theta_m$ 确定 $d_m=D_{\theta_m}(v_m)$
			> 算法1 在每个阶段采样一次扰动，并在内部优化期间保持其不变。
			* 图8 Poisson 固定总步数，外层更新太少或每轮训练太短均吃亏
		* 物理残差项对加噪的敏感性—固定 $u_m$，考察 $q(v)=R(u_m+D_\theta(v))$ 对带噪输入 $v$ 的敏感性
			* 式13–15 固定参数，对 $\frac12\|q(v_m)\|^2$ 取噪声期望，不含增量惩罚
				* 式15 小噪声、残差加权曲率可忽略时，近似多罚 $\frac{\sigma_m^2}2\|J_q(u_m)\Sigma^{1/2}\|_F^2$
				* （AI 评）跨轮希望修正随当前解变，轮内限制的是基底不变时残差对输入的局部变化
				* （AI 评）实际对一次抽样连训多步，期望展开不能保证实际敏感性下降
			* 噪声选择—表3 Darcy、KS 退火加噪比无噪声平均误差低，调度间对照另见有监督拟合
				* 附 B.1 取线性递增 $\beta:0\to10^{-4}$，将 $\sqrt{1-\prod_{i\le m}(1-\beta_i)}$ 降序排，Darcy 再乘 0.01
				* 表4 FNO 用空间相关高斯场替代独立高斯噪声，Darcy、KS 平均误差更低，Poisson 相近
				* 附 A.2 单独考察调度，FNO 有监督拟合正弦和，图9 退火较恒定、反向调度更利于若干弱模态
					* 图9 FNO 有监督拟合正弦和，振幅 $1,0.1,0.01$ 分别配频率对 $(1,8),(2,16),(4,32)$
					* 式46 跟踪各模态振幅相对平方误差，大振幅通常先学会，同幅异频的收敛轨迹也不同
		* KS 单阶段和迭代修正共用 Scale-PINN 稳定训练，在取模平方前给 PDE 残差加相邻优化步的预测差项
			* 附 B.4 第 $k$ 步预测记作 $w_k$，附加项 $(I-\alpha^2\Delta)(w_k-w_{k-1})/\tau$，与外轮增量分开
	* 保留已有解供下轮求值、求导，按配点和求导方式选择存场值续训或存旧网络另训
		* 算法1 固定网格用差分或谱求导，只存更新后的场值即可，下一轮接着训同一网络
			* 表1 去掉网络直接优化网格值，即使更新次数增至至少十倍，解误差仍高于多数 IterCorr 配置
		* 算法2 重采样配点、用 AD 求空间导数，每轮新训坐标网络，读入坐标及加噪后的累计场（乘边界因子前）
			* 附 E.1 从 $s_0=0$ 起累加缩放后的网络输出，$s_{m+1}=s_m+c_mD_{\theta_m}(x,s_m+\sigma_m\epsilon_m)$
			* 算法2 第16–18步，累计场乘边界因子得解 $u_{m+1}=b s_{m+1}$，按该解的原方程残差训练新增网络
			* 为保留坐标依赖，冻结旧网络参数，沿用各轮噪声，在新点依次重算各轮修正，求导图随轮数增长
			* 每步每格重采一点，格内噪声对坐标视作常量，首轮无噪后五轮递减
				* （AI 评）格内求导未计跨格噪声跳变，不能据此保证拼出的解跨格连续
			* 附 E.2 一阶 ODE，MSNN 只读坐标 vs 加读当前解（有、无噪声），误差范围重叠，末轮修正倍率也不同
	* 单例参考解生成代码，附 B.2 GitHub：VivianWu2021/IterCorr
		* 1D 周期 KS、KdV 给定初值，伪谱法配 ETDRK4 生成轨迹，分别见 ks、kdv 下的 pde.py
		* 2D Darcy 用 darcy/pde.py 的 solve_darcy 做有限差分，系数取现成数据首例、最近邻改分辨率
	* [公众号报道](https://mp.weixin.qq.com/s/Fl_HYcB_kgG62tPFu4fAtg)
* PhysicsTransformer-2607.24513 PDE 场按空间分块，各块投影为多 token，跨块交互后缓存各层 token 供密集查询，by 人大孙浩、闫梦涛等
	* "Physics Transformer: Tailoring Transformer for General PDE Prediction"
		* Guoze Sun; Rui Zhang; Jiankai Tang; Mengtao Yan; Runze Mao; Zhi X. Chen; Hao Sun
		* 人大高瓴、北大力学系
		> created on 2026-10-27 by Codex + GPT-6.1-Sol-high
	* 方法全称：Physics Transformer，通用 PDE 预测架构，各数据集分别训练
	* 保局部表示容量：先分 $P$ 个空间 patch，每块保留 $M$ 个自适应投影 token（sec3–4）
		* 不规则点集分块：Hilbert 排序后等点数切块，固定块数 $P$，逐层换坐标轴排列以移动边界（sec3.1）{_qc7k4q}
		* 块内投影：点特征 $F_p$ 生成分数 $S_p=F_pW_s$，各块共享 $W_s$
			* 编码权重：$\Phi_p=\operatorname{softmax}_{K_p}(S_p)$，沿块内 $K_p$ 个点归一化
			* 解码权重：$\Psi_p=\operatorname{softmax}_{M}(S_p)$，沿 $M$ 个 token 归一化
			* 编码：$T_p=\Phi_p^\top V_p$，$V_p=F_pW_v$（sec4.2，修正 sec3.2 的 $K_p$ 记号）
		* 点特征重建：$\overline F_p=\Psi_pT_p^{\prime}W_o$，供下一层重新分块投影（sec3.4）
		* 全域容量：块支撑不交，编码基张成空间维数 $\sum_p\operatorname{rank}(\Phi_p)\le PM$（sec4.3）
			* 达上界条件：每块 $K_p\ge M$ 且 $\Phi_p$ 列满秩，重建基对 $\Psi_p$ 同理
			* 对照：固定一次前传的基与混合权重，全域 $M$ token 的空间混合秩至多 $M$
		* （AI 评）局部秩可累加解释容量上限增加，未证明学得满秩，也未证明误差因此下降
	* 降 $PM$ 个 token 联合注意力代价：沿空间、槽位两轴分别交互（sec3.3、3.6）
		* 跨块：固定槽位 $m$，沿 $P$ 个 patch 注意力，加入块中心空间信息
		* 块内：固定 patch，沿 $M$ 个槽位注意力，再接 FFN
		* 复杂度：省略通道因子，投影 $O(NM)$，分轴注意力 $O(MP^2+PM^2)$，联合注意力 $O(P^2M^2)$
		* （AI 评）共享生成器鼓励槽位对齐，不保证同序号 token 对应同种物理机制
	* 密集查询复用支撑点计算：一次支撑点前传，缓存各层交互后的 token 和分块归属（sec3.5、Alg1）
		* 选局部 token 库：query 找最近支撑点，逐层取该支撑点所属 patch
		* 生成 query 特征：坐标编码与可选输入特征初始化，逐层生成 $M$ 个 softmax 解码权重
		* 更新 query 特征：各层只对所选 patch 的缓存 token 加权重建，末层接输出头
		* 解码实验：DrivAerML 50 个测试样本，固定 100K 支撑点缓存后查询完整网格（AppA.2、Tab9）
			* 支撑点与全网格误差几乎一致，例表面压力 $3.35\%\to3.34\%$、剪应力 $5.24\%\to5.25\%$
		* （AI 评）固定输入加密查询检验输出坐标泛化，不能单凭此推得更换输入采样也稳定
		* 输入点数另有消融：100K 点训练，推理输入从 100K 增至 1M，误差改善不足 $1\%$（sec5.6）
	* 消融边界：细分空间有收益，但块内样本太少可能使投影不稳（sec5.4–5.5）
		* （AI 评）TRL 块数从 1024 增至 4096 后误差回升，欠采样归因属推测，未直接测局部秩或条件数
	* （AI 评）函数投影视角不自动赋予离散不变性，点维 softmax 未显式补偿非均匀采样密度
	* 数据：全用现成集，无自建数据（sec5.1、AppB）
		* The Well：TRL2D 辐射冷却混合层、Gray–Scott 反应扩散，规则网格含时场
		* REALM：火箭燃烧室不规则网格反应流
		* F1-Airfoil：GRaM 2026 的 Warped-IFW 三维前翼瞬态流，输入 5 帧、联合预测后 5 帧，不自回归
			* 数据入口：[Warped-IFW](https://huggingface.co/datasets/gram-competition/warped-ifw)，列有 `.npz` 文件
			* 访问条件：登录 HF 并取得访问资格，匿名下载返回 401，官方竞赛代码未见 CFD 数据生成程序
		* NASA-CRM：飞机 RANS 表面场
		* DrivAerML：汽车高保真表面及体积流场，含压力、速度、壁面剪应力（AppB）
			* 文件：[run_1](https://huggingface.co/datasets/neashton/drivaerml/tree/main/run_1)，`.vtp`、体网格分片、面积 `.npy`
			* 生成程序：未见完整 CFD 生成流程，附带 OpenFOAM 默认输出不等于研究实际设置
			* 版本区别：论文用 500 例、400/50/50 划分，当前官方发布 484 例、400/34/50 划分
* PF-2608.12286 同参数多个稳态逐解生成，参考解排序监督，标签外解槽只训物理残差
	* "PatternFormer: Learning Multiple Solution Patterns in Reaction–Diffusion Systems"
		* Zhipeng Chang; Wenpeng Yin; Wenrui Hao;
		* Penn State
		> created on 2026-10-27 by Codex + GPT-6.1-Sol-high
	* 方法全称：PatternFormer
	* 多解正问题：学习 $p\mapsto\mathcal S(p)=\{u_1,\ldots,u_{K(p)}\}$，输出整组共存稳态；{_qas91f}
		* （AI 评）应同时学解的形态、区分不同分支、处理解数变化，逐样本回归误差不够评价
	* 推理—从参数生成解集：仅输入目标参数，逐解生成整场隐向量并解码为候选场（式7）
		* 场表示：自编码器 $E,D$ 编解码整场，投影层对接场隐向量与 Qwen2.5-7B，不用文本 tokenizer
		* 递推：以参数及已有解预测 $\hat z$，反馈用 $E(D(\hat z))$，意在保持编码器隐流形（Methods）{_qasg7b}
		* 结束生成：解集可完整枚举时由分类头预测 stop，推理不输入真解数；{_qas90t}
		* 参考解集不全：Gray–Scott 固定生成 $K=24$ 个候选槽
		* （AI 评）一次生成含逐解串行递推，不能按一次并行网络前传理解成本
	* 补精度与扩搜索：用数值精修、参数延拓或重复加噪生成
		* 精修：每个候选初始化 Newton 或准 Newton，收敛到离散残差 $\|F\|<10^{-9}$
		* 分支定位与精度分开看：椭圆例的直接输出已贴近不同分支，Newton 再降误差（Fig.5）
		* 远外推的延拓辅助策略：用训练域边界预测解组作种子，逐步推进参数（Fig.4）
		* Gray–Scott 扩搜索：对反馈隐向量加高斯噪声，多次生成后精修、去重、取并集（式9）
		* 标签外发现：某参数多次生成得63种图案，2种匹配参考、61种参考外（Fig.3B）
	* 判断找到多少解：验算物理有效性，排除平凡均匀态，再去重、合并对称等价解
		* 二维椭圆例与 Gray–Scott：训练、评价按 $D_4$ 归并，旋转、镜像图案算同一种
		* Gray–Scott 精修后按相对 $L^2$ 距离阈值 0.15 去重（Results、Methods）
		* 参考集不全：分别记找回参考解比例与验证后的不同解数（Fig.6、Evaluation metrics）
			> 参考集覆盖率只作相对检验，验证后的不同解数是主要指标。
		* （AI 评）解数取决于去重口径，离散稳态残差也不能证明动力学稳定
	* 训练—将无序解集变成序列标签：先固定排序，再监督整场隐向量的逐解生成（Methods）
		* 排序：1D 用 $\Phi(u)=\int_0^1u\,dx$，Gray–Scott 用激活物均值，罕见并列再比能量；{_qas90e}
		* （AI 评）排序只固定标签对应，不保证跨参数的分支编号连续，排序量交叉时仍可能换位
		* 学何时停：用完整解数标签，末解后加 stop，训练分类头（式4）
	* 训练—参考解不全：固定候选预算，全槽训物理残差，已知解槽另加数据监督（式5–6）{_qasa07}
		* Gray–Scott 的 stop 会过早终止，故固定预算，$K_t$ 为当前参数的参考解数
		* 已知解槽 $k\le K_t$：teacher forcing，训场与隐向量 MSE
		* 额外解槽 $K_t<k\le K$：固定预算内反馈自身预测，不用数据 loss，靠物理残差训练
		* 全槽残差：$\mathcal L_{\rm phys}=\lambda\sum_{k=1}^K[R(\hat u_k;p)-\epsilon]_+$
			* $R$ 为离散残差均方，容差内惩罚为零，意在减弱持续压低残差诱发的平凡态偏好（Methods）
			* （AI 评）平凡解也可满足 $R=0$，hinge 本身不能排除平凡解或重复分支
		* （AI 评）把标签当解集的部分观测，避免把参考解数直接当成可生成解数上限
		* （AI 评）额外槽无显式分支排斥项，物理可行不等于彼此不同，更不等于穷尽解集
	* 训练—支撑连续场生成：先训再冻住自编码器，再适配预训 LLM
		* 冻结 LLM 骨干，训 LoRA、投影层、标记嵌入与预测头
		* 先以同一方程族其他参数及其解集作上下文，后去上下文续训，部署只输入目标参数（式3）{_qasf0m}
			* （AI 评）主文未报告相对直接无上下文训练的独立消融，也不涉及教师输出匹配，不能直接称为蒸馏
	* 分支恢复：预训 Qwen 后适配好于随机骨干，接续已有 PDE 模型权重微调又进一步提高（Fig.6）
		* （AI 评）随机基线冻结随机骨干、仅训 LoRA，不能据此判断全量从头训的上限
	* 公开数据：[仓库](https://github.com/changzhipeng1-prog/PatternFormer)，release 为 evaluation-inputs-v1
		* 椭圆多解：1D 四次非线性（单参、双参）、2D 二次非线性，双参只发布测试分区；{_qas88r}
		* Gray–Scott 共存稳态：两组扩散系数，均公开解集、归一化信息与样本划分，参考解集不全；{_qas88z}
		* 生成代码：1D、双参、2D FEM、Gray–Scott 的数值生成与保存脚本均公开
		* （AI 评）缺部分初始解、网格等输入文件，不能把公开代码等同于已验证从零完整重建
