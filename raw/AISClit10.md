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
