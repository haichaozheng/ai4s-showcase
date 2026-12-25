# Week 08 Simulation Lab: Building an Opinion Polarization Simulation System with Mesa + LangGraph + Streamlit

> Corresponds to Week 08 Session 3 "Case Introduction" (plan.md teaching step 10): turn the `polarization-sim-case/` case into a lab — first understand the trio separately (Streamlit / Mesa / network & polarization metrics), then follow the design plan to complete **your own basic simulation system**.
>
> **Referenced document**: [`design-polarization-sim.md`](./design-polarization-sim.md) — the complete design plan for this case (15 sections + appendix), the "textbook" of this lab. Every design decision, code detail, and acceptance criterion in the main text links back to it (referred to as "design document §N"); this document does not repeat its arguments, only covers **how to read it, how to run it, and how to follow it**.
>
> **Reference implementation**: [`polarization-sim-case/`](./polarization-sim-case/) — a complete, runnable, testable, modifiable case: Streamlit console (10 tabs) + Mesa world layer + LangGraph mind graph + `run.json` run artifact; all 82 pytest tests green.
>
> Prerequisite: [`langgraph-intro-lab.md`](./langgraph-intro-lab.en.md) (StateGraph nodes / conditional edges); §1–§3 of this document do not depend on other lab documents.

## Lab Objectives

After completing this lab you should be able to:

- Explain the three-layer division of labor and the **single integration seam**: Streamlit as the configuration console and visualization, Mesa as the "world", LangGraph as each agent's "mind"; there is exactly one seam — one `graph.invoke()` call inside `Agent.step()` (design document §2)
- Build a minimal Streamlit app with "sidebar config → run button → charts", and explain its **rerun model** and the role of `st.session_state`
- Write a minimal world with Mesa 3.x (Model / Agent / NetworkGrid / AgentSet scheduling) and name the four key API differences of 3.x vs 2.x
- Explain the social structure each of the four network topologies corresponds to; compute polarization metrics with the case's `metrics.py`, and explain why `cross_cutting_ratio` is a "structural independent variable"
- Read the module map of the reference implementation (`src/mind|world|runner|viz|llm`) and point out which section of the design document each module corresponds to
- **Complete a design document for a basic simulation system following the design plan, and produce a minimal implementation along one of the three implementation routes** (§4, the main assignment of this lab)
- Explain the cost model `N agents × T rounds × K calls` and the positioning of the mock backend (design document §5)

**Panorama (one-sentence architecture)**:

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

## 0. Environment Setup

Activate `.venv` (Python 3.13) at the repository root. All case dependencies (mesa / streamlit / langgraph / networkx / plotly / pandas / pyyaml / openai) are **already installed** in the repository-root `.venv`; the case's own `polarization-sim-case/requirements.txt` is only a version-locked reference list — no need to install again.

```powershell
cd ai4s/weeks/week08
python -c "import importlib.metadata as m; print('mesa', m.version('mesa'), '| streamlit', m.version('streamlit'), '| langgraph', m.version('langgraph'), '| networkx', m.version('networkx'), '| plotly', m.version('plotly'))"
# 预期：mesa 3.5.5 | streamlit 1.65.0 | langgraph 1.3.6 | networkx 3.7 | plotly 7.1.0
```

**Three-step smoke test** (the instructor has already run it before class; run it once to confirm your environment matches):

```powershell
cd ai4s/weeks/week08/polarization-sim-case
python -m pytest -q              # ① 82 例全绿（网络/指标/心智图/世界/运行器/LLM/可视化）
python examples/run_basic.py     # ② 无头最小运行：10 agent × 4 轮，mock 后端，零成本
streamlit run app.py             # ③ 打开仿真控制台（默认端口 8501，Ctrl+C 停止）
```

**Two cognition backends** (design document §5, case README):

| Backend | Configuration | Purpose |
|---|---|---|
| `mock` (default) | No key needed | Deterministic rule-based cognition simulation: testing, demos, zero-cost end-to-end pipeline runs |
| `openai` | Pick model source in the sidebar + fill in the API Key, or the environment variable `POLARSIM_LLM_API_KEY` (headless runs) | Real LLM (school gateway `http://llm.swufe.edu.cn/v1` or the official DeepSeek API; see the case README "How students configure a real backend") |

> All examples and exercises in §1–§3 of this document are **zero-cost and need no key** (mock or pure code); only the §4 assignment route C involves real LLMs and cost management.
>
> ⚠️ Model names on the school gateway must carry the provider prefix (`Qwen/…`, `deepseek-ai/…`); a bare name yields a 503 `model_not_found`. Never put the API key in git and never write it into `run.json` (keep it only in session memory or an environment variable).

## 1. Streamlit Introduction: Turning Python Scripts into Web Apps

### 1.1 What Streamlit is and why it suits a simulation console

Streamlit lets you get a web app from **a Python script alone** — no HTML/JS/CSS, zero frontend. For a "configure → run → see results" simulation app, it is the shortest path: configuration controls in the sidebar, charts in the main area, one script covers everything (design document §8 choice: Web UI = streamlit).

Its execution model has one rule you must understand:

> **Every time the user interacts with a control, the entire script reruns from top to bottom.**

Rerunning means ordinary variables cannot retain results — hence `st.session_state`: a session-level dictionary that survives across reruns. The right way to write Streamlit scripts is "idempotent rendering": **read config → (compute on demand) → render**, and put anything that must persist across interactions into `session_state`.

### 1.2 Core component quick reference

| Component | Purpose | Where the case uses it |
|---|---|---|
| `st.sidebar.slider` / `selectbox` / `toggle` / `number_input` / `text_input` | Sidebar configuration controls, returning Python values | Sidebar = configuration console: agent count / topology / rounds / intervention toggle / comment-visibility slider (design document §4.1–4.2) |
| `st.sidebar.button` | Button; clicking triggers a rerun and returns True | "▶️ Run Simulation" "🔌 Test Connection" |
| `st.tabs([...])` | Main-area tabs | 10 result tabs (see §1.4) |
| `st.session_state` | Session state across reruns | Round-by-round rendering of intermediate results; no blank screen on long runs (design document §4.4, §11.1) |
| `st.progress` / `st.spinner` | Progress bar / spinner | Live process panel during runs |
| `st.plotly_chart` / `st.dataframe` | Charts / tables | Polarization curves, metrics comparison table, opinion distributions |
| `st.components.v1.html` | Embed arbitrary HTML/JS | vis-network network graph, mermaid mind graph (design document §4.3, §11.5) |

> Version note: since streamlit 1.65, `use_container_width=True` is deprecated (removed after 2025-12-31); new code should use `width="stretch"`. You will see both forms when reading the case code — use the new form in your own code.

### 1.3 Minimal example: configuration panel + polarization curve

Save the following code as `week08/sim_app_min.py` and run it (no API key needed). It demonstrates Streamlit's three basic things: sidebar config → button trigger → chart rendering:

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

Run it (from the `week08/` directory):

```powershell
streamlit run sim_app_min.py
```

**Three things to observe**:

1. **Sidebar controls are the configuration source**: `n` / `rounds` / `seed` are ordinary Python values — in the case these values are assembled into a cfg dict passed to the simulation backend (`make_cfg()` in `src/presets.py` is the single source of the configuration schema, design document §4.2)
2. **The button triggers a rerun, so results must go into `session_state`**: click "Run" → script reruns → the `if run:` branch computes → store into `session_state`; without that, the results are lost on the next interaction rerun
3. **The seed decides everything**: same seed, same config → identical curves (a minimal demonstration of reproducibility, design document §6)

> Advanced (optional reading): Streamlit officially provides `streamlit.testing.v1.AppTest`, which can **run your app headlessly** and simulate clicks — after `at.sidebar.button[0].click().run()`, assert `not at.exception`. Very useful when writing tests for simulation apps.

### 1.4 How the case uses Streamlit (against `polarization-sim-case/app.py` and design document §4)

| Design document | Where it lands in the case |
|---|---|
| §4.1 Page layout | Sidebar config + 10 tabs in the main area: 🧭 Environment & Config / 🕸️ Network Replay / 📈 Polarization Curves / 🧠 Cognition Trajectories / 🎙️ Agent Interviews / 💬 Comment Stream / ⚖️ A-B Comparison / 🔬 Scenario Comparison / 🗂️ Run History / 🧩 Mind Graph Structure |
| §4.2 Configuration schema | Each sidebar control corresponds to one cfg field; `presets.py DEFAULT_CFG` + `make_cfg(**overrides)` deep-copy with overrides |
| §4.3 Visualization | Network graph embedded via `st.components.v1.html` with vis-network (force-directed, color = opinion, size = degree); curves with plotly |
| §4.4 Progress & async | Zero-LLM preview in the "Environment & Config" tab before running; live process panel during runs (progress + per-round metrics + live network + per-agent decision log, rendered round by round via `session_state`) |
| §4.5 run artifact | Each run saves `runs/<timestamp>_seed<seed>/run.json`; the "Run History" tab reloads old results for comparison |
| §4.6 HITL buttons | The "run → see results → decide on intervention → run again" loop = the button version of human-in-the-loop; the conceptual contrast with LangGraph `interrupt` is in design document §4.6, §10.3 |

## 2. Mesa Principles Introduction: The "World" Layer of the Simulation

### 2.1 The ABM quintet

Mesa is a mature Python ABM (agent-based modeling) engine. Five core concepts:

| Concept | Mesa counterpart | Where it lands in this case (`src/world/`) |
|---|---|---|
| **Model** | `mesa.Model` | `PolarizationModel`: the world itself — network, round advancement, intervention hooks, data collection |
| **Agent** | `mesa.Agent` | `OpinionAgent`: an opinion holder with a position, a memory, and a "mind" |
| **Space** | `mesa.space.NetworkGrid` | The network as interaction space: agents placed on nodes, interacting only with neighbors |
| **Scheduler** | `model.agents` (AgentSet) | `shuffle_do("step")`: activate all agents in random order each round |
| **DataCollector** | `mesa.DataCollector` | Collect polarization metrics each round → pandas → curves |

One-sentence division of labor (design document §2): **Streamlit is the "interface/configuration", Mesa is the "ready-made simulation engine", LangGraph is the "bespoke agent mind graph" — each owns one layer, and none replaces the others.**

### 2.2 Key points of Mesa 3.x (must-read before writing code)

The case code is verified against the official Mesa 3.x migration guide (design document §3.2 warning box). Four key differences of 3.x vs 2.x — many Mesa tutorials online still use 2.x style, and copying them will error out:

1. **The Model's random source is passed via `super().__init__()`**. Since 3.5 use `rng=` (`seed=` is deprecated; passing it raises a FutureWarning): `super().__init__(rng=seed)`. The case's `model.py` uses exactly this style (`rng=seed` also accepts None)
2. **Agents no longer take unique_id**: `super().__init__(model)`; ids are assigned automatically (starting from 1)
3. **The Time / schedule modules are deprecated**: schedulers like `RandomActivation` are gone; use `shuffle_do("step")` / `do("step")` on `model.agents` (AgentSet)
4. **Agents are auto-registered into `model.agents` on creation**; no `schedule.add()` needed; `model.agents` is read-only

### 2.3 Minimal example: an opinion world of 12 agents

Save the following code as `week08/mini_world.py` and run it (no API key needed). No LLM, pure rules, zero cost — this is the minimal complete world of "network + agents + time advancement":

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

Run: `python mini_world.py` (from the `week08/` directory). Actual output:

```
agent 数: 12 ；边数: 24
第 1 轮：mean=-0.482  std=0.404
第 2 轮：mean=-0.489  std=0.319
第 3 轮：mean=-0.497  std=0.253
第 4 轮：mean=-0.501  std=0.203
第 5 轮：mean=-0.502  std=0.166
第 6 轮：mean=-0.504  std=0.136
```

**Observation: the rule is the engine.** Under the convergence rule (averaging with neighbors), the bimodal initial opinions converge round by round, and std drops from 0.404 to 0.136 — **consensus**. Swap that one rule line in `step()` and the world's fate changes instantly:

- "Move away from neighbors" (contrast rule) → opinion differentiation intensifies → **polarization**
- "Comments seen are almost all from the same camp → nudge a small step toward your own view" (echo radicalization; the case mock uses `ECHO_STEP=0.03` / `ECHO_THRESHOLD=0.2`) → **echo chamber ↑**

The case's MockLLM implements exactly the two rules "contrast entrenchment + echo radicalization" (`src/llm/client.py`), so the mock backend can demonstrate the mechanism of rising polarization at zero cost; whereas a real LLM backend's native RLHF tendency is polite moderation → convergence toward the center (design document §14 measured 0.66→0.58) — **the two backends may give opposite conclusions**, which is one of the most important teaching points of this case (§6 reflection question 3).

### 2.4 DataCollector in one sentence

At the end of each round's `model.step()`, call `datacollector.collect(model)`, storing the results of the metric functions (reading all agents' opinions + the network) into a DataFrame: `model.datacollector.get_model_vars_dataframe()` → pandas → plotly curves. The case's metric computation is in §3.3.

### 2.5 How the case uses Mesa (`src/world/` module map)

| File | Responsibility | Design document |
|---|---|---|
| `model.py` | `PolarizationModel`: assembly (personas / network / initial opinions / intervention hooks / round advancement); `assign_personas` name filling; topic loading | §3.2 |
| `agents.py` | `OpinionAgent.step()`: perceive neighbors' opinions and comments → mind graph `invoke` → write back opinion/memory → `model.record()` audit trail | §3.1–3.2 |
| `network.py` | `build_network`: four topologies via networkx; `compute_layout`: the layout is **computed once** and fixed throughout → during round replay nodes don't move, only colors change | §3.2, §11.1 |
| `metrics.py` | The polarization metrics quintet (§3.3) | §3.2 |
| `interventions.py` | Fact-check / echo-break intervention hooks | §3.4 |

**The single integration seam**: one `self.mind.invoke({...})` call inside `OpinionAgent.step()`. The mind graph (LangGraph) is defined once, shared as a template by all agents, each invoking with its own state — Mesa handles "how the world turns", LangGraph handles "how each agent thinks", and the interface is this one function call. This is what design document §2 calls "layer-by-layer decoupling".

## 3. Introduction to Social Network Simulation and Opinion Polarization Indices

### 3.1 Network = simulation space: four topologies

The network decides "who can influence whom". The case generates topologies with networkx and hosts them in `NetworkGrid` (node label = agent position):

| Topology | Parameters | Generator | Corresponding social structure |
|---|---|---|---|
| `small_world` | `k, p` | Watts–Strogatz | Acquaintance network (most common); combined with bimodal alternating odd/even = cross-group contact structure |
| `random` | `p` | Erdős–Rényi | Random social ties |
| `scale_free` | `m` | Barabási–Albert | Influencer / big-V network (hub-and-spoke) |
| `community` | `groups, k_intra, bridges` | Case's own implementation (`_community_graph`) | **Clustered network = precondition of echo-chamber structure**: small-world subgraphs within clusters + ring fallback for connectivity, `bridges` random bridge edges between groups (default 1 keeps it connected; 0 = pure echo chamber). Camps are derived from the same partition formula → "community + bimodal" automatically means "opinions aligned by cluster" |

Camp derivation rules: `community` topology → community membership; other topologies → index parity (design document §4.2 comment). Camp is the denominator for structural metrics like `cross_cutting_ratio`.

### 3.2 Opinion dynamics: the rule is the engine

- **Opinion scale**: `[-1, +1]`, always meaning "attitude toward the topic" — -1 strong opposition … +1 strong support. The topic must be explicitly injected into the prompt (design document §3.1: when the debate topic is unclear, the model falls back to moderation)
- **Three classic interaction rules** (you already saw the first one hands-on in §2.3):
  1. **Convergence/assimilation**: average with neighbors → consensus convergence
  2. **Contrast**: hearing dissenting views → repulsion, entrenching in the opposite direction → polarization
  3. **Echo radicalization**: hearing only like-minded voices → a small step toward your own view each round (wording-radical shift / group polarization)
- **Theoretical anchors** (for class discussion; see design document §3.1, §14):
  - **Two-step flow** (Lazarsfeld & Merton 1944; Katz & Lazarsfeld 1955): opinions do not flow directly from media to the masses but are relayed through "opinion leaders" → the case's `degree_weighted` degree-weighted speaking right (hubs speak often, ordinary people speak less often but are never permanently muted) is its soft version
  - **Contact hypothesis** (Allport 1954): cross-group contact reduces prejudice under "good conditions" (equal status, common goals, non-competitiveness) → the "cross-group contact" scenario is expected to show polarization ↓ (real LLM measured 0.74→0.57)
  - **Group polarization / echo chamber** (Sunstein 2017; Cinelli et al. 2021): homogenized information flows amplify extremes → the "echo chamber" scenario (mock demonstrates the ↑ mechanism; whether a real LLM goes ↑ is an empirical question — no leading prompts preset)

### 3.3 Focus: how the polarization index 0.739 and cluster count 2 are computed (`src/world/metrics.py`)

First run `python examples/run_basic.py` and look at this line printed each round:

```
第 1/4 轮 · 极化指数 0.739
```

This line comes from a callback in `examples/run_basic.py` — the per-round process display keeps only one number: the **polarization index**. Don't be fooled by this single number: in `metrics.py`, `polarization` is simply defined as the population standard deviation `pstdev` of opinions — the social-science concept "polarization index" is, at the bottom, a statistical quantity. Cluster count and standard deviation are likewise computed every round and written into `run.json` (still visible in the analysis tabs like "📈 Polarization Curves" and "⚖️ A-B Comparison" and in the per-round metrics comparison table), just no longer repeated in the per-round display line. Below we unpack these two quantities (polarization index, cluster count) one by one.

#### ① Polarization index = standard deviation (pstdev) of all opinions

The three core lines in `metrics.py`:

```python
mean = statistics.fmean(opinions)                       # 平均立场
std = statistics.pstdev(opinions) if n > 1 else 0.0     # 总体标准差
polarization = std                                      # 极化指数 ≡ 标准差
```

**Intuition**: opinions live on the `[-1, +1]` scale, and the standard deviation measures "how far everyone is from the average opinion". Everyone clustered in the middle → small std → no differentiation; half near -1 and half near +1 → large std → bimodal opposition.

**What level is 0.739?** Anchor it with a few benchmarks (all verifiable by hand with §3.4's `opinion_stats`):

| Opinion distribution (10 people) | polarization | Reading |
|---|---|---|
| Half at ±1 (`[-1]*5 + [1]*5`) | **1.000** | Scale maximum: perfectly bimodal opposition |
| Half at ±0.7 (bimodal initial `center=0.7`) | **0.700** | The case's default initial level |
| 0.739 (run_basic round 1 measured) | **0.739** | Bimodal ±0.7 initial with sampling noise added (theoretical value ≈0.716); then mock echo radicalization pushes the peaks up round by round: 0.739 → 0.779 → 0.821 → 0.862 |
| Uniformly spread over [-1, 1] (no structure) | ≈ **0.581** | "Background polarization" of random noise |
| Fully converged (std ≈ 0.03) | ≈ **0.03** | Consensus / moderation |

Two key points:

- **Bounded scale → naturally bounded metric**: opinions ∈ [-1,1], so pstdev maxes out at 1 (attained at half ±1), hence polarization ∈ [0,1] with no normalization needed. This is the reason for "choosing standard deviation as the polarization index" — it carries an interpretable upper bound by itself
- **Use the population standard deviation `pstdev`, not the sample standard deviation `stdev`**: these 10 agents are the "entire population", not a sample drawn from a larger population; divide by n rather than n-1 (at class scale n ≤ 50 the difference is small, but conceptually the choice must be right)

#### ② Cluster count n_clusters = split by "gaps" after sorting

This is the metric most easily glossed over in a one-line table entry, but the algorithm is only five lines of code (verbatim from `metrics.py`):

```python
GAP = 0.5                      # 断口阈值：相邻排序立场差超过它 → 新簇

srt = sorted(opinions)         # 第 1 步：全体立场升序排序
clusters = 1                   # 第 2 步：起点 1 簇
for a, b in zip(srt, srt[1:]): # 第 3 步：扫描每对相邻值
    if b - a > GAP:            # 第 4 步：差超过 0.5 = 一个"断口"
        clusters += 1          # 第 5 步：断口数 + 1 = 簇数
```

**In one sentence**: `cluster count = 1 + number of gaps`, where a gap is a place where two adjacent sorted opinions differ by > 0.5. It answers "how many groups of people are on the field", not "how far apart they are".

**Walk through it with real numbers**. Take a set of 10 opinions (5 left-wing + 5 right-wing):

```
排序后：-0.82  -0.74  -0.70  -0.61  -0.55 │ 0.58  0.66  0.72  0.79  0.85
相邻差： 0.08   0.04   0.09   0.06  【1.13】 0.08   0.06   0.07   0.06
```

Of the 9 adjacent differences, only 1 exceeds 0.5 (the 1.13 chasm in the middle) → cluster count = 1 + 1 = **2**. This is the typical source of "cluster count 2" in run_basic: a "bimodal society" where two camps each huddle together. Here `opinion_stats` returns:

```python
{'mean': 0.018, 'std': 0.7084, 'polarization': 0.7084, 'n_clusters': 2, 'extremist_fraction': 1.0}
```

**Now a counterexample**: put one moderate into the right-wing group (replace 0.58 with 0.02):

```
排序后：-0.82  -0.74  -0.70  -0.61  -0.55 │ 0.02 │ 0.66  0.72  0.79  0.85
相邻差： 0.08   0.04   0.09   0.06  【0.57】 【0.64】 0.06   0.07   0.06
```

Now there are **two** gaps (-0.55→0.02 differs by 0.57, 0.02→0.66 differs by 0.64) → cluster count = 1 + 2 = **3**: left-wing, moderates, right-wing — three groups. Yet its polarization = 0.6835, only slightly lower than the previous set — **the standard deviation is insensitive to "one small faction of moderates showing up", while the cluster count is sensitive**. This is why the two metrics must be read as a pair (see ③).

**Edge cases (keep in mind when reading curves)**:

- **GAP is a heuristic, not a clustering algorithm**: it does no k-means, ignores density — it just "sorts and looks for chasms". The 0.5 threshold corresponds to "half the scale width" — an opinion difference of half a grid or more counts as a different group; interpretable but not unique; changing the `GAP` value changes the result
- **Two clusters with overlapping tails get misjudged as 1 cluster**: when the initial opinion `center ≤ 0.5` (bimodal not spread enough), at n=10 about 16% of runs have overlapping cluster tails and no gap → cluster count reports 1, while std is still high as usual (design document §14 records this pitfall). So "cluster count 1" does not mean "no polarization"
- **A lone outlier conjures an extra cluster**: 9 people huddled + 1 extreme → gaps ×2 → cluster count 3. In small samples (n=10) one person's opinion can change the cluster count
- **Cluster count is insensitive to "how many people" and sensitive to "where they are"**: adding people to a cluster does not add a cluster; only shifting a whole cluster across the chasm does

#### ③ Why the polarization index and cluster count must be read as a pair

| Combination | Reading |
|---|---|
| High std + cluster count 2 | Classic polarization: two camps in opposition (run_basic round 1: 0.739 · 2) |
| High std + cluster count ≥3 | Polarized, with moderates/small factions between the two peaks |
| Low std + cluster count 1 | Consensus or moderation (endpoint of the §2.3 convergence rule: std 0.136) |
| Low std + cluster count ≥2 | Rare: everyone clustered in the middle yet split by a gap — check the GAP threshold |
| High std + cluster count 1 | Untrustworthy signal: most likely two clusters with overlapping tails (when center is too small); check the distribution histogram to confirm |

**Looking at std alone you don't know "how many groups"; looking at cluster count alone you don't know "how far apart"** — reading the polarization curve (std) + cluster count + opinion histogram as a trio is the complete reading of "watching polarization happen" (§3.5).

#### ④ Quick reference for the other three metrics

| Metric | Definition | Corresponding phenomenon |
|---|---|---|
| `extremist_fraction` | Fraction of people with `\|opinion\| > 0.5` | Degree of extremism (1.0 and 0.9 in the two examples above, respectively) |
| `mean_neighbor_diff` | Mean absolute difference of opinions at the two ends of each edge | Neighborhood disagreement (opinion tension along edges) |
| `cross_cutting_ratio` | Fraction of edges connecting **opposite-camp** endpoints | **Structural independent variable**: cross-group contact structure ≈ 0.6+, echo structure ≈ bridges/total edges. The answer to "why one ↓ and the other ↑" lies in this one line |

The first two read the "outcome" (what the opinion distribution looks like); `cross_cutting_ratio` reads the "structure" (what the information-flow channels look like) — **structure determines information flow, information flow determines direction**. Computed once per round into DataCollector → `rounds[].metrics` in `run.json` → curves.

### 3.4 Minimal example: topology comparison + metric computation

Save the following code as `week08/net_metrics.py` and run it (no API key needed). It reuses the case's `build_network` and `metrics` (and gets you acquainted with the case's package structure):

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

Run: `python net_metrics.py`. Actual output:

```
small_world  跨群暴露率: 0.5833
community    跨群暴露率: 0.0526
双峰立场指标: {'mean': 0.0, 'std': 0.7, 'polarization': 0.7, 'n_clusters': 2, 'extremist_fraction': 1.0}
趋同立场指标: {'mean': 0.0067, 'std': 0.0335, 'polarization': 0.0335, 'n_clusters': 1, 'extremist_fraction': 0.0}
```

**Observations**:

1. The cross-group exposure rates of the two structures differ by an order of magnitude (0.58 vs 0.05) — this is the **structural reason** behind the two mirror curves in the "🔬 Scenario Comparison" tab: in the contact scenario most of an agent's neighbors are from the opposite camp, while in the echo chamber nearly all are like-minded
2. Bimodal opinions → polarization=0.7, 2 clusters, 100% extremists; converged opinions → 0.03, 1 cluster. The metrics translate "distribution shape" into numbers you can plot
3. Note: `from src.world import metrics` triggers the case package's `__init__.py`, which loads the full dependency chain of mesa / langgraph / pandas along with it (about 1–2 seconds). It works, but this is also a package-design lesson: doing heavy imports in `__init__.py` makes callers who "just want one pure function" pay the full cost

### 3.5 From metrics to curves (design document §11)

Per-round metrics → DataCollector → `rounds[].metrics` in `run.json` → Streamlit rendering: polarization curves (vertical lines on intervention rounds), opinion distribution histograms (bimodality evolution), round-slider replay (node positions fixed, colors change with opinions → "watching polarization happen"), A/B dual-curve overlay. **The frontend is pure rendering, stateless** — all panels read from run.json, which is how "auditable and reproducible" is implemented (design document §6, §11.5).

## 4. Simulation Lab Design Plan (the main assignment of this lab)

> Assignment requirement: **design a basic simulation system based on the design plan (`design-polarization-sim.md`)** — first submit a design document (§4.4 template), then produce a minimal implementation along one implementation route (§4.5 acceptance).

### 4.1 Read the design document first: a reading guide

The design document's 15 sections are not short; read according to "what your current task needs":

| The question you need to answer | Which section to read |
|---|---|
| What is the three-layer architecture, why this division of labor, and where is the seam | §1–§2 |
| How to build the mind graph (state / nodes / conditional edges / comment flow / persona design) | §3.1, §3.3 |
| How to write the world-layer code (the four Mesa 3.x differences) | §3.2 |
| How to do interventions and counterfactuals | §3.4 |
| UI and configuration schema, run.json, HITL buttons | §4 |
| How to control cost (N×T×K) | §5–§6 |
| The teaching progression route (P1 bare calls → P2 graph → P3 UI → P4 counterfactuals) | §9 |
| How to make students "see" the value of LangGraph (contrast + ablation) | §10 |
| Visualization and analysis design (replay / trajectories / interviews / scenario comparison) | §11 |
| Risks and design decisions (why no polarization guidance on the real backend, why the topic is defined this way) | §14 |
| Acceptance criteria | §15 |

### 4.2 Assignment specification: design a basic simulation system

**The skeleton quintet** (agents + network + rules + interventions + adjudication points) — your system must fill these five slots:

| Skeleton slot | What to fill in your design |
|---|---|
| **Agents** | How many? What kind of people (persona)? How do they "think" each round (mock rules or mind graph)? |
| **Network** | What topology, what parameters? How are camps derived? |
| **Rules** | How do opinions change? (convergence / contrast / echo radicalization / your domain rules) Is the comment flow on? |
| **Interventions** | At least one toggleable intervention + an A/B comparison design (run twice with the same seed) |
| **Adjudication points** | Where does the human judge? (Streamlit button loop = the interrupt counterpart, design document §4.6) |

**Choose one of two topics**:

- **Topic 1 (default) · Opinion polarization variant**: reuse the case skeleton and answer the research question from a different angle. For example: change the topic (design document §14 provides a strong-frame vs neutral-frame comparison arm), change initial opinion strength (`center` 0.4–0.8 as the independent variable), change topology (bridges 0/1/3), turn speaking right on/off (`degree_weighted`), add an intervention of your own
- **Topic 2 (free) · Transfer to your own research area**: apply the quintet skeleton to your research field — technology diffusion, norm emergence, market herding, academic-evaluation disputes, policy adoption… An agent's "opinion" can be adoption willingness / attitude score / position direction, and an "intervention" can be a policy instrument / information injection. The last acceptance item in design document §15 is exactly this: "students can fit the skeleton to their own research topic"

**Eight-element checklist for the design document** (your design document must answer each item):

1. **Research question**: base layer (touched by any baseline run) + intervention layer (touched only when the intervention is on); write the two layers separately
2. **Agent definition**: count, persona (neutral demographic shell — no opinion or speaking style injected, design document §3.1), cognition rules or mind graph nodes
3. **Network**: topology + parameters + camp derivation rule + layout strategy
4. **Initial state**: opinion distribution (bimodal / uniform / clustered) + strength parameter
5. **Interaction rules**: mock rule version (mandatory); comment flow (on/off + visibility probability); speaking right (on/off)
6. **Interventions and A/B**: at least one intervention; how the A/B comparison runs (same seed, flip only the switch); expected difference and theoretical basis
7. **Metrics**: the polarization quintet or the corresponding metrics of your domain; at least one **structural independent variable** (e.g., an analog of cross_cutting_ratio)
8. **Reproducibility and audit trail**: seed strategy, run.json fields (config / trajectories / metrics / cost), what is recorded per round

### 4.3 Three implementation routes (A mandatory; choose at least one of B/C)

| Route | Content | New dependencies | Estimated effort |
|---|---|---|---|
| **A · Pure mock rule world (mandatory)** | Mesa + networkx + your rules + metrics + per-round audit trail (terminal output or CSV/run.json either is fine); no LLM, no UI | None (already installed in the repo) | Half a day–1 day |
| **B · A + Streamlit configuration console** | Sidebar config → run button → network graph (may start with a plotly scatter instead of vis-network) + metric curves; reproducible with the same seed | + streamlit / plotly (already installed) | + half a day–1 day |
| **C · B + LangGraph mind graph (advanced)** | `perceive → reflect → decide` minimal mind graph (refer to the case's `src/mind/`; you may cut retrieve_memory and the comment flow); real LLM backend; pre-run cost estimate | + langgraph (already installed) + API key | +1–2 days (including cost management) |

Cost red line for route C (design document §5): real backend call count = `N × T × K` (K = LLM calls per round; minimal mind graph K=1–2). **Start with 10 agents × 4 rounds** (≈40–80 calls); at this scale the official DeepSeek API costs about ¥0.1–0.2 per run (case README). Mock first — get the pipeline fully green under mock before switching to the real backend; that is the case's own development order, and it should be yours too.

### 4.4 Design document template (copy and fill in, save as `your-directory/DESIGN.md`)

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

### 4.5 Minimal implementation acceptance criteria (simplified from design document §15)

- [ ] ≥10 agents run ≥3 rounds in the network, with per-round opinions and reason/rule traces inspectable
- [ ] Change at least one parameter (topology / rules / initial distribution / visibility) → a visible difference appears in a same-seed comparison
- [ ] The A/B comparison of at least one intervention produces a difference (or explains why there is none)
- [ ] Same config + same seed → identical results (mock); for real backends, note the temperature and model name
- [ ] The config / trajectories / metrics / cost of one run are fully persisted (run.json or equivalent CSV + logs)
- [ ] Route B: the configuration console closes the loop "change parameter → run → produce chart"; route C: the estimated call count is visible before running
- [ ] The design document (§4.4 template) has an answer for each of the eight elements

### 4.6 Suggested submission directory

Create your own directory under `ai4s/weeks/week08/` (e.g., `simu-design-张三/`): `DESIGN.md` (design document) + `src/` (code) + `runs/` (run artifacts) + `README.md` (how to run). Do not modify `polarization-sim-case/` itself — the reference implementation is a shared asset; do your lab work in your own directory; if you want to modify the case for exercises (§5), do it on a copy or a branch.

## 5. Tweak and Observe (optional exercises)

1. **Rule replacement**: replace the convergence rule in §2.3 `mini_world.py` with "move away from neighbors" (contrast) → observe std rising; then replace it with "same-camp reinforcement" → reproduce the case mock's echo radicalization. Feel how "the rule is the engine"
2. **Topology experiments**: set `community`'s `bridges` to 0 / 1 / 3 and run the §3.4 metrics script → how do `cross_cutting_ratio` and cluster count change? With bridges=0 the network is disconnected — what does that mean for "information flow"?
3. **Comment flow**: push the case sidebar's `p_neighbor` / `p_other` to the extremes (1.0/0.0 and 0.0/1.0) and run once each → how do the comment sources cited in the reasons in the "Agent Interviews" tab differ?
4. **Ablation experiments** (design document §10.2; only doable on route C): remove the `reflect` node (perceive→decide direct) → does the reason become more templated? Remove `memory` → are opinion flips incoherent? Quantify "the value of the graph"
5. **Topic framing effect** (design document §14 revision 2): same seed, same network, run once each with the strong-frame vs neutral-frame topic version → separate the "framing effect" from the "network mechanism"
6. **Speaking right**: turn on `degree_weighted` → 🙈 (did not speak this round) appears in the comment stream; set `p_publish_min` to 0 → low-degree nodes go nearly silent and the "silent majority" pattern emerges. Updating opinions ≠ publishing comments — non-speakers' opinions evolve as usual, and the decision log stays auditable

## 6. Reflection Questions (write into your lab record)

1. Why does the three-layer division of labor mean "no one replaces anyone else"? If you mixed Streamlit logic into Mesa's `step()`, or hard-coded the mind graph as fixed rules inside `Agent.step()`, what would you lose in each case? (Hint: testability, replaceability, context management)
2. If the "single integration seam" (`Agent.step()` → `graph.invoke()`) became multiple seams (e.g., Streamlit calling the mind graph directly, and the intervention logic also invoking the LLM), what would happen to state management and auditability?
3. The mock backend and the real LLM backend may head in opposite directions under the same structure (§2.3). What does this mean for "simulation conclusions"? How would you mitigate the validity problem of silicon sampling (design document §14) in your design?
4. Why is `cross_cutting_ratio` a "structural independent variable" rather than an "outcome variable"? In your system, what quantity plays the same role?
5. Where do you place the adjudication points in your design? Against design document §4.6: what does the Streamlit-button = interrupt analogy specifically mean in your system? Why should the "agent cognition layer" have no human adjudication (§10.3)?
6. Cost model `N×T×K`: how many calls / how much money did your route actually spend? What did you trade for controllable cost (shrinking scale / mock first / model tiering / caching)? Which item are you willing to sacrifice, and which would you never sacrifice?

## 7. FAQ (troubleshooting)

| Symptom | Cause / fix |
|---|---|
| `streamlit run` won't open / port occupied | 8501 occupied: `streamlit run app.py --server.port 8502`; or use `netstat -ano \| findstr 8501` to find the process holding it |
| Mesa tutorial code from the web errors out (`schedule` / `Time` / `unique_id`) | That is 2.x style; the four 3.x differences are in §2.2; the case locks `mesa>=3.0,<4` |
| `FutureWarning: The use of the 'seed' keyword argument is deprecated` | mesa 3.5 replaced `seed=` with `rng=` (§2.2①); the case code already uses `rng=seed` |
| Network graph / mind graph tab blank | vis-network / mermaid rendering depends on a CDN; in offline classrooms, cache it in advance or use screenshots (case README "Known limitations") |
| Real backend 503 `model_not_found` | School gateway model names must carry the provider prefix (`Qwen/…`, `deepseek-ai/…`); use the sidebar's "🔌 Test Connection" to diagnose |
| Real backend too slow / too expensive to run | Mock first; shrink scale (start at 10×4); use a cheap model for reflect; check the sidebar's estimated call count before running (design document §5) |
| `use_container_width` deprecation warning | Replaced by `width="stretch"` since streamlit 1.65 (§1.2 version note) |
| `import src.world...` is slow / pulls in langgraph | The case package's `__init__.py` full import chain (§3.4 observation 3); when you only need a pure function, import the module file directly, or accept the 1–2 seconds |
| Garbled Chinese in the terminal | `$env:PYTHONUTF8="1"`; the terminal needs a UTF-8 font |
| `POLARSIM_LLM_API_KEY` doesn't seem to take effect | The environment variable is only used for headless runs; for UI runs, fill the key in the sidebar (session memory only). Neither goes into run.json / git |

## Appendix: File Map

| File | Role |
|---|---|
| `design-polarization-sim.md` | **Referenced document**: the complete design plan (every "design document §N" in this document refers to it) |
| `polarization-sim-case/` | **Reference implementation**: app.py + src/ (mind/world/runner/viz/llm/config) + tests/ (82 cases) + examples/run_basic.py |
| `polarization-sim-case/README.md` | Case usage guide: see the simulation in five steps / two-scenario demo / backend configuration / known limitations |
| `week08/sim_app_min.py` (student-created) | §1.3 minimal Streamlit app (code in the main text; save and run it yourself) |
| `week08/mini_world.py` (student-created) | §2.3 minimal Mesa world (code in the main text; save and run it yourself) |
| `week08/net_metrics.py` (student-created) | §3.4 network & metrics quick exercise (code in the main text; save and run it yourself) |
| `langgraph-intro-lab.md` (previous lab) | Prerequisite: StateGraph / nodes / conditional edges / round cap |
| `langgraph-multiagent-lab.md` (same week) | Parallel lab: the Subagents pattern (main agent + subagents-as-tools) |

## References

**This lab's document set**

- Referenced document (design plan): [`design-polarization-sim.md`](./design-polarization-sim.md)
- Reference implementation guide: [`polarization-sim-case/README.md`](./polarization-sim-case/README.md)

**Official documentation**

- Streamlit: <https://docs.streamlit.io> (includes `st.session_state`, `st.components.v1.html`, AppTest testing)
- Mesa documentation (3.x stable): <https://mesa.readthedocs.io/stable/> (core concepts and API: Model / Agent / AgentSet / NetworkGrid / DataCollector. ⚠️ Version trap: the bare domain and the `/latest/` path point to the **Mesa 4.0 pre-release** development docs, which differ from the 3.x API used in this course — trust the `/stable/` in the URL)
- Mesa getting-started tutorial: <https://mesa.readthedocs.io/stable/getting_started.html> (official tutorial series: first model → AgentSet activation → space → DataCollector; prerequisite reading for §2)
- Mesa 3.x migration guide: <https://mesa.readthedocs.io/stable/migration_guide.html> (official 2.x → 3.x difference list, matching the four key points in §2.2 of this document; many online tutorials are still 2.x style — defer to this page)
- Mesa example model library: <https://mesa.readthedocs.io/stable/examples.html> (complete implementations of classic ABMs; the three most relevant to this case: **Schelling** segregation model (cluster emergence), **Epstein Civil Violence** threshold model (individual rules → collective outcomes), **Virus on a Network** network contagion); user-contributed models at <https://github.com/mesa/mesa-examples>
- Mesa source and community: <https://github.com/mesa/mesa> (issues / Discussions / release notes; the case locks `mesa>=3.0,<4` — do not mix APIs while 4.0 is in development)
- LangGraph: <https://docs.langchain.com/oss/python/langgraph/overview> (StateGraph / conditional edges / persistence)
- networkx: <https://networkx.org> (`watts_strogatz_graph` / `gnp_random_graph` / `barabasi_albert_graph` / `spring_layout`)

**Theory and methods literature**

- Lazarsfeld, P. F., & Merton, R. K. (1944). Mass communication, popular taste and organized consumer action. (Original paper on the two-step flow; the book version is the entry below)
- Katz, E., & Lazarsfeld, P. F. (1955). *Personal Influence: The Part Played by People in the Flow of Mass Communications*. Free Press.
- Allport, G. W. (1954). *The Nature of Prejudice*. Addison-Wesley. (Contact hypothesis)
- Sunstein, C. R. (2017). *#Republic: Divided Democracy in the Age of Social Media*. Princeton University Press. (Echo chambers and group polarization)
- Cinelli, M., De Francisci Morales, G., Galeazzi, A., Quattrociocchi, W., & Starnini, M. (2021). The echo chamber effect on social media. *PNAS*, 118(9), e2023301118.
- Del Vicario, M., Bessi, A., Zollo, F., Petroni, F., Scala, A., Stanley, H. E., & Quattrociocchi, W. (2016). The spreading of misinformation online. *PNAS*, 113(3), 554–559.
- Watts, D. J., & Strogatz, S. H. (1998). Collective dynamics of 'small-world' networks. *Nature*, 393, 440–442.
- Barabási, A.-L., & Albert, R. (1999). Emergence of scaling in random networks. *Science*, 286, 509–512.
- ter Hoeven, E., Kwakkel, J., Hess, V., Pike, T., Wang, B., rht, & Kazil, J. (2025). Mesa 3: Agent-based modeling with Python in 2025. *Journal of Open Source Software*, 10(107), 7668. <https://doi.org/10.21105/joss.07668> ([Direct PDF link](https://www.theoj.org/joss-papers/joss.07668/10.21105.joss.07668.pdf); Mesa's official peer-reviewed paper, also the self-study material for this week after class; cite this when referencing simulation tools in the paper, not the GitHub repository)