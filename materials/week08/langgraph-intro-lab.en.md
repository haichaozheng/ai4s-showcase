# LangGraph Intro Lab: Build Your First StateGraph by Hand

> Corresponds to the Week 08 Session 1 in-class lab. We open with a warm-up using a **zero-configuration minimal graph** (no LLM calls — build intuition for "how state flows through the graph"); then Tasks 1 and 2 use **real LLM nodes** throughout (bare openai SDK, configured via `.env`): get the "generate → critique → revise" skeleton running; Task 3 switches to a different kind of graph — splitting the agent's cognition into three nodes: **perceive → reflect → decide** (`mind_graph_simple.py`, compare with the mind graph design of `polarization-sim-case`). Once these run, you'll have a complete mental model ready for Session 2 (equipping the graph with tools) and Session 3 (multi-agent orchestration).

## Lab Objectives

After completing this lab, you should be able to:

- Define shared state with `TypedDict`, assemble a StateGraph with `add_node` / `add_edge` / `add_conditional_edges`, then `compile()` and `invoke()` it
- Understand three correspondences: **a node is just an ordinary function** (reads state, returns a dict to update state — whether it calls an LLM internally, or which model it calls, the graph doesn't care), **an edge is just a constant**, and **a conditional edge is just a routing function** (returns a string naming the next node)
- Tell apart two kinds of nodes: **role-layer nodes** (generate/critique — several "personas" collaborating on one thing) and **cognition-layer nodes** (perceive/reflect/decide — how one "person" processes environmental information), and explain the scenarios each is suited to
- Pave the way for Sessions 2 and 3: Session 2 equips the same graph topology with on-demand tool calling (`coding/task2_mcp.py`), and Session 3 extends it into Subagents multi-agent orchestration (`task2_multiagent.py` is its full engineering version)

## 0. Environment Setup

After activating `.venv` from the repository root:

```powershell
cd ai4s/weeks/week08
python -c "import langgraph; print(langgraph.__version__)"
```

**Configure the LLM connection (required for Tasks 1–3 — real LLM calls throughout; the warm-up subsection doesn't need it)**: the easiest way is to create `week08/.env` and write in the following three lines (i.e., "Method A" below); if you'd rather not let the key touch disk, use environment variables instead ("Method B"):

```ini
# 学生实操（DeepSeek，便宜）：key 在 platform.deepseek.com 注册获取。
# deepseek-flash 为当前模型名（DeepSeek-V4.1-Flash）；旧名 deepseek-chat / deepseek-reasoner
# 已于 2026-07 停用——网上旧教程里若见到，请一并改掉。
LLM_BASE_URL=https://api.deepseek.com
LLM_MODEL=deepseek-flash
LLM_API_KEY=<你的 deepseek key>
```

### How to Set the API Key: Pick Either of Two Methods (Required for Tasks 1–3)

**Method A: write it into** `.env` — i.e., the third line of the template above (replace `<你的 deepseek key>` with your real key). Simple and intuitive; `.env` is already covered by `.gitignore`, so anything written there won't be committed.

**Method B: environment variables** — the key never lands on disk in any file (this is how the current repo is configured). The scripts' default configuration is already `https://api.deepseek.com` + `deepseek-flash`, so **you don't even need** to create a `.env` — just set a single `LLM_API_KEY` variable:

Windows PowerShell:

```powershell
# B1 临时——只在当前窗口有效，关掉就没了（适合快速试跑）
$env:LLM_API_KEY = "sk-你的key"

# B2 永久——用户级；重开终端才生效
#    （VS Code / Cursor 内置终端建议重启整个编辑器最稳）
setx LLM_API_KEY "sk-你的key"

# B3 一次性注入——分号后紧接你要跑的命令，key 只在那一次调用里生效、不留环境
#    例（做完任务二之后）：$env:LLM_API_KEY="sk-你的key"; python task2.py
$env:LLM_API_KEY = "sk-你的key"; python 你的脚本.py
```

### Connect the LangChain Official Docs MCP (Recommended, Can Be Done Before Class; Not Required for the Lab)

The official LangGraph documentation provides two **public** MCP servers (no registration, no API key needed). Plug them into the coding assistant you already use (Claude Code / Cursor / OpenCode / VS Code, etc.) and you can query the latest LangChain / LangGraph / LangSmith docs and API references anytime while doing the lab — your assistant will no longer make up APIs from stale memory:

| Server | URL | Coverage |
|---|---|---|
| `docs-langchain` | `https://docs.langchain.com/mcp` | Concept guides, tutorials, how-tos (why, how) |
| `reference-langchain` | `https://reference.langchain.com/mcp` | API reference: classes, methods, parameter signatures (Python / JS / Java / Go) |

Common client setups (see the [official instructions](https://docs.langchain.com/use-these-docs.md)):

- **Claude Code**: `claude mcp add --transport http docs-langchain https://docs.langchain.com/mcp` (same for reference — add one more entry)
- **Cursor / VS Code**: add both URLs to the MCP settings JSON (field names per the official page)
- **OpenCode**: add two `"type": "remote"` entries under `mcp.servers` in the project's `opencode.jsonc`; saving connects them automatically

> **Already configured in this repo**: just clone this project and it works — the root `opencode.jsonc`'s `mcp.servers` already contains these two `"type": "remote"` entries, nothing to add manually. (That file also holds tokens for other services and is already in `.gitignore` — **do not share it or paste it into docs**.) Only if you do the lab in another editor/client do you need to wire it up manually as described above.

This step **does not affect any task in this lab** — you can complete everything without it. Once it's set up, whenever you hit an uncertain API in a "Modify and Observe" step, just ask your assistant, e.g.:

> **Q**: "How can a LangGraph conditional edge return multiple node names?"  
> `**docs-langchain` answer** (key points from the official guide): a routing function can return a node name, `END`, **a list of names** (those nodes run in parallel in the next superstep — i.e., fan-out), or a `Send` object (map-reduce); you can also pass a dict that maps the function's output to node names.  
> `**reference-langchain` answer**: first `search_api("add_conditional_edges")` to locate `langgraph.StateGraph.add_conditional_edges`, then `get_symbol` for the full signature and parameter docs (supports Python / JS / Java / Go).

### Warm-up: A Minimal Runnable Graph (30 Seconds, No LLM Calls, No `.env` Needed)

Before the formal tasks, first put up the graph skeleton with a "fixed-output" node to build intuition for **how state flows through the graph**. The warm-up graph is also a straight line; the only difference is that the node makes no LLM call and returns fixed content as-is:

```mermaid
flowchart LR
    s([START]) --> m["mock_llm 节点<br/>（固定输出，不调 LLM）"]
    m --> f([END])
```

Save the code below as `week08/warmup.py` and run it (it needs no API key at all):

```python
from langgraph.graph import StateGraph, MessagesState, START, END


def mock_llm(state: MessagesState):
    return {"messages": [{"role": "ai", "content": "hello world"}]}


graph = StateGraph(MessagesState)
graph.add_node(mock_llm)          # 不传名字，LangGraph 自动取函数名 "mock_llm"
graph.add_edge(START, "mock_llm")
graph.add_edge("mock_llm", END)
graph = graph.compile()

result = graph.invoke({"messages": [{"role": "user", "content": "hi!"}]})
print(result["messages"][-1].content)   # hello world
```

**Observe three things**:

1. `MessagesState` is a ready-made state that ships with LangGraph (a `messages` list) — Task 1 defines its own state with `TypedDict`, and the principle is exactly the same
2. A node does exactly one thing: **receive state → return a dict to update state**. This `mock_llm` makes no LLM call and returns fixed content, but the way the graph is assembled (`add_node` / `add_edge` / `compile` / `invoke`) is no different from a real LLM graph
3. After running, `result["messages"]` contains two entries: your `"hi!"` and the AI's `"hello world"` — state **accumulates continuously as it flows through the graph**

**Run it in the terminal** (no API key, no `.env` needed):

```powershell
cd ai4s/weeks/week08
python warmup.py    # 预期输出：hello world
```

Starting from Task 1, we replace this mock node with a real LLM call. Task 1's code goes in a new file `week08/task1.py`; Task 2 copies it to `task2.py` and keeps modifying it. The repo ships reference implementations of both (`coding/task1.py` / `coding/task2.py`) — compare against them when you're done.

## 1. Task 1: Generate-Node Pipeline (Get the Flow Running First)

This task's target graph structure — a straight line with two endpoints:

```mermaid
flowchart LR
    s([START]) --> gen["generate 节点<br/>（LLM 依研究目标提假设）"]
    gen --> f([END])
```

Goal: research goal → (LLM) generates hypotheses → end. Create a new `task1.py`, copy the code below into it, and run it (`python task1.py`):

```python
import os
import sys
from typing import TypedDict

from dotenv import load_dotenv
from openai import OpenAI
from langgraph.graph import StateGraph, START, END

# Windows 控制台默认 GBK：统一按 UTF-8 输出，避免中文/特殊符号触发 UnicodeEncodeError
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

load_dotenv()


def _chat(system: str, user: str, temperature: float = 0.7) -> str:
    """一次 LLM 调用：裸 openai SDK，配置全走环境变量（与课程案例同一约定）。"""
    client = OpenAI(
        base_url=os.getenv("LLM_BASE_URL", "https://api.deepseek.com"),
        api_key=os.getenv("LLM_API_KEY") or os.getenv("DEEPSEEK_API_KEY") or "not-needed",
    )
    resp = client.chat.completions.create(
        model=os.getenv("LLM_MODEL", "deepseek-flash"),
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        temperature=temperature,
    )
    return resp.choices[0].message.content or ""


# 1) 共享状态：全图的「白板」，所有节点都读写它
class ResearchState(TypedDict):
    research_goal: str    # 研究目标（入口，由用户给出）
    hypotheses: str       # 当前版本的假设（generate 节点产出）
    round: int            # 已完成的生成轮数


# 2) 节点 = 普通函数：读状态 → 调 LLM → 返回 dict 更新状态
def generate(state: ResearchState) -> dict:
    user = (
        f"研究目标：「{state['research_goal']}」\n"
        "请据此提出 2 条面向研究目标的研究假设。要求：每条都是"
        "明确变量间关系、直指研究问题的陈述句，用编号列出。"
    )
    hyp = _chat(
        "你是一位科研假设生成器，只提出面向研究目标的研究假设。", user, temperature=0.8
    )
    return {"hypotheses": hyp, "round": state.get("round", 0) + 1}


# 3) 组装图：START → generate → END
g = StateGraph(ResearchState)
g.add_node("generate", generate)
g.add_edge(START, "generate")
g.add_edge("generate", END)
graph = g.compile()

# 4) 调用：传入初始状态，拿到最终状态
result = graph.invoke({
    "research_goal": "课程论文写作中使用AI对学生成长的影响机理是什么",
    "hypotheses": "",
    "round": 0,
})
print(f"轮数: {result['round']}")
print(f"假设:\n{result['hypotheses']}")
```

> The example research goal is a **mechanism question** ("课程论文写作中使用AI对学生成长的影响机理是什么" — *What is the mechanism through which using AI in course-paper writing affects students' growth*), well suited to deriving testable hypotheses. Note that it belongs to the same topic domain as Task 3's topic but has a **different input form**: the "role layer" generate–critique loop of Tasks 1/2 takes a **research question** as input, while the "cognition layer" perceive–reflect–decide mind graph of Task 3 takes a **stance proposition** as input (the topic is still "研究生在课程论文写作中应该尽可能多地使用AI工具辅助" — *Graduate students should use as many AI tools as possible to assist them in writing course papers* — stance evolution requires a refutable proposition; a question has no stance), so you can directly contrast the division of labor between the two kinds of graphs.

**Modify and Observe**:

1. Replace the research goal with a topic you're interested in, rerun, and watch how state flows through the whole graph
2. How do you print the graph's work at every step? (See the "Want to See Every Node?" subsection below)

### Run It in the Terminal

After copying the code into `task1.py`, run it in the terminal:

```powershell
cd ai4s/weeks/week08
python task1.py
```

Expected output: the first line is `轮数: 1`, followed by `假设:` and 2 numbered research hypotheses. If you get a 401 / connection error, go back to Section 0 to check the API key configuration; after changing the research goal in "Modify and Observe", just rerun with the same command.

### Want to See Every Node? Swap `invoke` for `stream`

`invoke` only returns the final state; you can't see the nodes executing one by one. Replace the call section at the end of `task1.py` with the following — it collects every step while the graph runs, **prints the final result first, then replays the entire working process from beginning to end** (the repo's reference implementation `coding/task1.py` already uses this style; you can run `python coding/task1.py` directly to compare):

```python
INIT = {
    "research_goal": "课程论文写作中使用AI对学生成长的影响机理是什么",
    "hypotheses": "",
    "round": 0,
}

print("开始运行图…（1 次 LLM 调用，稍等几秒）")
state = dict(INIT)   # 手动镜像图的合并规则（同名键覆盖），记录每个节点收到的状态
process_log = []
for step in graph.stream(INIT, stream_mode="updates"):
    for node, update in step.items():
        process_log.append((node, dict(state), update))   # 记下：收到什么、返回什么
        state.update(update)

result = state   # 保留与 invoke 版一致的命名——coding/test_task2.py 会断言模块级 result

# ① 输出最终结果
print(f"轮数: {state['round']}")
print(f"假设:\n{state['hypotheses']}")

# ② 再把整个工作过程打印一遍：ResearchState 逐字段展开，一行一个字段
FIELDS = ("research_goal", "hypotheses", "round")   # ResearchState 的全部字段

def _show(label: str, snapshot: dict) -> None:
    """逐字段打印快照：本步更新里没有的字段，标注（未更新）。"""
    print(f"  {label}:")
    for key in FIELDS:
        if key not in snapshot:
            print(f"    {key:<14}= （未更新）")
            continue
        text = "（空）" if snapshot[key] == "" else str(snapshot[key])
        text = text.replace("\n", "\n" + " " * 20)   # 多行文本的续行缩进对齐
        print(f"    {key:<14}= {text}")

print("\n===== 工作过程回放 =====")
for i, (node, received, update) in enumerate(process_log, 1):
    print(f"[第 {i} 步] 节点 {node}")
    _show("收到状态（完整）", received)
    _show("返回更新（增量）", update)
```

The replay output is exactly the answer to "how to print the graph's work at every step": what a node **receives** is the current full state (ResearchState expanded field by field), and what it **returns** is an increment containing only the fields it rewrote — fields marked `（未更新）` were not touched by this node and keep their original values in the graph's state, which is exactly why you "return a dict instead of mutating state directly". After finishing Task 2, swap `task2.py`'s `invoke` for the same snippet (`FIELDS` changed accordingly to `("research_goal", "hypotheses", "critique", "round", "passed")`), and every round of the "generate → critique → revise" loop will be preserved in the replay (the nodes in `coding/task2.py` print progress themselves, so you can still watch each round live while it runs).

> If you want a **full state snapshot** after each step, switch `stream_mode` to `"values"` (each step yields the entire merged state) — handy for watching how state accumulates step by step.

## 2. Task 2: Add a Critique Node and a Conditional Edge (the "generate → critique → revise" Loop)

This task's target graph structure — after critic there's one extra **choice node**, `route_after_critic` (the conditional edge's routing function, same name as in the code below): it reads state and decides which edge to take next — wrap up, or send it back to generate for another revision round (dashed lines are the rework path):

```mermaid
flowchart TD
    s([START]) --> gen["generate<br/>第 1 轮：提假设<br/>后续轮：依批评修订"]
    gen --> cri["critic<br/>LLM 方法学批评<br/>VERDICT: PASS / REVISE"]
    cri --> route{"route_after_critic<br/>路由函数（选择节点）"}
    route -->|"passed 或轮次用尽（round >= MAX_ROUNDS）"| f([END])
    route -.->|"未通过且轮次未用尽"| gen
```

Save Task 1's `task1.py` as `task2.py`, fill in the TODOs, and you get a loop with a round cap — this is exactly the structure of Session 2's multi-agent example. Modify `task2.py`:

```python
MAX_ROUNDS = 3


class ResearchState(TypedDict):
    research_goal: str
    hypotheses: str
    critique: str      # TODO: 补上这个字段（批评意见）
    round: int
    passed: bool       # TODO: 补上这个字段（批评者是否判为通过）


def generate(state: ResearchState) -> dict:
    if state.get("round", 0) == 0:
        user = (   # 第一轮：与任务一相同，依目标提假设
            f"研究目标：「{state['research_goal']}」\n"
            "请据此提出 2 条面向研究目标的研究假设。要求：每条都是"
            "明确变量间关系、直指研究问题的陈述句，用编号列出。"
        )
    else:
        user = (   # TODO: 后续轮次——把上一轮假设与批评意见一并交给 LLM，
                   #       要求它逐条回应批评、给出修订后的假设
            ...
        )
    hyp = _chat(
        "你是一位科研假设生成器，只提出面向研究目标的研究假设。", user, temperature=0.8
    )
    return {"hypotheses": hyp, "round": state.get("round", 0) + 1}


def critic(state: ResearchState) -> dict:
    # TODO: 让 LLM 从三个标准审阅假设——① 目标一致性 ② 可行性 ③ 新颖性；
    #       要求输出格式：第一行只能是 VERDICT: PASS 或 VERDICT: REVISE，随后逐条批评
    user = (
        ...
    )
    text = _chat("你是一位严格但公正的方法学批评者。", user, temperature=0.2)
    passed = ...   # TODO: 从裁决行解析——提示："VERDICT: PASS" in text
    return {"critique": text, "passed": passed}


def route_after_critic(state: ResearchState) -> str:
    # 条件边的路由函数——返回「下一步节点名」字符串：
    #       通过（passed）或轮次用尽（round >= MAX_ROUNDS）→ END；
    #       否则 → "generate"（送回上一节点，再修一轮）
    if state.get("passed") or state.get("round", 0) >= MAX_ROUNDS:
        return END
    return "generate"


# 组装处需要补三行（提示）：
#   g.add_node("critic", critic)
#   g.add_edge("generate", "critic")          # 原来 generate → END 要改掉
#   g.add_conditional_edges("critic", route_after_critic)
```

After running, observe the two endings of the real LLM critic: **verdict PASS → wrap up after one round**; **consecutive REVISE → sent back to `generate` for another revision round, until the `MAX_ROUNDS` cap** — this is the ReAct runaway-loop failure mode and fallback covered in Session 1.

**Modify and Observe**:

1. Add one line to the `generate` node — `print(f"[第 {state.get('round', 0) + 1} 轮]")` — and count how many rounds the loop actually ran
2. Add a 4th criterion to the critic — "ethical feasibility" — and watch the verdict change (run it twice; LLM verdicts are stochastic)
3. Change `MAX_ROUNDS` to 1 and to 5, and observe how the cap fallback works
4. (Optional) Temporarily change the critic's system prompt to "regardless of hypothesis quality, the first line is always VERDICT: REVISE" and watch the loop run to the cap before wrapping up — **remember to change it back after observing**

> When unsure about an API (e.g., how to pass the third argument of `add_conditional_edges`, or whether a routing function can return a list), just ask your assistant — this repo is already wired to `docs-langchain` / `reference-langchain` (see Section 0).

### How to Test (Cheapest to Most Expensive — Recommended Order)

The repo ships a **zero-cost smoke test** `coding/test_task2.py`: before importing your new `week08/task2.py`, it swaps `openai` for a fake client, so it can assert "how many rounds the loop actually ran and when it stopped" **without going online and without burning tokens**. After filling in the TODOs, run it first:

```powershell
cd ai4s/weeks/week08
python coding/test_task2.py
# [PASS]    round=1  passed=True   调用次数=2   ← 批评者永远PASS：1 轮收工
# [REVISE]  round=3  passed=False  调用次数=6   ← 批评者永远REVISE：靠 MAX_ROUNDS 兜底停下
# [小写]    round=3  passed=False  调用次数=6   ← 裁决小写匹配失败：退化为跑满上限（最隐蔽的坑）
# [OK] 图接线 / 条件边路由 / MAX_ROUNDS 兜底 / 裁决解析 均符合预期
```

### Run It in the Terminal

Once the TODOs are filled in and `python coding/test_task2.py` passes, run it for real:

```powershell
cd ai4s/weeks/week08
python task2.py
```

Expected: the loop runs 1–3 rounds (decided by the critic's verdict and `MAX_ROUNDS`), printing the revised hypotheses at the end. To see each round's internal output, add the round-count print from "Modify and Observe" item 1 — the repo's reference implementation has built-in progress printing (`[第 N 轮] generate：…` / `critic：…` / routing decision), which you can compare against.

## 3. Task 3: One Person's Mind Graph — Perceive, Reflect, Decide

### Case Background: Opinion Polarization / Information Cocoon Social Simulation

The full case behind this task is `polarization-sim-case/` (an extension case of the W7 simulation-decision / W8 agent work), answering a classic social-science question: **How do social network structure and discourse flow shape opinion polarization and information cocoons?**

The case is split into three layers, each using a bit of what you learned in this lab:

| Layer | Technology | Responsibility |
|---|---|---|
| Config panel & visualization | Streamlit | Set the debate topic, tune network/dissemination parameters, watch the live network graph and polarization curves |
| The "world" | Mesa | Agent network, round-by-round scheduling, data collection (`run.json`) |
| Each agent's "mind" | **LangGraph** | The shared template graph `perceive → retrieve_memory → reflect → decide` — this is the layer Task 3 has you replicate in minimal form |

Simulation setup: a number of agents with persona settings (`personas.yaml`) hold multiple rounds of discussion around a debate topic; each agent **publicly posts one comment per round** (= its own decision reason), and the comments others "scroll past" are injected into the next round's thinking — stances evolve as discourse flows; whether polarization emerges and how it evolves — run it and read the data.

Task 3 pulls out **one agent's mind** and turns it into a minimal version, `mind_graph_simple.py`: drop memory retrieval and the multi-agent world, keep only the core "perceive → reflect → decide" loop, and **you are its environment** — type in neighbors' stances and comments by hand and watch how it thinks and what stance it takes. Full design: `design-polarization-sim.md`; case usage: `polarization-sim-case/README.md`.

Tasks 1 and 2 build "**role layer**" graphs: several LLM personas (generator, critic) collaborating around one task. Task 3 switches to a completely different kind of graph — the "**cognition layer**": how one "person" processes environmental information. It is a minimal version of the mind graph (`perceive → retrieve_memory → reflect → decide`) from the `polarization-sim-case/src/mind/` case.

Target graph structure — note the diamond after `perceive`: **"are there neighbors?" is exactly a choice node**, the same mechanism as Task 2's `route_after_critic`, except it returns not `END` but two ordinary node names:

```mermaid
flowchart TD
    s([START]) --> p["perceive 感知<br/>纯代码：统计邻居立场"]
    p --> route{"route_after_perceive<br/>路由函数（选择节点）"}
    route -->|"有邻居"| r["reflect 反思<br/>LLM 第一人称心理活动"]
    route -.->|"无邻居（短路，不调 LLM）"| h["hold 保持原立场"]
    r --> d["decide 决策<br/>LLM 输出严格 JSON<br/>new_opinion + reason"]
    d --> f([END])
    h --> f
```

`perceive` is a pure-code node; it also works out `has_neighbors` (whether it heard anyone) and writes it into state; `route_after_perceive` reads this field to decide which edge to take next — **a routing function produces no new information; it only reads state and picks an edge**, exactly like `route_after_critic` reading `passed` / `round` in Task 2.

### Skeleton Code: Create `mind_graph_simple.py` and Fill In 3 TODOs

The imports and `_chat` are exactly the same as in Task 1 (you also need `import json, re, statistics`) — just copy them over. The skeleton provides the state definition, the pure-code node, routing, graph assembly, and the main loop; what's left for you to fill in are the three LLM nodes (`reflect` / `decide` / `hold`):

```python
MAX_MEMORY = 8  # 记忆滚动上限（防止无限增长）

OPINION_SCALE = "立场量表 [-1, +1]：-1 强烈反对，0 中立，+1 强烈支持。"


# 1) 共享状态：一个人的「白板」（total=False：字段可缺席，用 state.get 读）
class MindState(TypedDict, total=False):
    # -- 输入（每轮由外部喂进来）--
    persona: str              # 我是谁（中性人口学简介，不含立场）
    topic: str                # 讨论议题（大家在争什么）
    opinion: float            # 我当前的立场 [-1, +1]
    observation: list[float]  # 这轮听到的邻居立场
    seen_comments: list[str]  # 这轮刷到的他人评论
    memory: list[dict]        # 信念史（跨轮持久）
    round: int                # 当前轮次（记进记忆）
    # -- 认知过程（图内产生）--
    neighbor_mean: float      # perceive：邻居立场均值
    has_neighbors: bool       # perceive：有没有听到别人（条件边用）
    reflection: str           # reflect：反思文本
    new_opinion: float        # decide：新立场
    reason: str               # decide：公开理由（可审计、可被「访谈」）


# 2) 节点 = 普通函数

def perceive(state: MindState) -> dict:
    """感知：纯代码，不调 LLM——把环境信息整理成「我看到了什么」。"""
    obs = [float(x) for x in (state.get("observation") or [])]
    mean = statistics.fmean(obs) if obs else 0.0
    return {"neighbor_mean": mean, "has_neighbors": bool(obs)}


def route_after_perceive(state: MindState) -> str:
    """条件边：听到别人了才反思；什么都没听到 → hold（不硬想）。"""
    return "reflect" if state.get("has_neighbors") else "hold"


def reflect(state: MindState) -> dict:
    """反思：LLM 第一人称——我怎么看这个局面？我动摇了吗？"""
    # TODO: 把 topic / persona / 当前立场（附 OPINION_SCALE）/ 本轮邻居立场 /
    #       刷到的评论 / 记忆（memory 最近几条的「第 N 轮我在 X.XX」摘要）拼进 user，
    #       调 _chat（system：「你在扮演一个具体的人参与公共议题讨论。请保持角色、
    #       用第一人称说话。」，temperature=0.7），要求只输出 2-3 句心理活动、
    #       不给具体数值决定
    text = ...
    return {"reflection": text}


def decide(state: MindState) -> dict:
    """决策：LLM 输出严格 JSON；解析失败 → 保持原立场（兜底，不抛异常）。"""
    # TODO: ① 上下文（同 reflect）+「你刚才的反思」拼进 user，要求只输出一个
    #          严格合法的 JSON 对象 {"new_opinion": <float>, "reason": "<1-2 句>"}
    #          （system 强调只输出 JSON，temperature=0.3）
    #       ② 解析：用 re 找出文本中的 {…} 再 json.loads；任何失败 →
    #          new_opinion = 原立场（float(state.get('opinion', 0.0))），不抛异常
    #       ③ 记忆滚动：把本轮 {"round", "opinion"(原), "new", "reason"} 追加进
    #          memory，只保留最近 MAX_MEMORY 条
    ...
    return {"new_opinion": ..., "reason": ..., "memory": ...}


def hold(state: MindState) -> dict:
    """无邻居短路：不调 LLM，保持原立场，并记一条记忆。"""
    # TODO: 返回 原立场 + 一句理由（如「这轮没有邻居可以交流…」）+ 一条与 decide
    #       同结构的记忆（reflection 可标注「跳过反思」）
    ...


# 3) 组装图
def build_mind_graph():
    g = StateGraph(MindState)
    g.add_node("perceive", perceive)
    g.add_node("reflect", reflect)
    g.add_node("decide", decide)
    g.add_node("hold", hold)
    g.add_edge(START, "perceive")
    g.add_conditional_edges(
        "perceive",
        route_after_perceive,
        {"reflect": "reflect", "hold": "hold"},   # 路径映射：路由返回值 → 目标节点名
    )
    g.add_edge("reflect", "decide")
    g.add_edge("decide", END)
    g.add_edge("hold", END)
    return g.compile()


# 4) 主程序：for/while 循环代替 Mesa——每轮把「邻居立场 + 评论」喂给图，
#    跨轮的 opinion 与 memory 由外部保存再注入（对照案例里 Agent.step() 每轮调一次 invoke）
if __name__ == "__main__":
    graph = build_mind_graph()
    state = {
        "persona": "我是一名财经高校的硕士研究生，平时用 AI 查资料、改代码，也担心被它替代思考。",
        "topic": "研究生在课程论文写作中应该尽可能多地使用AI工具辅助",
        "opinion": 0.3,
        "memory": [],
    }
    print(f"议题：{state['topic']}\n初始立场：{state['opinion']:+.2f}\n")
    i = 0
    while True:
        i += 1
        raw = input("① 这轮听到的邻居立场 [-1,+1]（如 -0.7, -0.5, +0.6；回车=无邻居）：")
        observation = [float(x) for x in re.findall(r"[-+]?\d*\.?\d+", raw or "")]
        print("② 这轮刷到的评论（逐行输入，空行结束）：")
        comments = []
        while (line := input("   > ").strip()):
            comments.append(line)
        out = graph.invoke({**state, "observation": observation,
                            "seen_comments": comments, "round": i})
        state["opinion"], state["memory"] = out["new_opinion"], out["memory"]
        print(f"--- 第 {i} 轮 ---\n反思：{out.get('reflection', '')}")
        print(f"决策：{out['new_opinion']:+.2f}\n理由：{out['reason']}\n")
        if input("回车继续下一轮（输入 q 结束）：").strip().lower() == "q":
            break
    print(f"最终立场：{state['opinion']:+.2f}")
    print("\n=== 记忆轨迹（可被「访谈」） ===")
    for m in state["memory"]:
        print(f"第 {m['round']} 轮：{m['opinion']:+.2f} → {m['new']:+.2f}｜{m['reason']}")
```

> The repo's reference implementation `coding/mind_graph_simple.py` adds two pieces of engineering hardening on top of this skeleton — compare them after you finish: a `--demo` mode (built-in 3-round neighbor script, for classroom projection); and an EOF fallback for `input()` (doesn't crash when Ctrl+Z / the pipe is drained). Design differences in one sentence: the case's `MindState` has 20+ fields, its nodes are generated by a `make_nodes(llm)` closure factory, and it also carries a `retrieve_memory` retrieval loop; this skeleton cuts it down to 12 fields, module-level functions calling `_chat` directly, and memory only rolling-accumulating — **same structure, teaching-scale**.

### Run It in the Terminal

After filling in the TODOs, run interactive mode first (you are the outside environment):

```powershell
cd ai4s/weeks/week08
python mind_graph_simple.py          # 交互模式：你就是外界环境
python mind_graph_simple.py --demo   # 演示模式：内置 3 轮剧本，课堂投影用（对照参考实现自行补上）
```

**Interactive mode = you play the neighbors**: each round, type ① the neighbors' stances (e.g., `-0.6, -0.4`) and ② what they said (one line at a time; finish with a blank line). The agent perceives, reflects, and decides accordingly, outputting a new stance and a public reason; **leave the stance input empty = no neighbors this round**, taking the `hold` branch (no LLM call). At the end it prints the cross-round accumulated "memory trace", so you can look back at why it changed (or didn't change) its mind each round. Suggestion: make the first round's neighbor stances deliberately opposite to your initial stance (+0.30) and the comments substantive, to see whether it moves and how much.

**Classroom play**: one person acts as the "environment" typing in the neighbors' words, while everyone else **predicts first** which way the agent's stance will move and how far, then watches the actual decision — the gap between prediction and reality is itself discussion material (the LLM's tendency toward the middle ground; where the persuasion threshold lies).

### Modify and Observe

1. Inject `memory` into the `decide` prompt as well (right now only `reflect` sees the memory), and observe whether in round 3 it "remembers" the criticism from round 1
2. Delete the `hold` node and let the no-neighbors case go through `reflect` too, then observe what happens (the LLM invents reasons out of empty information — the value of the fallback branch)
3. Add the rule "only count as moved if the neighbors' stance mean differs from your current stance by more than 0.5" to `route_after_perceive` (or have `perceive` compute an extra field for it to read), going straight to `hold` when the rule isn't met — experience how a **choice node** saves LLM calls with a heuristic
4. Think: Task 2's loop is capped by `MAX_ROUNDS`; where is Task 3's loop cap? (Hint: in interactive mode you decide the number of rounds; in the case it's `MAX_RETRIEVE`)

> When modifying the graph, if you need to look up the latest API — e.g., how to write `add_conditional_edges`' path mapping — just ask your assistant (`docs-langchain` for concepts, `reference-langchain` for signatures); you can also compare against the full version in `polarization-sim-case/src/mind/graph.py`.

## 4. Reflection Questions (Write Them Into Your Lab Record)

1. In your graph, which step corresponds to "human judgment"? If you were to set a "pause and wait for a human verdict" breakpoint there, where would you put it, and why? (Breakpoint design lands in W9; this week's lab doesn't cover it)
2. What happens if you remove the `MAX_ROUNDS` cap? Drawing on this lab or the ReAct paper (`REACT.pdf`), give one example of a runaway loop.
3. This lab's "generate → critique → revise" loop is isomorphic to which step of your own research (e.g., W5 hypothesis refinement, W6 data-cleaning re-check)?
4. (Answer after doing Task 3) Task 2's generate/critique are "role layer" nodes; Task 3's perceive/reflect/decide are "cognition layer" nodes. Think it through together with `design-polarization-sim.md` §10.3: if you were to add an `interrupt` breakpoint to Task 3's graph, which node should it go on? Why should an agent's **cognition layer** not have human verdicts?

## 5. Submission

- `task1.py` (Task 1)
- `task2.py` (Task 2 final version)
- One complete round of `mind_graph_simple.py` interactive mode (what environment input you gave, how the agent reflected, how its stance moved; submit only if you did Task 3)
- Lab record: run outputs of each task + answers to the reflection questions

## Appendix: Reference Solution for Task 2

Open and check it (after writing it yourself first)

```python
def generate(state: ResearchState) -> dict:
    if state.get("round", 0) == 0:
        user = (
            f"研究目标：「{state['research_goal']}」\n"
            "请据此提出 2 条面向研究目标的研究假设。要求：每条都是"
            "明确变量间关系、直指研究问题的陈述句，用编号列出。"
        )
    else:
        user = (
            f"研究目标：「{state['research_goal']}」\n"
            f"上一轮假设：\n{state.get('hypotheses', '')}\n"
            f"批评意见：\n{state.get('critique', '')}\n"
            "请逐条回应批评，给出修订后的 2 条假设（仍面向研究目标、编号列出）。"
        )
    hyp = _chat(
        "你是一位科研假设生成器，只提出面向研究目标的研究假设。", user, temperature=0.8
    )
    return {"hypotheses": hyp, "round": state.get("round", 0) + 1}


def critic(state: ResearchState) -> dict:
    user = (
        f"研究目标：「{state['research_goal']}」\n"
        f"待审假设：\n{state['hypotheses']}\n"
        "请从三个标准审阅：① 目标一致性（是否紧扣研究目标）② 可行性（能否用数据/实验检验）"
        "③ 新颖性（是否只是常识）。"
        "输出格式：第一行只能是 VERDICT: PASS 或 VERDICT: REVISE；"
        "随后逐条给出具体、可操作的批评（若 PASS 则简述满足理由）。"
    )
    text = _chat("你是一位严格但公正的方法学批评者。", user, temperature=0.2)
    return {"critique": text, "passed": "VERDICT: PASS" in text}


def route_after_critic(state: ResearchState) -> str:
    if state.get("passed") or state.get("round", 0) >= MAX_ROUNDS:
        return END
    return "generate"  # 必须与 add_node 注册的节点名一字不差
```

Assembly:

```python
g = StateGraph(ResearchState)
g.add_node("generate", generate)
g.add_node("critic", critic)
g.add_edge(START, "generate")
g.add_edge("generate", "critic")
g.add_conditional_edges("critic", route_after_critic)
graph = g.compile()
```
