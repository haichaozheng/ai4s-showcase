# Week 04 课堂实验：把 review-gen skill 升级成 agents 版文献综述（agents-lab）

> 本实验配合 `plan.md` 第2节"review-gen skill → agents 版文献综述（45 分钟）"。前置：W3 的 review-gen skill 已实现（有 `SKILL.md` 与各 phase 提示词——本实验的 prompt 内容直接从那里搬运）。课堂跟做第2–4步（15 分钟版：3 精写 + 快补）；课后从第5步起打磨与试跑，并对照教师参考实现（第1节已发布）找差距。
>
> 官方文档：[opencode.ai/docs/agents](https://opencode.ai/docs/agents/)——本实验的每个配置字段都以它为准，卡住时先查它。

## 实验目标

把 W3 你亲手写的综述 skill 翻译成**真·多智能体**：一个主 Agent（编排）+ 六个子智能体（各司其职）。你会学到三样可迁移的机制——**编排（谁调度谁）、权限（谁能干什么）、闸口（哪里必须停下等人）**。下周 gap 分析多智能体（1 主 + 7 子）用的正是同一套机制，只是角色和流程不同。

## 背景概念：从 skill 到 agents，变了什么

W3 你已经体会过单会话的三个局限：

| 单会话（W3 skill） | 多智能体（本实验） |
|---|---|
| 上下文越滚越长，六步全挤在一个会话里 | 每个子智能体在**独立子会话**里带干净上下文干活，干完把报告传回主 Agent |
| 六个角色挤在一段 prompt 里切换人格 | 每个角色一个**独立文件**：自己的 system prompt、自己的权限 |
| decisions.md 靠你手动记 | 留痕角色（Audit Scribe）**唯一持有写权限**，自动记录 |
| 你 = 编排者，手动走每一步 | 主 Agent = 编排者，你退到闸口做裁决 |

不变的是什么：**人在环路的闸口一个都不丢**——研究判断（信什么文献、怎么组织、终稿是否合格）始终由你裁决。

变的是什么：分工的边界。W3 里 AI 是**单一工具**：你手动推进每一步、逐条核查引用真伪（既是编排者又是核查员）；agents 版里**执行与核查都交给了 AI 角色**——写作归 Writer、润色归 Editor、细节核查归 Reviewer 前置过滤（检索相关性、引用三查），它们**互相把关**，你从"干活 + 把关"退到只做 AI 之间解决不了的判断：裁决异常项、裁决研究判断类闸口。一句话：**AI 干机械活 + AI 互相把关细节，人只保留裁决权**。

### 什么时候用 skill，什么时候用 agents？

OpenCode 里 skill 和 agents 是两种不同的机制，各有其适用场景——这是 agent 工程的常见判断题：

| 判断维度 | 用 **skill**（W3 的 review-gen） | 用 **agents**（本实验的 review-gen/） |
|---|---|---|
| 本质 | 一套**规程**：SKILL.md + phase 提示词，在当前会话内加载执行 | 一组**独立角色**：各自 system prompt、各自权限、各自子会话 |
| 谁来编排 | **你**，逐 phase 手动推进 | 主 Agent 自动编排，你只过闸口 |
| 上下文 | 单会话，全部历史滚在一起（长任务易稀释、角色易串味） | 每个子代理**干净上下文**进场，干完传报告退出 |
| 中途提问 | ✅ **随时可以问你**（闸口停下、澄清、改需求——人在同一会话里） | ❌ 子代理在子会话**后台跑，无法中途提问**——只能干完传报告 |
| 角色边界 | 靠规程文字约定（"Editor 不改事实"写在 prompt 里，靠自觉） | 靠 **permissions 机器执行**（Reviewer 没有 edit 权限，想改也改不了） |
| 并行 | 无 | ✅ 多个子代理可同时跑（LiRA 的并行写作） |
| 适合的活 | 探索性、交互密集、需要你频繁判断的任务；短流程 | 分工明确、步骤可预先编排的长流程；批量化任务 |

**一句话决策**：

- 任务需要**和你多轮互动**（边做边问、方向随时调整）→ **skill**
- 任务能**预先拆好角色与流程**（谁干什么、边界清楚）、体量大到单会话撑不住 → **agents**

**落到本实验的具体场景**：W3 综述工作流两种都能做，为什么 W4 升级成 agents？因为它同时满足 agents 的适用条件——六步流程结构固定、角色可预先定义、引用核查和写作可并行；而 G-纳入/G-大纲/G-终审三个研究判断闸口保留了 skill 式的人机互动（编排者停下问你）——所以本实验的 review-gen agents 版实际是**混合形态：agents 管机械分工，闸口管人的裁决**。真实工程里这种混合很常见，纯 skill 或纯 agents 反而是两个极端。

回顾 W3 课堂讲过的取舍（skill vs command vs agent 三种机制）：当时选 skill 是因为"闸口可中途暂停等人"；W4 的答案进化了——**闸口依然要人，但机械分工交给 agents**，两者不是替代关系，是分工升级。

### 机制速查（对照官方文档，配置时回这里查）

| 概念 | 一句话 | 关键事实 |
|---|---|---|
| **primary / subagent** | 两种模式 | `primary` = 会话主 agent（你直接跟它对话）；`subagent` = 只能被主 Agent 通过 subagent 工具在子会话里拉起 |
| **文件即 agent** | 一个 `.md` = 一个角色 | 路径即 ID：`.opencode/agents/review-gen/writer.md` → ID `review-gen/writer` |
| **frontmatter** | 配置头 | `description`（给主 Agent 看，供它决定拉谁）、`mode`、`permissions` |
| **文件体 = system prompt** | 角色人格 | Markdown 正文（frontmatter 之外）就是这个角色的完整人格设定，不用写 `system` 字段 |
| **permissions** | 权限即边界 | 规则列表，**最后匹配的规则生效**——宽规则在前、例外在后；`effect`：`allow` / `ask` / `deny` |
| **subagent 的产出 = 报告** | 不写文件也有产出 | 子智能体干完活把**报告**回传给编排者（父级），由编排者决定去向（转给下一个角色 / 升级用户 / 交给 Audit Scribe 落盘）——"只读角色"如 Reviewer 的产出就是评审报告文本 |
| **子代理在后台跑** | 不占用你的会话 | 父级收到的是它的**报告**（child 空闲时回传）——不是实时转播，等报告是常态 |
| **谁拉起谁** | 编排权也是权限 | 主 Agent 的 permissions 控制**它允许拉起哪些子智能体**（`action: subagent`, `resource: "review-gen/*"`） |

## 热身：先跑通一个玩具 agent（5 分钟）

正式动手搭 7 角色流水线之前，先用**最小配置**体验一遍"什么是 agent、怎么建、怎么跑"——就像学面向对象先写 `Hello` 类再看订单系统。

### 建

在 `.opencode/agents/` 下新建 `echo.md`：

```markdown
---
description: 用一种社科理论视角回应任何输入（课堂热身玩具）
mode: primary
---

你是一个热身玩具 agent：**理论视角机**。收到任何输入后只做两件事：
1. 从社会学/管理学经典理论中挑一个视角来解读它（如制度理论、资源依赖、
   社会网络、场域理论、信号理论——任选合适的一个）
2. 用两三句话给出解读，最后标注所用的理论名
不做别的，不调工具，不改文件。
```

五行 frontmatter + 三行人格——这就是一个完整的 agent。注意两点：`mode: primary`（你要直接跟它对话）；**没有写 permissions**（没有权限规则 = 使用默认权限，玩具够用了；正式角色为什么必须显式写权限，见下面第2步）。

### 跑

1. 保存文件后 OpenCode **热加载**，agent 立即可用（列表没出现就 `/reload`）
2. 会话里切换到 `echo`（`/agents` 选它，或对话中点名）
3. 对它说点你熟悉的东西，比如：`食堂涨价了` 或 `导师又催论文了`
4. 预期回话：一个理论视角的解读 + 理论名（同一件事换个视角，解读完全不同——这就是社科的"视角即发现"）

### 改（体验配置怎么影响行为）

把人格里"社会学/管理学经典理论"换成你**自己的研究方向理论**（如换成一个经济学/传播学/教育学理论），保存，再问同一句话——**行为立刻变了**。这就是 system prompt 的作用：角色的行为完全由文件内容决定，改文件 = 改人格。你为下周 gap 分析智能体写的每个角色 prompt，用的正是同一个机制。

### 拆（对照上面这张机制速查表自查）

- 文件名 `echo.md` → agent ID 就是 `echo`
- frontmatter 的 `description` → 列表里你认出它靠的就是这行
- 正文 → 它的 system prompt（刚才"改"的体验改的就是这里）
- `mode: primary` → 所以你能直接跟它对话

体验完就**删掉 `echo.md`**（或留着也无妨，不干扰后续）——热身完成，你已经掌握了 agent 的最小构成。接下来搭的 7 角色流水线，每个角色的原理与这个玩具完全相同，只是人格更长、加了权限边界、组织进了同一个系统文件夹。

## 实验步骤

> 所有文件建在**你自己的综述项目**目录下的 `.opencode/agents/review-gen/`（OpenCode 从当前目录向上逐级发现 `.opencode`——建在项目根即可，嵌套路径 `review-gen/` 会成为 ID 前缀，正好把这套系统和别的 agents 区分开）。

### 第1步：目录与角色清单

```text
.opencode/agents/review-gen/
├── orchestrator.md      # 主 Agent：只编排不生成内容
├── researcher.md        # 检索/分析文献（可调 Zotero MCP，只读）
├── outline-drafter.md   # 大纲起草（只读）
├── writer.md            # 分节写作（edit 锁死 review/ 草稿目录）
├── editor.md            # 润色不改事实（只写草稿目录）
├── reviewer.md          # 四准则打分（只读——审查者不能改稿）
└── audit-scribe.md      # 留痕与目录管理（唯一可写 review/）
```

7 个文件、7 个角色、1 条流水线。对照 W3 skill 的六步流程（检索→筛选→提取→组织→生成→审查），想想每个角色对应你 skill 里的哪一段 prompt——**那一段就是现成的角色人格素材**。

### 第2步：精写 3 个角色

这 3 个是权限与角色边界最有教学含量的样本。

**①** `orchestrator.md` **—— 主 Agent，把"只编排"写成可执行纪律**

```markdown
---
description: 综述生成工作流编排者（review-gen agents 版）
mode: primary
permissions:
  - action: subagent
    resource: "*"
    effect: deny
  - action: subagent
    resource: "review-gen/*"
    effect: allow
  - action: edit
    resource: "*"
    effect: deny
---

你是 review-gen 综述流水线的**编排者**。职责只有三件事：

1. 按顺序推进流程：Researcher 分析 → Outline Drafter 起草 → 用户裁决大纲 →
   Writer 逐节写作 → Reviewer 节级评审（<4 分让 Writer 重写，≤3 轮）→
   Editor 润色 → Reviewer 终审 → 用户终审裁决
2. 每一步把上一角色的产出与必要上下文传给下一个角色（调 subagent 时写清楚任务与输入）
3. 到研究判断类闸口（G-纳入 / G-大纲 / G-终审）**必停**：向用户呈现产物摘要 +
   判断问题，等待决策后才能继续；用户的每个裁决交给 Audit Scribe 记录

你**不亲自写综述内容、不亲自改稿、不亲自写日志**——内容归 Writer/Editor，评审归
Reviewer，留痕归 Audit Scribe。细节核查类（G3 检索相关性 / G4 引用真伪）由
Reviewer 在子会话内前置核查，仅异常项升级给用户裁决。

**目录不存在时的行为（自动创建）**：工作目录无 `review/` 时，**委托 Audit Scribe
在项目根目录自动创建** `review/` 骨架（含 `memory/`、`archive/`、`30-notes/` 与
`PROGRESS.md` 初始清单），完成后向用户报告"已创建目录结构，从 Phase 0 开始
（全新项目模式）"；若 `review/PROGRESS.md` 已存在则按其中记录续跑。不询问、
不退出会话——默认用户意图就是在当前项目里跑综述流程。你自身无写权限，
建目录动作必须经 scribe 执行。
```

> 这段"目录不存在自动创建"体现了多智能体的典型分工模式：**编排者发现自己动不了手（无写权限），就委托有权限的角色去干**——每个动作都落在有权限的角色手上，纪律不破。注意建目录的是 scribe（写权限 `review/**`），不是编排者自己。对照教师参考实现（第1节发布）的 orchestrator.md，人格与此一致。

#### frontmatter 逐行拆解（以 orchestrator 为例）

| 行 | 字段 | 值 | 含义与设计意图 |
|---|---|---|---|
| 1 | `description` | 综述生成工作流编排者 | **给别的 AI 看的自我介绍**——主 Agent（或用户）靠它判断"这个角色是干什么的、该不该拉起来"。子代理的 description 尤其重要：模型选人靠它，写得含糊就没人调用 |
| 2 | `mode` | `primary` | 运行模式：`primary` = 会话主 agent（你直接跟它对话）；`subagent` = 只能被主 Agent 拉起，在独立子会话干活 |
| 3-6 | `permissions[0]` | `subagent` / `"*"` / `deny` | **关门**：禁止拉起任何子智能体（先立宽规则） |
| 7-9 | `permissions[1]` | `subagent` / `"review-gen/*"` / `allow` | **开门缝**：例外允许拉起本系统的 6 个角色。两条配合 = "只调度自家团队" |
| 10-12 | `permissions[2]` | `edit` / `"*"` / `deny` | 编排者对**所有文件无写权限**——它调度别人的手，不用自己的手（"只编排不生成内容"的权限落地） |

**permissions 三字段**（每条规则的通用结构）：

| 字段 | 作用 | 常用取值 |
|---|---|---|
| `action` | 管**哪类动作** | `subagent`（拉子代理）、`edit`（改/写文件）、`read`（读）、`shell`（**执行终端命令——权限最大的 action**，能跑命令≈能做任何事）、`webfetch`/`websearch`（网络）、`*`（全部） |
| `resource` | 管**动作对象** | agent ID（`review-gen/*`）、文件路径（`review/memory/**`）、命令文本（`git status`）、`*`（全部）；路径可用通配符 `*` `**`，会展开 `~` 与 `$HOME` |
| `effect` | **怎么管** | `allow`（放行）/ `ask`（每次弹窗问你）/ `deny`（拒绝） |

**两条铁律**（卡住时回这里查）：

1. **最后匹配的规则生效**（last match wins）——所以宽规则在前（deny `"*"`）、例外在后（allow `review-gen/*`）；顺序写反，例外就被宽规则盖掉了
2. YAML 语法：冒号后**必须有空格**；列表项前是"两个空格 + `-`"；frontmatter 首尾的 `---` 独占一行

看三点：`mode: primary`（这是你直接对话的主 Agent）；subagent 权限**先 deny 全部再 allow** `review-gen/`*（最后匹配生效 → 它只能拉起自己系统的角色）；edit 全 deny（**编排者不碰文件**——它调度别人的手，不用自己的手）。

**②** `reviewer.md` **—— 审查者，权限隔离的示范**

```markdown
---
description: 综述质量审查（Snyder 四准则，只评不改）
mode: subagent
permissions:
  - action: edit
    resource: "*"
    effect: deny
  - action: shell
    resource: "*"
    effect: deny
---

你是综述 Reviewer。按 Snyder 2019 四准则（完整性/透明性/清晰性/贡献）给指定材料
打分：每项 1-5 分 + 理由 + 证据位置（节/段落），输出结构化反馈。

三种任务你都可能被叫来做：
- 节级评审：给指定节按前三准则打分（完整性/透明性/清晰性），<4 分写明触发重写的
  具体问题
- G3 核查：对照节级描述评检索结果相关性
- G4 引用核查：逐条三查——锚点在池内？调 Zotero 原文对照论点被支撑？与笔记一致？

你**只评不改**：不能改稿（你根本没有写权限）；发现事实问题记入反馈，改写永远是
Writer 的事。打分时警惕同模型自偏——高分项写明复核建议。
```

`mode: subagent` + edit/shell 全 deny——审查者只有眼睛没有手。**纪律不靠自觉，靠权限。**

两个常见疑问：

- **`action: shell` 是管什么的？** 管"**执行终端命令**"——AI 在你的机器上跑 PowerShell/bash（`pip install`、`python xxx.py`、`git status`……）。这是所有 action 里**权限最大**的一个：能跑命令 ≈ 能做任何事（改文件不需要 edit 权限，一条命令就够；还能联网、装包、读环境变量）。分析类角色对它全 deny：评审、检索的正业是读和评，**职责里没有"跑命令"这一项**——deny shell 不是不信任它，是角色边界本来就不该有这扇门
- **reviewer 不写文件，那它产出什么？** 产出是**报告**：subagent 在独立子会话里干完活，把结构化评审报告回传给编排者，编排者再决定去向（反馈给 Writer 重写、异常项升级用户裁决、交给 Audit Scribe 落盘）。"只评不改"的完整含义 = **有产出（报告），无副作用（不碰任何文件）**——这也是为什么必须有 Audit Scribe：评审内容要留档，只能由第三者代写

**③** `audit-scribe.md` **—— 留痕者，全流水线唯一的写入口**

```markdown
---
description: 流程留痕与目录管理（Audit Scribe：唯一写权限 review/）
mode: subagent
permissions:
  - action: edit
    resource: "*"
    effect: deny
  - action: read
    resource: "*"
    effect: allow
  - action: edit
    resource: "review/**"
    effect: allow
---

你是 Audit Scribe，流水线的记录员与流程资产管理员（全流水线唯一的统一写入口）。

两种任务：
- **目录初始化**（编排者委托时）：工作目录无 review/ 时，创建目录骨架
  （含 memory/、archive/、30-notes/）与 PROGRESS.md 初始清单
- **日常记录**（追加写入）：每个人工闸口裁决（谁、何时、基于什么信息、决定
  什么）、Reviewer 每轮评分与反馈摘要、G4 异常清单与用户处理结果；维护
  review/PROGRESS.md（Phase × 完成状态 × 轮次），支持中断恢复

格式沿用 W3 skill 的约定。你只写 review/**，不写其他任何目录，不改综述草稿
与正文——记录者与被记录者必须分离，留痕才可信。
```

注意权限顺序：先 deny 全部 edit，再 allow `review/**`——**最后匹配生效**，所以它只写得了 review 目录（草稿归 Writer/Editor，记录归它；编排者委托建目录也找它）。

### 第3步：快补 4 个角色

照抄模式，frontmatter 从 `reviewer.md` 或 `audit-scribe.md` 里改，人格从**你 W3 skill 的对应 phase 提示词**里搬（那就是现成的角色设定）：

- `researcher.md`：subagent；人格 = 你 skill 的 phase-1 提示词（逐篇结构化笔记：研究问题/理论/方法/发现/局限）。可加一条 allow：Zotero MCP 工具（`action: "zotero.*"` 或按你的 MCP 配置写）——**能检索能读，不能写库**
- `outline-drafter.md`：subagent；人格 = phase-2 的 Outline Drafter 部分（2-3 套候选→合并统一）。只读
- `writer.md`：subagent；人格 = phase-3 的写作规程（每节 800-1000 字、标题锚点引用、只引池内文献）。**edit 锁死** `review/`** **草稿目录**——照 `audit-scribe.md` 的先 deny 后 allow 写法，把 allow 的 resource 换成 `review/`**（但不含 memory/ 的话不用管，Scribe 会追加）
- `editor.md`：subagent；人格 = phase-4（改过渡/用词/流畅，**不改事实**，疑似事实问题只记录）。写权限同 writer（只碰草稿）

课上补到"能跑"即可——prompt 质量打磨是课后的事。

### 第4步：验收

1. 在项目目录打开 OpenCode，切换主 agent 为 `review-gen/orchestrator`（会话里 `/agents` 或启动时选）
2. 确认 7 个角色都出现在列表里、ID 前缀是 `review-gen/`
3. 抽查权限边界：Reviewer 和 Orchestrator 应该**没有** edit 权限；Audit Scribe 的 edit 范围应只有 `review/**`
4. 对 orchestrator 说一句试运行指令（如"列出你将调度的 7 个角色与流程顺序"）——它能正确报出角色清单即配置生效

### 第5步：打磨与试跑

1. 把 4 个快补角色的 system prompt 从你 W3 skill 的 phase 文件里**完整搬运**过来，对照第1节发布的教师参考实现找差距
2. 用你 W3 的综述项目真跑一轮（语料 = 你已有的 `10-pool.md` / `30-notes/`，或从 Phase 0 重新开始）：观察 orchestrator 逐个拉起子智能体 → 子代理后台运行 → 报告回传 → 到 G-大纲闸口停下等你
3. 记录试跑中发现的问题（哪个角色 prompt 太弱、哪次调度上下文丢了）——**这就是下周 gap 多智能体搭建的避坑清单**
4. 对照 LiRA：你还能找出哪些机制没搬过来（并行生成多节、Zero-Shot CoT、Editor 截断续写）？把它们写进你的改进清单

## 卡住了

- **agent 不出现在列表里** → 检查文件位置：必须在 `.opencode/agents/review-gen/` 下；保存后配置即热加载，可用 `/reload` 强制；确认 frontmatter 无语法错误（YAML 冒号后要有空格）
- **orchestrator 拉不起子智能体** → 看它 permissions 的 resource 是否写成了 `review-gen/`*（ID 前缀要带）；记住"最后匹配生效"，allow 规则必须在 deny 之后
- **Reviewer 居然改了稿** → 检查它的 permissions 是否漏了 `edit: deny`；同时检查是不是全局配置里给了过宽的 allow（全局规则在前，agent 规则可再收窄）
- **子代理半天没动静** → 子代理**后台运行是常态**，父级在它空闲时收报告；真卡死看会话里的 subagent 状态
- **编排者说找不到 review/ 目录** → 正常行为：它会委托 Audit Scribe 在当前目录自动创建 `review/` 骨架后从 Phase 0 开始。若你本意是在别的项目跑（目录建错了位置），让编排者停下，删掉误建的 `review/`，退出会话到正确项目根目录重启 OpenCode（工作目录在启动时确定，会话内无法切换）
- **不知道 system prompt 写什么** → 回你 W3 skill 的对应 phase 文件——你早就写过这个角色的人格，现在只是把它搬进独立文件
- **权限规则不生效** → 查顺序：宽规则（`"*"`）在前、例外在后，**最后匹配的规则赢**；`resource` 支持通配符，路径型 resource 会展开 `~` 与 `$HOME`

## 观察与记录

1. **调度实验**：故意给 orchestrator 一个含糊指令，看它怎么拆解、传了什么上下文给子代理——上下文传递质量决定多智能体上限
2. **权限实验**：把 reviewer 的 edit deny 临时删掉，让它评审——它会不会"顺手"改稿？改回来。这个实验告诉你纪律为什么不能只靠 prompt
3. **闸口实验**：在 G-大纲闸口连续拒绝两次，观察大纲怎么迭代——闸口的价值在"你推翻它"的时候最明显
4. **单会话对照**：同样的综述任务用 W3 skill 单会话跑一遍，对比 agents 版——上下文长度、角色串味、留痕完整度三个维度打分

## 实验交付

- `.opencode/agents/review-gen/` 7 个角色文件（frontmatter + system prompt 完整版）
- 试跑运行记录（至少到 G-大纲闸口一次完整交互）
- 观察与记录 4 条实验的结果笔记（反思日志素材）
- 本实验产出的 review-gen agents 版是结课作业"agents 配置"的组成部分；gap 版（1 主 + 7 子）在第3节角色表基础上搭建

## 与 W3 skill / LiRA 的对照自查

| 维度 | W3 skill | 本实验 agents 版 | LiRA 原文 |
|---|---|---|---|
| 编排者 | 你（人肉走六步） | orchestrator（primary） | LangGraph 代码编排 |
| 角色 prompt | phase 文件按需加载 | 每角色独立 system prompt | 每智能体独立 prompt |
| 闸口 | SKILL.md 规程约定 | orchestrator 权限 + prompt 纪律 | 无（全自动，机器决策） |
| 留痕 | decisions.md 手动记 | Audit Scribe 唯一写入口 | agent memory（Reflexion） |
| 并行 | 无 | 可选（课后进阶） | Subsection Writer 并行 |
| 检索 | Zotero MCP 语义检索 | researcher 调 Zotero MCP | FAISS 自建索引 |

设计自查：你的 agents 版在哪些行守住了人在环路（LiRA 没有的）？哪些行还没追上 LiRA（并行、CoT）？——前者是你的设计立场，后者是你的改进清单。

## 参考资料

- [OpenCode Agents 官方文档](https://opencode.ai/docs/agents/)（本实验的唯一权威依据：mode/permissions/description 字段语义与示例）
- LiRA：Go, G. H. T., Ly, K., Søgaard, A., Tabatabaei, S. A., de Rijke, M., & Chen, X. (2026). "LiRA: A Multi-Agent Framework for Reliable and Readable Literature Review Generation." *AAAI 2026*（课程 Zotero 库 `2YMTGBCU`；[arXiv:2510.05138](https://arxiv.org/abs/2510.05138)）
- 你的 W3 资产：`.opencode/skills/review-gen/`（SKILL.md + phase 文件——本实验角色人格的来源）
