# Week 05 教学计划

## 本周主题

问题凝练与假设候选生成 — proposal-gen 多智能体（1 主 + 8 子），**研究设计作为流水线最后一步（overview）收口**

> Phase 2: Design 第2周，阶段成果一（研究选题与研究设计）评分节点。本周单一主线：以 W4 定稿的 Gap 证据表为输入，跑通 proposal-gen 全流程——**押主 gap→凝练研究问题→定 goal→生成假设候选（多轮锦标赛）→筛假设→研究设计收口（overview）**。研究设计不再单设环节：overview 综合最终假设清单，直接产出研究方法选择、技术路线与具体实施步骤；人的核心工作是对 AI 的方法建议做**人工审定**（方法选择是研究者的核心判断，不可委托）与**偏误自检**。方法论骨架两篇主引：Sandberg & Alvesson 2011 供问题构造的两档模式与假设的推导路径、Co-Scientist 2026 供生成链的引擎——W1 精读、本周落地复现其锦标赛循环。

> **课前准备**：① 教师预跑 proposal-gen 参考实现（`.opencode/agents/proposal-gen/` 9 文件）并留档（**须跑通至 60-overview.md**——第3节围绕 overview 的研究设计节讲解与实练，留档是课堂兜底）；② 准备 9 文件骨架模板包供第1节分发（prober / generator 课堂精写，其余 7 个课后照 lab 补全）；③ 演示语料兜底：仓库根 `gap-analysis/20-gaps.md`（优先用学生 W4 定稿的 Gap 证据表，质量不稳则用教师留档）；④ 确认罗家德等（2026）第5章分发渠道（PDF 或 Zotero），反思日志须回应它。

## 学习目标

**问题凝练与假设生成（proposal-gen 系统）**：

- 能说明 problematization 与 gap-spotting 的区别，能说出 gap-spotting 三模式（confusion / neglect / application spotting）各自的定义与 S&A 指出的共通不足（只触读者假设的表层），以及 problematization 的目标（think differently、打断制度化推理路线），说明为什么博士论文需要 problematization（S&A 2011；两法非互斥）；能说明 S&A 的完整弧线如何横跨凝练与生成两个环节（质疑假设出问句 → 发展替代假设出机制）
- 能从零配置并运行 proposal-gen 多智能体（1 主 + 8 子：prober + generator / reflection / ranker / evolution / meta-review / overview + 留痕）：主 Agent 推进"押主 gap→凝练→押注定 goal→生成链→评审排序→筛假设→概述"流程、管理三个必停闸口并传递上下文
- 能说明三级闸口的扇出结构（**押主 gap 定研究议程**——一篇论文锚定一个主 gap，其余幸存 gap 记入研究议程 backlog；押问题定扇出宽度；筛假设定收口严度——都是不可委托的判断；数量纪律分级：主 gap=1 为硬纪律，其余为默认旋钮，调整须留痕说理由）
- 能说明问句/陈述句纪律（prober 出问句、generator 出陈述句）与开放问/方向问之分（"如何/为什么/在什么条件下"是开放问题，"能否降低 X"是预埋答案的方向问）
- 能说明押问题时的"稳/险"权衡（Davis "That's Interesting!"）：押 gap-spotting 问从既有理论演绎（稳），押 problematization 问自建替代假设（险而有趣）
- 能说明 **goal 卡**（押问题即定研究 goal：问句+条件边界 / 研究者约束与偏好（W4 四维侦察预填）/ 背景材料指针 / 输出偏好——对齐 Co-Scientist 的 research goal 入口：目标+约束+偏好+背景）
- 能给研究假设下形式定义（对两个及以上可操作化概念之间关系的可证伪断言，含机制演绎链与可区分预测），并用验收清单与反例清单识别"不像假设"的产出
- 能用 Co-Scientist 式流程生成假设候选：每条候选带 gap 证据锚点、理论机制（演绎链，**两式推导**：gap-spotting 从既有理论演绎 / problematization 从替代假设演绎）、可证伪预测，经反方批评后人工筛选修订（AI 出候选与批评，取舍是研究者判断）；能说明 generator 的**两阶段工作流**（先建知识底座再生成——论文 literature exploration 的两阶段落地）与**辩论回合一回合**（论文多轮对话的课程缩减，有意偏离非遗漏）
- 能说明权限对称的新形态：**生成时检索接地（generator 检索必标 [检索新增]）、评审时核验真伪（reflection 逐条回查）**；prober 材料封死（websearch deny）
- 能说明轮次 = compute 旋钮（默认 2 轮上限 3）：Co-Scientist 的 test-time compute scaling 主结论（质量随计算提升）化为轮数；**能区分 reflection（条目级 novelty/correctness/quality）与 meta-review（流程级综合注入下轮）的评审分工——名称即论文用语**
- 能校准对 AI 生成假设的预期：系统保证**下限**（锚点真实/机制可推导/可证伪/不越界/引用可核验），"有价值"要到实施后判定——论文同样如此（KIRA6 也只是候选，专家盲评 novelty 3.64/5）；**Elo 是自评不是真值**，闸口②人工裁决是本系统唯一独立评价；能用轮末 Elo 统计（最高分/新入池 cohort 均值）画出迷你版论文 Fig. 2a（Elo × 轮次曲线），并与自己闸口②的裁决做一致性对照、抽查复算 Elo 算术

**研究设计收口（overview 环节）**：

- 能说明研究设计不是独立环节，而是**假设生成流水线的最后一步**：overview 综合最终假设清单、全部评审、裁决记录与 gap 证据，直接产出研究设计方案
- 能说明 overview 第3节"研究设计与技术路线"的三要素：**研究方法选择**（明确到方法+选择理由+至少 1 种替代方法对照）、**技术路线**（变量操作化→识别策略→样本与数据来源→分析步骤）、**具体实施步骤**（分阶段时间安排、每阶段交付物、关键卡点与预案）
- 能说明 overview 的材料纪律：全部从已有材料推导（goal 卡约束偏好、四维侦察可行性结论、可证伪预测），超出材料的能力判断如实标"需确认"不硬编
- 能对 overview 的方法建议做**人工审定**：方法选择不可委托——AI 给的是候选与对照，研究者核方法的前提假设与假设的可检验性是否匹配、技术路线在自己能力与时间约束内是否可行，逐条确认或标记待定
- 能对研究设计做偏误自检（"Elo 自评之坑"的延续——overview 也是 AI 综合，独立评价永远在人的审定里）

## 教学步骤（3节课）

**第1节 · 方法论与问句凝练：S&A + Co-Scientist + 精写 prober（45 分钟）**

1. 暖场衔接（5 分钟）：嗨皮诸葛项目调研开场——怎么进入社区、听到哪些原话、哪条原话推翻了最初设想；衔接到本周主线：W4 你手里有了验证过的空白，但"空白"不是"问题"——从空白到问题到假设到研究设计，凝练的每一步都是研究判断
2. 方法论讲授（18 分钟）：**S&A 2011 + Co-Scientist 2026 双线**——
   - S&A **gap-spotting 三模式**：① confusion spotting——前人结论互相矛盾，问"到底谁对"；② neglect spotting——某话题/群体/情境被忽视，问"为什么没人研究"；③ application spotting——把别处的理论或方法搬入新场景，问"这里还没试过"
   - S&A **指出的共通不足**：三种模式都只挑战读者假设的**表层**（数据矛盾/覆盖空白/适用范围）——而"被认为有趣且重要的研究，是那些挑战读者**部分而非全部**假设的研究"；neglect 的"没人做过"常因不重要，本身不构成贡献理由；application 默认原理论成立、只做外推
   - S&A **problematization 的更好方法**：不问"什么已知"（what is already known），而问"如何、在多大程度上可能换一种方式思考"（think differently）；核心目标是**打断制度化推理路线的复制与延续**
   - **课程立场：gap 与不一样的思考不对立，而是接力**——gap 决定"值得看哪里"（W4 证据表已给出空白位置），不一样的思考决定"怎么看"；本节课的目标正是把它落进 proposal-gen 的 prober：**针对一项已有的 gap，通过问题质疑升华为 goal 方向的分析目标**（对应步骤 4 的两档凝练：条件化追问近 gap-spotting、假设质疑追问近 problematization）。两法非互斥；**完整弧线**：质疑假设出问句（prober 环节）→ 发展替代假设出机制（generator 环节）——问题构造方式直接决定假设的推导路径
   - Co-Scientist **本来的 agent 与工作流程**：系统以 research goal（目标+约束+偏好+背景）为入口，进入自主生成锦标赛循环——**Generate**（按 goal 生成假设候选，细节见下条）、**Reflect**（独立评审 novelty/correctness/quality，防同模型自偏）、**Rank**（**Elo 锦标赛**：新假设 1200 入池、相似对优先捉对、top 对多轮对辩、胜负裁决更新分数）、**Evolve**（对高排位假设生成改进版，以新身份入池）、**Proximity**（近重复检测）、**Meta-review**（汇总评审与排名、生成下轮反馈）——六 agent 循环多轮，轮次即 test-time compute（论文主结论：质量随计算提升）；人只出现在两端（定 goal + 终审），中间全自动——锦标赛循环即论文核心贡献
   - **Generate 细节（严格按论文 Methods 原文）**：Generation agent **发起研究过程**——生成初始焦点领域（initial focus areas）并迭代扩展，产出一组针对 research goal 的初始假设与提案；它以策略库（一组 prompts 编码的 strategies）+ 外部工具（web search 等 API）运行——论文列出的代表策略四种（原文 "such as the following"，是示例非穷尽）：① **文献探索**（literature exploration through web search）——迭代搜索网页、检索并阅读相关论文，总结前人工作、建立科学事实知识库，在此基础上生成假设与研究计划；② **模拟科学辩论**（simulated scientific debates）——以 self-critique 与 self-play 模拟专家辩论，多轮对话推演，结束时产出精炼假设；③ **迭代假设识别**（iterative assumptions identification）——通过条件推理跳步（conditional reasoning hops）逐步识别可检验的中间假设及其子假设——若被证实可通向科学发现——再聚合为完整假设；④ **研究扩展**（research expansion）——回顾已有假设、research overview 与 Meta-review 上一轮反馈，识别假设空间中未被探索的方向；每条生成的假设均附**摘要与归类**，便于科学家快速抓住核心思想。所有假设须满足系统**默认判据**：goal 对齐（alignment）/ 合理性（plausibility——无显见缺陷，与前人文献矛盾处须明示并辩护）/ 新颖性（novelty——生成新知识而非文献综合）/ 可检验性（testability——在科学家约束内可经验验证）/ 安全性（safety）。注意：论文的消融证据是"**Reflection** agent 带外部检索有效防止貌似新颖实则不合理的幻觉假设"——检索防幻觉的功劳记在评审侧，不是生成侧
   - Davis "That's Interesting!"：押注的"稳/险"权衡——社科好假设挑战而非确认既有假设；机制本身就是贡献（problematization 路径）
3. 课堂精写 prober（12 分钟，跟做 `proposal-gen-lab.md`）：问句纪律——两档凝练（条件化追问 / 假设质疑追问，后者标被质疑假设）、开放问而非方向问（"如何/为什么/在什么条件下"，禁"能否降低 X"）、禁止给答案（问题清单是给用户押注用的，不是给答案预演用的）；**衔接呼应**：prober 就是"gap 升华为 goal 方向分析目标"的落点——条件化追问近 gap-spotting（稳）、假设质疑追问近 problematization（险而有趣），边写边讲
4. 课堂精写 prober 实练与答疑（15 分钟）：学生跟写自己的 prober.md（以自己的 W4 Gap 证据表为语料），教师巡场；常见问题现场纠（方向问混入、被质疑假设漏标、条件边界过宽）

**第2节 · 假设生成：设计图纸 + 精写 generator + 生成链锦标赛 + 试跑押注（45 分钟）**

5. proposal-gen 设计图纸（8 分钟，对照 `proposal-gen-lab.md`）：**按数据流讲生成过程逻辑（五段，边讲边在黑板画流程图）**——
   - **① 押主 gap**【闸口⓪·必停】：orchestrator 读 W4 Gap 证据表，呈现幸存 gap 清单 → 用户押 **1 个主 gap**（三问理由留痕）→ 其余幸存 gap 记入研究议程 backlog（下一篇论文的原材料）
   - **② 凝练**：prober 对主 gap 两档凝练 **2-5 个开放问**（每问带锚点/条件边界/被质疑假设）
   - **③ 押问题·定 goal**【闸口①·必停】：用户押 1-3 问（可改条件边界）+ 增改约束偏好 → orchestrator 组装 **goal 卡**（问句+边界 / 约束偏好 / 背景材料指针 / 输出偏好）——这就是 Co-Scientist 的 research goal 入口
   - **④ 生成链 2 轮循环**（轮间不停，每轮五个角色接力——evolution 仅非末轮：改进版下一轮入池同台，末轮跑无处评审无处比赛）：generator（每问 3-5 条假设；第 2 轮带 meta-critique 与上轮假设池做研究扩展）→ reflection（三维评审+一票否决+核验 [检索新增]）→ ranker（近重复+Elo 锦标赛，跨轮续赛不清零）→ evolution（改进版新身份入池）→ meta-review（轮末 meta-critique 注入下轮）；**每轮末 rating 表落盘 tournament state**（课后画迷你 Elo 曲线用）
   - **⑤ 筛假设+收口**【闸口②·必停】：用户自由裁定保留条数（0 条全毙合法、3+ 条并列允许）→ overview 综合最终假设+评审+裁决，产出研究概述（方法选择/技术路线/实施步骤三要素）
   - **三个必停闸口贯穿其间**（押主 gap 定研究议程 / 押问题定扇出宽度 / 筛假设定收口严度——都是不可委托的判断）；**论文 6 agent → 课程 8 子映射**：Generation→generator、Reflection→reflection、Ranking+Proximity→ranker、Evolution→evolution、Meta-review→meta-review+overview（拆出），课程自增 prober/audit-scribe（"问题从哪来"与"过程怎么留痕"是课程贡献）
   - **点题**：本课程研究设计不设独立系统——流水线最后一步 overview 直接产出方法选择、技术路线与实施步骤，人的工作在第3节的审定
6. 课堂精写 generator（13 分钟）：假设形式定义（对可操作化概念间关系的可证伪断言）+ 验收清单六条与反例清单（方向问句/综述句/元评论/裸相关/无边界泛化/不可证伪的价值或定义命题/研究计划句——出现即整体重做）；**工作流：先建知识底座再生成**（论文 literature exploration 两阶段——每问先探索式检索 2-4 次产出背景小结，假设在地基上生成，不边写边查）；两式推导（gap-spotting 从既有理论演绎 / problematization 先立替代假设再演绎）；中间假设跳步（条件推理拆 2-4 个可检验中间假设，聚合为完整假设）；反方批评与回应（竞争解释/混淆因素/反例+辩论回合一回合——生成即辩论；论文为多轮对话，课程缩一回合，有意缩减非遗漏）；第 2 轮研究扩展（定向探索+增量标注）；检索接地纪律（[检索新增] 标记、每假设 ≤3 次、禁用于新颖性判断）
7. 生成链机制讲解（10 分钟）：**reflection**（novelty/correctness/quality 三维 + 五一票否决 + 深度核验（子假设分解）+ 核验 [检索新增] 真伪——生成时检索接地、评审时核验真伪的权限对称）、**ranker**（近重复检测 + Elo 锦标赛——新假设 1200 入池、瑞士轮配对对辩、胜负裁决按 Elo 公式计分、跨轮续赛；锦标赛的精髓是对辩不是打分）、**evolution**（只生成新的不改旧的，改进版以新身份入池从 1200 打起，论文消融显示演化有效提升假设质量）、**meta-review**（轮间反馈，论文消融显示 meta-critique 注入提升下轮 correctness）；轮次 = compute 旋钮（默认 2 轮上限 3，第 2 轮 generator 带 critique 重跑——论文自我改进循环的亲手复现；轮次即 Fig. 2a 的时间桶，轮末 Elo 统计供课后画迷你曲线）
8. 试跑演示 + 现场押注（12 分钟）：教师以自己的 gap-analysis 产出演示（兜底：预跑留档输出，语料为仓库根 `gap-analysis/20-gaps.md`），从押主 gap 跑到押问题闸口①停下，现场请 1-2 位同学押一次注并说理由（稳/险权衡的现场体验）；**点明：一篇论文锚定一个主 gap，其余幸存 gap 是研究议程 backlog**
9. 预告第3节（2 分钟）：课后把生成链跑完两轮到闸口②筛假设；第3节讲流水线最后一步——overview 如何把幸存假设变成研究设计方案，以及人怎么审定它

**第3节 · 研究设计收口：overview + 人工审定 + 偏误自检（45 分钟）**

10. 新闻引子（5 分钟）：以"A股节后有望迎修复行情"新闻开场（[腾讯新闻 2026-10-08](https://news.qq.com/rain/a/20261008A039YI00)）——"节后修复行情"是因果判断还是相关现象？这就是**人工审定**的姿态：AI 给的方法建议，每一句都要过这一问
11. overview 研究设计讲解（15 分钟）：五节结构（背景意义/假设逻辑框架/**研究设计与技术路线**/待接地与风险/专家方向）；第3节三要素——**研究方法选择**（明确到方法：问卷实验/面板回归/DID/IV/案例-过程追踪等 + 选择理由（方法前提假设与可检验性的匹配点）+ 至少 1 种替代方法对照及不选原因）、**技术路线**（变量操作化 X/M/Y 各怎么测 → 识别策略（内生性怎么处理）→ 样本与数据来源 → 分析步骤 1→2→3）、**具体实施步骤**（分阶段时间安排、每阶段交付物、关键卡点与预案）；材料纪律（全部从 goal 卡约束偏好与四维侦察推导，超出材料的标"需确认"不硬编）；教师以预跑留档的 60-overview 演示研究设计节
12. 人工审定的实练（15 分钟）：学生携自己的（或教师留档的）60-overview 对第3节逐条审定——①方法选择：前提假设与假设的可检验性匹配吗？②替代对照：不选的理由你同意吗？③技术路线：变量可测吗、数据可得吗？④实施步骤：在自己的能力与时间约束（goal 卡约束偏好）内可行吗？审定结论逐条确认或标记待定，理由留痕。💡 课堂互动：抽取 2-3 位同学投屏自己的"overview 方法建议—人工审定"片段，全班评估审定质量
13. 偏误自检与阶段收束（10 分钟）：overview 也是 AI 综合——"Elo 自评之坑"同样适用，独立评价永远在人的审定里；审定记录与修订痕迹就是"做对"的证据；方法知识不够用时回 `knowledge/m3-2`（因果推断）、`m3-4`（方法选择）自学对照前提假设，拿不准的标待定并咨询导师（overview 第5节专家方向）；Phase 2 完成，预告 Phase 3 研究实施（W6 数据三路径与 StatsPAI 实证）

## 交付物

- **研究问题陈述 + goal 卡 + 假设候选清单 + 研究概述（含研究设计方案定稿）**（评分锚点，对应 milestones §2.1 + §2.2，计入阶段成果一（研究选题与研究设计）25%）
  - 研究问题陈述（凝练过程 + 三级押注记录（主 gap 三问理由、goal 卡约束偏好、条数裁决理由）+ "稳/险"权衡理由——由学生本人撰写，AI 只出问句候选；未押的幸存 gap 记入研究议程 backlog）
  - **假设候选清单**（Co-Scientist 式生成：每条带 gap 锚点、理论机制、可证伪预测；含反方批评、[检索新增] 标记与人工筛选修订记录、轮次与演化溯源；附 tournament state——Elo rating 表、比赛日志与轮末统计，观察实验 5 的迷你 Fig. 2a 由此画出）
  - **研究概述**（60-overview：AI 综合候选 + 人审定记录；第3节"研究设计与技术路线"即研究设计方案定稿——研究方法选择（含替代对照）/ 技术路线 / 具体实施步骤，逐条带人工审定痕迹，"需确认"项已确认或挂起）
  - 偏误自检记录（含对 overview 方法建议的人工审定记录 + 人工查新记录——闸口②后用 search-paper-ai4s-class 对留存假设做最终新颖性核查）
  - 阶段反思日志（阶段成果一组成部分，模板见 `templates/reflection-log.md`，须回应本周方法论阅读：罗家德等（2026）第5章）
- 方法论锚定：体现 problematization 意识与两式推导、研究假设的形式定义与验收、"做对"优先的方法论自觉、Co-Scientist 式假设生成（生成→反方批评→多轮锦标赛→人工筛选）、goal 卡（目标+约束+偏好）、问句/陈述句纪律与开放问纪律、研究设计收口（overview 三要素：方法选择+替代对照 / 技术路线 / 实施步骤）、方法建议人工审定（前提假设与可检验性匹配）、检索的证据意识（[检索新增] 标记与核验）、三级闸口（人定研究议程/扇出宽度/收口严度）、偏误自检（Elo 自评之坑与独立评价意识）

## 课后作业

1. **完成个人项目选题开题报告**：包括题目封面页（包括题目、姓名、学号），主体内容：选题背景、文献综述（包括文献检索、文献综述、研究空白分析）、研究目标与研究假设、研究方法与技术路线、使用 AI4S 的阶段性经验总结、文献列表。**提交截止日期：下周二（2026 年 12 月 15 日）晚上 8 点之前**，使用 PDF 文档在超星学习通作业提交。要求：内容详实、体现 AI4S 的经验。

## 参考资料

- **凝练方法论（prober 与两式推导主引）**：Sandberg, J. & Alvesson, M. (2011). "Ways of constructing research questions: gap-spotting or problematization?" *Organization*, 18(1), 23-44（gap-spotting 三模式 vs problematization；两者非互斥 → prober 两档凝练、generator 两式推导。课程 Zotero 库 Item Key：`4DD2EEAK`）
- **生成引擎（生成链主引）**：Gottweis, J. et al. (2026). "Accelerating scientific discovery with Co-Scientist." *Nature*, 655(8122), 487-496. DOI: 10.1038/s41586-026-10644-y（Generation / Reflection / Ranking / Evolution / Meta-review / research goal 入口 → 8 角色中的 6 个直接对应 + goal 卡 + 三级闸口；W1 第2步已精读，本周落地复现。课程 Zotero 库 Item Key：`BJ2VPBL2`）
- 理念：Davis, M.S. (1971). "That's Interesting! Towards a Phenomenology of Sociology and a Sociology of Phenomenology." *Social Studies of Science*, 1(2), 309-344（押注的"稳/险"标准：挑战受众既有假设的才 interesting）
- 理念：Locke, K. & Golden-Biddle, K. (1997). "Constructing Opportunities for Contribution: Structuring Intertextual Coherence and 'Problematizing' in Organizational Studies." *Academy of Management Journal*, 40(5), 1023-1042（Sandberg & Alvesson 的直接前驱：综述文本里 gap 如何被修辞构造出来）
- 理念：Angrist, J.D. & Pischke, J.S. (2009). *Mostly Harmless Econometrics*. Princeton University Press（审定 overview 识别策略的方法论参照）
- 理念：Kahneman, D. (2011). *Thinking, Fast and Slow*
- 工具：Paul, R. & Elder, L. (2014). *Critical Thinking: Tools for Taking Charge of Your Professional and Personal Life*. Pearson
- 工具：[opencode Agents 文档](https://opencode.ai/v2/docs/agents/)
