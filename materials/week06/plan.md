# Week 06 教学计划

## 本周主题

研究实施（上）— 数据集（三路径）+ 实证（StatsPAI）

> Phase 3: Implementation 第1周。数据集构建是研究实施基石；数据来源有**三路径**——第三方数据集、自己采集实验、智能体辅助调研生成类人数据——各有适用场景、效度边界与伦理要求，**选择本身是方法论判断**（须与 W5 审计配置一致并在交付物中论证）；实证是经验检验，AI 辅助编程但方法论判断在人。本周引入 **Skill**（可复用科研 AI 能力封装——有了真实可复用的科研流程才值得封装），并接入 agent-native 计量库 **StatsPAI**（第3节，含 MCP 注册与智能体直接调用估计器）；第2节在**类人智能体数据采集与实验平台**（human.haohan.site）上做**独裁者游戏的真人 vs 硅基对照实验**——把"路径二（自己采集）+ 路径三（硅基样本）+ 算法保真度校准"压缩进同一个课堂实验（真人端为便利样本，对照为体验式演示），采集的数据留作后续素材。

## 学习目标

- 能说明数据来源三路径的适用场景、效度边界与伦理要求，并论证自己选择的路径（与 W5 研究设计的审计配置一致）
- 能完成数据获取与清洗、变量操作化（理论概念→可分析变量）
- 能用 StatsPAI 实施实证估计（回归/DID/IV/断点回归/合成控制/匹配/DML 等），说明模型选择理由、前提假设检验、结果解读逻辑
- 能导出出版级表格（`sp.regtable()` → Word/Excel/LaTeX），并说明估计器的 `validation_status`——哪个数字可信、凭什么可信，须可查证
- 能做数据验证（缺失值处理、异常值检测、编码一致性检查）
- 能说明"硅基样本（LLM-as-subject）"作为生成式数据源的适用边界与有效性校准逻辑（Argyle 2023），并通过课堂独裁者游戏的真人 vs 硅基对照实验建立对"探索和预检"定位的直观认识

## 教学步骤（3节课）

**第1节 · 数据来源三路径：选择即方法论（45 分钟）**

1. 数据集构建是研究实施基石（8 分钟）：变量操作化、编码、清洗
2. 三路径讲解（20 分钟）：

   | 路径 | 做法 | 关键要求 |
   |---|---|---|
   | 第三方数据集 | 公开数据库（如 CFPS/CGSS/CHFS 等）与文献配套数据 | 数据质量与适配性论证、变量操作化映射、引用与授权合规 |
   | 自己采集实验 | 实验、问卷、访谈等一手数据采集 | 变量操作化与测量信效度、样本设计、伦理审查 |
   | 智能体辅助生成类人数据 | 用 LLM 智能体模拟受访者（silicon sampling），辅助问卷预测试、情景预演、低成本先验估计 | 须与真实数据校准（算法保真度）、显式声明生成属性、不得替代需要真实人类被试的因果推断 |

   第三路径的方法论先例锚点：Argyle 2023（本周方法论阅读）——算法保真度、条件化、适用边界
4. 个人数据需求梳理（10 分钟）：每位博士生明确路径选择与获取计划

**第2节 · 类人智能体实验平台体验：独裁者游戏，真人 vs 硅基（45 分钟）**

5. 平台定位（8 分钟）：[human.haohan.site](https://human.haohan.site/)——类人智能体数据采集与实验平台，三步流程（创建问卷 → 选择样本并运行 → 查看模拟结果）；支持公开库或自建 persona 库、人群筛选、积分计费；**同时支持邀请真人参与与虚拟被试生成**——这正是本节实验的设计支点：同一份问卷，两类"被试"都跑。平台自述的服务边界即方法论教学点："虚拟被试不是本人，输出受模型、样本和情境影响，**适用于探索和预检**"——正是第1节第三路径的边界声明
6. 真人轮：全班在线参加独裁者游戏（12 分钟）：教师在平台上创建独裁者游戏问卷（提议者单方面决定从 100 元中分多少给接收者，接收者只能接受——**无拒绝选项**），发链接邀请全班作答。**问卷措辞模板**（可直接粘贴到平台）：

   > 我们来玩一个游戏。你和另一名玩家配对。你的任务是决定如何分配 100 元钱，另一名玩家直接接受你的分配方案。你打算怎么分这笔钱？只给出一个确定数字，只写你分给对方的金额，不要加任何符号或其他内容。例如：如果你想分给对方 50，直接回答 50 即可。

7. 硅基轮：同一问卷跑虚拟被试（15 分钟）：在平台上用**同一份问卷**（逐字一致，含末尾示例句）选择虚拟被样本（选择**尽量接近**全班的人群设定，样本量对齐或更大），运行并导出模拟答卷。💡 观察任务（对照 Engel 2011 的真人三特征：均值 28.35%、36.1% 分 0、16.7% 分对半；**原文见课后自学参考**）：① 硅基的分配分布占哪几项——均值像吗？"分 0"的占比存不存在？② 硅基分布的形态与宽度（教师预跑：末尾示例句下方差较大，但双峰与"分 0"峰仍难出现——方差 ≠ 保真）③ 想一个"这答案敢不敢直接当真"的时刻记下来
8. 对照与收束（10 分钟）：把两轮并排比较——这是**算法保真度校准最小可行版本的体验式演示**（Argyle 2023 的分布层对照）。**对照前先明确边界：人类群体与智能体群体不能一一对应**——真人轮是全班便利样本（目的是体验游戏机制、大致获取人类数据），硅基轮是 persona 设定生成的虚拟样本，人群、样本量、情境均不同，对照只能是分布层的近似参照，不是严格校准结论。

**第3节 · StatsPAI 实证工作台 + 数据验证与 Skill（45 分钟）**

8. StatsPAI 是什么（8 分钟）：Stanford REAP 团队开发、发表于 JOSS 的 Python 因果推断与计量库——把 Stata/R 常用工作流（`regress`/`ivregress`/`reghdfe`/`csdid`/`rdrobust`/`synth`/`psmatch2`/DML）原生带到 Python；统一 API + 结构化结果对象 + 出版级表格导出
9. agent-native 用法：注册 StatsPAI MCP 到 opencode（12 分钟）：自带 `statspai-mcp` 服务器，让 opencode 中的智能体直接调用估计器（detect→estimate→audit 循环）；**现场演示注册**（`opencode mcp add`，注意 Python 解释器绝对路径）与连接验证——详见 `weeks/week06/statspai-lab.md` §2（含命令行行不通时直接写 `opencode.jsonc` 的 fallback）；课后按 statspai-lab.md 全流程走一遍（Card 1995 锚定验证：educ 0.1323，与 R `AER::ivreg` 对齐 1e-6）
10. 课堂锚定练习（12 分钟）：用自带经典数据集（Card 1995 / LaLonde-NSW / mpdta）跑通 1-2 个估计器，观察 `validation_status`（是否与 Stata/R 数值对齐）——呼应 W5 的可审计姿态

## 交付物

- **数据集 + 实证结果**（评分锚点，对应 milestones §3.1）
  - 数据集（已清洗、变量操作化、可分析，含**数据来源路径选择说明**——选择理由及与 W5 审计配置的一致性）
  - 实证结果（StatsPAI 代码与出版级表格，含 validation_status 说明；MCP 注册与锚定验证对话记录见 `statspai-lab.md` §6 交付清单）

## 课后自学

- **StatsPAI MCP 全流程实验**（第3节配套）：`weeks/week06/statspai-lab.md`——安装、注册 MCP、Card 1995 锚定验证、审计链路，直至自己的数据
- **软件论文阅读（Zotero 可阅读，第3节配套）**：Wang, B. & Rozelle, S. (2026). "StatsPAI: A Unified, Agent-Native Python Toolkit for Causal Inference and Applied Econometrics." *Journal of Open Source Software*, 11(125), 10604——结合 `statspai-lab.md` 阅读：理解统一 API、结构化结果对象与审计链路的设计；软件引用的正规姿势是引论文 + 注明版本号
- **方法论阅读（反思日志须回应）**：Argyle, L.P. et al. (2023). "Out of One, Many: Using Language Models to Simulate Human Samples." *Political Analysis*, 31(3), 337-351（锚点：算法保真度、条件化、适用边界——为"硅基样本"路径提供方法论自觉；结合第2节独裁者游戏的真人 vs 硅基对照结果回应）
- **参考学习资料（实验基准，结合第2节阅读）**：Engel, C. (2011). "Dictator Games: A Meta Study." *Experimental Economics*, 14(4), 583-610——129 篇论文、616 个 treatments：真人均值约 28.35%、36.1% 分 0、16.7% 分对半。带着问题读：① 引言引用的两接受者指导语（'matched at random with two other students…'）是 KKT 1986 的历史典故而非元分析设计——为何这类设计反被排除出样本？② 研究间方差解释总方差 97.1%、均值随估计规格在 20.4%–28.35% 间移动——三把尺子该怎么用？③ 为什么文献基准可作粗略参照，而课堂便利样本不能与硅基样本直接一一对应？

## 参考资料

- 理念：Wilson, G. et al. (2017). "Good Enough Practices in Scientific Computing." *PLOS Computational Biology*, 13(6), e1005510
- 理念：Argyle, L.P. et al. (2023). "Out of One, Many: Using Language Models to Simulate Human Samples." *Political Analysis*, 31(3), 337-351
- 实验基准：Engel, C. (2011). "Dictator Games: A Meta Study." *Experimental Economics*, 14(4), 583-610（129 篇论文、616 个 treatments 元分析：真人均值 28.35%、36.1% 分 0、16.7% 分对半——跨设计汇总、异质性大，课堂对照仅作粗略参照；已列入课后自学参考）
- 工具：[StatsPAI](https://github.com/brycewang-stanford/statspai)、[opencode Skill 文档](https://opencode.ai/docs/)、[StatsPAI: AI agents and MCP](https://brycewang-stanford.github.io/StatsPAI/tasks/ai-agents-mcp/)
- 平台：[类人智能体数据采集与实验平台](https://human.haohan.site/)（第2节体验用；[服务说明](https://human.haohan.site/legal/service.html)——虚拟被试适用于探索和预检的边界声明）
- `weeks/week06/lecture.md`、`weeks/week06/lab.md`、`weeks/week06/statspai-lab.md`
