# Week 04 教学计划

## 本周主题

发现空白→凝练问题→生成假设候选 — gap analysis 多智能体 + 选题

> Phase 2: Design 第1周。AI 辅助发现空白但研究价值由人判断。本周的核心升级：把"发现空白"从一次 LLM 对话升级为一条**有证据锚点、可核验、可审计的流水线**——1 个主 Agent 编排 + 7 个子智能体协作的 **gap-hypothesis 多智能体**（gap 识别与假设生成流水线，基于 opencode agents 的 primary/subagent 模式；**方法论骨架为三篇主引文献：Müller-Bloch & Kranz 2015 供识别链的类型学与定位策略、Sandberg & Alvesson 2011 供凝练的两档深度（gap-spotting / problematization）、Co-Scientist 2026 供生成链的引擎**）。教学路径分两步：先用学生熟悉的综述工作流做 **review-gen skill → agents 版**的机制脚手架（第2节），再按 gap 方法论给出 **gap-hypothesis 的设计图纸**（第3节），课后从零搭建。

## 学习目标

- 能说明 gap analysis 方法论：gap 不是"我觉得没人做"，而是系统性分析（Müller-Bloch & Kranz 2015 六类型：矛盾证据、理论应用真空、评价真空、方法冲突、知识真空、行动-知识冲突），并能用罗家德等（2026）第4章的研究类型图谱为 gap 类型标注坐标系
- 能说明 problematization 与 gap-spotting 的区别，并说明为什么博士论文需要 problematization
- 能说明多智能体分工的价值：单次 LLM 对话无证据锚点、不可核验、无留痕；流水线让每一步可查证、可审计
- 能把 W3 的 review-gen skill 翻译为 opencode agents 配置（primary/subagent 模式）：编排者从人换成主 Agent、权限即角色边界（谁可读/可写/只留痕）、人工闸口在多智能体中保留（到闸口必停），并说明 skill 与 agents 两种机制的取舍
- 能从零配置并运行 gap-hypothesis 多智能体（1 主 + 7 子：识别链 4 子 + 生成链 2 子 + 留痕 1 子）：主 Agent 推进"抽取→核验→凝练"识别链与"生成→评审"生成链、管理链间闸口并传递上下文，子智能体各司其职
- 能说明九个角色（1 主编排 + 7 子分职能 + 1 留痕）的职责与权限纪律：主 Agent 只编排不生成内容；Audit Scribe 全程留痕
- 能说明 gap-hypothesis 系统三篇方法论主引及其分工：Müller-Bloch & Kranz 2015（六类型与定位策略→识别链）、Sandberg & Alvesson 2011（gap-spotting vs problematization→Gap Prober 两档凝练）、Co-Scientist 2026（Generation/Reflection/竞争排序→生成链）
- 能用 Co-Scientist 式流程生成假设候选：每条候选带 gap 证据锚点、理论机制（演绎链）、可证伪预测，经反方批评后人工筛选修订（AI 出候选与批评，取舍是研究者判断）
- 能对 Gap Verifier 与 Gap Scout 的输出做**人工裁决**并记录修正点（研究价值由人判断，不可委托给 AI）
- 能对研究问题做"So What?"检验，说明贡献类型（理论/经验/方法论贡献），并用 Davis "That's Interesting!" 标准检验
- 能对 gap 分析做偏误自检（确认偏误、AI 引用文献真实性验证）

## 教学步骤（3节课）

> **课前准备**：① 教师提前搭好自己的 review-gen agents 版参考实现（`.opencode/agents/review-gen/` 下：`orchestrator.md`（primary）+ `researcher.md` / `outline-drafter.md` / `writer.md` / `editor.md` / `reviewer.md` / `audit-scribe.md`（subagent）——文件夹名 = 系统名，ID 前缀 `review-gen/` 即系统归属；权限纪律见第2节第5步与 `agents-lab.md`），并预跑通留档（课堂演示兜底）；② 教师准备 gap-hypothesis 版 8 文件骨架模板包供课后分发（`.opencode/agents/gap-hypothesis/` 结构：orchestrator + gap-extractor / gap-verifier / gap-scout / gap-prober + hypothesis-generator / hypothesis-reviewer + audit-scribe——识别链 `gap-` 前缀、生成链 `hypothesis-` 前缀、跨链角色不加；frontmatter + 权限已填好，system prompt 留要点提纲待学生自己写——创新类型标注与最近邻对比已并入 gap-verifier / gap-scout，不再单设 Innovation Mapper）；③ 确认第1节拟分享学生的综述语料——优先用学生综述做第2节演示，质量不稳则用 `weeks/week03/silicon-samples/review/90-final.md` 兜底；④ 准备"诱饵 prompt"用于第2节文献编造演示。学生端：W3 review-gen skill 已实现（`agents-lab.md` 的角色人格直接从其 phase 文件搬运）

**第1节 · W3 成果检查与分享（45 分钟）**

1. 随机抽 2-3 位同学投屏（20 分钟）：skill 目录结构、闸口放在哪与为什么（对照 LiRA 偏离度）、`decisions.md` 留痕节选、综述成果
2. 教师点评 + 发布参考实现（15 分钟）：对照自己的 skill 设计与参考实现找差距——先有自己的设计再看答案，差距才是学习材料
3. 衔接与主线引入（10 分钟）：W3 的"人工闸口"就是 W4 的"人工裁决"，人在环路主线贯穿；**这份综述就是本周 gap 分析的语料**——未完成综述的课后必须补齐，否则课后实操没有输入；预告本周从"发现空白"升级为多智能体流水线

**第2节 · review-gen skill → agents 版文献综述（45 分钟，用文献综述作教学案例）**

4. 为什么要 agents 化（8 分钟）：单会话的三个局限——上下文越滚越长、多个角色挤在一段 prompt 里、无分工留痕；LiRA 本身就是多智能体架构。本节课用学生熟悉的综述工作流练**机制**（编排/权限/闸口）；gap 分析是另一套系统，课后按第3节的设计图纸从零搭建
5. 映射与配置讲解（10 分钟）：教师打开自己的 agents 版参考实现，讲 W3 skill → agents 的角色映射与权限纪律——

   | W3 skill（学生=编排者） | agents 版（ID） | 权限纪律 |
   |---|---|---|
   | 学生手动推进六步 | `review-gen/orchestrator`（primary） | **只编排不生成内容** |
   | 检索/提取（Researcher） | `review-gen/researcher` | 可调 Zotero MCP，只读 |
   | G-大纲闸口前的大纲起草 | `review-gen/outline-drafter` | 只读 |
   | 分节生成 | `review-gen/writer` | **edit 范围锁死 `review/` 草稿目录** |
   | 润色不改事实 | `review-gen/editor` | 只写草稿目录，纪律写进 prompt |
   | Reviewer 四准则打分 | `review-gen/reviewer` | **只读，deny edit——审查者不能改稿** |
   | decisions.md 手动留痕 | `review-gen/audit-scribe` | **唯一可写 `memory/` 的角色** |
   | **G-纳入 / G-大纲 / G-终审** | **闸口保留** | 研究判断类必停；细节核查类（检索相关性、引用真伪）由 Reviewer 前置全量核查、异常项升级人工裁决 |

   最后一行是本节课的灵魂：agents 化 ≠ 全自动——**AI 干机械活 + AI 互相把关细节（Reviewer 前置核查，异常才升级人），人只保留裁决权**，人在环路的闸口一个都不丢

6. 学生跟做搭建（15 分钟，跟做 `agents-lab.md` 第2–4步）：把自己的 W3 skill 转成 agents 版——prompt 内容是现成的（W3 已写过），只加 frontmatter + 权限；3 个精写（orchestrator / reviewer / audit-scribe——权限与角色边界最有教学含量的样本，写完一个讲一个）+ 其余快补（课上补到"能跑"即可，prompt 质量打磨课后完成）。验收：agent 列表 7 个角色齐、权限边界正确（如 reviewer 无 edit 权限）
7. 教师演示运行 + AI 引用文献真实性验证（12 分钟）：以一篇 W3 综述为语料完整跑一轮（兜底：预跑留档输出），重点展示闸口中途停下等用户决策的实况与子代理后台运行→报告回传的形态；诱饵 prompt 当场演示 AI 编造文献（标题规范、作者合理、看着像真的）与核查方法（websearch / Zotero 逐条查）——这是课后人工裁决时必须复查的点，也是 gap-hypothesis 系统中 Gap Verifier 角色存在的理由

**第3节 · Gap 方法论、人工裁决与凝练（45 分钟）**

8. Gap 六类型（15 分钟）：类型学出处为 Müller-Bloch & Kranz (2015)（分析 40 篇质性综述汇总的六种研究空白，Miles 2017 七类型是其下游扩展——其 Empirical gap 即 M&K 的评价真空），六种逐一讲——

    | 类型 | 判定特征 | 社科示例 |
    |---|---|---|
    | 矛盾证据（Contradictory Evidence） | 多个可信实证研究考察**同一问题**，结论相反，且无人解释分歧来源 | 4 篇研究称远程办公提升个人生产率、3 篇称其降低团队创新——什么调节因素导致分化？ |
    | 理论应用真空（Theory Application Void） | 理论已有，但从未在其"应适用"的新情境/新现象中被应用和检验 | 制度理论预测"正式制度替代非正式制度"，数字平台治理情境下从未被检验——理论边界需探索；组织身份理论在中国国企情境未被应用 |
    | 评价真空（Evaluation Void） | 命题已被反复论及，但从未被实证检验——真伪悬置 | "平台治理去中心化提升治理效率"被反复论及，无实证检验→设计一个检验；数字政务理论多个命题停留在规范论证 |
    | 方法冲突（Methodological Conflict） | 问题已有、方法不足——结论不可靠或无法得出 | "数字经济对就业的影响"大量 OLS 回归未解决内生性→因果推断重检；质性发现缺量化验证→混合方法；横截面缺追踪→面板数据 |
    | 知识真空（Knowledge Void） | 现象太新，实证知识尚不存在 | 生成式 AI 2023 年进课堂，学生评估诚信的实证数据近乎为零；平台算法新规刚实施，效应无人研究 |
    | 行动-知识冲突（Action-Knowledge Conflict） | 实践先行、理论滞后——实践者的做法与研究知识不一致 | 企业已普遍用 LLM 做用户调研（硅样本），方法论研究几乎空白——课程案例正好命中；政府推行数字政务，效果与公共管理理论预测不符 |

    讲法要领：①每类讲"判定特征→例证→为什么是机会"，不逐字念定义——矛盾证据是最强形态（分歧被多篇文献锚定，比"没人做过"更可辩护，对应 m2-1 策略"找矛盾而非找空白"）、方法冲突是社科博士生最常用最易操作、知识真空是高危类型（与"伪空白"一步之遥——真空的前提是现象确实新且重要，不是你没搜到；顺势引出 Verifier 角色的存在理由）；②复合 gap 标主副类型（如"平台劳动政策因果评估"= 方法冲突+矛盾证据）；③收尾必讲两个口径——数据/情境维度归**可行性判断**（Feasibility Scout 的数据维侦察）而非类型学，避免学生问"数据空白哪去了"（"跨情境检验理论"在 M&K 里就是理论应用真空，不算丢；Feasibility Scout 即 Gap Scout 的数据维侦察）；类型标注用**罗家德等（2026）第4章研究类型图谱**作坐标系（分类之外还要定位：这个 gap 落在图谱的哪格、填补它属于哪类研究）
9. Problematization 深讲（12 分钟）：质疑既有研究的隐含假设——从"填空白"到"变视角"；社科实例课上讲一个（如制度理论从"制度约束行为"到"制度是被建构的"），其余深案例下沉课后自学。点明两者**非互斥**（原文：gap-spotting and problematization are not mutually exclusive）——gap 识别为 problematization 打底（先知道假设在哪、有没有人挑战过），problematization 把 gap 识别升级（从"补缺口"到"翻地基"）；Gap Prober 的两档凝练模式（条件化追问=gap-spotting 框架内、假设质疑追问=problematization）是本节思想在第10步架构中的落地
10. gap-hypothesis 多智能体设计 + 人工裁决讲授（15 分钟）：**一套独立的新系统**（不是 review agents 的改造——工作流由 gap 方法论决定，每个角色都有其存在的方法论理由），照角色表讲设计图纸，供学生课后从零搭建——

    | 角色 | 模式 | 职责 |
    |---|---|---|
    | 主Agent（编排） | primary | 编排两条链与三个闸口，传递必传上下文（综述语料→gap 证据→选中问题→假设清单）；**只编排不生成内容** |
    | Gap Extractor | subagent | 按 M&K 定位策略（limitations / future work 章节信号词、"然而/尽管"转折句、结论矛盾对照）扫描综述，抽取 gap 候选，按六类型标注（复合 gap 标主副类型）+ 锚点（文献、章节、页码） |
    | Gap Verifier | subagent | 新颖性三档核验：伪空白 / 相邻 / 候选真空白；"相邻"档列出最近邻工作与逐项对比 |
    | Gap Scout | subagent | 数据、方法、时间、伦理四维侦察，输出 MVR（最小可行研究）建议 + 贡献类型预判（理论/经验/方法论） |
    | Gap Prober | subagent | 两档凝练：条件化追问（gap-spotting 框架内）与假设质疑追问（problematization）——**产出必须是问句形式的研究问题，禁止给出答案或猜测结果方向**；每 gap 出 1-3 问 |
    | Hypothesis Generator | subagent | 每个押中问题生成 3-5 条假设候选（Co-Scientist 式）：每条带①gap 证据锚点②理论机制（演绎链）③可证伪预测，并附反方批评——竞争解释、混淆因素、反例；**无检索权限** |
    | Hypothesis Reviewer | subagent | 独立评审（对应 Co-Scientist 的 Reflection，防同模型自偏）：三准则打分（理论机制强度 / 可证伪性 / 新颖性与文献接地）+ 一票否决（锚点缺失 / 越界 / 张冠李戴）+ 组内排序；**持检索权（Zotero / websearch，只读）** |
    | Audit Scribe | subagent | 两链全程留痕（裁决、核验日志、人工修正点），唯一写工作目录的角色 |

    角色命名约定：**识别链加 `gap-` 前缀**（`gap-verifier` / `gap-scout` / `gap-prober`，gap-extractor 天然已带）、**生成链加 `hypothesis-` 前缀**（`hypothesis-generator` / `hypothesis-reviewer`）——ID `gap-hypothesis/gap-verifier` 一眼可辨链归属；orchestrator 与 audit-scribe 跨两链，不加前缀。

    **一个系统、两条链**（`gap-hypothesis/` 目录 = 系统边界，ID 前缀 `gap-hypothesis/`）：

    - **识别链**（gap-extractor → gap-verifier → gap-scout → gap-prober）：贴文献、可核验、产出**问句**——回答"哪里值得研究"
    - **生成链**（hypothesis-generator → hypothesis-reviewer）：超文献、理论猜想、产出**陈述句**——回答"答案可能是什么"
    - 分界线即接口纪律：**Gap Prober 出问句、Hypothesis Generator 出陈述句**；链间闸口必停——用户从分组问题清单（每问带锚点摘要 + 可行性结论 + 贡献类型预判）押 1-3 问（可修改条件边界），漏斗在此收口：人决定扇出宽度
    - 数量漏斗：抽取 5-15 个 gap → 核验与侦察砍批 → 每 gap 1-3 问 → 押 1-3 问 → 每问 3-5 条假设 → 评审排序 → 人工筛留每题 1-2 条
    - **设计与文献的对应表**（每个设计元素的文献出处——学生问"这个角色/机制凭什么存在"时对答案用；与 `gap-hypothesis-lab.md` 同一张表）：

    | 设计元素 | 文献依据 | 原文概念 |
    |---|---|---|
    | 识别链工作流（抽取→核验→侦察→凝练） | M&K 2015 | gap 识别的 modus operandi——系统化操作程序，保证严谨可复制 |
    | gap-extractor · 六类型标注 | M&K 2015 | six types：矛盾证据 / 理论应用真空 / 评价真空 / 方法冲突 / 知识真空 / 行动-知识冲突 |
    | gap-extractor · 定位策略 | M&K 2015 | localization strategies——limitations / future work 章节信号词、"然而/尽管"转折句、结论矛盾对照 |
    | gap-verifier · 三档核验 | M&K 2015 | 知识真空高危警示：真空 ≠ 你没搜到——gap 须核验，不可主观断言 |
    | gap-prober · 两档凝练 | S&A 2011 | gap-spotting（confusion / neglect / application spotting）vs problematization；原文明确两法非互斥 |
    | gap-prober · 问句纪律 | S&A 2011 | 研究问题的构造方式决定理论潜力——问句交人押注，AI 不替人给答案 |
    | hypothesis-generator · 三件套+反方批评 | Co-Scientist 2026 | Generation：假设带机制演绎与可验证预测；生成即辩论（竞争解释 / 混淆 / 反例内嵌） |
    | hypothesis-reviewer · 独立评审三准则 | Co-Scientist 2026 | Reflection：独立评审防同模型自偏（与 review-gen 的 Writer/Reviewer 同构）；correctness / quality / novelty 三维度 |
    | 数量漏斗 · 每问 3-5 条+组内排序 | Co-Scientist 2026 | 假设池批量生成+竞争排序——Elo 锦标赛的轻量替身 |
    | hypothesis-reviewer · 持检索权 | Co-Scientist 2026 | novelty is grounded in prior evidence（生成者不检索、检索者不生成） |
    | 三闸口 · 押问题与筛假设 | Co-Scientist 2026 | expert-in-the-loop：科学家评审不可省（课程强化为"人定扇出宽度"） |
    | 闸口① · "有趣"判断标准 | Davis 1971（S&A 上游） | 挑战受众既有假设的才 interesting——押注在稳（gap-spotting）与有趣（problematization）间权衡 |
    | Elo 自循环 / Evolution 不默认实现 | 有意偏离 Co-Scientist 2026 | 人工裁决优先（人在环路立场），作为可选进阶讲一句 |

    人工裁决要点：**三个闸口**——①识别链内（Gap Verifier 三档 + Gap Scout 四维侦察的异常升级裁决）②**链间闸口**（押问题：在 gap-spotting 与 problematization 两档贡献形态间做研究判断——押哪个问题、扇出多宽，是典型的不可委托判断）③**生成链末端**（筛假设：对 Hypothesis Reviewer 排序后的候选清单筛选修订，每题留 1-2 条）。另有"So What?"检验与贡献类型（理论/经验/方法论，Davis "That's Interesting!" 标准——好问题挑战而非确认既有假设）；社科假设必须能从理论推导而非 AI 编造，AI 出候选与批评、取舍是研究者判断
11. 布置课后任务（3 分钟）：用第2节学会的机制 + 第3节的设计图纸，从零搭建 gap-hypothesis 多智能体（8 文件骨架模板包已发，system prompt 自己写——写 prompt 就是把"这个角色为什么存在、边界在哪"想清楚的过程；重点写好三个精写角色：orchestrator / prober / reviewer——链间闸口、问句纪律、评审+检索权三个最有教学含量的边界，见 `gap-hypothesis-lab.md`）；以自己的 W3 综述为语料跑通全流程（详见课后练习）；选题可行性自检（数据可得性、方法适用性、博士论文工作量）；预告 W5 研究设计（本周 Gap 证据表、协变量结构与假设候选清单是 W5 的直接输入）

## 交付物

- **研究问题陈述 + Gap 证据表**（评分锚点，对应 milestones §2.1，计入阶段成果一（研究选题与研究设计）25%）
  - 研究领域现状概述
  - gap 分析过程和发现的研究空白（多智能体流水线产出）
  - 凝练的研究问题和初步研究方向（含贡献类型与"So What?"检验）
  - **假设候选清单**（Co-Scientist 式生成：每条带 gap 锚点、理论机制、可证伪预测；含反方批评与人工筛选修订记录，作为 W5 直接输入）
  - 选题可行性的初步判断
  - **Gap 证据表与协变量结构**（每条 gap 带证据锚点、类型标注、核验状态；与问题陈述共同构成 W5 输入）
  - 子智能体核验日志（Audit Scribe 留痕）与人工修正点记录
- **多智能体 agents 配置**：W3 review-gen skill 的 agents 版（第2节课堂跟做产出）与 gap-hypothesis 多智能体（1 主 + 7 子，两链结构，课后从零搭建）——`.opencode/agents/` 目录
- 方法论锚定：体现 gap analysis 方法论、problematization 意识、多智能体流水线价值、权限纪律、人工裁决记录、Co-Scientist 式假设生成（生成→反方批评→人工筛选）、"So What?"检验、贡献类型与"有趣"标准、偏误自检

## 课后自学

- Gap analysis 方法论：`knowledge/m2-1-gap-analysis.md`
- Prompt 驱动 gap 分析：`knowledge/m2-2-prompt-gap-analysis.md`
- Agent 辅助文献空白发现：`knowledge/m2-6-agent-topic-discovery.md`
- 选题验证：`knowledge/m2-3-topic-validation.md`
- 研究问题凝练：`knowledge/m2-4-research-question.md`
- 跨范式选题策略（推荐）：`knowledge/m2-5-cross-paradigm-topic.md`
- **方法论阅读（反思日志须回应）**：罗家德等（2026）第4章"社会计算驱动的研究方法"（研究类型图谱，为 gap 类型标注提供坐标系）
- 工具：[opencode Agents 文档](https://opencode.ai/v2/docs/agents/)（primary/subagent 配置方法）

## 课后练习（必须完成）

1. **从零搭建 gap-hypothesis 多智能体**（1 主 + 7 子，8 个文件）：以分发的 8 文件骨架模板为基础，自己写每个角色的 system prompt（参考第3节角色表与第2节学到的权限纪律，三个精写角色 orchestrator / prober / reviewer 优先）；同时打磨第2节课堂快补的 review agents 版 prompt，对照教师参考实现找差距
2. 以自己的 W3 综述（用自设计 review-gen skill 生成）为语料，运行 gap-hypothesis 多智能体完成至少 1 轮完整流程，对 Gap Verifier 与 Gap Scout 的输出做人工裁决并记录修正点，生成并人工筛选假设候选清单
3. 形成研究问题陈述初稿（含 Gap 证据表与协变量结构、偏误自检记录——含 AI 引用文献真实性抽查：抽 2-3 条锚点文献亲自核验）

## 参考资料

- **类型学（识别链主引）**：Müller-Bloch, C. & Kranz, J. (2015). "A Framework for Rigorously Identifying Research Gaps in Qualitative Literature Reviews." *ICIS 2015 Proceedings*（六类型 + 综述文本中的 gap 定位策略 → gap-extractor 的抽取与标注协议；Miles 2017 七类型为其下游扩展，其 Empirical gap 即评价真空。课程 Zotero 库 Item Key：`XLFSB8JV`）
- **凝练方法论（Gap Prober 主引）**：Sandberg, J. & Alvesson, M. (2011). "Ways of constructing research questions: gap-spotting or problematization?" *Organization*, 18(1), 23-44（gap-spotting 三模式 vs problematization；两者非互斥 → Gap Prober 两档凝练。课程 Zotero 库 Item Key：`4DD2EEAK`）
- **生成引擎（生成链主引）**：Gottweis, J. et al. (2026). "Accelerating scientific discovery with Co-Scientist." *Nature*, 655(8122), 487-496. DOI: 10.1038/s41586-026-10644-y（Generation / Reflection / 竞争排序 → hypothesis-generator / hypothesis-reviewer / 组内排序；W1 第2步已精读，本周落地复现。课程 Zotero 库 Item Key：`BJ2VPBL2`）
- 理念：Davis, M.S. (1971). "That's Interesting! Towards a Phenomenology of Sociology and a Sociology of Phenomenology." *Social Studies of Science*, 1(2), 309-344（Sandberg & Alvesson 的理论上游："有趣"的论文挑战受众既有假设）
- 理念：Locke, K. & Golden-Biddle, K. (1997). "Constructing Opportunities for Contribution: Structuring Intertextual Coherence and 'Problematizing' in Organizational Studies." *Academy of Management Journal*, 40(5), 1023-1042（Sandberg & Alvesson 的直接前驱：综述文本里 gap 如何被修辞构造出来）
- 工具：Yao, S. et al. (2022). "ReAct: Synergizing Reasoning and Acting in Language Models." arXiv:2210.03629
- 工具：[opencode Agents 文档](https://opencode.ai/v2/docs/agents/)
- `weeks/week04/lecture.md`、`weeks/week04/lab.md`、`weeks/week04/agents-lab.md`（第2节实验文档：review-gen skill → agents 版跟做指南）、`weeks/week04/gap-hypothesis-lab.md`（第3节实验文档：gap-hypothesis 多智能体从零搭建指南）
