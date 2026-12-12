# Week 06 课堂实验：把 StatsPAI 接入 opencode——安装、注册 MCP、agent 实证分析（statspai-lab）

> **本实验是"AI agent 获得真实工具能力"的完整闭环**：安装计量库 → 注册 MCP 让 opencode 里的 agent 直接调用估计器 → 用经典数据锚定验证（AI 报的数字凭什么可信）→ 审计链路（assumptions / audit）→ 换成自己的数据。全程在对话中完成，每一次调用都有留痕——这份对话记录本身就是里程碑 3.1"AI 辅助编程深度应用对话过程"的评分素材。
>
> 官方文档：[StatsPAI: AI agents and MCP](https://brycewang-stanford.github.io/StatsPAI/tasks/ai-agents-mcp/)、[opencode: MCP servers](https://opencode.ai/docs/mcp-servers/)——字段语义以它们为准，卡住时先查。

---

## 0. 为什么要把 StatsPAI 接成 MCP

现在到了实证环节，agent 调用计量工具有两条路：

| 路径 | 做法 | 适合场景 |
|---|---|---|
| **A. agent 写代码** | agent 生成 `import statspai as sp; sp.ivreg(...)` 并执行 | 复杂自定义、非标准流程、需要与 pandas 生态深度交互 |
| **B. MCP 工具调用** | agent 通过 `statspai` MCP 服务器直接调用 `tools.statspai.ivreg` | 标准估计 + 审计链路，输出结构化、带 provenance |

本周实验走路径 B。它的价值不只是"省代码"：

1. **结构化而非解析文本**：agent 读到的是 `estimate` / `se` / `ci` / `diagnostics` 的 JSON 字段，而不是解析打印出来的回归表——不抄错数字；
2. **审计链路内置**：每次拟合返回 `result_id`，可链式调用 `audit_result`（假设检查清单）——W5 "哪个数字可信、凭什么可信"的落地；
3. **数据不出本地**：MCP 服务器在本机读数据，发给模型的只有工具输出（可用 `detail="minimal"` 压缩）——涉密数据时这是关键边界。

StatsPAI 是**经过同行评审的开源软件**（2026 年 9 月发表于 JOSS，作者为斯坦福的 Wang 与 Rozelle），不是无名脚本。写论文用到它时引用下面这条——软件引用的正规姿势是引论文 + 注明版本号，别含糊地写"使用了某 Python 包"：

> Wang, B. & Rozelle, S. (2026). StatsPAI: A Unified, Agent-Native Python Toolkit for Causal Inference and Applied Econometrics. *Journal of Open Source Software*, 11(125), 10604. https://doi.org/10.21105/joss.10604

---

## 1. 安装 StatsPAI 到项目 `.venv`

遵守课程 Python 约定（官网 Python 3.13、不用 Anaconda base），在项目根目录：

```powershell
cd C:\haichao\teaching\2026-fall
.\.venv\Scripts\activate
python -m pip install statspai
```

先在 Python 里确认装好了：

```powershell
python -c "import statspai; print(statspai.__version__)"
```

> 💡 若你的 `python` 落到了 Anaconda 3.9（本机常见坑），说明虚拟环境没激活——回到 `weeks/week02/venv-setup.md` 第1步。这个坑下一节还会以另一种面目出现。

---

## 2. 在 opencode 中注册 StatsPAI MCP

StatsPAI 官方文档没有列 opencode 客户端（列的是 claude-code / cursor / claude-desktop / vscode / windsurf / codex），但它**兼容任何 stdio MCP 客户端**，而 opencode 的 local 服务器正是 stdio 传输——手动注册即可。注册有两条等价的路，都是往项目 `opencode.jsonc` 写同一个条目：**首选配置文件法（§2.1）**，它天然免疫 shell 与 CLI 版本差异；CLI 命令（§2.2）是更快的捷径，但在 Windows PowerShell 下有一个必须知道的坑。

### 2.1 主路径：直接写配置文件（推荐）

`opencode mcp add` 只是往项目配置文件写条目的便捷入口——**绕过命令直接写文件效果完全等价，而且最稳**：不受任何 shell、CLI 版本差异的影响（§2.2 的 PowerShell 坑即为一例）。

**方法一：手写 JSONC**。编辑（没有就新建）项目根目录的 `opencode.jsonc`，在 `mcp.servers` 下加一段。注意两点：JSON 字符串里的 Windows 路径要双反斜杠 `\\`；若文件已有其他服务器条目，只添加 `statspai` 这一项，不动其他内容：

```jsonc
{
  "$schema": "https://opencode.ai/config.json",
  "mcp": {
    "servers": {
      "statspai": {
        "type": "local",
        "command": ["C:\\你的项目路径\\.venv\\Scripts\\python.exe", "-m", "statspai.agent.mcp_server"]
      }
    }
  }
}
```

`command` 数组里有两个细节，都是官方文档强调过的最佳实践：

- **用 Python 解释器的绝对路径**（而不是裸的 `statspai-mcp` 命令）：客户端若用裸命令会沿 `PATH` 找到**随便哪个**环境里的 StatsPAI——可能是别的项目装的旧版。绝对路径钉死"运行的就是我刚刚装的这个"。
- **`-m statspai.agent.mcp_server`**：以模块方式启动 MCP 服务器（效果等同于 `statspai-mcp`，但与解释器绑定）。

`command` 里填**你的** `.venv` 的 Python 绝对路径（在你自己的项目根目录下）。保存后重启 opencode 会话（或 `/mcps` 里重连），配置即生效。

**方法二：让 opencode 替你写**（推荐，顺便练"AI 辅助配置"）。在 opencode 对话框里说（带上官方文档链接，让 AI 边查边写，出错可能性更小）：

```text
先参考官方文档 https://opencode.ai/docs/mcp-servers/ 确认 MCP 配置字段的写法，
帮我在本项目注册 statspai 的 MCP 服务器（项目级，写入 opencode.jsonc）：
本地 stdio 服务器，command 用本项目 .venv 里 Python 解释器的绝对路径，
参数 -m statspai.agent.mcp_server。
改完给我看修改前后的 diff，并告诉我怎么验证连接。
```

agent 会定位（或创建）`opencode.jsonc`、合并 `mcp.servers.statspai` 条目、保留已有配置——**这是让 AI 干"机械合并"而人审"diff 与路径正确性"的标准分工**。它给的路径若与本机 `.venv` 实际位置不符，人工改过来即可。

> ⚠️ 若你的项目路径里含空格或中文，`command` 数组写法（如上）天然免疫——这也是配置文件方式比 CLI 更稳的原因之一。

### 2.2 捷径：opencode mcp add 命令（注意 PowerShell 坑）

想一条命令搞定，可以用 CLI 捷径：

```powershell
opencode mcp add statspai -- C:\haichao\teaching\2026-fall\.venv\Scripts\python.exe -m statspai.agent.mcp_server
```

> ⚠️ **Windows PowerShell 坑**：PowerShell 向 npm 的 `.ps1` 启动脚本传参时，会把 `--` 这个分隔符吞掉，`opencode` 收不到 `--`，就把紧随其后的 `-m` 当成自己的 flag，报 `Unrecognized flag: -m`。**绕法**：改用 `cmd /c "opencode mcp add ..."` 运行，或在 cmd / Git Bash 里执行。配置文件法（§2.1）没有这个问题——这正是它被设为主路径的原因。

### 2.3 验证连接

```powershell
opencode mcp list
```

期望看到：

```text
✓ statspai  connected
```

也可以在 opencode 里输入 `/mcps` 查看与管理连接。

> 阅读练习：对照 [opencode MCP 文档](https://opencode.ai/docs/mcp-servers/) 的 Local 一节，回答——① `type: "local"` 与 `type: "remote"` 的区别是什么？② 如果想全局所有项目都能用这个服务器，CLI 要加什么参数？③ `disabled` 字段是干什么的？

### 2.4 连不上怎么办（排错清单）

| 症状 | 原因 | 处理 |
|---|---|---|
| `mcp add` 报 `Unrecognized flag: -m` | Windows PowerShell 吞掉了 `--` 分隔符（§2.2） | 用 `cmd /c "opencode mcp add ..."`，或在 cmd/Git Bash 运行；或改用配置文件法（§2.1） |
| `python` 落到 Anaconda 3.9（`statspai` 找不到） | 绝对路径写错 / `.venv` 里没装 | 核对路径；回到第1步确认 `.venv` 里 `import statspai` 成功 |
| 连接超时 | 服务器启动慢 | 在配置里加 `"timeout": {"startup": 60000}` |
| 握手异常 | 协议版本探测问题 | 在配置里加 `"protocol": "legacy"`（StatsPAI 支持的协议版本可用 `statspai-mcp --version` 查看） |
| 想重置 | — | 删除 `opencode.jsonc` 里的 `statspai` 条目重新 add |

无论走 CLI 还是写配置，殊途同归——**都是往项目 `opencode.jsonc` 的 `mcp.servers` 里写同一个条目**。排错时先打开这个文件，确认 `command` 路径真实存在且指向你装了 statspai 的那个解释器。

---

## 3. 锚定验证：Card (1995) IV 回归

### 3.0 先看数据，再谈模型（不可跳过）

实证方法论第一课：**没有跑过描述统计之前，不许碰估计器**。变量是不是你想的那个变量、取值范围合不合理、有没有离谱缺失——这些在回归表里全都看不见，但在 `describe_data` 里一目了然。同样地，让 agent 跑回归之前，先让它读数据：

```text
用 StatsPAI 的 load_data 加载 Card (1995) 数据（内置数据集名：card_1995），然后 describe_data
给我看数据画像：行列数、每个变量的类型、缺失、前几行、数值摘要。
再单独报告 nearc4==1 和 nearc4==0 两组的 educ 均值对比。
```

跑之前先认清这 9 个变量是什么——StatsPAI 的 `card_1995` 是完整 Card (1995) 数据的精简版（原始 NLSYM 抽取有 30 多列，含能力测验、父母教育、地区 dummy 等），这里只保留了本次回归的核心变量：

| 变量 | 含义 | 在模型中的角色 |
|---|---|---|
| `lwage` | 小时工资的对数（wage 取自然对数；原始工资单位为美分/小时，1976 年） | **因变量**（结果） |
| `educ` | 受教育年限（1976 年） | **内生解释变量**（要估回报的"处理"） |
| `exper` | 工作经验年限（= age − educ − 6） | 控制变量 |
| `expersq` | 经验平方（exper²） | 控制变量（刻画经验的非线性回报） |
| `black` | 黑人（=1） | 控制变量 |
| `south` | 住在南部（=1，1976 年） | 控制变量 |
| `smsa` | 住在大都会统计区 SMSA（=1，1976 年） | 控制变量 |
| `nearc4` | 1966 年家住四年制大学附近（=1） | **工具变量**（educ 的主工具） |
| `nearc2` | 1966 年家住两年制大学附近（=1） | 备选工具变量（稳健性用） |

> 💡 原始 Card 数据还含能力测验（`IQ`、`KWW`）与父母教育（`fatheduc`、`motheduc`）——Card (1995) 正是用它们论证 nearc4 的外生性；StatsPAI 精简版未收录，不影响本 lab 的锚定验证。

一次实测（StatsPAI 1.48.0，2026-12）的返回要点：

**数据画像**（`load_data` + `describe_data`）：

| 检查项 | 结果 | 说明 |
|---|---|---|
| 规模 | 3,010 行 × 9 列 | 与 Card (1995) NLSYM 原文样本量一致 |
| 数据真实性 | `simulated: false` | 真实数据，非模拟副本（StatsPAI 会标注） |
| 缺失 | 全部 0 | 9 列无任何缺失，无需插补 |
| 变量角色 | `lwage`(float) / `educ`(int, 1–18) / `exper`(int, 0–23) / `expersq`(=exper²) | 操作化合理：工资取对数、经验平方项显式建模 |
| 虚拟变量 | `black` / `south` / `smsa` / `nearc4` / `nearc2` 均 0/1 | 各列 `n_unique: 2`，编码干净，无需清洗 |

数值摘要（选摘）：`lwage` 均值 6.26（还原 e^6.26 ≈ 524 美分 ≈ **$5.24/小时**，1976 年价）、`educ` 均值 13.26 年（sd 2.68）、`exper` 均值 8.86 年（0–23）。

**工具变量的"第一阶段直觉"**（`transform_data` 分组）——数据自己先告诉你 IV 相关性成立不成立：

| | n | educ 均值 | lwage 均值 | exper 均值 | black 占比 |
|---|---|---|---|---|---|
| nearc4 = 1（家住 4 年制大学附近） | 2,053 | **13.53** | 6.31 | 8.68 | 21.2% |
| nearc4 = 0 | 957 | **12.70** | 6.16 | 9.23 | 28.0% |
| 差 | | **+0.83 年** | +0.16 | −0.55 | −6.8pp |

读这张表能看到三件事——正是 IV 设计的完整预演：

1. **相关性成立**：家住大学附近的人平均多读 0.83 年书——工具变量与内生变量的相关性有直觉证据（后面第一阶段 F=16.7 是正式版）；
2. **不平衡的预警**：两组在 `black`、`exper` 上也不平衡——工具变量可能不是"随机分配"的，这正是 IV 有效性的核心威胁（排除性约束无法直接检验，只能在论文里论证）；
3. **选数据角色的自觉**：为什么 `lwage` 是对数、为什么控制 `expersq`（经验回报非线性）——变量操作化的逻辑在建模前就应说清。

### 3.1 预备知识：内生性与 2SLS 的原理（为什么 educ 需要"工具"）

**先讲清楚：什么是内生变量**。回归语言里，"内生 / 外生"不看变量本身，只看**它与误差项 ε 的关系**：

- **外生变量（exogenous）**：`corr(x, ε) = 0`——它的变动与方程里没写进去的所有因素无关。方程里的 `exper`、`black`、`south`、`smsa` 近似如此（先这么假设）；
- **内生变量（endogenous）**：`corr(x, ε) ≠ 0`——它和误差项纠缠，OLS 对它的系数就是**有偏且不一致**的（样本再大也救不回来）。

**为什么 educ 是内生的**。误差项 ε 是什么？方程没写进去的所有影响工资的因素——能力、动机、家庭背景、运气……而其中的**能力**恰好同时踩在两条路上：

```text
              能力（在 ε 里，没被观测）
             ↗                        ↕
受教育年限 educ                      工资 lwage
（能干的人读书久、拿奖学金）        （能干的人挣得多）
```

educ 不是被"扔进"样本的随机数，它是**人们自己选的**——选择时用到了 ε 里的信息（能力、家境）。这就是"内生"的实质：**变量的取值由模型外的力量决定，而那些力量同时也在决定 y**。凡是"自选择"出来的变量——教育年限、是否参加培训、企业是否研发、城市是否宜居——都天然带着内生嫌疑。

**一句话判别法（给你自己的研究用）**：写下你关注的解释变量 x，问两个问题——① x 的取值是谁选的？如果答案是"样本自己选的"（自选择）或"与 y 互为因果"（反向因果）或"与某个未观测因素同源"（遗漏变量），x 就是内生的；② 那个共同因素（能力/动机/家境…）是否也影响 y？是——则 x 的系数必然被污染。两个问题都答"是"，你就需要 §3.1 后半的工具变量，或者换识别策略。

**问题从哪里来**。回到工资方程：

```text
lwage = β₀ + β₁·educ + β₂·exper + β₃·expersq + β₄·black + β₅·south + β₆·smsa + ε
```

educ 与 ε 相关（能力同时在两条路上），OLS 就把能力的贡献错误地记在 educ 头上——**能力偏误**（ability bias）是内生性在本文的具体名字，本质是遗漏变量偏差（OVB）的一例。

先说清 OVB 一般是什么：**遗漏变量偏差（Omitted Variable Bias）**——若有变量没写进回归，却同时满足 ① 影响 y、② 与 x 相关，x 的系数就会被污染：OLS 把漏掉变量的贡献错记到 x 头上。两个条件缺一不可——漏掉的变量若不影响 y，或与 x 不相关，都不产生偏差。本例里被漏掉的变量就是 ability。

偏差的推导只有几步（聚焦 educ 的系数 β₁，其余控制变量先收起）：

```text
① 真实模型（能力显式写入）：  lwage = β₀ + β₁·educ + γ·ability + ε,   E[ε | educ, ability] = 0
② OLS 漏掉 ability，误差项变成 u ≡ γ·ability + ε —— 它与 educ 相关
③ OLS 斜率的概率极限（OVB 公式）：  plim β̂₁ = β₁ + Cov(educ, u) / Var(educ)
④ 代入 u = γ·ability + ε，且 Cov(educ, ε) = 0：  Cov(educ, u) = γ·Cov(educ, ability)
⑤ 代回 ③：  plim β̂₁ = β₁ + γ · Cov(educ, ability) / Var(educ)
⑥ 记 δ ≡ Cov(educ, ability) / Var(educ)（即"ability 对 educ 回归"的斜率）：
     plim β̂₁ = β₁ + γ·δ        ← 能力偏误公式
```

插一句名词解释：β̂₁ 是随样本变化的随机数（换一批人重抽就变一个值）；plim（概率极限）问的是"样本量 n 越来越大时，β̂₁ 稳定收敛到哪个数"。收敛到 β₁ 叫**一致（consistent）**；收敛到 β₁ + γ·δ 就是**不一致**——数据再多也只会更精确地收敛到错误答案，这就是前文"样本再大也救不回来"的严格含义。

**公式怎么读**：偏差项 γ·δ 的符号由 sign(γ)·sign(δ) 决定——能力强的人既挣得多（γ>0）又读得久（δ>0），两正相乘 → **OLS 高估教育回报**，这就是经典能力偏误的预言。两条注记：① 把 δ = corr(educ, ability)·sd(ability)/sd(educ) 代入，标准差恒正，故偏差方向只由 γ·corr(educ, ability) 决定；② 真实回归还含 exper、black 等控制变量——由 **Frisch–Waugh–Lovell 定理**，δ 此时是把控制变量偏掉后、ability 对 educ 回归的**偏**系数，公式 plim β̂₁ = β₁ + γ·δ 不变。

§3.0 分组表里那个不平衡信号（nearc4 两组在 black、exper 上也不同）是同一个问题的另一种面孔：观测到的混杂之外，还有观测不到的。

**工具变量解决它的两个条件**。找一个变量 z（这里是 nearc4：家住 4 年制大学附近），须同时满足：

1. **相关性（relevance）**：z 与 educ 相关——住得近，上大学成本低，读书更久。**可检验**：§3.0 已经看到两组 educ 均值差 0.83 年，正式版就是第一阶段 F 检验（F > 10 的经验法则）；
2. **外生性 / 排除性（exogeneity / exclusion）**：z 只通过 educ 影响 lwage，不直接影响工资，也不与 ε 相关。**不可检验**——家住大学附近往往也意味着劳动力市场更发达、家庭背景更好，z 可能"漏"进工资。这只能靠论证（Card 用了黑人、南方、家境等控制变量缓解）。

**工具变量的选择标准（为自己选题找 z 时的核对单）**。上两个条件是"及格线"，真正为你的研究挑工具时按这张单逐项过：

| 标准 | 问的问题 | 怎么核 | Card 案例里的体现 |
|---|---|---|---|
| ① 相关性 | z 与内生变量足够相关吗 | 第一阶段 F（>10 经验法则；现代标准用 Olea-Pflueger 有效 F，看各潜在扰动水平）；分组均值差做直觉检查 | F=16.7，均值差 0.83 年 |
| ② 排除性 | z 只通过内生变量影响 y，没有"旁路"吗 | **无法统计检验**——靠设计论证 + 敏感性分析；问自己"z 还能通过什么渠道影响 y" | nearc4 可能旁路：当地劳动力市场、家庭区位偏好——用控制变量缓解 |
| ③ 外生性 | z 与误差项（未观测混杂）无关吗 | 同②不可直接检验；过度识别检验（Hansen J）在**多个工具**时间接考察 | 本例恰好识别，J 检验 not_applicable |
| ④ 可行性/可信度 | 这个 z 论文审稿人信吗 | 找先例文献（z 是否被用过、被质疑过）；z 的"随机性"来源可否讲故事 | nearc4 是 Card 原文设计：家庭居住地在校龄期近似外生 |
| ⑤ 单调性（若讲 LATE） | z 对内生变量的作用方向对所有人都一致吗 | 无法检验，靠论证；违反则 LATE 解释失效 | 假设"住得近不会让任何人少读书" |

三条务实经验（方法论自觉，不是操作技巧）：

- **强相关性是买来的，不是免费的**：与内生变量强相关的 z，往往也更可能与 y 有直接关联（相关性②排除性此消彼长）——"管道粗"和"管道漏"常常一起出现，别只盯 F 值高兴；
- **恰好识别的诚实**：一个内生变量配一个工具（本例）时排除性**完全无法检验**，结论的可信度全押在论证上；多放工具能做 J 检验，但每个新工具都在增加排除性风险——"加工具"不是免费的保险；
- **先讲机制再跑回归**：选 z 的顺序应当是"我能讲清 z 影响 educ 的机制、讲不清 z 直接影响 lwage 的机制"，而不是"跑出来 F 大就行"。§4 审计链路里的 `audit_result` 会把这些检查项逐条摆出来，但**论证本身是你的活，不可委托给 AI**。

**两阶段最小二乘的做法**。既然 educ = (educ 中被 z 解释的部分) + (与 ε 纠缠的部分)，那就把干净的部分单独拎出来：

```text
第一阶段（First stage）：  educ = π₀ + π₁·nearc4 + π₂·exper + ... + v
                          → 拿到拟合值 eduĉ（只由外生变量驱动，与 ε 无关）
第二阶段（Second stage）： lwage = β₀ + β₁·eduĉ + β₂·exper + ... + ε
                          → eduĉ 前面的 β₁ 就是 2SLS 估计
```

直觉：eduĉ 只随 nearc4 和外生控制变量变动，用它代替 educ，能力的干扰就被"过滤"掉了。第一阶段 F=16.7 意味着这根"管道"足够粗（不是弱工具），估计才站得住——若 F 很小，eduĉ 几乎只剩噪音，2SLS 会严重偏误且分布失真。

精确地说，第一阶段 F 检验的是 H₀: π₁ = 0（nearc4 对 educ 无预测力）：单工具时 F 恰为 π̂₁ 的 t 统计量的平方（F=16.7 ↔ t≈4.1，p<0.001）。F 越大，educ 的变动中能被 nearc4 系统解释的比例越高。F>10 的要求也能从 2SLS 公式读出：分母是 Var(eduĉ)，工具弱时 eduĉ 几乎只剩噪音、分母极小，分子的轻微污染都会被放大——有限样本偏误大致与 1/F 成正比并向 OLS 偏移，分布也不再正态。

**与上面的公式对接：偏差项为什么消失**。能力偏误公式说，问题归结为一件事——回归变量与能力相关。现在对第二阶段（用 eduĉ 回归）套用同一条 OVB 公式：

```text
① 第二阶段回归：  lwage = β₀ + β₁·eduĉ + 控制变量 + u,   u = γ·ability + ε
② OVB 公式套在 eduĉ 上：  plim β̂₂ₛₗₛ = β₁ + Cov(eduĉ, u) / Var(eduĉ)
③ 看 eduĉ 的成分：它 = π₀ + π₁·nearc4 + π̂₂·exper + …，只是外生变量的线性组合
④ 外生性意味着 nearc4 与每个控制变量都与 ability、ε 不相关：
     Cov(eduĉ, u) = γ·Cov(eduĉ, ability) + Cov(eduĉ, ε) = 0
⑤ 代回 ②：  plim β̂₂ₛₗₛ = β₁    ← 偏差项被构造性归零
```

注意这不是"假设能力消失"——能力还在数据里、还在 ε 里。2SLS 只是切断了能力进入回归变量的通道：把 educ 分解为 eduĉ（z 能解释的部分）与残差（z 解释不了的部分），能力只与残差相关（因为能力而多读的那些书全在残差里），eduĉ 只与 nearc4 和外生控制变量相关。

**估计的代价**。2SLS 识别的是**局部平均处理效应（LATE）**：只对"因 z 而改变 educ 的那部分人"（住得近才多读书的 compliers）有效，不是全人群的平均教育回报；同时估计量方差比 OLS 大（用了 educ 的部分变异）。**弱工具时偏误更糟**——2SLS 会向 OLS 偏移甚至反向。这些"代价"就是为什么 §4 的审计链路要盯住第一阶段 F、Anderson-Rubin 稳健推断和过度识别检验。

> 一句话版本：**educ 与误差项纠缠 → 用一个只影响 educ 的外生变量 z 重造一个干净的 eduĉ → 拿 eduĉ 回归**。表上看三个数：educ 系数（LATE）、第一阶段 F（管道粗不粗）、与 OLS 的差距（偏误有多大）。

### 3.2 让 agent 跑 2SLS

看完数据、明白原理，再回到对话框（仍然全程自然语言——这正是 MCP 路径的意义）：

```text
数据已检查过。现在在 Card (1995) 数据上做 2SLS：
lwage 对 educ 回归，educ 用 nearc4 做工具变量，
控制 exper、expersq、black、south、smsa，报告第一阶段 F。
```

agent 会通过 Code Mode 调用 `tools.statspai.ivreg`（数据已在服务器缓存为 `data_id` 句柄，无需重传）。

### 3.3 对照标准答案（真实实测值）

一次全流程实跑（StatsPAI 1.48.0，2026-12）的输出：

| 指标 | 数值 |
|---|---|
| **educ 系数** | **0.1323** |
| **SE** | **0.0492** |
| 95% CI | [0.0358, 0.228] |
| **第一阶段 F (nearc4)** | **16.72** |
| N | 3,010 |

---

## 4. 审计链路：从"跑出数"到"审稿人姿态"

IV 拟合时传 `as_handle=true` 会拿到 `result_id`（如 `r_e3a9d537`），后续所有审计工具都挂在它上面——**这是 StatsPAI agent-native 设计的核心：结果不是终点，是链式审计的起点**。

### 4.1 假设检查（结果自带）

刚才的 IV 结果里 `assumptions` 部分已经给出：

- `weak_instrument`: **passed**（F=16.72 > 10）
- `overid_test`: **not_applicable**（恰好识别，无法做过度识别检验——带 reason）
- `anderson_rubin_ci`: **not_run**（弱工具稳健推断还没算，`next_calls` 里直接给出了调用参数）

注意它的措辞自觉："declared by the method; not established by this fit——a passed diagnostic is a failure to reject, not a proof"。**诊断通过 ≠ 假设成立**，这是方法论话语，不是免责声明。

### 4.2 逐项审计

让 agent 继续追问（对话示例）：

```text
对刚才那个 IV 结果跑 audit_result，列出文献要求的检查，
缺什么就告诉我缺什么；然后跑 Anderson-Rubin 弱工具稳健检验。
```

agent 会调用 `tools.statspai.audit_result({result_id: "r_..."})`。这个工具的官方说明（StatsPAI 工具目录原文）一句话讲清了它的功能：

> Reviewer-grade audit of a fitted result (result_id from an as_handle=true call): every robustness check the literature expects for the design, with status 'passed|failed|missing|not_applicable' and a suggest_function for each missing one. not_applicable checks (an overid test on a just-identified IV) carry a 'reason' and are left out of n_total.

逐句解码，四个信息点：

1. **输入是拟合时缓存的 `result_id`**——即 `as_handle=true` 的产物，§4 开头说的那个句柄；
2. **清单不是 AI 现场发挥，而是"该研究设计下文献要求的全部稳健性检查"**——内容由方法族（IV / DID / RD…）决定，IV 设计返回弱工具、过度识别、稳健推断这几项；
3. **每项标四态之一**：`passed` / `failed` / `missing` / `not_applicable`；missing 项附 `suggest_function`，直接告诉你下一步调什么；
4. **not_applicable 项带 reason，且不计入分母（n_total）**——比如恰好识别的 IV 做不了过度识别检验（一个工具对一个内生变量，没有多余约束可检），这不是扣分项。

刚才实跑返回的 `summary`（`passed: 2, not_applicable: 1, n_total: 2`）正好实证了第④点：三项检查里那条 not_applicable 没进分母。

**近亲：`tools.statspai.audit`**。工具目录里还有另一个描述几乎相同的条目，官方说明原文：

> Reviewer-grade audit on a result. Returns the literature checklist (parallel-trends test, honest-DID, Bacon decomposition, placebo, balance, ...) with status per item and the concrete suggest_function to call to fill any missing high-importance check.

实测（同一 `result_id` 分别调两者）：输出完全同构——同样的 verdict、同样的检查项、同样的 summary。差别只在签名：`audit` 的 `result_id` 是可选的（也可以直接用 `result` 关键字传入拟合结果，供程序化调用），`audit_result` 的 `result_id` 必填。可以当作**同一审计引擎的两个入口**；本 lab 统一用 `audit_result`——StatsPAI 官方推荐工作流点名的就是它——你在别处见到 `audit` 当等价物处理即可。

---

## 5. 换成你的数据（个人实证入口）

以 W5 经审计确认的方法条目为准。两种典型入口：

**① 从设计出发（推荐）**：

```text
我有一份数据在 <你的文件路径>，研究设计与变量角色是 <treatment/outcome/面板结构>。
先用 StatsPAI 的 detect_design 和 recommend 帮我识别设计、推荐估计器，
说明每个推荐的适用前提；我确认后再跑。
```

**② 从 Stata 迁移**（博士生友好路径）：

```text
把我这条 Stata 命令翻译成 StatsPAI 调用并执行：
reghdfe lwage educ exper, absorb(id year) cluster(id)
```

`from_stata` / `from_r` 工具会返回等价的调用参数（Tier-1 命令已支持：regress / xtreg / reghdfe / ivreg2 / csdid / did_imputation / synth / rdrobust）——翻译不出的命令会给近似建议而不是瞎猜，这本身就是一个"AI 不确定时该坦白"的工程示范。

**产出对接**：跑完的估计用 `sp.regtable()` 导出 Word/Excel/LaTeX（lab.md 第6步），连同 `validation_status` 说明一起，就是里程碑 3.1 的实证交付物。

**动手一次**：跑完 Card 1995（§3）或你自己的数据（本节）后，把导出也走一遍——

```text
把刚才的估计结果用 StatsPAI 导出成出版级表格：
先给我看 markdown 预览，确认无误后再导出 Word 一份（或我指定的 LaTeX/Excel）。
注意：当前版本 MCP 的 result_id 不能直接传给 sp.regtable，
请用 Python 路径（路径 A）：在同一脚本里 fit 之后直接 sp.regtable(m, ...) 导出。
```

注意两点：导出的是**刚才那次估计**的结果（同一脚本内 fit 后立刻导出，数值应与 §3.3 基准一致），不是重新换了数据的拟合；导出文件与 §6 交付清单里的对话记录一起归档，就是里程碑 3.1 的实证交付物。

---

## 6. 交付与检查清单

**交付**（并入 lab.md 主交付物）：

- 注册成功的 `opencode mcp list` 截图/输出
- Card 1995 锚定验证对话记录（含你对照基准值的核实动作）
- 审计链路对话（audit）
- 个人数据的 detect/recommend 或 from_stata 对话

**验收检查点**：

- [ ] 我能说清路径 A（agent 写代码调 `sp.ivreg`）与路径 B（MCP 工具调用）的区别及各自适用场景
- [ ] 我能说出为什么 MCP 注册要用 Python 解释器的**绝对路径**
- [ ] agent 报出 0.1323 后，我能在 1 分钟内说出两种独立核实手段
- [ ] 建模前我先让 agent 跑了 `describe_data`，能说出数据画像里**至少一个**会影响后续建模决定的发现（如缺失、取值范围、虚拟变量编码）
- [ ] 我能说出"内生变量"的定义（与误差项相关的解释变量），并用"谁选的 x、共同因素是否也影响 y"两个问题判别自己研究里的内生变量
- [ ] 我能说出 IV 有效性的两个及格条件（相关性、排除性）以及哪条可检验、哪条只能论证
- [ ] 为自己的研究找工具变量时，我会先过 §3.1 的五条选择标准核对单，并理解"强相关与排除性此消彼长"的权衡
- [ ] 我看到了结果里的 `data_provenance` 和 `replay` 字段，知道它们对应"可审计性"的哪项要求
- [ ] 我用 `sp.regtable()` 实际导出过一次表格（Python 路径：同一脚本内 fit 后导出），能说出 Word/Excel/LaTeX 各自的用途场景，并知道当前版本 MCP 的 `result_id` 不能直接链给 `sp.regtable`
- [ ] 我知道 `assumptions.checks` 里 `not_applicable` 和 `not_run` 的区别（前者带 reason 不计入分母，后者是"该跑还没跑"）

**卡住了**：

- 连接问题 → 先 `/mcps` 看状态，再查本文 2.4 排错清单 → 问 AI（附 `opencode mcp list` 输出与报错）→ 同学互助 → 举手教师
- 找不到合适工具 → 让 agent 用 `search_functions` 搜任务关键词，再 `describe_function` 看参数
- 结果被质疑可信度 → 展示 `validation_status` / evidence 字段与 replay 代码，这是你的证据链
