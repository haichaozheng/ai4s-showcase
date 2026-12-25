# Week 08 仿真实验：用 Mesa + LangGraph + Streamlit 搭一个舆论极化仿真系统

> 对应 Week 08 第 3 节「案例引入」（plan.md 教学步骤 10）：把 `polarization-sim-case/` 案例做成实验——先分别读懂三件套（Streamlit / Mesa / 网络与极化指标），再按设计方案完成一个**自己的基础仿真系统**。
>
> **引用文档**：[`design-polarization-sim.md`](./design-polarization-sim.md)——本案例的完整设计方案（15 节 + 附录），是本实验的"教科书"。正文所有设计决策、代码细节、验收标准都回链到它（记作「设计文档 §N」），本文不重复其论证，只讲**怎么读、怎么跑、怎么照着做**。
>
> **参照实现**：[`polarization-sim-case/`](./polarization-sim-case/)——可跑、可测、可改的完整案例：Streamlit 控制台（10 个 tab）+ Mesa 世界层 + LangGraph 心智图 + `run.json` 运行工件；pytest 82 例全绿。
>
> 前置：[`langgraph-intro-lab.md`](./langgraph-intro-lab.md)（StateGraph 节点 / 条件边）；本文 §1–§3 不依赖其他实验文档。

## 实验目标

完成后你应能：

- 说清三层分工与**唯一结合缝**：Streamlit 当配置台与可视化、Mesa 当"世界"、LangGraph 当每个 agent 的"心智"；结合缝只有一处——`Agent.step()` 里调一次 `graph.invoke()`（设计文档 §2）
- 用 Streamlit 搭一个「侧栏配置 → 运行按钮 → 图表」的最小应用，并解释它的**重跑模型**与 `st.session_state` 的作用
- 用 Mesa 3.x 写一个最小世界（Model / Agent / NetworkGrid / AgentSet 调度），说出 3.x 相对 2.x 的四个关键 API 差异
- 解释四种网络拓扑各自对应的社会结构；用案例的 `metrics.py` 计算极化指标，并说明 `cross_cutting_ratio` 为什么是"结构自变量"
- 读懂参照实现的模块地图（`src/mind|world|runner|viz|llm`），指出每个模块对应设计文档的哪一节
- **按设计方案完成一个基础仿真系统的设计文档，并沿三条实现路线之一做出最小实现**（§4，本实验的主作业）
- 说明成本模型 `N agents × T rounds × K 次调用` 与 mock 后端的定位（设计文档 §5）

**全景图（一句话架构）**：

```mermaid
flowchart TB
    subgraph UI["Streamlit · 配置台 + 可视化（app.py）"]
        S1["侧栏配置 → cfg dict"]
        S2["10 个 tab：网络回放 / 极化曲线 / 认知轨迹 / 访谈 / 评论流 / A-B 对比 …"]
    end
    subgraph WORLD["Mesa · 世界层（src/world/）"]
        M1["PolarizationModel：网络 / 轮次推进 / 干预钩子"]
        M2["OpinionAgent × N"]
        M3["metrics + DataCollector"]
    end
    subgraph MIND["LangGraph · 心智层（src/mind/，共享模板图）"]
        G["perceive → retrieve_memory → reflect → decide"]
    end
    LLM[("LLM：mock（零成本）/ OpenAI 兼容端点")]
    R[("run.json：config + seed + 轨迹 + 成本")]

    S1 --> M1
    M1 --> M2
    M2 -- "Agent.step()：唯一结合缝 graph.invoke()" --> G
    G --> LLM
    M3 --> R
    R --> S2
```

## 0. 环境准备

在仓库根激活 `.venv`（Python 3.13）。案例依赖（mesa / streamlit / langgraph / networkx / plotly / pandas / pyyaml / openai）仓库根 `.venv` **已全部装好**，案例自带的 `polarization-sim-case/requirements.txt` 只是版本锁定的备查清单，无需重复安装。

```powershell
cd ai4s/weeks/week08
python -c "import importlib.metadata as m; print('mesa', m.version('mesa'), '| streamlit', m.version('streamlit'), '| langgraph', m.version('langgraph'), '| networkx', m.version('networkx'), '| plotly', m.version('plotly'))"
# 预期：mesa 3.5.5 | streamlit 1.65.0 | langgraph 1.3.6 | networkx 3.7 | plotly 7.1.0
```

**三步冒烟测试**（教师课前已跑通；你跑一遍确认环境一致）：

```powershell
cd ai4s/weeks/week08/polarization-sim-case
python -m pytest -q              # ① 82 例全绿（网络/指标/心智图/世界/运行器/LLM/可视化）
python examples/run_basic.py     # ② 无头最小运行：10 agent × 4 轮，mock 后端，零成本
streamlit run app.py             # ③ 打开仿真控制台（默认端口 8501，Ctrl+C 停止）
```

**两种认知后端**（设计文档 §5、案例 README）：

| 后端 | 配置 | 用途 |
|---|---|---|
| `mock`（默认） | 无需任何 key | 确定性规则模拟认知：测试、演示、零成本跑通全管线 |
| `openai` | 侧栏选模型来源 + 填 API Key，或环境变量 `POLARSIM_LLM_API_KEY`（无头运行） | 真实 LLM（学校网关 `http://llm.swufe.edu.cn/v1` 或 DeepSeek 官方 API，详见案例 README「学生怎么配真实后端」） |

> 本文 §1–§3 的全部示例与练习**零成本、不需要任何 key**（mock 或纯代码）；§4 作业路线 C 才涉及真实 LLM 与成本管理。
>
> ⚠️ 学校网关的模型名必须带提供商前缀（`Qwen/…`、`deepseek-ai/…`），裸名会 503 `model_not_found`。API Key 绝不进 git、绝不写进 `run.json`（只存会话内存或环境变量）。

## 1. Streamlit 介绍：把 Python 脚本变成网页应用

### 1.1 Streamlit 是什么、为什么适合做仿真控制台

Streamlit 让你**只用 Python 脚本**就得到一个网页应用——不写 HTML/JS/CSS，零前端。对"配置 → 运行 → 看结果"的仿真应用，它是最短路径：侧栏放配置控件、主区放图表，一个脚本全包（设计文档 §8 选型：Web UI = streamlit）。

它的执行模型有一条必须理解的规则：

> **每次用户与控件交互，整个脚本从头到尾重跑一遍。**

重跑意味着普通变量保不住结果——所以要有 `st.session_state`：一个跨 rerun 存活的会话级字典。写 Streamlit 脚本的正确姿势是"幂等渲染"：**读配置 → （按需）计算 → 渲染**，把需要跨交互保留的东西放进 `session_state`。

### 1.2 核心组件速查

| 组件 | 用途 | 本案例用在哪 |
|---|---|---|
| `st.sidebar.slider` / `selectbox` / `toggle` / `number_input` / `text_input` | 侧栏配置控件，返回 Python 值 | 侧栏 = 配置台：agent 数 / 拓扑 / 轮数 / 干预开关 / 评论可见性滑杆（设计文档 §4.1–4.2） |
| `st.sidebar.button` | 按钮，点击触发 rerun 并返回 True | 「▶️ 运行仿真」「🔌 测试连接」 |
| `st.tabs([...])` | 主区分标签页 | 10 个结果 tab（见 §1.4） |
| `st.session_state` | 跨 rerun 的会话状态 | 分轮渲染中间结果、长跑不白屏（设计文档 §4.4、§11.1） |
| `st.progress` / `st.spinner` | 进度条 / 转圈 | 运行中实时过程面板 |
| `st.plotly_chart` / `st.dataframe` | 图表 / 表格 | 极化曲线、指标对照表、立场分布 |
| `st.components.v1.html` | 嵌入任意 HTML/JS | vis-network 网络图、mermaid 心智图（设计文档 §4.3、§11.5） |

> 版本提示：streamlit 1.65 起 `use_container_width=True` 已弃用（2025-12-31 后移除），新代码用 `width="stretch"`。读案例代码时两种都见得到，自己写时请用新写法。

### 1.3 最小示例：配置面板 + 极化曲线

把下面代码存成 `week08/sim_app_min.py` 运行（不需要 API key）。它演示 Streamlit 的三件基本事：侧栏配置 → 按钮触发 → 图表渲染：

```python
import random
import statistics

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="最小舆论极化仿真", layout="wide")

# ---------- 侧栏：配置面板 ----------
st.sidebar.header("⚙️ 仿真配置")
n = st.sidebar.slider("agent 数", 5, 50, 12)
rounds = st.sidebar.slider("轮数", 2, 20, 6)
seed = st.sidebar.number_input("随机种子", 0, 9999, 42)
run = st.sidebar.button("▶️ 运行仿真", type="primary")

# ---------- 主区 ----------
st.title("最小舆论极化仿真（mock 规则）")
st.caption("每轮每人随机遇到一位全场陌生人，立场向对方加权靠拢——均场版意见动力学")

if run:
    rng = random.Random(int(seed))
    ops = [rng.choice([-0.7, 0.7]) for _ in range(int(n))]  # 双峰初始立场
    std_hist = [statistics.pstdev(ops)]
    for _ in range(int(rounds)):
        ops = [0.8 * o + 0.2 * rng.choice(ops) for o in ops]
        std_hist.append(statistics.pstdev(ops))
    st.session_state["std_hist"] = std_hist   # 结果存进会话状态，rerun 后仍在
    st.session_state["ops"] = ops

if "std_hist" in st.session_state:
    st.subheader("逐轮立场标准差（极化指数）")
    fig = go.Figure(
        go.Scatter(y=st.session_state["std_hist"], mode="lines+markers",
                   hovertemplate="第 %{x} 轮 · std=%{y:.3f}<extra></extra>")
    )
    fig.update_layout(height=350, xaxis_title="轮次", yaxis_title="立场标准差")
    st.plotly_chart(fig, width="stretch")

    st.subheader("末轮立场分布")
    st.dataframe(
        pd.DataFrame({"agent": range(len(st.session_state["ops"])),
                      "opinion": [round(o, 3) for o in st.session_state["ops"]]}),
        width="stretch", hide_index=True,
    )
else:
    st.info("在侧栏点「▶️ 运行仿真」开始。")
```

运行（在 `week08/` 目录下）：

```powershell
streamlit run sim_app_min.py
```

**观察三点**：

1. **侧栏控件就是配置源**：`n` / `rounds` / `seed` 是普通 Python 值——案例里这些值被组装成 cfg dict 传给仿真后端（`src/presets.py` 的 `make_cfg()` 是配置 schema 的唯一来源，设计文档 §4.2）
2. **按钮触发 rerun，结果必须进 `session_state`**：点「运行」→ 脚本重跑 → `if run:` 分支计算 → 存入 `session_state`；没有它，下一次交互重跑时结果就丢了
3. **seed 决定一切**：同 seed 同配置 → 曲线完全相同（可复现性的最小演示，设计文档 §6）

> 进阶（选读）：Streamlit 官方提供 `streamlit.testing.v1.AppTest`，可以**无头运行**你的应用并模拟点击——`at.sidebar.button[0].click().run()` 后断言 `not at.exception`。给仿真应用写测试时非常有用。

### 1.4 案例怎么用 Streamlit（对照 `polarization-sim-case/app.py` 与设计文档 §4）

| 设计文档 | 案例落点 |
|---|---|
| §4.1 页面布局 | 侧栏配置 + 主区 10 个 tab：🧭 环境与配置 / 🕸️ 网络回放 / 📈 极化曲线 / 🧠 认知轨迹 / 🎙️ agent 访谈 / 💬 评论流 / ⚖️ A-B 对比 / 🔬 场景对比 / 🗂️ 运行历史 / 🧩 心智图结构 |
| §4.2 配置 schema | 侧栏每个控件对应 cfg 的一个字段；`presets.py DEFAULT_CFG` + `make_cfg(**overrides)` 深拷贝覆盖 |
| §4.3 可视化 | 网络图用 `st.components.v1.html` 嵌 vis-network（力导向、颜色=立场、大小=度数）；曲线用 plotly |
| §4.4 进度与异步 | 跑前「环境与配置」tab 零 LLM 预览；跑中实时过程面板（进度 + 逐轮指标 + 实时网络 + 逐 agent 决策日志，`session_state` 分轮渲染） |
| §4.5 run artifact | 每次运行存 `runs/<时间戳>_seed<seed>/run.json`；「运行历史」tab 重载旧结果对比 |
| §4.6 HITL 按钮 | 「运行 → 看结果 → 决定干预 → 再运行」循环 = human-in-the-loop 的按钮版；与 LangGraph `interrupt` 的概念对照见设计文档 §4.6、§10.3 |

## 2. Mesa 原理介绍：仿真的"世界"层

### 2.1 ABM 五件套

Mesa 是 Python 的成熟 ABM（agent-based modeling，基于主体的建模）引擎。五个核心概念：

| 概念 | Mesa 对应 | 本案例落点（`src/world/`） |
|---|---|---|
| **Model** | `mesa.Model` | `PolarizationModel`：世界本体——网络、轮次推进、干预钩子、数据采集 |
| **Agent** | `mesa.Agent` | `OpinionAgent`：一个有立场、有记忆、有"心智"的意见持有者 |
| **Space（空间）** | `mesa.space.NetworkGrid` | 网络即互动空间：agent 放在节点上，只能与邻居互动 |
| **Scheduler（调度）** | `model.agents`（AgentSet） | `shuffle_do("step")`：每轮随机顺序激活所有 agent |
| **DataCollector** | `mesa.DataCollector` | 每轮采集极化指标 → pandas → 曲线 |

一句话分工（设计文档 §2）：**Streamlit 是"界面/配置"，Mesa 是"现成仿真引擎"，LangGraph 是"自造 agent 心智图"——三者各占一层，谁也不替代谁。**

### 2.2 Mesa 3.x 关键点（写代码前必看）

案例代码按 Mesa 3.x 官方迁移指南核实（设计文档 §3.2 警告框）。3.x 相对 2.x 的四个关键差异——网上大量 Mesa 教程还是 2.x 写法，照抄会报错：

1. **Model 的随机源经 `super().__init__()` 传入**。3.5 起用 `rng=`（`seed=` 已弃用，传了会出 FutureWarning）：`super().__init__(rng=seed)`。案例 `model.py` 即此写法（`rng=seed` 同时兼容传 None）
2. **Agent 不再传 unique_id**：`super().__init__(model)`，id 自动分配（从 1 起）
3. **Time / schedule 模块已废弃**：`RandomActivation` 等调度器没了，改用 `model.agents`（AgentSet）的 `shuffle_do("step")` / `do("step")`
4. **agent 创建即自动注册**进 `model.agents`，无需 `schedule.add()`；`model.agents` 只读

### 2.3 最小示例：12 个 agent 的意见世界

把下面代码存成 `week08/mini_world.py` 运行（不需要 API key）。无 LLM、纯规则、零成本——这是"网络 + agent + 时间推进"的最小完整世界：

```python
import random
import statistics

import networkx as nx
import mesa
from mesa.space import NetworkGrid


class RuleAgent(mesa.Agent):
    """一个有立场的 agent：每轮与邻居立场加权平均（趋同规则）。"""

    def __init__(self, model, opinion: float):
        super().__init__(model)  # Mesa 3.x：unique_id 自动分配，不传
        self.opinion = opinion

    def step(self):
        nbs = [
            a.opinion
            for a in self.model.grid.get_neighbors(self.pos, include_center=False)
        ]
        if nbs:
            self.opinion = 0.8 * self.opinion + 0.2 * statistics.fmean(nbs)


class MiniWorld(mesa.Model):
    def __init__(self, n: int = 12, seed: int = 42):
        super().__init__(rng=seed)  # Mesa 3.5：rng= 取代已废弃的 seed=
        G = nx.watts_strogatz_graph(n, 4, 0.3, seed=seed)
        self.grid = NetworkGrid(G)
        rng = random.Random(seed)
        for i in range(n):
            op0 = rng.choice([-0.7, 0.7])  # 双峰初始立场
            a = RuleAgent(self, op0)
            self.grid.place_agent(a, i)  # 节点标号 = 位置

    def step(self):
        self.agents.shuffle_do("step")  # Mesa 3.x：AgentSet 取代 schedule


if __name__ == "__main__":
    model = MiniWorld()
    print("agent 数:", len(model.agents), "；边数:", model.grid.G.number_of_edges())
    for r in range(6):
        model.step()
        ops = [a.opinion for a in model.agents]
        print(f"第 {r + 1} 轮：mean={statistics.fmean(ops):+.3f}  std={statistics.pstdev(ops):.3f}")
```

运行：`python mini_world.py`（在 `week08/` 目录下）。实测输出：

```
agent 数: 12 ；边数: 24
第 1 轮：mean=-0.482  std=0.404
第 2 轮：mean=-0.489  std=0.319
第 3 轮：mean=-0.497  std=0.253
第 4 轮：mean=-0.501  std=0.203
第 5 轮：mean=-0.502  std=0.166
第 6 轮：mean=-0.504  std=0.136
```

**观察：规则是引擎。** 趋同规则（与邻居平均）下，双峰初始立场逐轮收敛，std 从 0.404 降到 0.136——**共识**。把 `step()` 里那一行规则换掉，世界命运立刻改变：

- 「远离邻居」（对比规则）→ 立场分化加剧 → **极化**
- 「刷到的评论几乎全同阵营 → 朝己见推一小步」（回音激化，案例 mock 的 `ECHO_STEP=0.03` / `ECHO_THRESHOLD=0.2`）→ **回音室 ↑**

案例的 MockLLM 正是「对比固守 + 回音激化」两条规则（`src/llm/client.py`），所以 mock 后端零成本就能演示极化上升的机制；而真实 LLM 后端的原生 RLHF 倾向是礼貌中庸 → 向中心收敛（设计文档 §14 实测 0.66→0.58）——**两个后端可能给出相反结论**，这是本案例最重要的教学点之一（§6 反思题 3）。

### 2.4 DataCollector 一句话

每轮 `model.step()` 末尾调 `datacollector.collect(model)`，把指标函数（读全体 agent 立场 + 网络）的结果存进 DataFrame：`model.datacollector.get_model_vars_dataframe()` → pandas → plotly 曲线。案例的指标计算见 §3.3。

### 2.5 案例怎么用 Mesa（`src/world/` 模块地图）

| 文件 | 职责 | 设计文档 |
|---|---|---|
| `model.py` | `PolarizationModel`：组装（personas / 网络 / 初始立场 / 干预钩子 / 轮次推进）；`assign_personas` 姓名补位；议题加载 | §3.2 |
| `agents.py` | `OpinionAgent.step()`：感知邻居立场与评论 → 心智图 `invoke` → 写回立场/记忆 → `model.record()` 留痕 | §3.1–3.2 |
| `network.py` | `build_network`：networkx 四种拓扑；`compute_layout`：布局**只算一次**、全程固定 → 轮次回放时节点不动、只有颜色变 | §3.2、§11.1 |
| `metrics.py` | 极化指标五件套（§3.3） | §3.2 |
| `interventions.py` | 事实核查 / 破茧（echo_break）干预钩子 | §3.4 |

**唯一结合缝**：`OpinionAgent.step()` 里调一次 `self.mind.invoke({...})`。心智图（LangGraph）只定义一次、所有 agent 共享模板，各自用自己的状态 invoke——Mesa 管"世界怎么转"，LangGraph 管"每个 agent 怎么想"，接口只有这一个函数调用。这就是设计文档 §2 说的"逐层解耦"。

## 3. 社交网络模拟与观点极化指数介绍

### 3.1 网络 = 仿真空间：四种拓扑

网络决定"谁能influence谁"。案例用 networkx 生成拓扑、`NetworkGrid` 承载（节点标号 = agent 位置）：

| 拓扑 | 参数 | 生成器 | 对应社会结构 |
|---|---|---|---|
| `small_world` | `k, p` | Watts–Strogatz | 熟人网络（最常用）；配合 bimodal 奇偶交替 = 跨群接触结构 |
| `random` | `p` | Erdős–Rényi | 随机社交 |
| `scale_free` | `m` | Barabási–Albert | 大V / influencer 网络（ hub-and-spoke） |
| `community` | `groups, k_intra, bridges` | 案例自实现（`_community_graph`） | **分群网络 = 回音室结构前提**：簇内 small-world 子图 + 环兜底连通，组间 `bridges` 条随机桥边（默认 1 保连通；0 = 纯回音室）。camp（阵营）按同一套切分公式派生 → 「community + bimodal」自动等于「立场按簇对齐」 |

阵营（camp）的派生规则：`community` 拓扑 → 社区归属；其余拓扑 → 索引奇偶（设计文档 §4.2 注释）。camp 是 `cross_cutting_ratio` 等结构指标的分母。

### 3.2 意见动力学：规则是引擎

- **立场量表**：`[-1, +1]`，一律指"对议题（topic）的态度"——-1 强烈反对 … +1 强烈支持。议题必须显式注入 prompt（设计文档 §3.1：辩题不明时模型只会退回中庸）
- **三类经典互动规则**（§2.3 已亲手见过第一类）：
  1. **趋同/同化**：向邻居平均 → 共识收敛
  2. **对比**：听到相异观点 → 排斥、向反方向固守 → 极化
  3. **回音激化**：只听到同派 → 每轮朝己见小步移动（wording-radical shift / 群体极化）
- **理论锚点**（课堂讨论用，详见设计文档 §3.1、§14）：
  - **两级传播**（Lazarsfeld & Merton 1944；Katz & Lazarsfeld 1955）：意见不是直接从媒体流向大众，而是经"意见领袖"中转 → 案例的 `degree_weighted` 度数加权发言权（枢纽高频发言、普通人低频但不被永久禁言）是它的软版本
  - **接触假说**（Allport 1954）：跨群接触在"好条件"（地位平等、共同目标、非竞争）下减少偏见 → 「跨群接触」场景预期极化 ↓（真实 LLM 实测 0.74→0.57）
  - **群体极化 / 回音室**（Sunstein 2017；Cinelli et al. 2021）：同质化信息流放大极端 → 「回音室」场景（mock 演示 ↑ 机制；真实 LLM 是否 ↑ 是经验问题，不预设 prompt 引导）

### 3.3 聚焦：极化指数 0.739 与簇数 2 是怎么算出来的（`src/world/metrics.py`）

先跑 `python examples/run_basic.py`，看每轮打印的这一行：

```
第 1/4 轮 · 极化指数 0.739
```

这行来自 `examples/run_basic.py` 的回调——逐轮过程显示只保留一个数：**极化指数**。别被这一个数骗了：在 `metrics.py` 里，`polarization` 就直接定义为立场的总体标准差 `pstdev`——"极化指数"这个社会科学概念，底层就是一个统计学量。簇数与标准差同样每轮都计算、写进 `run.json`（「📈 极化曲线」「⚖️ A-B 对比」等分析 tab 与逐轮指标对照表里仍能看到），只是不再在逐轮显示行里重复。下面把这两个量（极化指数、簇数）各自拆开讲透。

#### ① 极化指数 = 全体立场的标准差（pstdev）

`metrics.py` 里的核心三行：

```python
mean = statistics.fmean(opinions)                       # 平均立场
std = statistics.pstdev(opinions) if n > 1 else 0.0     # 总体标准差
polarization = std                                      # 极化指数 ≡ 标准差
```

**直觉**：立场在 `[-1, +1]` 量表上，标准差量的是"大家离平均立场有多远"。大家都挤在中间 → std 小 → 无分化；一半人在 -1 附近、一半人在 +1 附近 → std 大 → 双峰对立。

**0.739 是什么水平？** 用几个基准锚定（都可用 §3.4 的 `opinion_stats` 手算验证）：

| 立场分布（10 人） | polarization | 读法 |
|---|---|---|
| 全部 ±1 对半开（`[-1]*5 + [1]*5`） | **1.000** | 量表上限：完全双峰对立 |
| 全部 ±0.7 对半开（双峰初始 `center=0.7`） | **0.700** | 案例默认初始水平 |
| 0.739（run_basic 第 1 轮实测） | **0.739** | 初始双峰 ±0.7 叠加抽样噪声（理论值 ≈0.716）；随后 mock 回音激化逐轮推峰：0.739 → 0.779 → 0.821 → 0.862 |
| 均匀铺满 [-1, 1]（无结构） | ≈ **0.581** | 随机噪声的"背景极化" |
| 全部趋同（std ≈ 0.03） | ≈ **0.03** | 共识/中庸 |

两个要点：

- **量表有界 → 指标天然有界**：立场 ∈ [-1,1]，pstdev 最大就是 1（±1 对半开时取到），所以 polarization ∈ [0,1]，不需要归一化。这是"选标准差当极化指数"的原因——它自带可解释的上限
- **用总体标准差 `pstdev` 而非样本标准差 `stdev`**：这 10 个 agent 就是"全体人口"，不是从更大总体里抽的样本，除以 n 而非 n-1（n ≤ 50 的课堂规模下两者差异也很小，但概念上要选对）

#### ② 簇数 n_clusters = 排序后按"断口"切分

这是最容易被表格一句话糊弄过去的指标，其实算法只有五行代码（`metrics.py` 原文）：

```python
GAP = 0.5                      # 断口阈值：相邻排序立场差超过它 → 新簇

srt = sorted(opinions)         # 第 1 步：全体立场升序排序
clusters = 1                   # 第 2 步：起点 1 簇
for a, b in zip(srt, srt[1:]): # 第 3 步：扫描每对相邻值
    if b - a > GAP:            # 第 4 步：差超过 0.5 = 一个"断口"
        clusters += 1          # 第 5 步：断口数 + 1 = 簇数
```

**一句话**：`簇数 = 1 + 断口数`，断口 = 排序后相邻两个立场差 > 0.5 的地方。它回答的是"场上有几拨人"，不是"离得多远"。

**用真实数字走一遍**。取一组 10 人立场（左派 5 人 + 右派 5 人）：

```
排序后：-0.82  -0.74  -0.70  -0.61  -0.55 │ 0.58  0.66  0.72  0.79  0.85
相邻差： 0.08   0.04   0.09   0.06  【1.13】 0.08   0.06   0.07   0.06
```

9 个相邻差里只有 1 个超过 0.5（中间那道 1.13 的鸿沟）→ 簇数 = 1 + 1 = **2**。这就是 run_basic 里「簇数 2」的典型来源：两个阵营各自抱团的"双峰社会"。此时 `opinion_stats` 返回：

```python
{'mean': 0.018, 'std': 0.7084, 'polarization': 0.7084, 'n_clusters': 2, 'extremist_fraction': 1.0}
```

**再看一个反例**：往右派里放一个中间派（把 0.58 换成 0.02）：

```
排序后：-0.82  -0.74  -0.70  -0.61  -0.55 │ 0.02 │ 0.66  0.72  0.79  0.85
相邻差： 0.08   0.04   0.09   0.06  【0.57】 【0.64】 0.06   0.07   0.06
```

现在有**两个**断口（-0.55→0.02 差 0.57，0.02→0.66 差 0.64）→ 簇数 = 1 + 2 = **3**：左派、中间派、右派三拨人。而它的 polarization = 0.6835，只比上一组低了一点点——**标准差对"多出一小撮中间派"不敏感，簇数敏感**。这就是两个指标必须配对读的原因（见 ③）。

**边界情况（读曲线时心里要有数）**：

- **GAP 是启发式，不是聚类算法**：它不做 k-means、不管密度，就是"排序找鸿沟"。0.5 这个阈值对应"半个量表宽度"——立场差半格以上就不算同一拨人，可解释但不唯一；改 `GAP` 值结果就变
- **两簇尾巴相交时会被误判为 1 簇**：初始立场 `center ≤ 0.5` 时（双峰不够开），n=10 下约 16% 的运行两簇尾巴相交、没有断口 → 簇数报 1，但 std 照常偏高（设计文档 §14 已记录此坑）。所以「簇数 1」不等于「没有极化」
- **孤立离群值会凭空多出一簇**：9 人抱团 + 1 人极端 → 断口 ×2 → 簇数 3。小样本（n=10）下一个人的意见就能改变簇数
- **簇数对"人数"不敏感、对"位置"敏感**：每簇加人不会加簇；簇整体平移越过鸿沟才会

#### ③ 为什么极化指数和簇数要配对读

| 组合 | 读法 |
|---|---|
| std 高 + 簇数 2 | 经典极化：两派对立（run_basic 第 1 轮的 0.739 · 2） |
| std 高 + 簇数 ≥3 | 极化且有中间派/小派系在两峰之间 |
| std 低 + 簇数 1 | 共识或中庸（§2.3 趋同规则的终点：std 0.136） |
| std 低 + 簇数 ≥2 | 少见：大家都挤在中间却被断口切开——检查 GAP 阈值 |
| std 高 + 簇数 1 | 不可信信号：大概率是两簇尾巴相交（center 太小时），看分布直方图确认 |

**单看 std 不知道"几拨人"，单看簇数不知道"分得多开"**——极化曲线（std）+ 簇数 + 立场直方图三件套一起看，才是"看着极化发生"的完整读法（§3.5）。

#### ④ 其余三个指标速查

| 指标 | 定义 | 对应现象 |
|---|---|---|
| `extremist_fraction` | `|立场| > 0.5` 的人数比例 | 极端化程度（上面两组例子里分别是 1.0 和 0.9） |
| `mean_neighbor_diff` | 每条边两端立场的绝对差均值 | 邻里分歧度（边上观点张力） |
| `cross_cutting_ratio` | 连接**异阵营**端的边占比 | **结构自变量**：跨群接触结构 ≈ 0.6+，回音结构 ≈ bridges/总边数。「为什么一个 ↓ 一个 ↑」的答案就在这一行 |

前两个读"结果"（意见分布长什么样），`cross_cutting_ratio` 读"结构"（信息流通道长什么样）——**结构决定信息流，信息流决定走向**。每轮算一次进 DataCollector → `run.json` 的 `rounds[].metrics` → 曲线。

### 3.4 最小示例：拓扑对比 + 指标计算

把下面代码存成 `week08/net_metrics.py` 运行（不需要 API key）。复用案例的 `build_network` 与 `metrics`（顺带认识案例的包结构）：

```python
import pathlib
import sys

CASE = pathlib.Path(__file__).resolve().parent / "polarization-sim-case"
sys.path.insert(0, str(CASE))

from src.world.network import build_network
from src.world import metrics as M

N = 12

# 1) 跨群接触结构：small_world + 奇偶交替阵营
G1 = build_network("small_world", {"k": 4, "p": 0.3}, N, seed=42)
camps1 = {i: i % 2 for i in range(N)}  # 奇偶 = 两个阵营
print("small_world  跨群暴露率:", M.cross_cutting_ratio(G1, camps1))

# 2) 回音室结构：community 分群（簇内密/簇间疏，bridges=1）
G2 = build_network("community", {"groups": 2, "k_intra": 3, "bridges": 1}, N, seed=42)
camps2 = {i: min(1, (i * 2) // N) for i in range(N)}  # 与 _community_graph 同一套切分公式
print("community    跨群暴露率:", M.cross_cutting_ratio(G2, camps2))

# 3) 极化指标：双峰初始立场 vs 趋同立场
bimodal = [-0.7] * 6 + [0.7] * 6
print("双峰立场指标:", M.opinion_stats(bimodal))

flat = [0.05, -0.04, 0.02, 0.0, -0.03, 0.04]
print("趋同立场指标:", M.opinion_stats(flat))
```

运行：`python net_metrics.py`。实测输出：

```
small_world  跨群暴露率: 0.5833
community    跨群暴露率: 0.0526
双峰立场指标: {'mean': 0.0, 'std': 0.7, 'polarization': 0.7, 'n_clusters': 2, 'extremist_fraction': 1.0}
趋同立场指标: {'mean': 0.0067, 'std': 0.0335, 'polarization': 0.0335, 'n_clusters': 1, 'extremist_fraction': 0.0}
```

**观察**：

1. 两种结构的跨群暴露率差一个数量级（0.58 vs 0.05）——这就是「🔬 场景对比」tab 里两条镜像曲线的**结构原因**：接触场景里 agent 的邻居多为对面阵营，回音室里几乎全是同派
2. 双峰立场 → polarization=0.7、2 簇、极端者 100%；趋同立场 → 0.03、1 簇。指标把"分布形状"翻译成可画曲线的数
3. 注意：`from src.world import metrics` 会触发案例包的 `__init__.py`，连带加载 mesa / langgraph / pandas 全依赖链（约 1–2 秒）。能用，但这也是个包设计教训：`__init__.py` 里做重导入会让"只想用一个纯函数"的调用方付出全量代价

### 3.5 从指标到曲线（设计文档 §11）

逐轮指标 → DataCollector → `run.json` 的 `rounds[].metrics` → Streamlit 渲染：极化曲线（干预轮画竖线）、立场分布直方图（双峰性演化）、轮次滑块回放（节点位置固定、颜色随立场变 → "看着极化发生"）、A/B 双曲线叠加。**前端纯渲染、无状态**——所有面板都从 run.json 读，这是"可审计可复现"的落地方式（设计文档 §6、§11.5）。

## 4. 仿真实验设计方案（本实验主作业）

> 作业要求：**根据设计方案（`design-polarization-sim.md`）设计一个基础的仿真系统**——先交设计文档（§4.4 模板），再沿一条实现路线做出最小实现（§4.5 验收）。

### 4.1 先读设计文档：阅读指引

设计文档 15 节不短，按"你现在的任务需要什么"来读：

| 你要回答的问题 | 读哪节 |
|---|---|
| 三层架构是什么、为什么这样分工、结合缝在哪 | §1–§2 |
| 心智图怎么建（状态/节点/条件边/评论流通/persona 设计） | §3.1、§3.3 |
| 世界层代码怎么写（Mesa 3.x 四个差异点） | §3.2 |
| 干预与反事实怎么做 | §3.4 |
| 界面与配置 schema、run.json、HITL 按钮 | §4 |
| 成本怎么控（N×T×K） | §5–§6 |
| 教学递进路线（P1 裸调用 → P2 图 → P3 界面 → P4 反事实） | §9 |
| 怎么让学生"看见" LangGraph 的价值（对照 + 消融） | §10 |
| 可视化与分析设计（回放/轨迹/访谈/场景对比） | §11 |
| 风险与设计决定（为什么真实后端不加极化引导、议题为什么这么定） | §14 |
| 验收标准 | §15 |

### 4.2 作业规格：设计一个基础仿真系统

**骨架五件套**（agent + 网络 + 规则 + 干预 + 裁决点）——你的系统必须能填进这五格：

| 骨架 | 你的设计里填什么 |
|---|---|
| **agent** | 几个？什么人（persona）？每轮怎么"想"（mock 规则 or 心智图）？ |
| **网络** | 什么拓扑、什么参数？阵营怎么派生？ |
| **规则** | 意见怎么变？（趋同/对比/回音激化/你的领域规则）评论流通开不开？ |
| **干预** | 至少一个可开关的干预 + A/B 对比设计（同 seed 跑两次） |
| **裁决点** | 人在哪里判断？（Streamlit 按钮循环 = interrupt 对照，设计文档 §4.6） |

**选题二选一**：

- **题一（默认）· 舆论极化变体**：沿用案例骨架，换一个角度回答研究问题。例如：换议题（设计文档 §14 给了强框架 vs 中立框架的对照臂）、换初始立场强度（`center` 0.4–0.8 当自变量）、换拓扑（bridges 0/1/3）、开/关发言权（`degree_weighted`）、加一个你自己的干预
- **题二（自由）· 迁移到自己的课题**：把五件套骨架套到你的研究领域——技术扩散、规范涌现、市场羊群、学术评价争议、政策采纳……agent 的"立场"可以是采用意愿/态度分数/持仓方向，"干预"可以是政策工具/信息投放。设计文档 §15 最后一条验收就是它："学生能用自己的课题套骨架"

**设计文档八要素清单**（你的设计文档必须逐项回答）：

1. **研究问题**：基座层（任何基线运行都触及）+ 干预层（开干预才触及），两层分开写
2. **agent 定义**：数量、persona（中性人口学壳——不注入立场与说话风格，设计文档 §3.1）、认知规则或心智图节点
3. **网络**：拓扑 + 参数 + camp 派生规则 + 布局策略
4. **初始状态**：立场分布（bimodal / uniform / clustered）+ 强度参数
5. **互动规则**：mock 规则版（必做）；评论流通（开/关 + 可见性概率）；发言权（开/关）
6. **干预与 A/B**：至少一个干预；A/B 对比怎么跑（同 seed、只翻开关）；预期差异与理论依据
7. **指标**：极化五件套或你领域的对应指标；至少一个**结构自变量**（如 cross_cutting_ratio 的 analog）
8. **可复现与留痕**：seed 策略、run.json 字段（config / 轨迹 / 指标 / 成本）、逐轮记录什么

### 4.3 三条实现路线（必做 A，B/C 至少选一）

| 路线 | 内容 | 新增依赖 | 预估工作量 |
|---|---|---|---|
| **A · 纯 mock 规则世界（必做）** | Mesa + networkx + 你的规则 + 指标 + 逐轮留痕（终端输出或 CSV/run.json 均可）；无 LLM、无界面 | 无（仓库已装） | 半天–1 天 |
| **B · A + Streamlit 配置台** | 侧栏配置 → 运行按钮 → 网络图（可先用 plotly 散点代替 vis-network）+ 指标曲线；同 seed 可复现 | + streamlit / plotly（已装） | +半天–1 天 |
| **C · B + LangGraph 心智图（进阶）** | `perceive → reflect → decide` 最小心智图（参照案例 `src/mind/`，可砍掉 retrieve_memory 与评论流）；真实 LLM 后端；跑前成本预估 | + langgraph（已装）+ API key | +1–2 天（含成本管理） |

路线 C 的成本红线（设计文档 §5）：真实后端调用数 = `N × T × K`（K = 每轮 LLM 调用次数，最小心智图 K=1–2）。**先 10 agent × 4 轮起步**（≈40–80 次调用）；DeepSeek 官方 API 这个规模约 ¥0.1–0.2/跑（案例 README）。mock 先行——管线在 mock 下全绿再换真实后端，是案例自己的开发顺序，也是你的。

### 4.4 设计文档模板（复制填写，存为 `你的目录/DESIGN.md`）

```markdown
# 我的仿真系统设计：〈题目〉

## 1 研究问题
- 基座层：〈任何基线运行都触及的问题〉
- 干预层：〈打开干预开关后触及的问题〉
- 理论依据：〈两级传播 / 接触假说 / 群体极化 / 领域理论，引设计文档或文献〉

## 2 agent 定义
- 数量 N = 〈〉；persona = 〈中性人口学壳的内容〉
- 认知：〈mock 规则描述 / 心智图节点与条件边（路线 C）〉

## 3 网络与初始状态
- 拓扑 = 〈〉，参数 = 〈〉；camp 派生 = 〈〉
- 初始立场分布 = 〈〉，强度参数 = 〈〉

## 4 互动规则
- 每轮规则（伪代码或一句话）：〈〉
- 评论流通：开/关；可见性概率 = 〈〉
- 发言权：开/关；度数加权 = 〈〉

## 5 干预与 A/B
- 干预：〈名称 + 实现方式 + 触发轮次〉
- A/B：同 seed 跑〈开关〉两次，预期差异 = 〈〉

## 6 指标
- 结果指标：〈〉；结构自变量：〈〉
- 每轮采集方式：〈DataCollector / 自记列表〉

## 7 可复现与留痕
- seed 策略：〈〉；落盘字段：〈config / 轨迹 / 指标 / 成本〉

## 8 实现路线与计划
- 路线 = 〈A / B / C〉；目录结构：〈〉；里程碑：〈〉

## 9 裁决点（HITL）
- 人在哪里判断：〈〉；对应设计文档 §4.6 的哪种对照

## 10 已知风险
- 〈对照设计文档 §14 风险表，写你自己的〉
```

### 4.5 最小实现验收标准（由设计文档 §15 简化）

- [ ] ≥10 个 agent 在网络里跑 ≥3 轮，逐轮立场与理由/规则痕迹可查
- [ ] 改至少一个参数（拓扑 / 规则 / 初始分布 / 可见性）→ 同 seed 对照出可见差异
- [ ] 至少一个干预的 A/B 对比跑出差异（或解释为何无差异）
- [ ] 同配置 + 同 seed → 结果完全一致（mock）；真实后端注明温度与模型名
- [ ] 一次运行的 config / 轨迹 / 指标 / 成本完整落盘（run.json 或等价 CSV+日志）
- [ ] 路线 B：配置台能跑通「改参数 → 运行 → 出图」闭环；路线 C：跑前能看到预估调用数
- [ ] 设计文档（§4.4 模板）八要素逐项有答案

### 4.6 提交物目录建议

在 `ai4s/weeks/week08/` 下建自己的目录（如 `simu-design-张三/`）：`DESIGN.md`（设计文档）+ `src/`（代码）+ `runs/`（运行工件）+ `README.md`（怎么跑）。不要改动 `polarization-sim-case/` 本体——参照实现是公共资产，你的实验它自己目录里做；想改案例做练习（§5）请在副本或分支上改。

## 5. 改一改，观察（选做练习）

1. **规则替换**：把 §2.3 `mini_world.py` 的趋同规则换成「远离邻居」（对比）→ 观察 std 上升；再换成「同阵营强化」→ 复现案例 mock 的回音激化。体会"规则是引擎"
2. **拓扑实验**：`community` 的 `bridges` 取 0 / 1 / 3，跑 §3.4 的指标脚本 → `cross_cutting_ratio` 与簇数怎么变？bridges=0 时网络不连通，对"信息流"意味着什么？
3. **评论流通**：把案例侧栏 `p_neighbor` / `p_other` 拉到两极（1.0/0.0 与 0.0/1.0）各跑一次 → 「agent 访谈」tab 里 reason 引用的评论来源有何不同？
4. **消融实验**（设计文档 §10.2，路线 C 才可做）：去掉 `reflect` 节点（perceive→decide 直连）→ reason 是否变模板化？去掉 `memory` → 立场翻转是否不连贯？把"图的价值"量化
5. **议题框架效应**（设计文档 §14 修订二）：同 seed、同网络，强框架版 vs 中立版议题各跑一遍 → 分离"框架效应"与"网络机制"
6. **发言权**：开 `degree_weighted` → 评论流里出现 🙈（本轮未发言）；把 `p_publish_min` 设 0 → 低度节点近乎沉默，"沉默大多数"形态出现。更新观点 ≠ 发表评论——未发言者立场照常演化，决策日志可审计

## 6. 反思题（写进实验记录）

1. 三层分工为什么"谁也不替代谁"？如果把 Streamlit 逻辑混进 Mesa 的 `step()`、或把心智图写死成 `Agent.step()` 里的硬编码规则，分别失去什么？（提示：可测试性、可替换性、上下文管理）
2. "唯一结合缝"（`Agent.step()` → `graph.invoke()`）如果变成多个缝（比如 Streamlit 直接调心智图、干预逻辑也 invoke LLM），状态管理与可审计性会发生什么变化？
3. mock 后端与真实 LLM 后端在同样结构下走向可能相反（§2.3）。这对"仿真结论"意味着什么？silicon sampling 的效度问题（设计文档 §14）在你的设计里怎么缓解？
4. `cross_cutting_ratio` 为什么是"结构自变量"而不是"结果变量"？在你的系统里，什么量扮演同样的角色？
5. 你的设计里裁决点放在哪？对照设计文档 §4.6：Streamlit 按钮 = interrupt 的类比在你的系统里具体指什么？为什么"agent 认知层"不该有人裁决（§10.3）？
6. 成本模型 `N×T×K`：你的路线实际花了多少调用/钱？你用什么换来了可控成本（压规模 / mock 先行 / 模型分层 / 缓存）？哪一项你愿意牺牲、哪一项绝不愿？

## 7. 常见问题（排错）

| 现象 | 原因 / 处理 |
|---|---|
| `streamlit run` 打不开 / 端口被占 | 8501 被占：`streamlit run app.py --server.port 8502`；或 `netstat -ano | findstr 8501` 找到占用进程 |
| 网上 Mesa 教程代码报错（`schedule` / `Time` / `unique_id`） | 那是 2.x 写法；3.x 四个差异点见 §2.2，案例锁 `mesa>=3.0,<4` |
| `FutureWarning: The use of the 'seed' keyword argument is deprecated` | mesa 3.5 起用 `rng=` 取代 `seed=`（§2.2①）；案例代码已用 `rng=seed` |
| 网络图 / 心智图 tab 空白 | vis-network / mermaid 渲染依赖 CDN；离线教室提前缓存或改用截图（案例 README「已知限制」） |
| 真实后端 503 `model_not_found` | 学校网关模型名必须带提供商前缀（`Qwen/…`、`deepseek-ai/…`）；点侧栏「🔌 测试连接」排查 |
| 跑真实后端太慢 / 太贵 | mock 先行；压规模（10×4 起步）；reflect 用便宜模型；跑前看侧栏预估调用数（设计文档 §5） |
| `use_container_width` 弃用警告 | streamlit 1.65 起用 `width="stretch"` 取代（§1.2 版本提示） |
| `import src.world...` 很慢 / 连带加载 langgraph | 案例包 `__init__.py` 全量导入链（§3.4 观察 3）；只要纯函数时可直接导入模块文件，或接受这 1–2 秒 |
| 终端中文乱码 | `$env:PYTHONUTF8="1"`；终端需 UTF-8 字体 |
| 找不到 `POLARSIM_LLM_API_KEY` 生效 | 无头运行才用环境变量；界面运行用侧栏填 key（仅会话内存）。两者都不进 run.json / git |

## 附：文件地图

| 文件 | 角色 |
|---|---|
| `design-polarization-sim.md` | **引用文档**：完整设计方案（本文所有「设计文档 §N」均指它） |
| `polarization-sim-case/` | **参照实现**：app.py + src/（mind/world/runner/viz/llm/config）+ tests/（82 例）+ examples/run_basic.py |
| `polarization-sim-case/README.md` | 案例使用说明：五步看见仿真 / 两场景演示 / 后端配置 / 已知限制 |
| `week08/sim_app_min.py`（学生自建） | §1.3 最小 Streamlit 应用（代码见正文，自存自跑） |
| `week08/mini_world.py`（学生自建） | §2.3 最小 Mesa 世界（代码见正文，自存自跑） |
| `week08/net_metrics.py`（学生自建） | §3.4 网络与指标速练（代码见正文，自存自跑） |
| `langgraph-intro-lab.md`（上一实验） | 前置：StateGraph / 节点 / 条件边 / 循环上限 |
| `langgraph-multiagent-lab.md`（同周） | 平行实验：Subagents 模式（主智能体 + 子智能体即工具） |

## 参考资料

**本实验文档体系**

- 引用文档（设计方案）：[`design-polarization-sim.md`](./design-polarization-sim.md)
- 参照实现说明：[`polarization-sim-case/README.md`](./polarization-sim-case/README.md)

**官方文档**

- Streamlit：<https://docs.streamlit.io>（含 `st.session_state`、`st.components.v1.html`、AppTest 测试）
- Mesa 文档（3.x 稳定版）：<https://mesa.readthedocs.io/stable/>（核心概念与 API：Model / Agent / AgentSet / NetworkGrid / DataCollector。⚠️ 版本陷阱：裸域名与 `/latest/` 路径指向的是 **Mesa 4.0 预发布**开发文档，与本课所用 3.x API 有差异，认准 URL 里的 `/stable/`）
- Mesa 入门教程：<https://mesa.readthedocs.io/stable/getting_started.html>（官方教程系列：第一个模型 → AgentSet 激活 → 空间 → DataCollector，§2 的前置阅读）
- Mesa 3.x 迁移指南：<https://mesa.readthedocs.io/stable/migration_guide.html>（2.x → 3.x 官方差异清单，对应本文 §2.2 四要点；网上大量教程仍是 2.x 写法，以此页为准）
- Mesa 示例模型库：<https://mesa.readthedocs.io/stable/examples.html>（经典 ABM 完整实现；与本案最相关的三个：**Schelling** 隔离模型（簇涌现）、**Epstein Civil Violence** 阈值模型（个体规则 → 集体结局）、**Virus on a Network** 网络传播）；用户贡献模型见 <https://github.com/mesa/mesa-examples>
- Mesa 源码与社区：<https://github.com/mesa/mesa>（issues / Discussions / release notes；案例锁 `mesa>=3.0,<4`，4.0 开发中勿混用 API）
- LangGraph：<https://docs.langchain.com/oss/python/langgraph/overview>（StateGraph / 条件边 / persistence）
- networkx：<https://networkx.org>（`watts_strogatz_graph` / `gnp_random_graph` / `barabasi_albert_graph` / `spring_layout`）

**理论与方法文献**

- Lazarsfeld, P. F., & Merton, R. K. (1944). Mass communication, popular taste and organized consumer action.（两级传播原始文论；书籍版见下条）
- Katz, E., & Lazarsfeld, P. F. (1955). *Personal Influence: The Part Played by People in the Flow of Mass Communications*. Free Press.
- Allport, G. W. (1954). *The Nature of Prejudice*. Addison-Wesley.（接触假说）
- Sunstein, C. R. (2017). *#Republic: Divided Democracy in the Age of Social Media*. Princeton University Press.（回音室与群体极化）
- Cinelli, M., De Francisci Morales, G., Galeazzi, A., Quattrociocchi, W., & Starnini, M. (2021). The echo chamber effect on social media. *PNAS*, 118(9), e2023301118.
- Del Vicario, M., Bessi, A., Zollo, F., Petroni, F., Scala, A., Stanley, H. E., & Quattrociocchi, W. (2016). The spreading of misinformation online. *PNAS*, 113(3), 554–559.
- Watts, D. J., & Strogatz, S. H. (1998). Collective dynamics of 'small-world' networks. *Nature*, 393, 440–442.
- Barabási, A.-L., & Albert, R. (1999). Emergence of scaling in random networks. *Science*, 286, 509–512.
- ter Hoeven, E., Kwakkel, J., Hess, V., Pike, T., Wang, B., rht, & Kazil, J. (2025). Mesa 3: Agent-based modeling with Python in 2025. *Journal of Open Source Software*, 10(107), 7668. <https://doi.org/10.21105/joss.07668>（[PDF 直链](https://www.theoj.org/joss-papers/joss.07668/10.21105.joss.07668.pdf)；Mesa 官方同行评审论文，也是本周课后自学资料；论文中引用仿真工具时用这条，不要引 GitHub 仓库）