# Week 08 Session 2 Advanced Lab: Giving the Graph Tools — LangGraph Tools and Zotero MCP

> Corresponds to Week 08 Session 2 (tools and MCP advanced case). Session 1's `coding/task1.py` / `coding/task2.py` are all "pure LLM nodes" — state, nodes, conditional edges, and loops are all there, but not a single tool call. This lab starts from a **hand-written tool-calling loop `run_agent`** (`coding/play_run_agent.py`) (it assumes you have never studied any agent framework before), then proceeds in three steps:
>
> 1. See clearly **the two basic ways to place "tools" in LangGraph** (standalone tool node / `ToolNode` wrapper), and this session's main thread — "putting the on-demand loop inside the critic node" — in contrast with "who makes the decision" from 1.1;
> 2. Master the MCP protocol with a **toy MCP service (play case)** — no Zotero dependency, no LLM calls;
> 3. Upgrade Session 1's `coding/task2.py` to **`coding/task2_mcp.py`**: when the critic critiques "novelty", it **calls 2 read-only Zotero MCP tools on demand** to search your own literature library for evidence, instead of guessing blindly from the LLM's memory.
>
> Runtime environment: repo-root `.venv` (Python 3.13) with `mcp 2.3.0`, `langgraph 1.3.6`, `fastmcp 4.0.11`, `zotero-mcp 0.13.2` installed. **No dependency** on `langchain` / `langchain-openai` / `langchain-mcp-adapters` (`coding/play_toolnode.py` only uses langgraph's bundled `langchain-core` for comparison; LLM calls go through the bare `openai` SDK).
> Looking up docs: this repo has already wired in two official documentation MCPs, `docs-langchain` / `reference-langchain` (see `langgraph-intro-lab.md` Section 0); when unsure about an API, just ask the assistant.

## Lab Objectives

After completing this lab you should be able to:

- Explain the essence of a "tool" in LangGraph: **a function + a JSON Schema for the LLM to see**; know its two placements in a StateGraph (standalone tool node / `ToolNode`) and the scenarios each suits
- Name the **host / client / server** trio of MCP and the two operations `tools/list` → `tools/call`; understand that both W3's OpenCode and your Python script are hosts of the `zotero-mcp` server — **the same server, and switching hosts requires no changes to the server**
- Run the play case to completion: bring up a toy MCP service, have the client list tools, call a tool, and install MCP tools into a StateGraph
- Upgrade `coding/task2.py` to `coding/task2_mcp.py`: the graph topology remains `generate → critic → conditional edge`; the state gains the `evidence` / `tool_ok` fields, the critic node internally calls 2 read-only Zotero MCP tools on demand, and critiques based on real paper titles from the library; MCP down / zero hits / illegal tool name / rounds exhausted all have fallbacks
- Know how to pick only **read-only** tools out of 41 MCP tools via a per-task whitelist and re-validate before execution; write/delete tools must never enter an autonomous loop (human-approval breakpoints land in W9 and are not covered this week)

## 0. Environment Preparation (done before class; no dependency installs during class)

Activate `.venv` at the repo root and enter `ai4s/weeks/week08/`:

```powershell
python -c "import importlib.metadata as m; print(m.version('mcp'), m.version('langgraph'), m.version('zotero-mcp-server'))"
# 预期：2.3.0 1.3.6 0.13.2
zotero-mcp version        # 预期：Zotero MCP v0.13.2
```

- **Zotero desktop is running** and the literature library organized in W3 is usable (≥20 papers)
- Session 1's LLM configuration (`.env` + `LLM_API_KEY` environment variable) is still valid: `coding/play_run_agent.py`, `coding/play_toolnode.py`, the real run of `coding/task2_mcp.py`, and the real integration test `coding/test_task2_mcp.py` all need it; the §2 MCP play case does not
- **You can attend class even without W3 / without Zotero installed**: the §2 MCP play case runs as usual; Session 3's `coding/task2_mcp.py` automatically takes the no-tool fallback branch (which conveniently verifies the fallback). The optional automated acceptance entry `coding/test_task2_mcp.py` needs the Zotero desktop and LLM configuration; to test only the MCP layer add `--mcp-only` (no key needed, but Zotero is still required)

> Why use the `zotero-mcp` executable? In W3's `opencode.jsonc`, `"command": ["zotero-mcp"]` is exactly this server — back then OpenCode launched it; now your Python script launches it.

## 1. From a Hand-Written Tool Loop to "Tools" in LangGraph

Session 1's graph has only LLM nodes and not a single tool call. Before entering LangGraph, first clarify "what tool calling is really about" with a piece of hand-written code (`coding/play_run_agent.py`) — this is new material and assumes you have never studied any agent framework before.

### 1.1 A Required Primer: the Tool-Calling Loop (hand-written `run_agent`)

**One tool = an ordinary Python function + a JSON Schema for the LLM to see**:

```python
def roll_dice(sides: int = 6) -> str:          # ① 普通函数：真正干活的代码
    return f"🎲 掷出 {random.randint(1, sides)} 点（{sides} 面骰）"

DICE_TOOL = {
    "schema": {                                  # ② JSON Schema：给 LLM 看的「说明书」
        "type": "function",
        "function": {
            "name": "roll_dice",
            "description": "掷一次骰子并返回点数。",
            "parameters": {
                "type": "object",
                "properties": {"sides": {"type": "integer", "description": "骰子面数，默认 6"}},
            },
        },
    },
    "func": roll_dice,                           # schema 给 LLM 看；func 由代码执行
}
```

**The loop `run_agent`**: the LLM only makes "decisions" — whether to call a tool, which one, and with what arguments (it returns `tool_calls`); **the one that actually executes the tool is always ordinary code**. One round has four steps:

1. **Reasoning (decision)**: send `messages` + tool schemas to the LLM; if it returns `tool_calls`, record "which tool to call and with what arguments"
2. **Acting (execution)**: the code looks up `func` by `name`, `json.loads` the `arguments` (a JSON string) into arguments, then executes; even a tool error is wrapped into a string
3. **Observing (backfill)**: append the result back into `messages` as `{"role": "tool", "tool_call_id": ..., "content": ...}` and enter the next round
4. **Termination / fallback**: when the LLM no longer returns `tool_calls`, that is the final answer; `for step in range(1, max_steps + 1)` forces a stop at `MAX_STEPS` (the same idea as Session 1's `MAX_ROUNDS`)

**Put the several pieces of code together and you get this diagram**:

```mermaid
flowchart TD
    subgraph TOOL["DICE_TOOL：一个 dict，两半分工"]
        S["schema（给 LLM 看）<br/>name + description + parameters"]
        F["func = roll_dice（代码执行）<br/>普通 Python 函数"]
    end

    U["user_input"] --> MSG["messages = [system, user]"]
    MSG --> LLM["LLM：chat.completions.create(...)<br/>messages=当前 messages<br/>tools=[DICE_TOOL['schema']]"]
    S -.->|"每轮随 tools= 发送"| LLM
    LLM --> Q{"msg.tool_calls 非空？"}
    Q -->|"空 → 最终回答"| DONE["return msg.content"]
    Q -->|"非空 → 逐条 tc 处理"| ASK["messages.append({role:'assistant',<br/>tool_calls: [...]})"]
    ASK --> LOOK["by_name[name]<br/>按名字查函数"]
    F -.->|"循环前建表：{name: func}"| LOOK
    LOOK --> EXEC["args = json.loads(arguments)<br/>result = func(**args)"]
    EXEC --> ADD["messages.append({role:'tool',<br/>tool_call_id, content: result})"]
    ADD -->|"带工具结果再问 LLM"| LLM
    CAP["for step in range(1, MAX_STEPS+1)<br/>步数用尽 → 强制 return"] -.->|"外层兜底"| LLM
```

**Key points of the diagram**:

1. **`DICE_TOOL` is split in half and used in two places**: `schema` is only sent to the LLM via `tools=` (the LLM only ever sees the manual, never the function code); `func` is only looked up by name via `by_name[name]` in the code and executed by Python
2. **How the loop turns**: the LLM returns `tool_calls` → first `append` the assistant message carrying `tool_calls` into `messages` → look up and execute one by one → wrap each result as a `role:"tool"` message (with the matching `tool_call_id`) and `append` it back into `messages` → call the LLM again; the `ADD → LLM` edge is the loop's back edge
3. **Two exits**: `msg.tool_calls` empty → `return msg.content`; steps exhausted → `MAX_STEPS` fallback return
4. **Mapping to LangGraph**: the whole diagram is "one tool-calling loop" — when putting it into a StateGraph, first look at the two framework placements: split `LOOK → EXEC → ADD` into a standalone tool node (placement ① in 1.2, sample in `coding/play_tool_graph.py` in §2.5), or let `ToolNode` take over execution and backfill (placement ② in 1.2, comparison in §1.3). This session's main thread puts the whole loop verbatim inside the `critic` node so the LLM decides on demand — see §3

Companion script `coding/play_run_agent.py` (fully runnable; needs Session 1's `.env` / `LLM_API_KEY`):

```powershell
python coding/play_run_agent.py
```

Expected output (number of steps is decided by the model, dice values are random):

```
[第 1 步] 决策调用：roll_dice({'sides': 6})
[第 1 步] 观察结果：🎲 掷出 4 点（6 面骰）
[第 2 步] 决策调用：roll_dice({'sides': 6})
[第 2 步] 观察结果：🎲 掷出 2 点（6 面骰）
[第 3 步] 最终回答：两次点数之和为 6。
```

**Remember the three things inside the loop** — the rest of this lab answers "where do they come from and how do they go into the graph":

- **schema**: hand-written (above) → or auto-generated by `@tool` (`coding/play_toolnode.py`) → or dynamically provided by the MCP server's `tools/list` (Session 2)
- **Tool implementation**: a local function (`roll_dice`) → or a tool inside an MCP server (`zotero_search_items`)
- **Loop control**: `MAX_STEPS` fallback; who decides the calls (code / model) — see 1.2 below

> Without `LLM_API_KEY` set, `coding/play_run_agent.py` will get a 401 — this does not block you from continuing: the §2 play MCP case runs fully offline (§1.3's `coding/play_toolnode.py` and §3.8's optional `coding/test_task2_mcp.py` likewise need the LLM configuration).

### 1.2 "Tools" in LangGraph: Two Placements of the Same Loop

LangGraph did not invent another "tool" concept; what it manages is: **at which step of the graph this tool call happens, which state field the result goes into, and how failure / loop caps fall back**. In §1.1 you have already seen the hand-written loop (model decides → code executes → backfill); inside a StateGraph, first look at the two basic placements (this session's main thread then installs the on-demand loop inside the critic node):

| Placement | Who decides the calls | What the graph looks like | How state records it | Suited for |
|---|---|---|---|---|
| **① Standalone tool node** (deterministic) | Code | `START → tool_node → downstream nodes` | Define your own fields (e.g. `dice` / `lot`) | Every round **must** call once; controllable and testable; sample in `coding/play_tool_graph.py` (§2.5) |
| **② `ToolNode` + `@tool`** (framework wrapper) | LLM + framework | `agent → tools(ToolNode) → agent` | langchain-core's `AIMessage` / `ToolMessage` | Quickly build a standard ReAct; this lab only uses `coding/play_toolnode.py` as a **comparison** |

> **The placement used by this session's task `coding/task2_mcp.py`**: the graph topology stays `generate → critic → conditional edge` (same as Session 1's task2), and §1.1's **on-demand tool loop goes inside the `critic` node** — the LLM decides whether to call, which one, and with what arguments; the code executes the MCP tools and backfills the results as `role:"tool"`; only **2 read-only tools** are picked from `tools/list` via a per-task whitelist, rather than handing all 41 tools to the model. See §3.2 for details.

### 1.3 A First Look at Placement ②: `coding/play_toolnode.py` (real LLM decisions + `ToolNode`)

Now hand "deciding" to the LLM for real; the graph looks like this:

```
START → agent（LLM：返回 tool_calls 或最终回答）→ 条件边
             ├─ 有 tool_calls → tools（ToolNode：执行 roll_dice → 回填 ToolMessage）→ agent
             └─ 无 tool_calls → END
```

```powershell
python coding/play_toolnode.py              # 额外看 mermaid 图：加 --show-graph
```

Needs Session 1's `.env` / `LLM_API_KEY`, the same configuration as `coding/play_run_agent.py`.

The tool side takes just two lines: `@tool` auto-generates the JSON Schema from the **function signature + docstring**; `convert_to_openai_tool` converts it into the OpenAI `tools` format (bundled with langchain-core, no `langchain-openai` needed); `ToolNode([roll_dice])` is a ready-made "execute + backfill" node:

```python
from langchain_core.tools import tool
from langchain_core.utils.function_calling import convert_to_openai_tool
from langgraph.prebuilt import ToolNode

@tool
def roll_dice(sides: int = 6) -> str:
    """掷一次骰子，返回点数。sides 为骰子面数（默认 6）。"""
    ...

tools_node = ToolNode([roll_dice])
OPENAI_TOOLS = [convert_to_openai_tool(roll_dice)]   # 给 LLM 看的 tools schema
```

The `agent` node sends the request with the bare `openai` SDK, passing `tools=OPENAI_TOOLS`; the core is "OpenAI response → `AIMessage`":

```python
resp = client.chat.completions.create(
    model=model,
    messages=[{"role": "system", "content": "..."}, *convert_to_openai_messages(state["messages"])],
    tools=OPENAI_TOOLS,
)
msg = resp.choices[0].message
ai = AIMessage(
    content=msg.content or "",
    tool_calls=[
        {
            "name": tc.function.name,                            # 模型决定调哪个工具
            "args": json.loads(tc.function.arguments or "{}"),   # JSON 字符串 → dict（对应 §1.1）
            "id": tc.id,                                         # ToolNode 回填 ToolMessage 时用它对应
            "type": "tool_call",
        }
        for tc in (msg.tool_calls or [])
    ],
)
```

This snippet wires the `msg.tool_calls` returned by the LLM in §1.1 verbatim into LangGraph's `AIMessage.tool_calls`:

- **The model decides "whether to call, which one, and with what arguments"**: a non-empty `msg.tool_calls` means "call a tool"; empty means the final answer (`content`)
- **The model only sees the schema and never executes code**: `@tool`'s schema goes into `tools=` via `convert_to_openai_tool`; `ToolNode` takes `name` and finds the same-named function in `[roll_dice]` to execute
- **`id` strings together a question and its answer**: `ToolNode` copies `tc.id` into the backfilled `ToolMessage.tool_call_id` (when multiple `tool_calls` run in parallel, this is how they are matched up); `content=""` means this AI message only initiates tool calls and has no final answer
- **You can connect a real LLM without `langchain-openai`**: message conversion uses langchain-core's bundled `convert_to_openai_tool` / `convert_to_openai_messages`, while model calls still go through the bare `openai` SDK

The conditional edge `route_after_agent` inspects the last `AIMessage.tool_calls`: non-empty → `"tools"`; empty → `END`. `tools → agent` sends the tool results back to the LLM so it can give the final answer based on the real dice values; `llm_calls` + `MAX_STEPS=4` in `AgentState` are the runaway-loop fallback.

> **What LangGraph manages here**: `StateGraph(AgentState)` builds the graph, `MessagesState` stores messages, the conditional edge `route_after_agent` decides `tools` vs `END`, `ToolNode` handles execution and backfill, `tools → agent` forms the loop, and `llm_calls` / `MAX_STEPS` provide the fallback. Inside the `agent` node, calling the model with the bare `openai` SDK is only the implementation of the "model decision" cell — the graph's flow is still entirely managed by LangGraph.

Expected output (the model's wording and dice values will vary):

```
给 LLM 看的 OpenAI tools schema（由 @tool 自动生成再转换）：
[{"type": "function", "function": {"name": "roll_dice", ...}}]

[agent 第 1 次] LLM 决定调用：roll_dice({'sides': 20})
route_after_agent → tools
[agent 第 2 次] LLM 给出最终回答：掷出 🎲 12 点（20 面骰）。
route_after_agent → __end__

=== 跑完后的消息 ===
[HumanMessage] '请用工具帮我掷一次 20 面骰子，告诉我掷出了几点。'
[AIMessage] ''  tool_calls=[{'name': 'roll_dice', 'args': {'sides': 20}, 'id': 'call_...', 'type': 'tool_call'}]
[ToolMessage] '🎲 掷出 12 点（20 面骰）'（name=roll_dice）
[AIMessage] '掷出 🎲 12 点（20 面骰）。'
```

> Compare with §1.1's `coding/play_run_agent.py`: the same job, but the framework version replaces "execute + backfill" with `ToolNode` + `AIMessage` / `ToolMessage`. `ToolNode` ≈ packaging "execute tool → backfill observation" as a ready-made node; `create_agent` (LangChain v1, formerly `create_react_agent`) ≈ also packaging the "LLM decides → ToolNode → back to LLM" loop.
>
> **What the framework saves and what it does not**: it saves the boilerplate for execution and backfill; it does not save "whether this call should happen, at most how many rounds, whether human approval is needed" — those remain design decisions in your graph. This course's main thread does not use `ToolNode`; instead it puts the on-demand loop directly inside the `critic` node and manages the whitelist, round cap, and fallbacks itself; `coding/play_toolnode.py` serves only as a framework comparison.

## 2. MCP Basics: Server and Client

### 2.1 MCP Host

When you said "search for semantic retrieval" in OpenCode, the AI called `zotero_semantic_search`. At that moment **OpenCode was the MCP host** — it launched the `zotero-mcp` subprocess, discovered tools, handed the tool schemas to the LLM, and executed calls on the LLM's behalf.

Now the host becomes **your own Python graph**. Without MCP you would have to write a pile of Zotero-specific API calls; with MCP your script only needs to launch `zotero-mcp` like a generic client, do `tools/list` and `tools/call` — **the server does not change by a single line**. That is what a protocol buys you: tools are decoupled from "who uses them".

One sentence separating the two jobs: **MCP manages "how tools are discovered and called"; LangGraph manages "at which step of the graph the call happens, which state the result goes into, and how failures fall back"** — orthogonal concerns.

### 2.2 Minimum MCP Knowledge (5 Points)

1. **The trio**: **host** (the host application: OpenCode, or your script) / **client** (the MCP client session inside the host) / **server** (`zotero-mcp`, or our toy `coding/play_mcp_server.py`)
2. **Transport**: local **stdio** — the host launches the server as a subprocess and passes JSON-RPC messages via stdin/stdout; remote servers use Streamable HTTP. This lab is all stdio
3. **Two operations**:
   - `tools/list` → the tool list: name, description, `inputSchema` (JSON Schema; the wire-protocol field is called `inputSchema`, the Python SDK attribute is `input_schema`)
   - `tools/call` → pass an arguments dict, get back a `CallToolResult`: `content` (a list of texts, `getattr(c, "text", "")`) + `is_error`
4. Capabilities are not limited to tools (there are also resources and prompts); this course only uses tools; every session starts with an `initialize()` handshake
5. **Permission boundary**: the server exposes all tools (`zotero-mcp` measured at **41**, including write/delete); **which ones get called is decided by the host / code / model**. Only read-only tools can be safely wired into an autonomous loop

### 2.3 Play 1: Bring the Toy MCP Service Online

`coding/play_mcp_server.py` uses `FastMCP` to write two toy tools (full code in the file, about 30 lines):

```python
from fastmcp import FastMCP

mcp = FastMCP("play")

@mcp.tool
def roll_dice(sides: int = 6) -> str:
    """掷一次骰子，返回点数。"""
    ...

@mcp.tool
def draw_lot(options: str) -> str:
    """从逗号分隔的选项里随机抽一支签。"""
    ...

if __name__ == "__main__":
    mcp.run()      # 默认 stdio 传输
```

`@mcp.tool` generates the `inputSchema` from the function signature + docstring — **without writing any schema code**.

**How do you start it?** The server itself cannot be run directly via `python coding/play_mcp_server.py` to see results (it will sit at stdio waiting for a client to send JSON-RPC; press `Ctrl+C` to exit — that is not an error); it must be launched by a **client** over stdio. From the `week08/` directory, run the client with the `.venv` Python (§2.4's `coding/play_mcp_client.py`); it will automatically spawn `coding/play_mcp_server.py` as a subprocess:

```powershell
cd C:\haichao\teaching\2026-fall\ai4s\weeks\week08
C:\haichao\teaching\2026-fall\.venv\Scripts\python.exe coding/play_mcp_client.py
```

With `.venv` already activated, just run `python coding/play_mcp_client.py`; `coding/play_tool_graph.py` (§2.5) also launches it the same way.

### 2.4 Play 2: Play the Protocol with a Bare Client — `coding/play_mcp_client.py`

```powershell
python coding/play_mcp_client.py
```

The client's three-step routine (the same code you will use later for the Zotero MCP):

```python
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

params = StdioServerParameters(
    command=sys.executable,
    args=["coding/play_mcp_server.py"],
    env={**os.environ, "PYTHONUTF8": "1"},     # Windows 中文/emoji 必加
)
async with stdio_client(params) as (read, write):
    async with ClientSession(read, write) as session:
        await session.initialize()                                # ① 握手
        tools = (await session.list_tools()).tools                # ② 发现
        res = await session.call_tool("roll_dice", {"sides": 6})  # ③ 调用
        print(res.is_error, "\n".join(c.text for c in res.content))
```

The **client ↔ MCP server interaction steps** behind this code:

```mermaid
sequenceDiagram
    autonumber
    participant C as 客户端 coding/play_mcp_client.py
    participant S as Server coding/play_mcp_server.py 子进程

    Note over C,S: 启动：StdioServerParameters 指定 command / args / env
    C->>S: 启动子进程，建立 stdin/stdout 管道（stdio 传输）
    C->>S: ① initialize() 握手
    S-->>C: 协议版本、server 信息
    C->>S: ② tools/list
    S-->>C: tools 清单（name、description、inputSchema）
    C->>S: ③ tools/call roll_dice {"sides": 6}
    S->>S: 参数校验 → 执行 roll_dice()
    alt 参数合法
        S-->>C: CallToolResult：is_error=False + 文本结果
    else 参数不合法
        S-->>C: CallToolResult：is_error=True + 错误文本
    end
    Note over C,S: async with 退出 → 关闭 stdio 管道 → server 子进程结束
```

The mapping: ① corresponds to `session.initialize()`; ② corresponds to `session.list_tools()` (getting the schemas); ③ corresponds to `session.call_tool(...)` (getting back a `CallToolResult`); finally the client script ends and `async with` automatically shuts down the server subprocess.

Expected output (dice values and lottery results are random):

```
发现 2 个工具：
- roll_dice: 掷一次骰子，返回点数。
  inputSchema: {"properties": {"sides": {"default": 6, "type": "integer", "description": "骰子面数，默认 6。"}}, "type": "object", ...}
- draw_lot: 从一组选项里随机抽一支签。
  inputSchema: {"properties": {"options": {"type": "string", ...}}, "required": ["options"], ...}

call roll_dice → is_error: False
  result: 🎲 掷出 4 点（6 面骰）

call draw_lot → is_error: False
  result: 🎯 抽中：写引言

call roll_dice 传错参数 → is_error: True
  result: 1 validation error for call[roll_dice] ... Input should be a valid integer ...
```

**Observe three points**:

1. The tool schemas are **provided by the server**; the client hardcodes nothing — switch servers and you get a different set of tools;
2. Bad arguments do not crash the client; they come back as `is_error=True` + error text (the caller must check `is_error`);
3. Both the server-side and client-side MCP code are LLM-independent — **an LLM is not a prerequisite for MCP**.

### 2.5 Play 3: Install MCP Tools into a StateGraph — `coding/play_tool_graph.py`

```powershell
python coding/play_tool_graph.py
```

Graph structure: `START → roll (node calls MCP roll_dice) → draw (node calls draw_lot) → verdict (pure code) → END`. The core is just an ordinary function call inside a node:

```python
def mcp_call(tool: str, args: dict) -> str:          # 同步门面：asyncio.run 包一层
    return asyncio.run(_call_play_tool(tool, args))

def roll(state: PlayState) -> dict:                  # 工具节点 = 普通函数
    out = mcp_call("roll_dice", {"sides": 6})
    return {"dice": out}                             # 结果写进状态字段
```

Expected output:

```
[roll]  MCP roll_dice → 🎲 掷出 2 点（6 面骰）
[draw]  MCP draw_lot  → 🎯 抽中：先写引言

=== 最终状态 ===
问题：今晚先写引言还是先查文献？
骰子说：🎲 掷出 2 点（6 面骰）
抽签说：🎯 抽中：先写引言
```

> **Key observation**: swap `roll_dice` for `zotero_search_items` — does the shape of the graph have to change? — **No**, only the tool name, arguments, and state fields change. This is placement ① (standalone tool node); Session 3's main thread goes further and hands "whether to search, what to search, which tool to use" to the critic's LLM to decide on demand — the graph returns to `generate → critic`, and the loop is installed inside the critic node.

## 3. Advanced Task: Wire Session 1's task2 Critic to Zotero MCP

### 3.1 Problem: task2's Critic Is "Guessing"

One of the critic's three criteria in Session 1's `coding/task2.py`: **③ novelty (is it just common knowledge)**. The critic is just an LLM — it does not know what is in the library you built in W3 and can only guess from parametric memory. The result is either claiming "this is novel" (when someone in the library already did it) or fabricating a nonexistent paper to "support" it. This is exactly the hallucination point W3 kept emphasizing, and W3 already gave you the antidote: **your own Zotero library + Zotero MCP**.

### 3.2 Design Decision: Why Let the Critic Call Read-Only MCP Tools On Demand?

```
第 1 节 task2（before）:
START → generate → critic → route_after_critic ──(REVISE 且未到上限)──→ generate / END

第 2 节 task2_mcp（after）:
START → generate → critic（内部按需调 Zotero MCP 的 2 个只读工具）→ route_after_critic ──→ generate / END
```

The improved design diagram (graph topology unchanged; inside the critic node there is one extra on-demand retrieval mini-loop):

```mermaid
flowchart TD
    START([START]) --> G["generate<br/>LLM 生成/修订假设，round 记录轮次"]
    G --> D

    subgraph CRITIC["critic 节点内部（按需调用只读 Zotero MCP 工具）"]
        D["get_tools_for_task('novelty_check')<br/>MCP tools/list → 白名单只留 2 个只读工具 schema"]
        Q{"LLM 本轮返回 tool_calls？"}
        T["call_zotero_tool(name, args)<br/>二次白名单校验 → MCP tools/call"]
        H["命中：结果回填 role:'tool'<br/>evidence 累积（≤1800字），tool_ok=True"]
        F["报错 / 零命中 / 非法工具名<br/>错误或零命中文本回填 role:'tool'"]
        V["最终裁决文本<br/>首行 VERDICT: PASS 或 VERDICT: REVISE"]

        D --> Q
        Q -->|"是（且未到 MAX_TOOL_ROUNDS=2）"| T
        T -->|"成功且非空"| H
        T -->|"异常或零命中"| F
        H --> Q
        F --> Q
        Q -->|"否；或轮数用尽→强制无工具裁决"| V
    end

    V --> R{"route_after_critic<br/>passed 或 round ≥ MAX_ROUNDS？"}
    R -->|"否：REVISE，回 generate 下一轮重新按需检索"| G
    R -->|"是：PASS 或达上限"| E([END])
```

Key state: `generate` writes `hypotheses` and `round`; `critic` writes `critique`, `passed`, `evidence` (accumulated and trimmed to 1800 characters), and `tool_ok`; the entry no longer needs `search_terms`. `route_after_critic` only looks at `passed` / `round`, exactly as in Session 1's `coding/task2.py`.

Why let the critic itself decide "whether to search, what to search, whether to switch tools"?

- **Closer to a real agent**: consistent with §1.1's `run_agent` and §1.3's `coding/play_toolnode.py` — the LLM decides, the code executes
- **Adapts to the current round**: query terms can be generated on the fly from the current hypothesis and the previous round's critique; on zero hits for keywords it can switch to `zotero_semantic_search` and retry; it can skip when novelty does not need checking
- **Fewer useless calls**: retrieval is no longer an unavoidable fixed call every round
- **Practices the full chain**: `tools/list` to get schemas → convert to OpenAI `tools` → LLM returns `tool_calls` → call MCP → backfill `role:"tool"` → then verdict

Costs and constraints (held down by code):

- **More expensive, slower**: each round's critic usually becomes "1 decision + 1 verdict after getting results"; capped with `MAX_TOOL_ROUNDS=2`, and when rounds are exhausted a tool-less verdict is forced
- **Less controllable**: the model might not call tools, write bad keywords, or hallucinate tool names — prompt guidance + pre-call whitelist re-validation + on tool error/zero hits, backfill `role:"tool"` and continue
- **Do not dump all 41 tools at the model**: `zotero-mcp` measures at 41 tools (including write/delete); `TASK_TOOLS["novelty_check"]` keeps only the two read-only tools `zotero_search_items` + `zotero_semantic_search`, cutting both schema tokens and mis-call risk

> To see the contrast with "code-fixed pre-retrieval" (placement ①, one mandatory search per round): modify §4; `coding/play_tool_graph.py` (§2.5) is also a minimal sample of placement ①.

### 3.3 Two Changes: State + 2 Fields, Critic Upgrade

**① Add 2 fields to the state** (the other 5 are exactly the same as in `coding/task2.py`):

```python
class ResearchState(TypedDict, total=False):
    research_goal: str
    hypotheses: str
    critique: str
    round: int
    passed: bool
    # —— 第 2 节新增：critic 自主检索收集到的证据与工具状态 ——
    evidence: str      # critic 检索到的证据（已裁剪，最多 1800 字符）
    tool_ok: bool      # 是否成功拿到过至少一条非空证据
```

(No `search_terms`: what to search is decided by the LLM inside the critic.)

**② Upgrade the critic into a node that can call MCP tools**: the internal loop + prompt are in §3.5; the synchronous functions that call MCP are in §3.4.

**The graph wiring is unchanged** — like `coding/task2.py` it only has `generate` and `critic`, no `retrieve_evidence`:

```python
g.add_node("generate", generate)
g.add_node("critic", critic)
g.add_edge(START, "generate")
g.add_edge("generate", "critic")
g.add_conditional_edges("critic", route_after_critic)
```

### 3.4 Wrap Zotero MCP as Synchronous Functions the Critic Can Call: `coding/zotero_mcp_tools.py`

The same MCP client code as `coding/play_mcp_client.py`, except the server is now `zotero-mcp`. But this time it feeds the critic's autonomous loop, so three extra things are done: **per-task tool filtering, whitelist re-validation, and result trimming**.

**① Per-task whitelist: pick only 2 read-only tools out of 41**

```python
TASK_TOOLS = {
    "novelty_check": ["zotero_search_items", "zotero_semantic_search"],
}
SEARCH_MAX_CHARS = 600        # 关键词检索结果裁剪长度
SEMANTIC_MAX_CHARS = 1200     # 语义检索返回很长，多裁一些
EVIDENCE_MAX_CHARS = 1800     # evidence 总长上限
```

- `zotero_search_items`: **keyword** metadata substring matching — fast and precise; use 1–3 short English keywords in `query`, and only use `qmode="everything"` when you need to search abstracts too
- `zotero_semantic_search`: **semantic** retrieval — recalls items with different wording but similar topics; depends on the semantic index built in W3 (`zotero-mcp update-db`); errors out when no index exists (the node catches it as a fallback)

**② `get_tools_for_task(task="novelty_check")`**: `initialize()` → `tools/list` → keep only whitelisted tools → convert to the OpenAI `tools` format (`name` / `description` / `parameters = input_schema`). When MCP is unavailable or none of the whitelisted tools exist, it raises an exception upward and the critic takes the no-tool fallback.

**③ `call_zotero_tool(name, arguments, task="novelty_check")`**: the `name` returned by the model is **re-validated against the whitelist in code first** (`PermissionError` rejects `zotero_add_item` / `zotero_delete_item` etc.), then `tools/call` is issued; `is_error=True` raises an exception; success text is trimmed per tool (keywords 600 / semantic 1200 characters) and returned with a prefix:

```
### zotero_search_items「silicon samples」
# Search Results for 'silicon samples'
...
```

An empty return string means zero hits; exceptions are not swallowed — the critic node turns them into `role:"tool"` error messages, backfills them, and continues.

**④ Startup and self-check**

- Launch command: `zotero-mcp` (the same one as in W3's `opencode.jsonc`), environment variables `PYTHONUTF8=1` + `ZOTERO_LOCAL=true`; the code looks for it in order: `ZOTERO_MCP_CMD` → PATH → repo-root `.venv\Scripts\zotero-mcp.exe`
- Read-only boundary: only the two read-only tools in the whitelist appear in the schema, and only whitelisted tools can be executed
- Do not build the graph; test the tools directly first:

```powershell
python coding/zotero_mcp_tools.py --tools          # 看 novelty_check 的白名单工具 schema（实测 2 个）
python coding/zotero_mcp_tools.py "silicon samples"  # 直接跑关键词检索
```

`--tools` expected output (excerpt):

```
任务 novelty_check 允许的只读工具： ['zotero_search_items', 'zotero_semantic_search']
[
  {
    "type": "function",
    "function": {
      "name": "zotero_search_items",
      "description": "Search Zotero items by substring match against metadata ...",
      "parameters": { ... "required": ["query"] ... }
    }
  },
  ...
]
```

Search expected output (using the instructor library as an example; your library's hits will vary):

```
检索词：['silicon samples']
### 检索词「silicon samples」
# Search Results for 'silicon samples'

## 1. Where Silicon Samples Go Wrong: Item-Level Coefficient Distortion in LLM- Simulated Chinese Public Opinion
**Type:** journalArticle
**Item Key:** 577U4MJ3
**Date:** 2026-10-12
**Authors:** Cui, Mingkun; Xiong, Shenghao
**Abstract:** Do regressions fitted to survey responses simulated by large language models return the coefficients human data would? ...
```

> **How should search terms be chosen?** Now the critic's LLM decides, but the rules are unchanged (review W3 step 5): `zotero_search_items` is metadata substring matching, and **more words narrow it**; so the prompt requires `query` to use 1–3 **short English keywords** (e.g. `"silicon samples"`), not a whole Chinese sentence stating the research goal. On zero hits, switch to `zotero_semantic_search` or shorter keywords.

### 3.5 The On-Demand Tool Loop and Prompt Inside the Critic Node

`coding/task2_mcp.py`'s `_complete()` returns the full OpenAI message (including `tool_calls`); the critic first calls `get_tools_for_task("novelty_check")` to get the 2 read-only tool schemas, then enters the "LLM decides → code calls MCP → backfill `role:"tool"` → verdict again" mini-loop (full code in the file; the core is below):

```python
tool_schemas = None
try:
    tool_schemas = get_tools_for_task("novelty_check")   # tools/list + 白名单筛选
except Exception as e:                                   # Zotero 没开 / 找不到命令
    print(f"  [兜底] Zotero MCP 不可用：{type(e).__name__}: {e}")

# tool_schemas 为空 → 无工具兜底提示词；否则提示词里写清 2 个工具的用法
messages = [{"role": "system", "content": system}, {"role": "user", "content": user}]
evidence_chunks, tool_ok, final_text = [], False, ""

for step in range(1, MAX_TOOL_ROUNDS + 2):               # MAX_TOOL_ROUNDS = 2
    force_final = (not tool_schemas) or (step > MAX_TOOL_ROUNDS)
    if step > MAX_TOOL_ROUNDS:
        messages.append({"role": "user", "content": "检索轮数已用尽：请立即停止调用工具……"})
    msg = _complete(messages, tools=None if force_final else tool_schemas, temperature=0.2)
    tool_calls = list(getattr(msg, "tool_calls", None) or [])
    if force_final or not tool_calls:
        final_text = msg.content or ""
        break

    # 先把带 tool_calls 的 assistant 消息记入历史（OpenAI 期望的格式）
    messages.append({"role": "assistant", "content": msg.content or "", "tool_calls": [...]})
    for tc in tool_calls:
        try:
            args = json.loads(tc.function.arguments or "{}")
            result = call_zotero_tool(tc.function.name, args, task="novelty_check")
        except Exception as e:                           # 非法工具名 / JSON 错 / MCP 报错
            content = f"工具调用失败：{type(e).__name__}: {e}。不要引用任何具体文献；若无法核查，只做方法学判断。"
        else:
            if result.strip():
                tool_ok = True
                evidence_chunks.append(result)           # 累积证据，最后截到 1800 字
                content = result
            else:
                content = "（零命中：文献库中未检索到匹配条目）"
        messages.append({"role": "tool", "tool_call_id": tc.id, "content": content})
```

Rules in the prompt (when `tool_schemas` is available):

1. Before judging criterion ③ novelty, first call `zotero_search_items`: use 1–3 **short English keywords** in `query` (more words narrow it), and use `qmode="everything"` when abstracts should be searched too
2. If keywords return zero hits, or you want semantically similar papers, call `zotero_semantic_search` (use a brief English topic description in `query`)
3. At most 2 retrieval rounds; you may skip tool calls when novelty does not need checking
4. When citing the closest paper in the library you **must use the full title**; if there is no directly relevant paper, write only "**no direct counterpart found in the personal library**" and **must not assert "nobody has studied this"**
5. When tools are unavailable, error out, or return zero hits: make only methodological judgments (① goal alignment, ② feasibility) and **cite no specific papers**

Fallback summary table:

| Failure | How the code handles it |
|---|---|
| `zotero-mcp` not found / Zotero not running / `tools/list` fails | `get_tools_for_task` raises → caught and switched to the **no-tool prompt** (no novelty assessment, no paper citations) |
| Model hallucinates a tool name outside the whitelist (e.g. `zotero_add_item`) | `call_zotero_tool` raises `PermissionError` → error text backfilled as `role:"tool"`, verdict continues |
| Arguments are not valid JSON / not an object | `json.loads` / validation raises → error backfilled, no crash |
| MCP `is_error=True` / subprocess exception | Exception backfilled as `role:"tool"`; the LLM can switch tools or fall back to methodological-only judgment |
| Zero hits (empty string returned) | "Zero hits" text backfilled; the LLM can switch to semantic search, or fall back to methodological judgment |
| Model keeps calling tools | `MAX_TOOL_ROUNDS=2` exhausted → append a user instruction and force a final verdict **without `tools`** |
| Final text still empty | Return fallback `VERDICT: REVISE` |

The `VERDICT: PASS / REVISE` first-line format and `route_after_critic` are completely unchanged (so the loop/round-cap logic needs no changes).

### 3.6 Run and Observe

```powershell
python coding/task2_mcp.py
```

Flow (each round: 1 LLM call in generate; the critic does at most 2 rounds of on-demand MCP retrieval + 1–3 LLM calls; the outer loop runs at most `MAX_ROUNDS=3` rounds). The script prints **every step's input, output, tool arguments, retrieved evidence, hypothesis improvements, and the feedback process**:

```
========================================================================
task2_mcp：critic 按需调用只读 Zotero MCP 工具
========================================================================
开始运行图…（每轮 generate 1 次 LLM + critic 按需调 MCP 并裁决；最多 3 轮，请耐心等待）

========================================================================
[第 1 轮] ① generate：调用 LLM 生成/修订假设
========================================================================

[generate · system 提示词]
你是一位科研假设生成器，只提出面向研究目标的研究假设。

[generate · user 输入]
研究目标：「如何提高LLM-based silicon samples的类人保真度」
...

[generate · 首次生成的假设]
1. ...
2. ...

========================================================================
[第 1 轮] ② critic：调用 LLM 审阅（按需调用 Zotero MCP 工具）
========================================================================
[critic] 发现 2 个只读工具（任务白名单：novelty_check）：
  - zotero_search_items：Search Zotero items by substring match ...
    参数：query, qmode, ...；必填：query
  - zotero_semantic_search：Semantic search ...
    参数：query, ...；必填：query

[critic · system 提示词]
你是一位严格但公正的方法学批评者，可以按需调用只读 Zotero MCP 工具核查证据，不编造文献。

[critic · user 输入（含待审假设与工具使用规则）]
研究目标：「...」
待审假设：
1. ...
2. ...
...

[critic] 工具循环 第 1 步：调用 LLM（tools=2 个只读工具）
[critic] 第 1 步 LLM 思考（reasoning）        # 模型返回 reasoning_content 时显示
...
[critic] LLM 决定调用工具：zotero_search_items
[critic] 工具参数 arguments：{"query": "silicon samples"}
[critic] MCP 返回证据（641 字符，已裁剪）：
### zotero_search_items「silicon samples」
# Search Results for 'silicon samples'
...
[critic] 已回填 role:"tool"（tool_call_id=call_...）
[critic] 工具反馈已回填 messages（当前 4 条），交由下一轮 LLM 思考裁决

[critic] 工具循环 第 2 步：调用 LLM（tools=2 个只读工具）

[critic] 裁决完成（tool_ok=True，成功证据 1 条，evidence 共 641 字符）

[critic · 最终裁决全文]
VERDICT: PASS
...
[critic] 解析裁决：VERDICT: PASS → passed=True
[route] route_after_critic: passed=True round=1 → __end__

========================================================================
运行结束 · 最终状态
========================================================================
轮数: 1
通过: True
证据检索成功: True

[最终状态 · 检索证据]（共 641 字符）
...
[最终状态 · 假设]
1. ...
2. ...

[最终状态 · 批评]
VERDICT: PASS
...
```

Whether the model decides to call tools, how many times, the query terms, and whether it switches to semantic search are all up to the model; actual output will vary.

**What you see in multi-round runs**: if the critic returns `VERDICT: REVISE`, when control returns to `generate` for round 2, the log additionally prints `generate · 上一轮假设（待改进）`, `generate · 上一轮批评/反馈`, and `generate · 改进后的假设`; the critic re-prints its tool calls, retrieved evidence, and full final verdict every time.

**Observe** the critic's critique: does item ③ **cite the full title of a real paper in your library** (the instructor library hits "Where Silicon Samples Go Wrong: ...")? Compare its critique with the critique from Session 1's `coding/task2.py` — without evidence it can only talk air about "needing novelty"; with evidence it can say "the difference from XX (2026) is...". Also note whether the `query` the critic chose itself is short enough, and whether on zero hits it retries with `zotero_semantic_search`.

### 3.7 Fallback Verification (required, one command)

Close the Zotero desktop, or — without closing Zotero — temporarily point the command at a nonexistent executable, and run once:

```powershell
$env:ZOTERO_MCP_CMD = "not-a-real-cmd"; python coding/task2_mcp.py
Remove-Item Env:ZOTERO_MCP_CMD    # 验证完恢复，否则后面命令还会找不到
```

Expected: the output shows `[兜底] Zotero MCP 不可用：...`; the critic receives no `tools` and explicitly makes only methodological judgments without citing any paper titles; at the end `证据检索成功: False`. If the model returns `REVISE` every round, the outer loop still ends via the `MAX_ROUNDS` fallback. **The graph does not crash** — this is what "failure modes and fallbacks" look like at the tool layer (last session's floor was the round cap; this session adds tool failures).

### 3.8 Run `coding/task2_mcp.py` Directly and Observe the Results

Acceptance is based mainly on a **real run of `coding/task2_mcp.py`** (command and log example in §3.6):

```powershell
python coding/task2_mcp.py
```

The terminal prints, step by step, each round's "generated hypotheses / improved hypotheses, critic thinking and feedback, tool arguments, full retrieved evidence (trimmed), full final verdict". Check the output against at least these 4 things:

1. **The critic discovers the 2 read-only tools itself**: the log shows `发现 2 个只读工具：zotero_search_items, zotero_semantic_search`
2. **The critic decides the calls itself**: you see `critic：LLM 决定调用 <工具名>(<参数>)`, rather than search terms hard-coded in code
3. **Evidence is really backfilled**: on a hit you see `检索到证据 ... 字符（已裁剪）` and finally `证据检索成功: True`; on zero hits/errors the log has `[兜底]` and `证据检索成功: False`
4. **The critique uses library papers**: item ③'s novelty critique contains the **full title** of a real library paper (the instructor library example is "Where Silicon Samples Go Wrong: ..."); when there is no directly relevant paper it writes "no direct counterpart found in the personal library", fabricates nothing, and never asserts "nobody has studied this"

> Real acceptance is not hard-coded into assertions: the model's wording, whether it switches to semantic search, and the number of calls all change between runs. **Optional acceptance entry**: if you want repeatable automated assertions, also run the real integration test `python coding/test_task2_mcp.py` (6 steps checking real MCP whitelist/truncation, LLM `tool_calls` backfill, and the full graph; add `--mcp-only` to test only the MCP layer, no LLM key needed). It is only an auxiliary check and does not replace running `coding/task2_mcp.py` directly and observing the results.

## 4. Modify and Observe

1. **Contrast: switch back to a fixed `retrieve_evidence` pre-retrieval node (placement ①)**: add a standalone node back between `generate → critic`, put the query terms in the state field `search_terms`, and search once every round. Compare with the current critic-autonomous on-demand approach: the fixed node is more controllable, cheaper, and easier to test; but it does not know what the critic wants to verify, cannot change terms on zero hits, and searches even when novelty need not be assessed. Make a table of the two versions' critic critique quality, LLM/MCP call counts, and elapsed time.
2. **Expose only the keyword tool**: temporarily change `TASK_TOOLS["novelty_check"]` to keep only `["zotero_search_items"]`, and compare recall when the semantic index is not built (`zotero_semantic_search`'s error gets backfilled) versus after building it; review W3 step 8.
3. **Cache schemas / reuse the MCP session**: currently both `get_tools_for_task` and every `call_zotero_tool` restart a `zotero-mcp` subprocess; cache the schemas in a module variable (`_SCHEMA_CACHE`), or restructure retrieval to keep a `ClientSession` connection open, and measure how much time drops and how much code complexity rises.
4. **Rewrite the critic's internal tool loop with `ToolNode`**: switch the state from `TypedDict` to `MessagesState`, wrap `call_zotero_tool` as a `@tool`, and hand retrieval results to `ToolNode` to backfill `ToolMessage` — experience what the framework saves (execution + backfill) and what it forces you to accept (message structure, langchain-core type dependency).
5. **Trimming experiment**: raise `SEARCH_MAX_CHARS=600` / `SEMANTIC_MAX_CHARS=1200` / total `1800` to 2000 / 4000 / 8000 respectively, run the same research goal, and compare critic critique quality and token/time cost; think about what the truncated content might later cause you to miss (e.g. contrary conclusions, sample scope).
6. **Safety boundary**: try `call_zotero_tool("zotero_delete_item", {...})` directly against the real module (it raises `PermissionError`); then think about what would happen if `zotero_add_item` were accidentally whitelisted and the model fabricated a paper and wrote it into your library — why must write operations like these have a human ruling (the mechanism that pauses before dangerous tool execution for human approval lands in W9 and is not covered this week)?
7. **Prompt and model experiments**: compare how different LLMs (or two runs of the same model) differ on "whether to search, how to choose the query, whether to switch to semantic search"; set `MAX_TOOL_ROUNDS` to 0 / 1 / 2 and observe the risk of "assessing novelty without retrieving" and the quality of evidence.

## 5. Reflection Questions (write into the lab record)

1. What is the essence of a "tool" in LangGraph? Which lines does `ToolNode` save, and what does it not save?
2. In this lab, who are the MCP host / client / server respectively? The same `zotero-mcp` server was launched first by OpenCode and then by your graph — what does that show MCP decoupled?
3. After the critic got evidence, which classes of hallucination were suppressed? Which can still occur (evidence truncated, personal library incomplete, critic only sees fragments)?
4. If MCP went down and there were no try/except fallback, what would happen to the critic loop and the graph? Why do `tool_ok` / the no-tool prompt also count as part of the graph design?
5. Which MCP tools must never enter an autonomous loop? Which two lines of defense does this session's code use to guarantee they are never called?
6. "Fixed pre-retrieval node" (placement ①) vs "critic autonomous on-demand calls" (this session's main thread) vs `ToolNode` (§1.3 comparison): which stage of your research workflow does each suit? Why expose only 2 read-only tools instead of all 41?
7. When a tool errors or returns zero hits, why is the error text backfilled as `role:"tool"` and the LLM let to continue, rather than raising an exception and terminating the graph? What is the cost of doing this?

## 6. Submission

- Play-case run outputs: the contrast between `coding/play_run_agent.py` and `coding/play_toolnode.py` (real LLM decisions + `ToolNode`); `coding/play_mcp_client.py`'s tool list + call results; `coding/play_tool_graph.py`'s final state
- `coding/zotero_mcp_tools.py --tools` output (confirm the whitelist has only the 2 read-only tools)
- One real run output of `coding/task2_mcp.py`: which tool/which query terms the critic decided to call, and the full title of a library paper appearing in the critique
- Fallback verification record (the output of 3.7)
- Optional acceptance: passing output of the real integration test `coding/test_task2_mcp.py` (real MCP + real LLM)
- Reflection question answers

## 7. FAQ (Troubleshooting)

| Symptom | Cause / Fix |
|---|---|
| `No module named 'mcp'` / `zotero-mcp` not found | Use the repo-root `.venv` Python; activate `.venv` first, then `cd ai4s/weeks/week08`; or set `$env:ZOTERO_MCP_CMD = "<仓库根>\.venv\Scripts\zotero-mcp.exe"` |
| Real run takes the fallback: `[兜底] Zotero MCP 不可用` | Zotero desktop not running / wrong command path / expired authorization (W3 Section 6.1); open Zotero first, then try `python coding/zotero_mcp_tools.py "silicon samples"` |
| `[兜底] 零命中` or "zero hits" text backfilled | Search terms too long or in Chinese; keyword search is metadata substring matching (more words narrow it) — have the critic switch to short English keywords or `zotero_semantic_search` |
| `zotero_semantic_search` errors / no results | Semantic index not built (W3 requires running `zotero-mcp update-db`); the code backfills the error to the LLM, and the model can fall back to `zotero_search_items` or methodological judgment |
| `[兜底] Zotero MCP 调用失败：PermissionError` | The model returned a tool name outside the whitelist (e.g. `zotero_add_item`); `call_zotero_tool`'s re-validation rejects it and backfills `role:"tool"` — this is the defense line working as designed |
| `工具调用失败：JSONDecodeError` | The model's `arguments` are not valid JSON; the error is backfilled to the LLM to re-decide, no crash |
| Log shows "检索轮数已用尽" | The model wanted to call tools for 2 consecutive rounds, hitting the `MAX_TOOL_ROUNDS` cap; the code forces a final verdict without `tools` |
| `RuntimeError: asyncio.run() cannot be called from a running event loop` | A synchronous node called `asyncio.run` inside an environment that already has an event loop (e.g. a Jupyter async cell); run it in a `.py` script, or change the node to `async def` + `await` |
| Garbled Chinese / emoji errors in the terminal | Windows needs `PYTHONUTF8=1` (the script already sets stdout to UTF-8; it is also passed in the env when launching the MCP server) |
| Terminal spews FastMCP banners / update notices | Server stderr noise; does not affect results; can be ignored (or `2>$null`) |
| `is_error` / `isError` attribute name | Python SDK 2.x uses `res.is_error`; the wire-protocol JSON uses `isError` |
| `401` / connection errors | LLM key not set or network down; go back to Session 1's environment setup; `coding/test_task2_mcp.py` also needs the LLM key (add `--mcp-only` to test only the MCP layer) |

## Appendix: File List for This Lab

| File | Purpose |
|---|---|
| `langgraph-tool-mcp-lab.md` | This lab document |
| `coding/play_run_agent.py` | Primer: hand-written tool-calling loop `run_agent` (tool = function + JSON Schema; needs LLM key) |
| `coding/play_mcp_server.py` | Play case: toy MCP server (FastMCP, `roll_dice` / `draw_lot`, stdio) |
| `coding/play_mcp_client.py` | Play case: bare `mcp` SDK client (`initialize` → `tools/list` → `tools/call`) |
| `coding/play_tool_graph.py` | Play case: install MCP tools into a minimal StateGraph (`roll → draw → verdict`) |
| `coding/play_toolnode.py` | Comparison: real LLM decisions + `@tool` + `ToolNode` framework wrapper (needs LLM configuration) |
| `coding/zotero_mcp_tools.py` | Advanced: wrap `zotero-mcp` as the synchronous functions `get_tools_for_task()` (whitelist of 2 read-only tool schemas) + `call_zotero_tool()` (re-validation + trimming); CLI self-check available |
| `coding/task2_mcp.py` | Advanced: on-demand-tool version of Session 1's `coding/task2.py` (`generate → critic → conditional edge`; critic calls Zotero MCP on demand, backfills `role:"tool"`, with fallbacks) |
| `coding/test_task2_mcp.py` | Optional acceptance: real integration test (real Zotero MCP tool discovery/whitelist/retrieval/truncation + real LLM `tool_calls` and full graph; needs Zotero + LLM key) |
| `coding/task1.py` / `coding/task2.py` / `coding/test_task2.py` | Session 1 prerequisite materials (unchanged) |