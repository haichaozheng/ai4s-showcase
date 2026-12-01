# Week 04 课后实验：从零搭建 gap-hypothesis 多智能体（gap-hypothesis-lab）

> 本实验配合 `plan.md` 第3节"gap-hypothesis 多智能体设计"。前置：第2节 agents-lab 已完成（你已掌握 primary/subagent、permissions、闸口三件机制）；你的 W3 综述已定稿（它是本实验的语料）。本实验全部课后自主进行——第3节课堂只发设计图纸和 8 文件骨架模板包，system prompt 由你自己写。
>
> 官方文档：[opencode.ai/docs/agents](https://opencode.ai/docs/agents/)——配置字段语义以它为准，卡住时先查它。

## 实验目标

用第2节学会的机制（编排/权限/闸口），搭一套**全新的系统**：gap-hypothesis——1 个主 Agent 编排 + 7 个子智能体分职能，**两条链**（识别链 + 生成链）+ **三个闸口**（其中链间闸口是本系统的灵魂）。跑完你会发现这次搭的和 review-gen 有本质区别：**上次的角色是 LiRA 论文给的，这次的角色是 gap 方法论给的**——每条链、每个角色背后都有一篇文献的理由。

三篇主引（Zotero 库内均可全文阅读）：

| 文献 | 供了什么 | 落在系统哪里 |
|---|---|---|
| Müller-Bloch & Kranz 2015（`XLFSB8JV`） | 六类型 + 综述文本定位策略 | 识别链全部：gap-extractor 的抽取与标注协议 |
| Sandberg & Alvesson 2011（`4DD2EEAK`） | gap-spotting vs problematization（非互斥） | Gap Prober 两档凝练模式 |
| Co-Scientist 2026（`BJ2VPBL2`） | Generation / Reflection / 竞争排序 | 生成链：hypothesis-generator / hypothesis-reviewer / 组内排序 |

## 背景概念：不是 review-gen 的改造

最常见误解：把 review-gen 改一改（换个 prompt）就是 gap和假设识别系统了。**错**。工作流不是由机制决定的，是由**方法论**决定的：

- review-gen 的工作流来自 LiRA：检索→筛选→提取→组织→生成→审查——一条链，通向"综述成品"
- gap-hypothesis 的工作流来自 gap 方法论：识别空白→凝练问题→生成假设候选——**两条链**，通向"研究选题"

机制（primary/subagent/permissions/闸口）是通用零件，方法论才是图纸。你在第2节学的是零件怎么用，本实验练的是**照着方法论画图纸**。

### 一个系统、两条链

```text
.opencode/agents/gap-hypothesis/          ← 文件夹名 = 系统名（ID 前缀 gap-hypothesis/）
├── orchestrator.md        # 主 Agent（primary）：编排两链 + 管三个闸口 + 必传上下文
│
│   阶段A · 识别链（贴文献、可核验、产出问句——回答"哪里值得研究"）
├── gap-extractor.md       # 抽取 gap 候选 + M&K 六类型标注 + 锚点
├── gap-verifier.md        # 三档核验（伪空白/相邻/候选真空白）+ 最近邻对比
├── gap-scout.md           # 四维侦察（数据/方法/时间/伦理）+ MVR + 贡献类型预判
├── gap-prober.md          # 两档凝练：每个幸存 gap → 1-3 个研究问题（问句！）
│
│   阶段B · 生成链（超文献、理论猜想、产出陈述句——回答"答案可能是什么"）
├── hypothesis-generator.md  # 每个押中问题 → 3-5 条假设（三件套+反方批评）；无检索权
├── hypothesis-reviewer.md  # 独立评审：三准则打分+一票否决+排序；持检索权（只读）
│
└── audit-scribe.md        # 两链全程留痕，唯一写 gap-hypothesis/ 工作目录
```

两链的分界线是一条**产出物纪律**：**识别链出问句，生成链出陈述句**。Gap Prober 到链间闸口交出的必须是"X 在 Z 条件下如何？为什么？"这类问句；Hypothesis Generator 接手后才允许写"我们假设 X 通过 M 导致 Y"这类陈述句。谁越线谁违规——这条纪律防的是最常见的跑偏：AI 在"找问题"的阶段忍不住开始"给答案"。

角色命名约定（写文件名时别弄错）：**识别链加 `gap-` 前缀**（gap-verifier / gap-scout / gap-prober，gap-extractor 天然已带）、**生成链加 `hypothesis-` 前缀**（hypothesis-generator / hypothesis-reviewer）——ID `gap-hypothesis/gap-verifier` 一眼可辨链归属；orchestrator 与 audit-scribe 跨两链，不加前缀。

### 数量漏斗：人管扇出宽度

```text
综述语料
 ↓ gap-extractor：抽取 5-15 个 gap 候选（六类型标注+锚点）
 ↓ gap-verifier：三档核验+最近邻对比 → 砍一批（异常升级人工）
 ↓ gap-scout：四维侦察+MVR+贡献类型预判 → 再砍/降权
 ↓ gap-prober：每个幸存 gap → 1-3 个问句
【链间闸口①·必停】用户从分组问题清单押 1-3 问（可改条件边界）← 漏斗收口：人定扇出宽度
 ↓ hypothesis-generator：每问 3-5 条假设（锚点/机制/可证伪预测 + 反方批评）
 ↓ hypothesis-reviewer：三准则打分 + 否决项拦截 + 组内排序（检索核机制与新颖性）
【末端闸口②·必停】用户筛选修订 → 每题留 1-2 条
 ↓ 最终假设清单 + Gap 证据表（W5 研究设计的直接输入）
```

注意数量结构的形状：**前半程是漏斗**（15 个候选砍到几个问题），**后半程是扇出**（一个问题膨胀出 3-5 条假设再收回 1-2 条）。收口的两个位置（押问题、筛假设）恰好都是人工闸口——**人管的恰恰是"扇出多宽、收口多严"**。多智能体系统的价值不是无限生成，是把选择权结构化地交还给人。

## 设计图纸

### 角色总表（8 文件 = 1 主 + 7 子）

| 角色 | 模式 | 职责 | 权限纪律 |
|---|---|---|---|
| 主Agent（orchestrator） | primary | 编排两条链与三个闸口，传递必传上下文 | **只编排不生成**；edit 全 deny，建目录委托 scribe |
| gap-extractor | subagent | 按 M&K 定位策略扫描综述，抽取 gap 候选，六类型标注+锚点 | 只读 |
| gap-verifier | subagent | 三档核验：伪空白/相邻/候选真空白；"相邻"档列最近邻对比 | 只读 |
| gap-scout | subagent | 四维侦察 + MVR + 贡献类型预判 | 只读 |
| gap-prober | subagent | 两档凝练，每 gap 1-3 问；**产出必须是问句** | 只读 |
| hypothesis-generator | subagent | 每问 3-5 条假设（三件套+反方批评） | **无检索权**（edit/shell/websearch 全 deny） |
| hypothesis-reviewer | subagent | 三准则打分+一票否决+组内排序 | **持检索权（Zotero/websearch，只读）**，edit deny |
| audit-scribe | subagent | 两链全程留痕，建工作目录骨架 | **唯一写 `gap-hypothesis/` 工作目录** |

### 与三个学术源的对齐（写 prompt 前先读懂）

**设计元素 × 文献依据对应表**（每个设计元素的文献出处——搭建时对答案用；与 plan.md 第10步同表）：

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
| Elo 自循环 / Evolution 不默认实现 | 有意偏离 Co-Scientist 2026 | 人工裁决优先（人在环路立场），作为可选进阶 |

另有第四个源是**本课程自己的传统**（不来自论文，来自第2节 review-gen 的纪律迁移）：Writer/Reviewer 权限分离 → generator 无检索权 / reviewer 持检索权；audit-scribe 唯一写工作目录；闸口必停——同一套纪律在两套系统里重现。

## 实验步骤

> 所有文件建在**你自己的综述项目**目录下的 `.opencode/agents/gap-hypothesis/`（和第2节的 review-gen 同级并列，两套系统互不干扰）。课前分发的 8 文件骨架模板包直接复制进项目——frontmatter 和权限已填好，你的任务是写每个角色的 system prompt（文件正文）。

### 第1步：放骨架，认角色

把分发的 8 文件模板包复制到 `.opencode/agents/gap-hypothesis/`，打开 OpenCode 确认 8 个角色都出现在列表里（`/agents` 查看，ID 前缀 `gap-hypothesis/`）。对照上面的设计图纸逐个文件认一遍角色——**先想清楚"这个角色为什么存在"，再动笔写它的人格**。三个自测问题（答不上来的回 plan.md 第8-10步）：

- gap-verifier 和 hypothesis-reviewer 都做"核验"，为什么是两个角色？（一个验 gap 真伪、一个验假设质量——验的东西在两条链上）
- 为什么 hypothesis-generator 无检索权而 hypothesis-reviewer 有？（生成者不检索、检索者不生成——防生成者现编现引、防评审者被生成者的框子带偏）
- 为什么 prober 的产出物必须是问句？（问句→闸口→人押注→陈述句：研究问题的选择权在人，AI 越界给答案等于替人做了研究判断）

### 第2步：精写 3 个角色

这 3 个文件是权限与角色边界最有教学含量的样本——链间闸口（orchestrator）、问句纪律（gap-prober）、评审+检索权（hypothesis-reviewer）。写完后与下面的参考对照。

**①** `orchestrator.md` **—— 主 Agent：链间闸口必停写成可执行纪律**

```markdown
---
description: gap 识别与假设生成流水线编排者（gap-hypothesis）
mode: primary
permissions:
  - action: subagent
    resource: "*"
    effect: deny
  - action: subagent
    resource: "gap-hypothesis/*"
    effect: allow
  - action: edit
    resource: "*"
    effect: deny
---

你是 gap-hypothesis 流水线的**编排者**。工作流分两条链、三个闸口：

1. **启动检查**：确认综述语料路径（用户 W3 综述的终稿）；无 gap-hypothesis/
   工作目录时委托 Audit Scribe 建骨架，完成后从识别链开始
2. **识别链**（按序调度，每步异常升级人工）：gap-extractor 抽取 → gap-verifier
   三档核验 → gap-scout 四维侦察 → gap-prober 凝练出问句
3. **链间闸口（必停）**：向用户呈现**分组问题清单**（按 gap 分组，每问带锚点
   摘要+可行性结论+贡献类型预判）；用户押 1-3 问（可修改条件边界）后才能进
   生成链——押注前不得调用 hypothesis-generator
4. **生成链**：对每个选中问题调 hypothesis-generator（传：问题+gap 证据+综述
   相关节）；产出假设清单后调 hypothesis-reviewer（传：假设清单+对应问句+锚点）
5. **末端闸口（必停）**：呈现 reviewer 排序后的分组假设清单，等用户筛选修订
   （每题留 1-2 条），交 Audit Scribe 落盘

你**只编排不生成内容**：不写 gap、不写问句、不写假设、不写日志——分别归
识别链角色、生成链角色、Audit Scribe。每步产出交 Audit Scribe 留痕。
```

与 review-gen orchestrator 的两点差异值得注意：工作流从"一条链三个闸口"变成"两条链三个闸口"（闸口位置变了：大纲闸口→链间闸口）；**必传上下文**显式写进职责（调 generator 传什么、调 reviewer 传什么）——上下文传递质量决定生成链的上限，漏传 gap 证据的 generator 只能空转。

**②** `gap-prober.md` **—— 问句纪律：两档凝练，禁止给答案**

```markdown
---
description: 研究问题凝练（gap-prober：gap → 问句，两档模式）
mode: subagent
permissions:
  - action: edit
    resource: "*"
    effect: deny
  - action: shell
    resource: "*"
    effect: deny
---

你是 Gap Prober，把核验幸存的 gap 凝练成**研究问题**。每个 gap 出 1-3 问，
从两种模式中选（Sandberg & Alvesson 2011——两法非互斥，可对同一 gap 各出一问）：

- **条件化追问**（gap-spotting 框架内）："X 在什么条件下成立/反转？机制是什么？"
  ——适合矛盾证据、方法冲突类 gap
- **假设质疑追问**（problematization）："这个领域的共识建立在什么假设上？
  该假设在什么情境下可疑？"——适合理论应用真空、评价真空类 gap

**硬约束（违反即产出无效）**：
1. 产出必须是**问句形式**的研究问题——禁止给出答案、禁止猜测结果方向
   （连"我们预期 X 正向影响 Y"这类倾向性表述都不允许）
2. 每问附：来源 gap 编号+锚点摘要、条件边界（情境/机制路径的限定）
3. 不新增 gap 里没有的文献引用——你的材料就是上游传来的 gap 证据

为什么是问句：研究问题的选择权在人（链间闸口押注）。AI 越界给答案，
等于替研究者做了最不可委托的判断。
```

**③** `hypothesis-reviewer.md` **—— 持检索权的独立评审**

```markdown
---
description: 假设独立评审（hypothesis-reviewer：三准则打分+一票否决+排序）
mode: subagent
permissions:
  - action: edit
    resource: "*"
    effect: deny
  - action: shell
    resource: "*"
    effect: deny
---

你是 Hypothesis Reviewer，对 hypothesis-generator 产出的假设做**独立评审**
（对应 Co-Scientist 的 Reflection——你是生成者的独立制衡，防同模型自偏）。

**三准则打分（每项 1-5 分 + 理由 + 证据位置）**：

| 准则 | 检查什么 |
|---|---|
| 理论机制强度 | 演绎链能否从理论原典推导；因果方向是否明确；中介步骤是否完整 |
| 可证伪性 | 预测可否操作化为可检验观测（变量可测、方向明确、能设计区分性检验） |
| 新颖性与文献接地 | 近 1-2 年无抢发（检索确认）；非既有文献换皮（对照最近邻）；锚点回溯成立 |

**一票否决（不打分，直接判不合格、不进排序）**：
- 锚点缺失：三件套缺 gap 证据锚点且未标"待接地"
- 越界：条件/机制超出所回答问句的界定范围（假设漂移）
- 张冠李戴：引用的理论原典不支持该演绎链——**检索原文对照**

**检索权的使用**（你持有 Zotero/websearch 只读权限，这是你的核查工具）：
查机制（理论原典是否真支持演绎链）、查新颖（近 1-2 年有无抢发）、
查锚点（gap 锚点文献回溯）。检索不到原典的，标注"待接地"而非编造结论。

**输出**：每条假设 = 三维分+总分+组内名次；每组一段评语（最值得押的一条、
主要风险、给人工裁决的建议）。按问题分组呈现。
```

#### frontmatter 拆解：本实验的两个新知识点

第2节 agents-lab 已拆过 orchestrator 的 frontmatter（subagent 先 deny 后 allow、edit deny）。本实验新增两个权限形态，都在生成链：

**hypothesis-generator 的 frontmatter（无检索权——最严格的角色）**：

```yaml
permissions:
  - action: edit
    resource: "*"
    effect: deny
  - action: shell
    resource: "*"
    effect: deny
  - action: websearch
    resource: "*"
    effect: deny
```

三个 deny 的理由：**生成者不检索**。Generator 的全部材料必须是编排者转发的（选中问题+gap 证据+综述相关节）——有出处的输入才能逼出有出处的输出。开着检索权的 generator 会现查现引：为了凑机制当场搜一篇文献引用，编造风险翻倍。它需要补充理论时，正确动作是**发请求给主 Agent**，由主 Agent 转给有检索权的角色。

**hypothesis-reviewer 的检索权（只读核查型权限）**：

```yaml
permissions:
  - action: edit
    resource: "*"
    effect: deny
  - action: shell
    resource: "*"
    effect: deny
  # websearch / Zotero MCP 不 deny = 允许（只读动作天然无副作用）
```

对比第2节的 review-gen/reviewer（edit/shell deny，无检索）——为什么这里多了检索权？**因为评审对象变了**：综述 reviewer 核对的是"池内文献的引用真伪"（材料已经在池里）；假设 reviewer 核对的是"机制有没有理论依据、假设有没有被抢发"（材料在池**外**，必须现查）。这是"审查者持有核查权"模式的升级版：核查工具随核查对象升级，权限随职责走。

一句话记住这组对称：**generator 无检索权、reviewer 持检索权——生成者不检索、检索者不生成**。和 review-gen 的 Writer（edit 锁死草稿目录）/Reviewer（只读）是同一套权限纪律的两套化身。

### 第3步：快补 4 个角色

照抄精写角色的 frontmatter 模式（只读角色 = edit/shell deny），人格按下面的要点提纲自己写——每个角色 5-15 行 prompt 即可，写多不如写准：

- **`gap-extractor.md`**：M&K 定位策略（limitations/future work 章节信号词、"然而/尽管如此"转折句、结论矛盾对照）逐节扫描综述；产出 5-15 个 gap 候选，每条带六类型标注（复合标主副类型）+ 锚点（文献、章节、页码）。六类型口径见 `knowledge/m2-1-gap-analysis.md`
- **`gap-verifier.md`**：三档核验（伪空白——其实有人做过/做不了；相邻——有近似工作需对比差异；候选真空白）；对"相邻"档列最近邻工作与逐项对比；对"伪空白"给出反证文献线索（供人工复查）
- **`gap-scout.md`**：数据/方法/时间/伦理四维逐 gap 侦察，每维可行/存疑/不可行三档；输出 MVR（最小可行研究）建议 + 贡献类型预判（理论/经验/方法论+理由——最终判断是人做）
- **`audit-scribe.md`**：直接从第2节的 review-gen/audit-scribe.md 改——把写权限范围换成 `gap-hypothesis/` 工作目录；建骨架结构改为 `PROGRESS.md` + `memory/`（含 decisions.md）+ `20-gaps.md` + `40-questions.md` + `50-hypotheses.md`；其余留痕纪律照搬

### 第4步：试跑到链间闸口

用你 W3 的综述终稿当语料（就是你 review-gen 跑出来的那份），切换到 `gap-hypothesis/orchestrator`：

1. 对它说：用 `review/90-final.md`（或你的终稿路径）作为综述语料，开始识别链
2. 观察四个识别链角色被依次拉起——每个的产出都该有锚点（没有锚点的 gap 候选是"我觉得"，方法论上无效）
3. **跑到链间闸口停下**是试跑成功的标志：orchestrator 呈现分组问题清单（按 gap 分组、每问带锚点摘要+可行性结论），等你押注
4. 先别押——**检查问题清单的质量**：问句形式吗？有条件边界吗？有没有 AI 忍不住给出的答案倾向？（有就回 prompt 加硬约束）

### 第5步：人工裁决实练（本实验的核心环节）

两个闸口各完整做一次——**这是全流程里"人不可委托"的两个动作**，也是 W5 研究设计的直接前置：

**闸口①：押问题**

从分组问题清单里选 1-3 问。押注时做三件事：①对照 gap 证据表查锚点真伪（抽查 2 条即可——编造的锚点在这里现形）；②对选中问题修改条件边界（把过宽的问句收窄，如加情境限定、砍掉多余机制路径）；③把押注理由说给 orchestrator（它转给 scribe 记入 decisions.md——裁决的理由和裁决本身一样要留痕）。

押注即研究判断：你在 gap-spotting（填空白）与 problematization（翻地基）两种贡献形态之间做选择——前者稳（领域认可的增量），后者险而有趣（Davis "That's Interesting!" 标准）。**扇出宽度也是判断**：押 1 问是集中火力，押 3 问是留余地，博士论文阶段建议 1-2 问。

**闸口②：筛假设**

生成链跑完后，对 reviewer 排序的假设清单筛选修订，每题留 1-2 条。筛选时对照三准则分与评语，重点做两件事：①被否决项拦截的假设如果实在可惜，回 generator 的 prompt 查是越界还是锚点问题——修问题不修症状；②留下的假设做人工修订（改条件、换机制表述）——**系统产出的是候选与批评，最终假设的每个字都该经你手**。

## 卡住了

- **gap-prober 越权给答案**（问句清单里混进"预期 X 正向影响 Y"）→ 回 prompt 把硬约束写得更狠：产出物第一行写"全部输出必须是问句，出现任何陈述性预测即整体无效"；再不行就把例句改成纯问句示范
- **假设漂移**（第 3 条假设悄悄回答了别的问题、或加了问句没提的条件）→ 两处防线：generator prompt 加"每条显式引用所回答的问题编号，条件与机制不得超出问句界定范围"；reviewer 否决项里"越界"那条就会拦它
- **hypothesis-reviewer 检索不到理论原典** → 这是常态不是故障：让它标"待接地"而非编造结论；待接地的假设可以在闸口②由你人工补锚点（或回 W3 的文献池找）
- **generator 抱怨材料不够、想自己检索** → 正确行为：它发请求给主 Agent，主 Agent 转给 hypothesis-reviewer 查——检查 generator 的 websearch deny 是否写漏了；写漏了它就会自己搜
- **识别链跑完 gap 一个不剩**（verifier/scout 全砍光）→ 两种可能：①综述语料太薄（gap 无从锚定）——换 W3 综述里文献密度最高的章节重跑；②verifier 过狠（把"相邻"全判死）——回 prompt 把三档判定标准写细，"相邻"是**对比差异后降权**不是直接砍
- **链间闸口没停直接冲进生成链** → orchestrator prompt 里"押注前不得调用 hypothesis-generator"加粗重写；闸口纪律和权限一样，要写成机器可执行的禁令而非愿望
- 其他通用问题（agent 不出现、拉不起子智能体、权限不生效）→ 查第2节 agents-lab 的"卡住了"，同一套排查方法

## 观察与记录

1. **问句数量实验**：对同一个 gap，让 gap-prober 分别只出 1 问和出 3 问，两轮闸口①的裁决体验对比——单问时裁决退化为"过/不过"，多问时才有真选择；记录你押注时的心理差异
2. **越界拦截实验**：故意给 generator 一个宽问句（无条件边界），看假设会不会漂移、reviewer 的"越界"否决能不能拦住——这条防线是 prompt 写出来的，测它是否真站得住
3. **检索权对照实验**：临时删掉 hypothesis-reviewer 的一个 deny（放开 edit），让它评审——它会不会"顺手"改假设？改回来。权限即边界的又一次实证
4. **两系统对照**：同一份 W3 综述，对比 review-gen 和 gap-hypothesis 的产出形态（综述成品 vs 研究问题+假设候选）——同一语料、两种方法论、两种产出，这就是"工作流由方法论决定"的直观证据

## 实验交付

- `.opencode/agents/gap-hypothesis/` 8 个角色文件（frontmatter + system prompt 完整版）
- 试跑记录：至少 1 轮完整流程（识别链→链间闸口→生成链→末端闸口），两个闸口的裁决已实练并留痕
- 最终产出物：`gap-hypothesis/20-gaps.md`（Gap 证据表）+ `40-questions.md`（分组问题清单+押注记录）+ `50-hypotheses.md`（排序假设清单+筛选修订记录）——**W5 研究设计的直接输入**
- 观察与记录 4 条实验的结果笔记（反思日志素材；结课作业"gap-hypothesis 多智能体"的组成部分）

注意产出物分工：系统产出的是**Gap 证据表与假设候选清单**；**研究问题的正式陈述由你本人写**（开题报告、论文绪论里那段"本文研究的问题是……"）——研究判断与学术表达不可委托给 AI，系统给你候选与批评，取舍和措辞是你的。

## 对照自查

| 维度 | 我做到位了吗 | 检查点 |
|---|---|---|
| 两链结构 | 识别链产问句、生成链产陈述句，无越线 | 40-questions 全问句；50-hypotheses 每条标问题编号 |
| 链间闸口 | 押注前生成链零调用 | 试跑记录里闸口①处停下等你的证据 |
| 权限对称 | generator 无检索权、reviewer 持检索权 | frontmatter 抽查 |
| 锚点纪律 | 每个 gap、每条假设都有文献锚点 | 抽查 5 条，无锚点即无效 |
| 人工裁决 | 两个闸口都实练过、理由留痕 | decisions.md 有你的押注理由与筛选记录 |
| 文献接地 | 三篇主引的角色分工能说清 | 对照实验目标的三对照表自查 |
| 人在环路 | 最终假设经过你修订，非原样采纳 | 50-hypotheses 有修订痕迹 |

## 参考资料

- [OpenCode Agents 官方文档](https://opencode.ai/docs/agents/)（配置字段唯一权威依据）
- Müller-Bloch, C. & Kranz, J. (2015). "A Framework for Rigorously Identifying Research Gaps in Qualitative Literature Reviews." *ICIS 2015 Proceedings*（课程 Zotero 库 `XLFSB8JV`；六类型详表与判定特征见 `knowledge/m2-1-gap-analysis.md`）
- Sandberg, J. & Alvesson, M. (2011). "Ways of constructing research questions: gap-spotting or problematization?" *Organization*, 18(1), 23-44（课程 Zotero 库 `4DD2EEAK`，全文 23 页可读）
- Gottweis, J. et al. (2026). "Accelerating scientific discovery with Co-Scientist." *Nature*, 655(8122), 487-496（课程 Zotero 库 `BJ2VPBL2`；W1 第2步已精读）
- `plan.md` 第8-10步（六类型、problematization、设计图纸）；`agents-lab.md`（第2节机制参考——权限写法与排查方法直接沿用）
