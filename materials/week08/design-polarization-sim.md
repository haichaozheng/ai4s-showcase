# 设计方案：Streamlit + Mesa + LangGraph 社会仿真应用（收敛版）

> 案例：**舆论极化 / 信息茧房**（LLM 意见动力学）
> 定位：ai4s 课程 W7（仿真决策）/ W8（智能体）延伸案例，社科博士生 PBL 模板

---

## 1. 目标与定位

构建一个课堂可跑、学生可改、过程可审计的社会仿真应用，同时满足：

1. **网络结构仿真**——agent 在网络里互动、立场涌现极化（Mesa）；
2. **类人认知**——agent 不是硬编码规则，而是"感知→回忆→反思→决定→说理由"（LangGraph）；
3. **低门槛交互**——配置/运行/可视化全在浏览器，纯 Python，零前端（Streamlit）；
4. **可审计可复现**——每轮立场与理由留痕，配置+种子+结果存盘可重载。

研究问题（两层）：**基座层——"社会网络中同伴（朋友）的观点与评论会提高舆论极化吗？"**
（默认，任何基线运行都触及）；**干预层——"事实核查能否缓解舆论极化？代价是什么？"**
（打开干预开关、跑 A/B 对比后触及）。

---

## 2. 架构总览

```
┌──────────────────────────────────────────────────────────┐
│  Streamlit 应用（配置台 + 可视化 + HITL 按钮）              │
│  侧栏：参数配置   主区：网络图/极化曲线/agent 访谈/A-B 对比   │
├──────────────────────────────────────────────────────────┤
│  世界层 · Mesa                                             │
│  Model / Agent 群体 / NetworkGrid / 时间调度 / DataCollector │
├──────────────────────────────────────────────────────────┤
│  心智层 · LangGraph（每个 agent 的认知图，共享模板）           │
│  perceive → retrieve_memory → reflect → decide             │
├──────────────────────────────────────────────────────────┤
│  产物层 · run.json                                          │
│  config + seed + 每轮立场/边/reason + 指标 + 成本            │
└──────────────────────────────────────────────────────────┘
```

结合缝只有一处：**Mesa 的 `Agent.step()` 里调一次 `graph.invoke()`**。Streamlit 调 Mesa，Mesa 调 LangGraph，LangGraph 调 LLM（学校网关 `llm.swufe.edu.cn/v1`，经 openai SDK；默认模型 `Qwen/Qwen4-35B-A3B-FP8`，另有零成本 mock 后端）。逐层解耦。

**为什么这样分工（呼应课程"harness vs framework"）**：Streamlit 是"界面/配置"，Mesa 是"现成仿真引擎"，LangGraph 是"自造 agent 心智图"——三者各占一层，谁也不替代谁。

---

## 3. 核心设计

### 3.1 心智图（LangGraph）——应用的心脏

图**只定义一次（模板），所有 agent 共享**，各自用自己的状态 `invoke`。

**State：**

```python
class MindState(TypedDict):
    persona: str            # 中性人口学简介（姓名/年龄/性别/教育背景）
    topic: str              # 讨论议题（大家在争什么）
    observation: list       # 这轮看到的邻居立场（感知输入）
    seen_comments: list     # 本轮刷到的他人公开发言 [{pos, opinion, comment, neighbor}]
    memory: list[dict]      # 长期记忆 / 信念史（跨轮持久）
    opinion: float          # 当前立场 [-1, +1]
    reflection: str         # 反思：我怎么看这些邻居、信念是否要动
    new_opinion: float      # 决定：新立场
    reason: str             # 理由 = 本轮公开发布的评论（可审计、可访谈、邻居可见）
    uncertain: bool         # 是否需再查记忆（条件边用）
```

**节点：**

| 节点 | 职责 | LLM | 模型 |
|---|---|---|---|
| `perceive` | 解析邻居立场 → observation | 否（纯代码） | — |
| `retrieve_memory` | 从 memory 取相关经验（可选向量检索） | 否/轻 | — |
| `reflect` | "结合 persona、所见、所记，我怎么看？" | 是 | 便宜快模型 |
| `decide` | 产出 new_opinion + reason（JSON） | 是 | 强模型 |

**条件边：**

```
perceive → (无邻居) → 保持原立场，直接结束
reflect  → (uncertain=True) → retrieve_memory（再查记忆，循环，上限 2 次防失控）
reflect  → (uncertain=False) → decide
decide   → END
```

**Prompt 要点：**
- `reflect`：给 persona + 邻居立场 + 记忆摘要，要求输出"我对当前局面的判断 + 是否动摇"；
- `decide`：要求**严格 JSON** `{new_opinion: float, reason: str}`，reason 用第一人称、可被"访谈"；
- persona = **中性人口学壳**（仅姓名、年龄、性别、教育背景，不注入立场与说话风格）：
  立场完全由初始分布与网络交互涌现，避免 persona 带来需求特征（demand characteristics，
  见 §14：先观察大模型本身的倾向）；本案例人格库为 14 名研究生
  （`personas.yaml`，以财经领域专业为主，另含社会学、法学；agent 数超过库容时姓名程序化补位、全场唯一，人口学字段轮换复用库内条目）；
- **议题（topic）必须显式注入** system+user：辩题不明时"反对/支持"无所指，真实 LLM
  会退回中庸收敛（观察到的真实行为），极化无从谈起——默认议题在 `personas.yaml`
  顶层 `topic:`，侧栏可改，生效议题记录进 run.json `model_versions.topic`；
- **评论流通（comments）**：每人每轮公开发布一条评论（= decide 的 reason，零额外
  LLM 成本）；他人"刷到"的评论原文（附其当前立场）注入 reflect/decide——观点影响的
  介质从数字升级为话语。**可见性概率模型**（cfg `comment_visibility`）：评论对全场
  公开，但每个 (评论者, 阅读者) 对独立抽样——邻居以 p_neighbor（默认 0.9）看到、
  非邻居以 p_other（默认 0.1）看到（「即使公开发布，也是默认邻居看到的概率更高」：
  高邻居概率 = 回音室结构，低非邻居概率 = 广场残余曝光；跨簇信息流仍主要交给
  echo_break 干预）。抽样用 `model.random`（seed 控制）→ 可复现；侧栏两滑杆可调。
  **发言权开关 `degree_weighted`（默认关）= 度数加权发言概率**：开启后每人每轮按
  度数加权概率决定是否公开发言——发言概率**随度数线性插值**（`degree_weighted_prob`
  纯函数）：全场度最低的节点以 `p_publish_min`（默认 0.3）、度最高的以
  `p_publish_max`（默认 0.9）发言，中间节点按度数线性插值，**不被永久禁言**——
  低度节点只是说得更少。每轮用 `model.random` 抽样 → seed 可复现。
  **更新观点 ≠ 发表评论**：未发言者立场照常
  被心智图演化（只是 `published=False`、评论文本不公开，决策日志可审计、邻居刷
  不到）——两级传播理论的软版本（Lazarsfeld & Merton 1944：枢纽高频、普通人低频，
  更接近真实社媒发声频率分布）。发言权（度数概率）由本开关控制；思考（是否真
  LLM 认知）由认知后端全局决定（mock=全员模拟思考零成本 / openai=全员真实思考，
  §5），两者独立；echo_break 加跨簇边直接改变枢纽地位 → 发言权结构与干预联动。
  已发布旧评论不消失（时间线语义）。

### 3.2 世界层（Mesa）

> ⚠️ **以下代码已按 Mesa 3.x 官方迁移指南核实**（2026-12-24）。3.x 相对 2.x 的关键差异：
> ① Model 必须 `super().__init__(seed=...)`，seed 经 super 传入；
> ② Agent **不再传 unique_id**（自动分配，从 1 起），`super().__init__(model)`；
> ③ **Time/schedule 模块已废弃**——`RandomActivation` 等调度器改用 `model.agents`（AgentSet）的 `shuffle_do("step")` / `do("step")`；
> ④ agent 创建时自动注册进 `model.agents`，**无需 `schedule.add()`**；`model.agents` 只读。

```python
class OpinionAgent(mesa.Agent):
    def __init__(self, model, persona, op0):
        super().__init__(model)                   # Mesa 3.x：unique_id 自动分配，不传 uid
        self.persona, self.opinion, self.memory = persona, op0, []
        self.mind = build_mind_graph()            # 共享图模板（一个模型建一次即可）

    def step(self):
        nb = [a.opinion for a in self.model.grid.get_neighbors(self.pos, include_center=False)]
        out = self.mind.invoke({                  # ← 唯一结合缝
            "persona": self.persona, "observation": nb,
            "memory": self.memory, "opinion": self.opinion,
        })
        self.opinion = clamp(out["new_opinion"])
        self.memory = out["memory"]
        self.model.record(self.unique_id, self.round, self.opinion, out["reason"])
```

```python
class PolarizationModel(mesa.Model):
    def __init__(self, cfg, seed=None):           # cfg = Streamlit 传来的配置 dict
        super().__init__(seed=seed)               # Mesa 3.x 必须；seed 传给 super
        self.round, self.intervention = 0, cfg["interventions"]
        self.grid = build_network(cfg["network"])  # networkx → mesa.space.NetworkGrid
        self.datacollector = ...
        for i in range(cfg["agents"]["n"]):
            a = OpinionAgent(self, personas[i], init_opinion(i, cfg))
            self.grid.place_agent(a, a.pos)       # 自动注册进 model.agents，无需 schedule.add

    def step(self):
        self.agents.shuffle_do("step")            # Mesa 3.x：AgentSet 取代 schedule（串行随机激活）
        if self.intervention.get("fact_check", {}).get("enabled") and self.round == ...:
            apply_fact_check(self)                # 反事实干预钩子
        self.round += 1
        self.datacollector.collect(self)
```

> 注：`shuffle_do` 仍是串行执行（课堂够用）；大规模并行化见 §5 速度条目。

**网络拓扑**（networkx 生成 → Mesa NetworkGrid）：

| 拓扑 | 参数 | 对应社会结构 |
|---|---|---|
| small_world | Watts-Strogatz `k, p` | 熟人网络（最常用）；配合 bimodal 奇偶交替 = 跨群接触结构 |
| random | Erdős–Rényi `p` | 随机社交 |
| scale_free | Barabási–Albert `m` |  influencer/大V 网络 |
| community | `groups, k_intra, bridges` | **分群网络（回音室结构前提）**：节点连续切分为 groups 组，组内 small-world 子图（`k_intra` 邻居 + 环兜底连通），组间 `bridges` 条随机桥边（默认 1 保整体连通；0 = 纯回音室）。camp（阵营）按同一套切分公式确定 → 「community + bimodal」自动等于「立场按簇对齐」 |

**极化指标**（`metrics.py`）：立场标准差、双峰系数、簇数量（聚类后）、平均邻居立场差、**跨群暴露率 `cross_cutting_ratio`**（连接异阵营端的边占比：接触结构 ≈ 0.6+、回音结构 ≈ bridges/总边数——「为什么一个↓一个↑」的结构自变量，进 run.json 与曲线）。每轮算一次进 DataCollector。

### 3.3 记忆设计

- **短期**：当轮 observation（图内 State，调用结束即弃）；
- **长期**：`memory` 列表（信念史/关键事件），存 Mesa agent 属性，跨轮持久；
- **进阶（P5 可选）**：memory 配向量库（faiss），`retrieve_memory` 语义检索——"类人记忆"升级，留作扩展。

### 3.4 反事实 / 干预（仿真决策的核心）

干预 = "改一个参数再跑一遍"，Streamlit 侧栏做开关：

| 干预 | 实现 | 政策问题 |
|---|---|---|
| 事实核查 | 指定轮注入"真实立场"信号 | 平台该不该上核查 |
| 破茧/破洞 | 随机加跨簇连接 | 算法该不该推异质内容 |
| 媒体 bias | 改 persona 初始立场分布 | 信息源极化的后果 |

A/B 对比：同 seed 跑"核查开/关"两次，叠加极化曲线。

---

## 4. Streamlit 应用设计

### 4.1 页面布局

```
┌─ 侧栏（配置）────────────┐  ┌─ 主区（tabs）─────────────────────┐
│ 研究目标 [文本]           │  │ [环境配置][网络回放][极化曲线]      │
│ agent 数 [slider 5–50]   │  │ [认知轨迹][访谈][A-B][历史][心智图] │
│ 拓扑 [select]+参数        │  │                                   │
│ 初始立场 [select]         │  │ 环境配置：跑前预览——初始网络/人设/  │
│ 轮数 [slider 2–20]       │  │ 立场分布/配置成本（build_preview，  │
│ 干预：核查/破洞 [toggle]  │  │ 零 LLM 调用，与仿真初始态一致）     │
│ 模型：认知后端预设下拉    │  │ 运行中：实时过程面板——进度+逐轮指标 │
│ 思考开关=认知后端         │  │ +实时网络（plotly 逐轮刷新）        │
│ 种子 [number]            │  │ +逐 agent 决策日志（event_cb，      │
│ [▶ 运行仿真] [预估成本]   │  │ 边跑边看，LLM 后端可看它逐个想完）  │
└──────────────────────────┘  └───────────────────────────────────┘
```

### 4.2 配置 schema（侧栏 → 后端）

```yaml
goal: "社会网络中同伴（朋友）的观点与评论会提高舆论极化吗"   # 基座层默认；干预层备选见 §14
topic: ""                            # 讨论议题（全场辩论的共同话题）；空 → 回退 personas.yaml 顶层 topic
agents: { n: 20, persona_template: "policy_debate" }
network: { topology: "small_world", params: { k: 4, p: 0.3 } }
# topology 可选 small_world / random / scale_free / community；
# community 参数：{ groups: 2, k_intra: 3, bridges: 1 }（分群网络=回音室结构前提，§3.2）
# camp（阵营）由拓扑派生：community → 社区归属；其余 → 索引奇偶。写入 run.json agents 元数据
opinions: { init_distribution: "bimodal", center: 0.7, range: [-1, 1] }
                              # center = 初始立场强度（双峰/三簇中心距原点距离，侧栏滑杆 0.4–0.8）：
                              # 初始极化指数 ≈ √(center²+σ²)，起点分裂程度成为可操纵的自变量；
                              # uniform 忽略。center≤0.5 时 n=10 下约 16% 运行初始簇数被判 1（GAP=0.5 断口）
rounds: 8
interventions:
  fact_check: { enabled: true, round: 4, strength: 0.5 }
  echo_break: { enabled: false }
model:
  backend: "openai"                      # mock（零成本，默认）/ openai（真实 LLM）
  base_url: "http://llm.swufe.edu.cn/v1" # 学校网关（OpenAI 兼容端点）；自己的网关改这里
  reflect: "Qwen/Qwen4-35B-A3B-FP8"      # 可分层：reflect 用便宜模型，decide 用强模型
  decide:  "Qwen/Qwen4-35B-A3B-FP8"      # 模型名须带提供商前缀（Qwen/、deepseek-ai/…）
  temperature: 0.7
  # API Key 绝不进配置：侧栏填写（仅会话内存）或环境变量 POLARSIM_LLM_API_KEY
# 思考 = 全局开关：由 model.backend 决定（mock=全员模拟思考零成本 /
# openai=全员真实思考），无逐 agent 选择性闸门（§14 2026-12-24 决定）
comment_visibility:
  p_neighbor: 0.9                # 邻居看到某条评论的概率（回音室结构）
  p_other: 0.1                   # 非邻居看到某条评论的概率（广场残余曝光）
  degree_weighted: false         # 度数加权发言概率（默认关：人人每轮发言）
  p_publish_min: 0.3             # 全场度最低节点的每轮发言概率
  p_publish_max: 0.9             # 全场度最高节点的每轮发言概率
  # degree_weighted 开：发言概率随度数**线性插值**（度越高概率越高，无人被永久禁言）；
  # 更新观点 ≠ 发表评论——未发言者立场照随心智图演化，仅 published=false 留痕。
  # 发言权（度数概率）与思考（后端全局开关）独立
reproducibility: { seed: 42, save_artifact: true }
```

### 4.3 可视化（关键：网络图用嵌入组件）

Streamlit 内建网络图较弱，**用 `st.components.v1.html()` 嵌 vis-network**（或 ECharts graph）：

```python
import streamlit.components.v1 as components
components.html(vis_network_html(nodes, edges), height=500)
# nodes: 颜色映射立场[-1红,0灰,+1蓝]，大小映射度数
# edges: 网络邻接
```

- **网络图**：vis-network 力导向，节点颜色=立场，一眼看极化分簇；
- **极化曲线**：plotly/altair 折线（极化指数 vs 轮次），干预轮画竖线标记；
- **agent 访谈**：`st.selectbox` 选 agent + 轮次 → 显示该轮 `reason`（稳健，无需 JS↔Python 桥）；
- **A/B 对比**：两条极化曲线叠加 + 差异摘要。

> 进阶（可选）：vis-network 点击节点 → `postMessage` 回 Streamlit 联动访谈面板。需 JS 桥，留作 P5。

### 4.4 进度与异步

仿真跑几分钟（LLM 调用），不能阻塞：

- **短跑（课堂默认，10 agent×4 轮）**：`st.spinner` / `st.progress` 同步跑；
- **长跑**：后台线程/进程跑，`st.progress` + 轮询状态；或 `st.session_state` 存中间结果分轮渲染。

### 4.5 run artifact（可复现的核心）

每次运行存 `runs/<时间戳>_seed<seed>/`：

```json
// run.json
{
  "config": { ...完整配置... },
  "seed": 42,
  "model_versions": { "reflect": "...", "decide": "...", "mesa": "3.x", "langgraph": "..." },
  "rounds": [
    { "round": 0, "opinions": {"0": -0.3, ...}, "edges": [[0,1],...], "metrics": {...} }
  ],
  "reasons": [ { "agent": 7, "round": 3, "reason": "我看到邻居都转向了……" } ],
  "cost": { "llm_calls": 240, "tokens": 180000, "usd": 1.2 }
}
```

Streamlit 加"重载历史 run"下拉 → 重新渲染旧结果做对比。

### 4.6 HITL 按钮（= W8 断点对照）

Streamlit 的"运行 → 看结果 → 决定干预 → 再运行"循环**本身就是 human-in-the-loop**：

| Streamlit | LangGraph 对照 |
|---|---|
| [▶ 运行] 按钮 | 图执行 |
| 看极化曲线后决定"要不要开核查" | `interrupt` 断点 |
| 改配置再跑 | `Command(resume=...)` |

**教学点**：同一个"人裁决"概念，Streamlit 里是按钮、LangGraph 里是 interrupt——学生能看到两种实现，呼应 W8"断点设在判断处"。

---

## 5. 成本与性能控制（头号约束）

**成本模型**：`N agents × T rounds × K 次 LLM 调用/心智图`，默认 K=2（reflect+decide）。
20×6×2 = **240 次/跑**；A/B ×2 → 480 次。

**成本控制（按有效性）：**

1. **认知后端全局开关**（最根本）：`mock` = 全员模拟思考、**零 LLM 调用**（课堂先跑通流程）；`openai` = 全员真实思考。无逐 agent 选择性闸门——保真度均匀，"要不要想"是全局决定而非逐人裁剪（§14 2026-12-24 决定）；
2. **压规模**：课堂先 10 agent × 4 轮跑通，再按需放大；
3. **模型分层**：reflect 用便宜快模型，decide 用强模型；
4. **缓存**：相同 (persona, observation, memory) 命中缓存；
5. **跑前预估**：Streamlit 显示"本次预估 N 次调用 / ~$X"，超过阈值警告。

**速度**：`step()` 阻塞在多节点 LLM 图；Mesa 默认串行 → 慢。课堂小规模可接受；大规模需异步化或降 LLM 触发频率。

---

## 6. 可审计与可复现

- **逐轮留痕**：`model.record(agent_id, round, opinion, reason)` 全存；
- **运行工件**：`run.json`（§4.5）含 config/seed/模型版本/轨迹/成本；
- **可访谈**：存了 reason → 能回看"agent 7 第 3 轮为何转向"——纯 ABM 给不了的定性证据；
- **LLM 非确定性**：固定 seed/温度/模型版本并写入 artifact；同配置多 seed 对比看稳健性。

---

## 7. 项目结构

```
polarization-sim/
├── app.py                    # Streamlit 入口（配置侧栏 + 结果 tabs）
├── pyproject.toml
├── README.md
├── src/
│   ├── mind/                 # LangGraph 心智层
│   │   ├── graph.py          # build_mind_graph()
│   │   ├── state.py          # MindState
│   │   ├── nodes.py          # perceive/retrieve/reflect/decide
│   │   └── prompts.py        # persona/reflect/decide 提示词
│   ├── world/                # Mesa 世界层
│   │   ├── model.py          # PolarizationModel
│   │   ├── agents.py         # OpinionAgent
│   │   ├── network.py        # 拓扑生成
│   │   ├── metrics.py        # 极化指数/聚类
│   │   └── interventions.py  # 事实核查/破洞
│   ├── viz/                  # 可视化
│   │   ├── network_html.py   # vis-network HTML 生成
│   │   └── charts.py         # plotly 极化曲线
│   ├── runner/               # 运行与产物
│   │   ├── run.py            # 单次运行 + 存 run.json
│   │   └── artifacts.py      # 重载历史 run
│   ├── llm/                  # LLM 接入（mock / OpenAI 兼容）+ 成本预估
│   └── config/
│       ├── personas.yaml
│       └── experiments.yaml
├── runs/                     # 运行工件（gitignore）
└── tests/
```

---

## 8. 技术栈与版本

| 组件 | 选型 | 备注 |
|---|---|---|
| Python | ≥3.11 | |
| 仿真内核 | **mesa（≥3.0, <4）** | ✅ 已核实迁移指南：`super().__init__(seed)`、Agent 自动 unique_id、AgentSet 取代 schedule（§3.2）；仍锁版本 |
| 心智编排 | **langgraph + langchain-core** | StateGraph / 条件边 |
| LLM 接入 | **openai SDK**（OpenAI 兼容） | 学校网关 + mock 后端零成本测试；分层与缓存留作进阶 |
| Web UI | **streamlit** | 配置 + 可视化 |
| 网络图 | **vis-network**（经 `st.components.v1.html`） | 力导向；备选 ECharts graph / pyvis |
| 图表 | plotly / altair | 极化曲线 |
| 网络拓扑 | networkx | 小世界/随机/无标度 |
| 数据 | pandas / numpy | DataCollector、指标 |
| 配置 | pyyaml | persona/实验 |

---

## 9. 实施阶段（教学递进）

| 阶段 | 内容 | 目的 | 规模 |
|---|---|---|---|
| **P1 基线** | 10 agent，`step()` 里**一次裸 LLM 调用**（方式 a） | 跑通"仿真+LLM"，体会成本 | 10×4 |
| **P2 心智图** | 升级 perceive→reflect→decide 图（方式 b） | "agent 心智是一张图"，能访谈理由 | 10–20×6 |
| **P3 Streamlit** | 配置侧栏 + 运行按钮 + 网络图/曲线 | 学生亲手改参数看涌现 | 同上 |
| **P4 反事实** | 干预开关 + A/B 对比 + run.json | 仿真决策：反事实实验 | ×2 变体 |
| **P5 进阶** | 异步 / 向量记忆 / OpenCode 薄集成 | 工程深化 | 选做 |

**关键 pedagogical 设计**：P1（裸调用）vs P2（图）的对比是讨论题——"多出来的图换来了什么？"（答案：可审计认知 + 可访谈理由 + 类人记忆，而非"能跑"）。

---

## 10. 学生如何感知 LangGraph 的价值（设计主线）

**设计原则**：LangGraph 的价值不能被"讲"出来，必须被"看到"。两个感知通道（设计过程对照、实验结果消融）+ 一个概念对照（断点）。断点机制教学不在本案例重复——归 W8 第 2 节专门材料（§10.3）。

### 10.1 通道一 · 设计过程：P1 裸调用 vs P2 图（对照实验）

同一研究问题跑两个版本（§9 的 P1/P2），**唯一差别是 `step()` 里的认知实现**：

| | P1 裸调用 | P2 心智图 |
|---|---|---|
| `step()` 内容 | 一次 LLM 调用出立场+理由 | `graph.invoke()`：perceive→retrieve→reflect→decide |
| 学生看到的工件 | 一段 prompt + 一个输出 | **图结构图**（mermaid 渲染进 Streamlit）+ **逐节点认知轨迹** |
| 加"记忆/工具/断点" | 改 prompt、改代码逻辑 | **改图**（加节点/条件边），认知流程显式可见 |

**展示工件**（Streamlit 内置两个面板）：
- **图结构图**：`graph.get_graph().draw_mermaid_png()` 渲染心智图为图片嵌进页面（默认走 mermaid.ink 需联网；离线降级：`st.components.v1.html` + mermaid.js CDN）——学生第一次"看见"认知是一张图；
- **认知轨迹面板**：每个节点的输入/输出落 trace（perceive 的 observation → retrieve 命中的记忆 → reflect 的反思文本 → decide 的 JSON），选 agent+轮次即可逐节点回看。

**课堂讨论题**："两个版本的极化曲线可能差不多，那图换来了什么？"——预期答案：**可审计的认知过程 + 可访谈的理由 + 显式可控的流程（条件边/循环上限）+ 可扩展性**，而非"能跑"。

### 10.2 通道二 · 实验结果：消融实验（把价值量化）

用消融（ablation）证明图里每个部件的贡献——**去掉一个部件，观察退化**：

| 消融变体 | 预期退化 | 感知点 |
|---|---|---|
| 去掉 `reflect`（perceive→decide 直连） | reason 变模板化，缺"我看到→我怎么想→我决定"链条 | 反思环节的价值 |
| 去掉 `memory`（每轮从零开始） | 立场翻转不连贯、忘记之前说过的话 | 记忆的价值 |
| 去掉条件边循环上限（演示用） | 失控循环 / token 爆炸 | 流程控制的价值 |
| P1 裸调用 vs P2 全图 | **指标相近，reason 质量差异大** | "结果像 ≠ 认知像" |

**度量方法**（社科学生熟悉的定性+定量混合）：
- reason 结构完整性 rubric（是否含观察引用/信念权衡/结论，1–3 分人工盲评）；
- 立场翻转的"有据率"（翻转的 agent 中 reason 给出理由的比例）;
- 学生盲评：混排 P1/P2 的 reason，猜哪条来自图版本。

### 10.3 概念对照 · 断点设在判断处（只对照，不做 interrupt 练习）

本案例的"人判断"只有一个真实位置：**研究判断层**——"看完结果，决定下一个干预/是否再跑"。它已被 Streamlit"跑→看→决定→再跑"循环覆盖（§4.6）：

| 层次 | 谁判断 | 本案例落点 | 需要真 interrupt？ |
|---|---|---|---|
| 研究判断层 | 研究者 | Streamlit 干预按钮循环 | 否——按钮已覆盖 |
| agent 认知层 | ~~人~~ | **不该有人**——agent 改主意正是仿真要观察的涌现对象 | 否——粒度错误 |
| 机制教学层 | — | interrupt/Command 机制教学在 W9 写作-审计工作流落地（本周实验不涉及） | 否——不重复 |

**为什么不给 agent 的 decide 节点设 interrupt**：20 agent × 每轮 1 次 → 一轮挂 20 个 pending interrupt，人裁决不过来；且人在认知层逐点介入等于把"涌现"干预掉，仿真不再是仿真。

**可选讨论题（不做练习）**：若一定要"真断点"，唯一说得通的粒度是**轮次边界断点**（轮与轮之间暂停，研究者决定继续/调整/终止）——但 Streamlit 分次运行同样能做，故只作讨论题。

**案例聚焦**：本案例的 LangGraph 价值在**心智图**（可审计认知），断点（人工裁决）设计在 W9 写作-审计工作流落地——各归其位，本身即"何时用什么工具"的示范。

### 10.4 与 W8 学习目标的逐条对应

| W8 目标（plan.md） | 本案例落点 |
|---|---|
| StateGraph：状态/节点/边/条件边 | MindState + 四节点图 + 记忆检索循环（§3.1） |
| 失败模式与兜底（循环、幻觉观察） | retrieve 循环上限 2；decide 强制 JSON + 解析失败重试（§3.1、§12） |
| 人工裁决 / 断点机制（本周目标已移除，W9 落地） | 本案例只做概念对照（§4.6、§10.3），不设 interrupt 练习 |
| "何时值得上框架、何时 prompt 纪律就够" | P1 vs P2 对照 + 消融 + 跑前成本预估（§5、§10.1、§10.2） |
| 裁决点 / 断点设在判断处（断点机制 W9 落地） | Streamlit 干预按钮 = 裁决断点（§4.6） |

---

## 11. 仿真过程可视化与分析设计

**目标**：学生要能"看见仿真在发生"，而不只是看最终曲线。五层感知，全部由 run.json 驱动（前端纯渲染，无状态）。

### 11.1 过程感知（运行时）

- **逐轮进度**：`st.progress` + 当前轮次/已消耗调用数实时显示；
- **分轮渲染**：每轮结束即把快照写入 `st.session_state`，页面无需等全部跑完（长跑不白屏）；
- **轮次滑块（核心交互）**：跑完后拖动滑块回放任意轮的网络状态——节点**位置固定**（networkx 布局只算一次），**颜色随立场变化** → 直观"看着极化发生"。

### 11.2 认知感知（每个 agent）

- **认知轨迹面板**：选 agent + 轮次 → 纵向展示 perceive→retrieve_memory→reflect→decide 各节点的输入输出（§10.1）；
- **agent 访谈**：选 agent → 显示其跨轮 reason 时间线；进阶版：一个"访谈者"LangGraph 图读该 agent 的 memory + reasons，回答"你第 3 轮为什么转向？"——**用 LangGraph 分析 LangGraph 生成的数据**，本身即教学点。

### 11.3 结构感知（网络）

- vis-network 力导向图：节点颜色=立场（红→灰→蓝连续映射），大小=度数，hover 显示 persona；
- **簇叠加**：Louvain 社区检测的簇用节点描边/底色区分 → "信息茧房"一眼可见；干预（破洞）后簇边界变化可直接观察。

### 11.4 结果分析（事后）

- **极化曲线**：基线 vs 干预 A/B 叠加，干预轮画竖线标记；
- **立场分布直方图**：轮 0 → 轮 T 的分布演化（双峰性可视化）；
- **指标对照表**：std / 双峰系数 / 簇数 / 平均邻居立场差，逐轮 pandas 表 + 差异高亮；
- **成本仪表盘**：实际调用数/tokens/USD vs 跑前预估，偏差归因（缓存命中率、模型输出长度）。

### 11.5 可视化技术落点

| 组件 | 实现 |
|---|---|
| 网络图（含轮次回放） | `st.components.v1.html` + vis-network；每轮快照预生成 JSON，滑块切换重渲染 |
| 图结构图 | `draw_mermaid_png()`（联网）或 mermaid.js CDN 组件（离线） |
| 曲线/直方图 | plotly |
| 认知轨迹/访谈 | 纯 Streamlit（selectbox + markdown），数据来自 run.json 的 trace/reasons 字段 |
| 全部数据来源 | run.json（§4.5）——需在其 schema 中追加 `traces` 字段（逐节点输入输出摘要） |

> run.json schema 增补：`"traces": [{ "agent": 7, "round": 3, "nodes": {"perceive": {...}, "reflect": "...", "decide": {...}} }]`。

---

## 12. 课堂交付（45 分钟一节课版）

1. **主案例演示**（15 分钟）：跑 20 agent 基线，看极化簇涌现；打开"认知轨迹"面板抽查一个 agent 的 perceive→reflect→decide，展示图结构图（mermaid）；
2. **学生动手**（18 分钟）：改侧栏参数（拓扑/轮数/核查开关），看结果变化；
3. **反事实讨论**（8 分钟）：A/B 对比 → "核查降了极化但加剧沉默，你信吗？"；
4. **价值讨论 + HITL 对照**（4 分钟）："如果去掉 reflect 节点，reason 会差在哪？"（§10.2 消融）→ 点出"这个'决定干预'按钮 = W8 的 interrupt 断点"。

**交付物**：可跑的 `polarization-sim`（P1–P4）+ 极化可视化 + A/B 对比 + 一段 agent 访谈记录 + AI 使用声明草稿。

---

## 13. 可选：OpenCode 薄集成

不强求。想要联动时：

- 加一个 OpenCode command `run_sim`，shell 出 `streamlit run app.py` 或调仿真后端；
- 或 OpenCode 主代理通过 tool 触发仿真、把 run.json 路径回对话；
- Streamlit 仍开浏览器做精美可视化，OpenCode 仍是 agent 流水线（proposal-gen / review-gen）的 harness。

**两者解耦**：Streamlit 独立可用，OpenCode 集成是锦上添花。

---

## 14. 风险与开放问题

| 风险 | 应对 |
|---|---|
| 成本爆炸（N×T×K） | 后端全局开关（mock 零成本）+ 压规模 + 模型分层 + 缓存 + 跑前预估（§5） |
| Mesa 3.x API 差异 | ✅ 已按官方迁移指南核实并修正（§3.2 代码用 3.x 写法）；仍锁 `mesa<4`、动手前跑通最小例 |
| LLM 非确定性 → 不可复现 | 固定 seed/温度/模型版本，存 run.json |
| 合成样本效度（silicon sampling 偏差） | 课堂辩论题：仿真结论 ≠ 实证证据 |
| 心智图失控循环 | retrieve 循环上限 2 |
| Streamlit 网络图弱 | `st.components.v1.html` 嵌 vis-network（§4.3） |
| 长跑阻塞 | 后台任务 + 进度轮询（§4.4） |

**设计决定（2026-12-24）：不给真实 LLM 后端加"群体极化"prompt 引导。**
议题显式注入后（§3.1），真实后端的原生倾向——RLHF 礼貌/中庸——是向中间收敛
（实测：Qwen4-35B，10 agents × 4 轮，bimodal 初始，无干预，极化指数 0.66→0.58，
7/10 agent 收敛向中心）。**刻意不矫正它**：
① 模型的原生收敛倾向本身就是本案例的观测对象（"大模型本身的特征"，
silicon sampling 偏差直接可见，而非只停在风险表里一行字）；
② mock 后端极化单调上升（硬编码强化规则）vs 真实后端收敛的对照，
恰好演示"仿真结论依赖认知后端"——两个后端给出相反结论，学生必须追问为什么。
若学生想让真实后端涌现极化，可作为练习自行设计 prompt 引导并做有/无引导对照
（透明标注是 prompt 引导，不冒充自发涌现）。

**设计决定（2026-12-24）：默认议题定为「研究生在课程论文写作中应该尽可能多地使用AI工具辅助」。**
选题标准四条：① 真实两面性——学术诚信是硬争议
（效率/工具革命 vs 写作即思维/学术规范），双方都有可辩护理由，评论流才有分化张力；
② persona 贴合——人格库以财经高校研究生为主（含社会学、法学），辩题发生在其真实处境；③ 可观察偏差——
保留"问 LLM 对使用 AI 的看法"的反身性，且学术规范属价值敏感域，RLHF 的原生
倾向（说教/谨慎/一边倒）直接可见；④ 课堂安全。与课程形成**元循环**：学生在
ai4s 课里正用 AI 辅助科研，仿真镜像了课堂本身，是反思触发的天然素材。
**修订（2026-12-24，同日）**：原议题「研究生在课程论文与学术写作中建议尽可能多地
使用AI辅助」含先在的极化框架——"尽可能多"是最大化主张、"建议"是预设论断——
既削弱①的"真实两面性"，也可能让真实 LLM 的原生倾向观测混入"对极端框架的反应"。
改为中立命题「研究生在课程论文与学术写作中应该使用AI工具」：去掉先在立场、保留
学术诚信的底层两面性，且与"支持/反对议题"量表及网络图图例读感最顺。
**修订二（2026-12-24，同日，授课教师决定）**：默认议题再改为「研究生在课程论文写作中
应该尽可能多地使用AI工具辅助」——范围收窄到课程论文写作（更具体、更贴研究生真实处境），
主张恢复"尽可能多"的强框架以制造课堂辩论张力。代价如实记录：①"真实两面性"减弱
（支持侧预设为极端、反对侧反成默认理性立场），②真实 LLM 轨道的原生倾向观测混入
"对极端框架的反应"。该框架本身是现成的对照素材：同 seed、同网络，仅换议题措辞
（强框架版 vs 中立版）各跑一遍，即可分离"框架效应"与"网络机制"；中立版
「研究生在课程论文与学术写作中应该使用AI工具」保留为对照臂（侧栏议题框直接输入即可，
零代码）。
备选（课堂演示"换课题扩展性"用）：财经应用版「金融机构在信贷、风控、投顾等
业务中建议深度应用AI」——换 `personas.yaml` 的 topic 行即可，代码零改动。

**设计决定（2026-12-24）：初始立场强度做成侧栏可调参数（`opinions.center`，滑杆
0.4–0.8，默认 0.7），而非固定某个"正确"初始极化值。** 理由：① 合成量表没有外部
"真值"可校准（现实舆论调查无法直接映射到本仿真的立场 std），起点选择是教学法
决策而非校准问题；② n=10 下 std 的标准误 ≈0.16，纠结 0.50 还是 0.55 是伪精度，
重要的是选对 regime（中等分裂 vs 强分裂）；③ 实测：center=0.7 → 初始极化 ≈0.71
（100% 双簇）；0.55/σ0.12 → ≈0.56（99% 双簇）；0.5 → ≈0.52 但 16% 运行初始簇数
=1（断口阈值 GAP=0.5 之下两簇尾巴相交）——滑杆 help 里明示该陷阱；④ 起点成为
自变量后，"初始极化水平如何影响极化动力学"本身可做练习（低起点 vs 高起点各跑
一臂）。默认保持 0.7：强分裂叙事 + 与既有实测记录（真实 LLM 0.66→0.58）可比。

**设计决定（2026-12-24）：默认研究问题从"事实核查能否缓解舆论极化？"改为
"社会网络中同伴（朋友）的观点与评论会提高舆论极化吗？"** 理由：① 问题与默认
体验对齐——学生第一次跑的是基线（不开干预），看到的正是同伴影响机制
（邻居立场数字 + 评论流通 + 邻居可见概率更高），mock 的固守规则与真实 LLM 的
中庸收敛对照都在回答这个问题；② 事实核查是**干预层**问题，要开开关、跑 A/B
才触及，原定默认值写于评论流通机制之前，与基座机制错位；③ 两层结构保留：
goal 只是标签（显示于环境与配置 tab、记录进 run.json），干预层问题
"事实核查能否缓解舆论极化？代价是什么？"在打开 fact_check 开关后使用，
A/B 对比 tab 的教学主线（§3.4 反事实实验）不变。

**设计决定（2026-12-24）：发言权做成「度数加权发言概率」（`degree_weighted`），
"枢纽/关键"判据用度数中心性（degree ≥ 全场中位数）。** 理由：
① "枢纽"字面就是网络枢纽（连接数 = 评论曝光度），两级传播理论
（Lazarsfeld & Merton 1944）是舆论极化课堂的理论锚点，判据与理论对齐；
② 枢纽地位由网络结构决定、相对稳定，评论流里"高频 vs 低频"对比清晰可读；
发言者集合不随立场逐轮漂移；③ 与 echo_break 联动漂亮——加跨簇边直接改变
枢纽地位，发言权结构随干预变化，两个机制互相解释；④ 中位数阈值零调参
（n 小、无需精调），`key_degree` 可设整数留给学生做练习。
**演进（同日，用户反馈）：从"只有关键 agent 发表评论"的二元禁言开关，改为
度数加权的逐轮发言概率**——枢纽以 `p_publish_key`（默认 0.9）高频发言、普通
结点以 `p_publish_silent`（默认 0.3）低频发言但**不被永久禁言**，更接近真实
社媒的发声频率分布；`p_publish_silent=0` 即退回旧的"沉默大多数"二元模式，
一个机制覆盖两种形态。**更新观点 ≠ 发表评论**：未发言者立场仍被心智图照常
演化（只是 `published=false`、评论文本不公开，决策日志可审计）——发言权
（度数概率）与思考（后端全局开关）仍是两类独立决策。此前已发布的旧评论不
消失（真实时间线语义）。
**再演进（同日，两场景演示轮）：发言概率从"中位数阈值二分"改为随度数
线性插值**——`p_publish_min`/`p_publish_max` = 全场度最低/最高节点的每轮
发言概率，中间节点按度数线性插值（`degree_weighted_prob` 纯函数，全场同度
取中点）；`key_degree` 阈值移除。理由：① 连续加权下"度数→发声频率"的
映射更贴近真实社媒的长尾分布，且无需中位数这类离散判据；② 与两场景演示
耦合更好——回音室里枢纽=簇内意见领袖（放大回声），接触场景里枢纽=跨群
桥梁，发言权结构连续地跟随网络结构；③ 端点语义保留：`p_publish_min=0`
仍可让低度节点近乎沉默（概率语义上不被永久禁言）。

**设计决定（2026-12-24）：两场景演示「跨群接触 ↓ vs 回音室 ↑」，mock 与
真实 LLM 双线分工。** 结构：新增 `community` 分群拓扑（§3.2）+ camp 阵营
派生（community→社区归属，其余→索引奇偶，与 `_community_graph` 同一套切分
公式）+ `cross_cutting_ratio` 跨群暴露指标（结构自变量）。机制：mock 新增
**回音激化引擎**——刷到的评论几乎全同阵营（异见占比 ≤ `ECHO_THRESHOLD`=0.2）
→ 每轮朝己见方向走常量小步 `ECHO_STEP`=0.03（群体极化 / wording-radical
shift）；这是对 mock 原"只看数字"哲学的有意扩展（回音机制需读评论阵营），
docstring 已注明。交互：`SCENARIOS` 预设（跨群接触 = small_world+bimodal+
p_other=0+度数加权；回音室 = community+bimodal+同可见性）+ 「🔬 场景对比」
tab（同 seed 一键跑两场景，叠加极化曲线 + 跨群暴露曲线、并排网络图、差异
摘要；对比运行不落盘）。**关键教学点：mock 与真实 LLM 的走向可能相反**——
mock 的极化来自规则（对比固守 + 回音激化），确定性 ↑；真实 LLM 在跨群高质量
说理下会软化（接触假说 ↓，已实测 Qwen4-35B 0.74→0.57），回音室场景是否 ↑
是经验问题（遵守上方"不加群体极化 prompt 引导"的决定，不矫正）。故 ↓/↑
镜像对比是真实 LLM 的现象，mock 用于零成本演示 ↑ 的机制；同一结构下两个
后端方向相反，恰好对应接触理论"好条件 vs 坏条件"的细分，学生必须追问
为什么（§14 首条决定的延伸）。回音室 `bridges` 默认 1（保证连通图；0 =
纯回音室可测）；回音初始立场复用 bimodal（camp 由拓扑派生，不加新分布）。

---

## 15. 验收标准

- [ ] 10+ agent 在网络里跑出可见极化（立场分簇）；
- [ ] Streamlit 侧栏改参数 → 运行 → 出图，闭环课堂可完成；
- [ ] 每个 agent 每轮立场与**理由**可查（访谈面板）；
- [ ] 至少一个反事实 A/B 对比跑出差异；
- [ ] 一次运行的 config/seed/轨迹/成本完整存 run.json，可重载复现；
- [ ] 成本课堂可承受（单次 < 数美元，mock 零成本预跑 + Flash 模型 + 压规模）；
- [ ] 轮次滑块回放 + 认知轨迹面板可用（§11.1、§11.2）；
- [ ] 学生能指出 LangGraph 的至少 2 个具体价值，且能用 §10.2 消融或 §10.1 对照佐证；
- [ ] 学生能用自己的课题套"agent+网络+规则+干预+裁决点"骨架。

---

## 附：与课程主线的呼应

- **W7 仿真决策** → 反事实 A/B（§3.4）+ Streamlit"跑→看→决定"循环；
- **W8 human-in-the-loop / 断点** → Streamlit 干预按钮 = interrupt 对照（§4.6）；
- **W8 框架成本权衡** → P1 vs P2 对比 + 跑前成本预估（§5、§9）；
- **审计/可复现主线** → run.json + 逐轮留痕（§6）；
- **"何时用现成引擎、何时自己造图"** → 本方案即答案：世界用 Mesa（现成引擎），心智自己造图（LangGraph），界面用 Streamlit（现成 UI），OpenCode 集成可选；
- **W8"框架的代价与收益"** → §10 两通道感知（设计对照 / 消融实验）+ 断点概念对照 + §5 成本模型：收益（显式状态、可控流程、可断点）与代价（N×T×K 调用）都让学生亲眼看到；interrupt 机制教学归 W8 第 2 节专门材料，本案例不重复。