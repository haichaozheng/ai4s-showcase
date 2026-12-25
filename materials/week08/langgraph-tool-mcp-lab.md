# Week 08 第 2 节进阶实验：给图装上工具——LangGraph Tools 与 Zotero MCP

> 对应 Week 08 第 2 节（工具与 MCP 进阶案例）。第 1 节的 `coding/task1.py` / `coding/task2.py` 全是「纯 LLM 节点」——状态、节点、条件边、循环都有了，但没有一次工具调用。本实验从一个**手写工具调用循环 `run_agent`**（`coding/play_run_agent.py`）起步（不假设你之前学过任何 agent 框架），再分三步：
>
> 1. 看清 **LangGraph 里「工具」的两种基本放法**（独立工具节点 / `ToolNode` 封装），以及本节主线「把按需循环放进 critic 节点内部」，对照 1.1 里「谁做决策」；
> 2. 用一个**玩具 MCP 服务（play 案例）**把 MCP 协议玩明白——不依赖 Zotero、不调 LLM；
> 3. 把第 1 节的 `coding/task2.py` 升级为 **`coding/task2_mcp.py`**：critic 在批评「新颖性」时**按需调用 Zotero MCP 的 2 个只读工具**检索你自己的文献库拿证据，不再凭 LLM 记忆瞎猜。
>
> 运行环境：仓库根 `.venv`（Python 3.13），已装 `mcp 2.3.0`、`langgraph 1.3.6`、`fastmcp 4.0.11`、`zotero-mcp 0.13.2`。**不依赖** `langchain` / `langchain-openai` / `langchain-mcp-adapters`（`coding/play_toolnode.py` 只用 langgraph 自带的 `langchain-core` 做对照，LLM 调用走裸 `openai` SDK）。
> 查文档：本仓库已接 `docs-langchain` / `reference-langchain` 两个官方文档 MCP（见 `langgraph-intro-lab.md` 第 0 节），不确定 API 时直接问助手。

## 实验目标

完成后你应能：

- 说明 LangGraph 里「工具」的实质：**函数 + 给 LLM 看的 JSON Schema**；知道它在 StateGraph 里的两种放法（独立工具节点 / `ToolNode`）及各自适用场景
- 说出 MCP 的 **host / client / server** 三角色与 `tools/list` → `tools/call` 两件事；理解 W3 的 OpenCode 和你的 Python 脚本都是 `zotero-mcp` 这个 server 的 host——**同一份 server，换 host 不用改 server**
- 跑通 play 案例：玩具 MCP 服务上线、客户端列出工具、调用工具、把 MCP 工具装进 StateGraph
- 把 `coding/task2.py` 升级为 `coding/task2_mcp.py`：图拓扑仍是 `generate → critic → 条件边`；状态加 `evidence` / `tool_ok` 2 个字段，critic 节点内部按需调用 Zotero MCP 的 2 个只读工具，依据库内真实文献标题批评；MCP 挂了 / 零命中 / 非法工具名 / 轮数用尽都有兜底
- 知道按任务白名单从 41 个 MCP 工具里只挑**只读**工具，并在执行前二次校验；写 / 删类工具绝不进入自主循环（人工审批断点 W9 落地，本周不涉及）

## 0. 环境准备（课前完成；课上不装依赖）

在仓库根激活 `.venv`，进入 `ai4s/weeks/week08/`：

```powershell
python -c "import importlib.metadata as m; print(m.version('mcp'), m.version('langgraph'), m.version('zotero-mcp-server'))"
# 预期：2.3.0 1.3.6 0.13.2
zotero-mcp version        # 预期：Zotero MCP v0.13.2
```

- **Zotero 桌面端开着**，W3 整理的文献库可用（≥20 篇）
- 第 1 节的 LLM 配置（`.env` + `LLM_API_KEY` 环境变量）仍然有效：`coding/play_run_agent.py`、`coding/play_toolnode.py`、真实运行 `coding/task2_mcp.py` 和真实集成测试 `coding/test_task2_mcp.py` 都需要；§2 的 MCP play 案例不需要
- **没做 W3 / 没装 Zotero 也能上课**：§2 的 MCP play 案例照常跑通；第 3 节 `coding/task2_mcp.py` 会自动走无工具兜底分支（正好验证兜底）。可选自动化验收入口 `coding/test_task2_mcp.py` 需要 Zotero 桌面端与 LLM 配置；只测 MCP 层可加 `--mcp-only`（不需要 key，但仍需 Zotero）

> 为什么用 `zotero-mcp` 这个可执行文件？W3 的 `opencode.jsonc` 里 `"command": ["zotero-mcp"]` 就是这个 server——当时由 OpenCode 启动它，现在由你的 Python 脚本启动它。

## 1. 从手写工具循环到 LangGraph 里的「工具」

第 1 节的图只有 LLM 节点，还没有一次工具调用。在进 LangGraph 之前，先把「工具调用到底是怎么回事」用一段手写代码（`coding/play_run_agent.py`）说清楚——这是新知识，不假设你之前学过任何 agent 框架。

### 1.1 先补一课：工具调用循环（手写 `run_agent`）

**一个工具 = 普通 Python 函数 + 给 LLM 看的 JSON Schema**：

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

**循环 `run_agent`**：LLM 只做「决策」——要不要调工具、调哪个、参数是什么（返回 `tool_calls`）；**真正执行工具的永远是普通代码**。一轮四步：

1. **Reasoning（决策）**：把 `messages` + 工具 schema 发给 LLM；若它返回 `tool_calls`，记下「调哪个工具、参数是什么」
2. **Acting（执行）**：代码按 `name` 找到 `func`，把 `arguments`（JSON 字符串）`json.loads` 成参数后执行；工具报错也包成字符串
3. **Observing（回填）**：把结果作为 `{"role": "tool", "tool_call_id": ..., "content": ...}` 追加回 `messages`，进入下一轮
4. **终止 / 兜底**：LLM 不再返回 `tool_calls` 就是最终回答；`for step in range(1, max_steps + 1)` 到 `MAX_STEPS` 强制停（和第 1 节 `MAX_ROUNDS` 同一思路）

**把代码里的几块东西拼在一起，就是这张图**：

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

**看图要点**：

1. **`DICE_TOOL` 被拆成两半用**：`schema` 只随 `tools=` 发给 LLM（LLM 永远只看到说明书，看不到函数代码）；`func` 只在代码里按名字 `by_name[name]` 查表后由 Python 执行
2. **环是怎么转起来的**：LLM 返回 `tool_calls` → 先把带 `tool_calls` 的 assistant 消息 `append` 进 `messages` → 逐条查表执行 → 每条结果包成 `role:"tool"`（带对应 `tool_call_id`）消息 `append` 回 `messages` → 再调 LLM；`ADD → LLM` 这条边就是循环的回头边
3. **两个出口**：`msg.tool_calls` 为空 → `return msg.content`；步数用尽 → `MAX_STEPS` 兜底 return
4. **和 LangGraph 的对应**：整张图就是「一次工具调用循环」——放进 StateGraph 先看两种框架放法：把 `LOOK → EXEC → ADD` 拆成一个独立工具节点（1.2 放法 ①，§2.5 `coding/play_tool_graph.py` 样例），或让 `ToolNode` 接管执行与回填（1.2 放法 ②，§1.3 对照）。本节主线则把整段循环原样放进 `critic` 节点内部，让 LLM 按需决策——见 §3

配套脚本 `coding/play_run_agent.py`（完整可运行；需要第 1 节的 `.env` / `LLM_API_KEY`）：

```powershell
python coding/play_run_agent.py
```

预期输出（步数由模型决定，点数随机）：

```
[第 1 步] 决策调用：roll_dice({'sides': 6})
[第 1 步] 观察结果：🎲 掷出 4 点（6 面骰）
[第 2 步] 决策调用：roll_dice({'sides': 6})
[第 2 步] 观察结果：🎲 掷出 2 点（6 面骰）
[第 3 步] 最终回答：两次点数之和为 6。
```

**记住循环里的三样东西**——本实验后面都在回答「它们从哪来、怎么放进图」：

- **schema**：手写（上面）→ 或 `@tool` 自动生成（`coding/play_toolnode.py`）→ 或 MCP server 的 `tools/list` 动态给出（第 2 节）
- **工具实现**：本地函数（`roll_dice`）→ 或 MCP server 里的工具（`zotero_search_items`）
- **循环控制**：`MAX_STEPS` 兜底；谁决定调用（代码 / 模型）——见下面 1.2

> 没设 `LLM_API_KEY` 时 `coding/play_run_agent.py` 会 401——不影响继续：§2 的 play MCP 案例全部离线可跑（§1.3 的 `coding/play_toolnode.py` 与 §3.8 可选的 `coding/test_task2_mcp.py` 同样需要 LLM 配置）。

### 1.2 LangGraph 里的「工具」：同一条循环的两种放法

LangGraph 没有发明另一套「工具」概念，它管的是：**这次工具调用发生在图的哪一步、结果进入哪个状态字段、失败/循环上限怎么兜底**。§1.1 你已经看过手写循环（模型决定 → 代码执行 → 回填）；进到 StateGraph 里，先看两种基本放法（本节主线再把按需循环装进 critic 节点内部）：

| 放法 | 谁决定调用 | 图长什么样 | 状态怎么记 | 适用 |
|---|---|---|---|---|
| **① 独立工具节点**（确定性） | 代码 | `START → tool_node → 后续节点` | 自己定义字段（如 `dice` / `lot`） | 每轮**必须**调一次、可控可测；`coding/play_tool_graph.py`（§2.5）样例 |
| **② `ToolNode` + `@tool`**（框架封装） | LLM + 框架 | `agent → tools(ToolNode) → agent` | langchain-core 的 `AIMessage` / `ToolMessage` | 快速搭标准 ReAct；本实验只用 `coding/play_toolnode.py` 做**对照** |

> **本节任务 `coding/task2_mcp.py` 的放法**：图拓扑保持 `generate → critic → 条件边`（与第 1 节 task2 一样），把 §1.1 的**按需工具循环放进 `critic` 节点内部**——LLM 决定是否调、调哪个、参数是什么，代码执行 MCP 工具并把结果回填 `role:"tool"`；只从 `tools/list` 里按任务白名单挑出 **2 个只读工具**，不把 41 个工具全交给模型。详见 §3.2。

### 1.3 放法 ② 先看一眼：`coding/play_toolnode.py`（真实 LLM 决策 + `ToolNode`）

现在把「决策」真的交给 LLM，图长这样：

```
START → agent（LLM：返回 tool_calls 或最终回答）→ 条件边
             ├─ 有 tool_calls → tools（ToolNode：执行 roll_dice → 回填 ToolMessage）→ agent
             └─ 无 tool_calls → END
```

```powershell
python coding/play_toolnode.py              # 额外看 mermaid 图：加 --show-graph
```

需要第 1 节的 `.env` / `LLM_API_KEY`，与 `coding/play_run_agent.py` 同一套配置。

工具一侧只要两行：`@tool` 从**函数签名 + 文档字符串**自动生成 JSON Schema；`convert_to_openai_tool` 把它转成 OpenAI `tools` 格式（langchain-core 自带，不需要 `langchain-openai`）；`ToolNode([roll_dice])` 是现成的「执行 + 回填」节点：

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

`agent` 节点用裸 `openai` SDK 发请求，带上 `tools=OPENAI_TOOLS`；核心是「OpenAI 响应 → `AIMessage`」：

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

这一段把 §1.1 里 LLM 返回的 `msg.tool_calls` 原样接进 LangGraph 的 `AIMessage.tool_calls`：

- **模型决定「调不调、调哪个、参数是什么」**：`msg.tool_calls` 非空就是「要调工具」；为空就是最终回答（`content`）
- **模型只看到 schema，不执行代码**：`@tool` 的 schema 经 `convert_to_openai_tool` 放进 `tools=`；`ToolNode` 拿 `name` 在 `[roll_dice]` 里找到同名函数执行
- **`id` 串起一问一答**：`ToolNode` 把 `tc.id` 抄进回填的 `ToolMessage.tool_call_id`（多条 `tool_calls` 并行时靠它对号）；`content=""` 表示这条 AI 消息只发起工具调用、没有最终回答
- **没装 `langchain-openai` 也能接真 LLM**：消息互改用 langchain-core 自带的 `convert_to_openai_tool` / `convert_to_openai_messages`，模型调用仍走裸 `openai` SDK

条件边 `route_after_agent` 看最后一条 `AIMessage.tool_calls`：非空 → `"tools"`；为空 → `END`。`tools → agent` 把工具结果送回 LLM，让它依据真实点数给出最终回答；`AgentState` 里的 `llm_calls` + `MAX_STEPS=4` 是失控循环兜底。

> **LangGraph 在这里管什么**：`StateGraph(AgentState)` 搭图、`MessagesState` 存消息、条件边 `route_after_agent` 决定走 `tools` 还是 `END`、`ToolNode` 负责执行与回填、`tools → agent` 构成循环、`llm_calls` / `MAX_STEPS` 兜底。`agent` 节点内部用裸 `openai` SDK 调模型只是「模型决策」这一格实现——图的流转仍全由 LangGraph 管。

预期输出（模型措辞与点数以实际为准）：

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

> 对照 §1.1 `coding/play_run_agent.py`：同一件事，框架版把「执行 + 回填」换成了 `ToolNode` + `AIMessage` / `ToolMessage`。`ToolNode` ≈ 把「执行工具 → 回填 observation」做成现成节点；`create_agent`（LangChain v1，旧名 `create_react_agent`）≈ 把「LLM 决策 → ToolNode → 回 LLM」的循环也包好。
>
> **框架省的是什么、不省的是什么**：省掉执行与回填的样板代码；不省「这次调用该不该发生、最多几轮、要不要人审批」——这些仍是你图里的设计决策。本课主线不用 `ToolNode`，而是把按需循环直接放进 `critic` 节点并自己管白名单、轮数上限与兜底；`coding/play_toolnode.py` 只作框架对照。

## 2. MCP 基础：server 和 client

### 2.1 MCP host

在 OpenCode 里说「搜一下语义检索」，AI 就调了 `zotero_semantic_search`。那时 **OpenCode 是 MCP host**——它启动 `zotero-mcp` 子进程、发现工具、把工具 schema 交给 LLM、替 LLM 执行调用。

现在 host 换成**你自己的 Python 图**。如果没有 MCP，你得为 Zotero 写一堆专属 API 调用；有了 MCP，你的脚本只需要像一个通用客户端那样启动 `zotero-mcp`、`tools/list`、`tools/call`——**server 一行不改**。这就是协议的作用：工具与「谁在用它」解耦。

一句话分清两者分工：**MCP 管「工具怎么被发现和调用」；LangGraph 管「调用发生在图的哪一步、结果进哪个状态、失败怎么兜底」**——正交。

### 2.2 MCP 最小知识（5 条）

1. **三角色**：**host**（宿主应用：OpenCode、或你的脚本）/ **client**（host 里的 MCP 客户端会话）/ **server**（`zotero-mcp`、或我们的玩具 `coding/play_mcp_server.py`）
2. **传输**：本地 **stdio**——host 把 server 作为子进程启动，via stdin/stdout 传 JSON-RPC 消息；远程用 Streamable HTTP。本实验全是 stdio
3. **两个动作**：
   - `tools/list` → 工具清单：名字、描述、`inputSchema`（JSON Schema；线协议字段叫 `inputSchema`，Python SDK 属性是 `input_schema`）
   - `tools/call` → 传参数 dict，返回 `CallToolResult`：`content`（文本列表，`getattr(c, "text", "")`）+ `is_error`
4. 能力不止 tools（还有 resources、prompts），本课只用到 tools；每次会话先 `initialize()` 握手
5. **权限边界**：server 暴露全部工具（`zotero-mcp` 实测 **41 个**，包含写/删）；**调用哪些由 host / 代码 / 模型决定**。只读工具才能放心接进自主循环

### 2.3 Play 1：让玩具 MCP 服务上线

`coding/play_mcp_server.py` 用 `FastMCP` 写两个玩具工具（完整代码见文件，约 30 行）：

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

`@mcp.tool` 从函数签名 + 文档字符串生成 `inputSchema`——**不写任何 schema 代码**。

**怎么启动它？** server 本身不能直接 `python coding/play_mcp_server.py` 看结果（会停在 stdio 等客户端发 JSON-RPC，按 `Ctrl+C` 退出即可，不是报错）——要由**客户端**经 stdio 启动。在 `week08/` 目录下用 `.venv` 的 Python 跑客户端（§2.4 的 `coding/play_mcp_client.py`），它会自动把 `coding/play_mcp_server.py` 作为子进程拉起来：

```powershell
cd C:\haichao\teaching\2026-fall\ai4s\weeks\week08
C:\haichao\teaching\2026-fall\.venv\Scripts\python.exe coding/play_mcp_client.py
```

已激活 `.venv` 时直接 `python coding/play_mcp_client.py`；`coding/play_tool_graph.py`（§2.5）也会用同样的方式启动它。

### 2.4 Play 2：裸客户端玩协议——`coding/play_mcp_client.py`

```powershell
python coding/play_mcp_client.py
```

客户端三步曲（也是后面调 Zotero MCP 的同一套代码）：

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

这段代码背后的 **client ↔ MCP server 交互步骤**：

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

对应关系：① 对应 `session.initialize()`；② 对应 `session.list_tools()`（拿到 schema）；③ 对应 `session.call_tool(...)`（拿回 `CallToolResult`）；最后客户端脚本结束，`async with` 自动关掉 server 子进程。

预期输出（点数、抽签结果随机）：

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

**观察三点**：

1. 工具 schema 是 **server 给的**，客户端没有硬编码——换一个 server 就换一套工具；
2. 参数错误不会让客户端崩，而是以 `is_error=True` + 错误文本返回（调用方要检查 `is_error`）；
3. MCP 的服务端/客户端代码都与 LLM 无关——**LLM 不是 MCP 的必要条件**。

### 2.5 Play 3：把 MCP 工具装进 StateGraph——`coding/play_tool_graph.py`

```powershell
python coding/play_tool_graph.py
```

图结构：`START → roll（节点内调 MCP roll_dice）→ draw（节点内调 draw_lot）→ verdict（纯代码）→ END`。核心就是节点里一次普通函数调用：

```python
def mcp_call(tool: str, args: dict) -> str:          # 同步门面：asyncio.run 包一层
    return asyncio.run(_call_play_tool(tool, args))

def roll(state: PlayState) -> dict:                  # 工具节点 = 普通函数
    out = mcp_call("roll_dice", {"sides": 6})
    return {"dice": out}                             # 结果写进状态字段
```

预期输出：

```
[roll]  MCP roll_dice → 🎲 掷出 2 点（6 面骰）
[draw]  MCP draw_lot  → 🎯 抽中：先写引言

=== 最终状态 ===
问题：今晚先写引言还是先查文献？
骰子说：🎲 掷出 2 点（6 面骰）
抽签说：🎯 抽中：先写引言
```

> **关键观察**：把 `roll_dice` 换成 `zotero_search_items`，图的形状要改吗？——**不用**，只改工具名、参数与状态字段。这是放法 ①（独立工具节点）；第 3 节主线进一步把「查不查、查什么、用哪个工具」交给 critic 的 LLM 按需决定——图回到 `generate → critic`，循环装进 critic 节点内部。

## 3. 进阶任务：把第 1 节 task2 的 critic 接上 Zotero MCP

### 3.1 问题：task2 的 critic 在「猜」

第 1 节 `coding/task2.py` 里 critic 的三条标准之一：**③ 新颖性（是否只是常识）**。critic 只有一个 LLM——它不知道你 W3 建的文献库里有什么，只能凭参数记忆猜。结果要么说「有新意」（其实库里早有人做过），要么编造一篇不存在的文献来「佐证」。这正是 W3 反复强调的幻觉点，而 W3 已经给了你解药：**你自己的 Zotero 库 + Zotero MCP**。

### 3.2 设计决策：为什么让 critic 按需调用只读 MCP 工具？

```
第 1 节 task2（before）:
START → generate → critic → route_after_critic ──(REVISE 且未到上限)──→ generate / END

第 2 节 task2_mcp（after）:
START → generate → critic（内部按需调 Zotero MCP 的 2 个只读工具）→ route_after_critic ──→ generate / END
```

改进后的设计图（图拓扑不变，critic 节点内部多一个按需检索小循环）：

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

关键状态：`generate` 写 `hypotheses` 与 `round`；`critic` 写 `critique`、`passed`、`evidence`（累积并截到 1800 字）与 `tool_ok`；入口不再需要 `search_terms`。`route_after_critic` 只看 `passed` / `round`，与第 1 节 `coding/task2.py` 完全一致。

为什么让 critic 自己决定「要不要查、查什么、要不要换工具」？

- **更贴合真实 agent**：与 §1.1 `run_agent`、§1.3 `coding/play_toolnode.py` 一致——LLM 决策，代码执行
- **适配本轮内容**：查询词可按当前假设和上一轮批评临场生成；关键词零命中可换 `zotero_semantic_search` 再查；不需要核查新颖性时可跳过
- **减少无效调用**：不是每轮必然固定检索一次
- **练完整链路**：`tools/list` 拿 schema → 转 OpenAI `tools` → LLM 返回 `tool_calls` → 调 MCP → 回填 `role:"tool"` → 再裁决

代价与约束（靠代码兜住）：

- **更贵、更慢**：每轮 critic 通常变成「决策 1 次 + 拿到结果再裁决 1 次」；用 `MAX_TOOL_ROUNDS=2` 封顶，轮数用尽强制无工具裁决
- **更不可控**：模型可能不调工具、写错关键词或幻觉工具名——提示词引导 + 调用前二次白名单校验 + 工具报错/零命中回填 `role:"tool"` 后继续
- **不把 41 个工具全丢给模型**：`zotero-mcp` 实测 41 个工具（含写/删）；`TASK_TOOLS["novelty_check"]` 只留 `zotero_search_items` + `zotero_semantic_search` 两个只读工具，既降 schema token 也降误调风险

> 想看「代码固定预检索」的对照（放法 ①，每轮必查一次）：见 §4 改一改；`coding/play_tool_graph.py`（§2.5）也是放法 ① 的最小样例。

### 3.3 改动两处：状态 + 2 个字段，critic 升级

**① 状态加 2 个字段**（其余 5 个与 `coding/task2.py` 完全一样）：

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

（没有 `search_terms`：查什么由 critic 里的 LLM 决定。）

**② critic 升级为可调用 MCP 工具的节点**：内部循环 + 提示词见 §3.5，调用 MCP 的同步函数见 §3.4。

**图接线不变**——和 `coding/task2.py` 一样只有 `generate` 与 `critic`，没有 `retrieve_evidence`：

```python
g.add_node("generate", generate)
g.add_node("critic", critic)
g.add_edge(START, "generate")
g.add_edge("generate", "critic")
g.add_conditional_edges("critic", route_after_critic)
```

### 3.4 把 Zotero MCP 包成可被 critic 调用的同步函数：`coding/zotero_mcp_tools.py`

和 `coding/play_mcp_client.py` 同一套 MCP 客户端代码，只是 server 换成 `zotero-mcp`。但这次要供给 critic 的自主循环，所以多做了三件事：**按任务筛工具、二次白名单校验、结果裁剪**。

**① 任务白名单：41 个里只挑 2 个只读工具**

```python
TASK_TOOLS = {
    "novelty_check": ["zotero_search_items", "zotero_semantic_search"],
}
SEARCH_MAX_CHARS = 600        # 关键词检索结果裁剪长度
SEMANTIC_MAX_CHARS = 1200     # 语义检索返回很长，多裁一些
EVIDENCE_MAX_CHARS = 1800     # evidence 总长上限
```

- `zotero_search_items`：**关键词**元数据子串匹配，快、准；`query` 用 1–3 个短英文关键词，必要时 `qmode="everything"` 才搜摘要
- `zotero_semantic_search`：**语义**检索，字面不同但主题相近也能召回；依赖 W3 建过语义索引（`zotero-mcp update-db`），未建索引时会报错（由节点捕获兜底）

**② `get_tools_for_task(task="novelty_check")`**：`initialize()` → `tools/list` → 只保留白名单里的工具 → 转成 OpenAI `tools` 格式（`name` / `description` / `parameters = input_schema`）。MCP 不可用或白名单工具一个都没有时向上抛异常，由 critic 走无工具兜底。

**③ `call_zotero_tool(name, arguments, task="novelty_check")`**：模型返回的 `name` **先在代码里二次校验白名单**（`PermissionError` 拒绝 `zotero_add_item` / `zotero_delete_item` 等），再 `tools/call`；`is_error=True` 抛异常；成功文本按工具裁剪（关键词 600 / 语义 1200 字符），返回带前缀的文本：

```
### zotero_search_items「silicon samples」
# Search Results for 'silicon samples'
...
```

返回空串表示零命中；异常不吞，由 critic 节点转成 `role:"tool"` 的错误消息回填并继续。

**④ 启动与自检**

- 启动命令：`zotero-mcp`（与 W3 的 `opencode.jsonc` 同一份），环境变量 `PYTHONUTF8=1` + `ZOTERO_LOCAL=true`；代码依次找 `ZOTERO_MCP_CMD` → PATH → 仓库根 `.venv\Scripts\zotero-mcp.exe`
- 只读边界：只有白名单里的两个只读工具会出现在 schema 里，也只有在白名单里的工具能被执行
- 不建图，先直接验工具：

```powershell
python coding/zotero_mcp_tools.py --tools          # 看 novelty_check 的白名单工具 schema（实测 2 个）
python coding/zotero_mcp_tools.py "silicon samples"  # 直接跑关键词检索
```

`--tools` 预期（截取）：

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

检索预期（以教师库为例，你的库里命中的文献以实际为准）：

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

> **检索词怎么给？** 现在由 critic 的 LLM 决定，但规则不变（回看 W3 第 5 步）：`zotero_search_items` 是元数据子串匹配、**多词收窄**；所以提示词要求 `query` 用 1–3 个**短的英文关键词**（如 `"silicon samples"`），不要塞整句中文研究目标。零命中就换 `zotero_semantic_search` 或更短的关键词。

### 3.5 critic 节点里的按需工具循环与提示词

`coding/task2_mcp.py` 的 `_complete()` 返回完整 OpenAI message（含 `tool_calls`）；critic 先 `get_tools_for_task("novelty_check")` 拿 2 个只读工具 schema，然后进入「LLM 决策 → 代码调 MCP → 回填 `role:"tool"` → 再裁决」小循环（完整代码见文件，核心如下）：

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

提示词里的规则（`tool_schemas` 可用时）：

1. 判断 ③ 新颖性前先调 `zotero_search_items`：`query` 用 1–3 个**短的英文关键词**（多词收窄），必要时 `qmode="everything"` 同时搜摘要
2. 若关键词零命中，或想找语义相近文献，再调 `zotero_semantic_search`（`query` 用简短英文主题描述）
3. 最多检索 2 轮；不需要核查新颖性时可以不调工具
4. 引用库内最接近的文献时**必须用完整标题**；无直接相关文献只写「**个人库内未见直接对应**」，**不得断言「无人研究」**
5. 工具不可用、报错或零命中时：只做方法学判断（① 目标一致性、② 可行性），**不引用任何具体文献**

兜底总表：

| 故障 | 代码怎么处理 |
|---|---|
| `zotero-mcp` 找不到 / Zotero 没开 / `tools/list` 失败 | `get_tools_for_task` 抛错 → 截获并走**无工具版提示词**（不评新颖性、不引用文献） |
| 模型幻觉白名单外工具名（如 `zotero_add_item`） | `call_zotero_tool` 抛 `PermissionError` → 错误文本回填 `role:"tool"`，继续裁决 |
| 参数不是合法 JSON / 不是 object | `json.loads` / 校验抛错 → 错误回填，不崩 |
| MCP `is_error=True` / 子进程异常 | 异常回填 `role:"tool"`，LLM 可换工具或按兜底只做方法学判断 |
| 零命中（返回空串） | 回填「零命中」文本，LLM 可换语义检索，仍不行则方法学兜底 |
| 模型一直要调工具 | `MAX_TOOL_ROUNDS=2` 用尽 → 追加 user 指令，**不带 `tools`** 强制最终裁决 |
| 最终文本仍为空 | 返回兜底 `VERDICT: REVISE` |

`VERDICT: PASS / REVISE` 首行格式与 `route_after_critic` 完全不变（所以循环/上限逻辑不用动）。

### 3.6 运行与观察

```powershell
python coding/task2_mcp.py
```

流程（每轮 generate 1 次 LLM；critic 最多 2 轮按需 MCP 检索 + 1–3 次 LLM；大循环最多 `MAX_ROUNDS=3` 轮）。脚本把**每一步的输入、输出、工具参数、检索证据、假设改进和反馈过程**都打印出来：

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

模型决定是否调工具、调用几次、查询词以及是否换语义检索，输出以实际为准。

**多轮时能看到什么**：critic 若给 `VERDICT: REVISE`，回到 `generate` 第 2 轮时，日志会额外打印 `generate · 上一轮假设（待改进）`、`generate · 上一轮批评/反馈` 和 `generate · 改进后的假设`；critic 每次都重新打印工具调用、检索证据与最终裁决全文。

**观察** critic 的批评里：第 ③ 条是否**引用了你库里真实文献的完整标题**（教师库会命中《Where Silicon Samples Go Wrong: ...》）；把它的批评与第 1 节 `coding/task2.py` 的批评对比——没证据时它只能空谈「需具有新颖性」，有证据时它能说出「与 XX（2026）的区别在于……」。也注意日志里 critic 自己选的 `query` 是否够短、零命中时是否会用 `zotero_semantic_search` 再查。

### 3.7 兜底验证（必做，一行命令）

关掉 Zotero 桌面端，或者不关 Zotero、临时把命令指到不存在的可执行文件，跑一遍：

```powershell
$env:ZOTERO_MCP_CMD = "not-a-real-cmd"; python coding/task2_mcp.py
Remove-Item Env:ZOTERO_MCP_CMD    # 验证完恢复，否则后面命令还会找不到
```

预期：输出 `[兜底] Zotero MCP 不可用：...`，critic 不会收到 `tools`，明确只做方法学判断且不引用任何文献标题；最后 `证据检索成功: False`。若模型每轮都 `REVISE`，大循环仍由 `MAX_ROUNDS` 兜底结束。**图没有崩**——这就是「失败模式与兜底」在工具层的样子（上一节课的下限是轮次上限，这一节多了工具故障）。

### 3.8 直接运行 `coding/task2_mcp.py` 并观察结果

验收以**真实运行 `coding/task2_mcp.py`** 为主（命令与日志示例见 §3.6）：

```powershell
python coding/task2_mcp.py
```

终端会把每轮的「生成假设 / 改进假设、critic 思考与反馈、工具参数、检索证据全文（已裁剪）、最终裁决全文」逐步打印出来。对照输出，至少确认 4 件事：

1. **critic 自己发现 2 个只读工具**：日志出现 `发现 2 个只读工具：zotero_search_items, zotero_semantic_search`
2. **critic 自己决定调用**：出现 `critic：LLM 决定调用 <工具名>(<参数>)`，而不是代码固定写死检索词
3. **证据确实回填**：命中时出现 `检索到证据 ... 字符（已裁剪）`，最后 `证据检索成功: True`；零命中/报错时日志有 `[兜底]` 且 `证据检索成功: False`
4. **批评意见用到了库内文献**：第 ③ 条新颖性批评里出现库内真实文献的**完整标题**（教师库示例为《Where Silicon Samples Go Wrong: ...》）；没有直接相关文献时写「个人库内未见直接对应」，不编造、不断言「无人研究」

> 真实验收不写死在断言里：模型措辞、是否换语义检索、调用次数都会随运行变化。**可选验收入口**：如果想得到可重复的自动断言，再跑真实集成测试 `python coding/test_task2_mcp.py`（6 步检查真实 MCP 白名单/截断、LLM `tool_calls` 回填与完整图；加 `--mcp-only` 只测 MCP 层、不需要 LLM key）。它只是辅助核验，不替代直接运行 `coding/task2_mcp.py` 观察结果。

## 4. 改一改，观察

1. **对照：改回固定 `retrieve_evidence` 预检索（放法 ①）**：在 `generate → critic` 之间加回一个独立节点，查询词放状态字段 `search_terms`，每轮必查一次。与当前 critic 自主按需对比：固定节点更可控、便宜、好测；但它不知道 critic 想核查什么，零命中不能换词，不需要评新颖性时也会查。把两种版本的 critic 批评质量、LLM/MCP 调用次数和耗时列个表。
2. **只开放关键词工具**：把 `TASK_TOOLS["novelty_check"]` 临时改成只留 `["zotero_search_items"]`，对比语义索引未建时（`zotero_semantic_search` 报错被回填）与建了索引后的召回差异；回看 W3 第 8 步。
3. **缓存 schema / 复用 MCP 会话**：当前 `get_tools_for_task` 与每次 `call_zotero_tool` 都会重启一次 `zotero-mcp` 子进程；把 schema 缓存到模块变量（`_SCHEMA_CACHE`）或把检索改成保持一个 `ClientSession` 长连接，测耗时降了多少、代码复杂度升了多少。
4. **用 `ToolNode` 重写 critic 内部工具循环**：把状态从 `TypedDict` 换成 `MessagesState`，把 `call_zotero_tool` 包成 `@tool`，检索结果交给 `ToolNode` 回填 `ToolMessage`——体会框架省了什么（执行+回填）、又逼你接受了什么（消息结构、langchain-core 类型依赖）。
5. **裁剪实验**：把 `SEARCH_MAX_CHARS=600` / `SEMANTIC_MAX_CHARS=1200` / 总长 `1800` 分别调到 2000 / 4000 / 8000，跑同一研究目标，对比 critic 批评质量与 token/耗时；想一想被截掉的内容之后可能漏掉什么（如相反结论、样本范围）。
6. **安全边界**：直接对真实模块试 `call_zotero_tool("zotero_delete_item", {...})`（会抛 `PermissionError`）；再想一想如果白名单里误放了 `zotero_add_item`，模型编造一条文献写进你的库会发生什么——为什么这类写操作必须有人裁决（在危险工具执行前暂停等人审批的机制 W9 落地，本周不涉及）？
7. **提示词与模型实验**：对比不同 LLM（或同一模型的两次运行）对「查不查、query 怎么选、要不要换语义检索」的差异；把 `MAX_TOOL_ROUNDS` 改成 0 / 1 / 2，观察「不检索直接评新颖性」的风险与证据质量。

## 5. 反思题（写进实验记录）

1. LangGraph 里「工具」的本质是什么？`ToolNode` 省了哪几行、没省什么？
2. 你这次实验里 MCP 的 host / client / server 分别是谁？同一个 `zotero-mcp` server 先后被 OpenCode 和你的图启动，说明 MCP 解耦了什么？
3. critic 接上证据后，哪类幻觉被压住了？哪类仍可能存在（证据被截断、个人库不全、critic 只看片段）？
4. 如果 MCP 挂了而没有 try/except 兜底，critic 循环和图会怎样？为什么 `tool_ok` / 无工具版提示词也算图设计的一部分？
5. 哪些 MCP 工具绝不该放进自主循环？本节代码用哪两道防线保证它们不会被调用？
6. 「固定预检索节点」（放法 ①）vs「critic 按需自主调用」（本节主线）vs `ToolNode`（§1.3 对照）：各自适合你科研流程里的什么环节？为什么只暴露 2 个只读工具，而不是 41 个？
7. 工具报错或零命中时，为什么把错误文本作为 `role:"tool"` 回填再让 LLM 继续，而不是直接抛异常终止图？这样做的代价是什么？

## 6. 提交

- play 案例运行输出：`coding/play_run_agent.py` 与 `coding/play_toolnode.py`（真实 LLM 决策 + `ToolNode`）的对照；`coding/play_mcp_client.py` 的工具列表 + 调用结果；`coding/play_tool_graph.py` 最终状态
- `coding/zotero_mcp_tools.py --tools` 输出（确认白名单只有 2 个只读工具）
- `coding/task2_mcp.py` 一轮真实运行输出：critic 决定调用了哪个工具/什么查询词，批评意见中出现库内文献完整标题
- 兜底验证记录（3.7 的输出）
- 可选验收：真实集成测试 `coding/test_task2_mcp.py` 通过输出（真实 MCP + 真实 LLM）
- 反思题答案

## 7. 常见问题（排错）

| 现象 | 原因 / 处理 |
|---|---|
| `No module named 'mcp'` / `zotero-mcp` 找不到 | 用仓库根 `.venv` 的 Python；先激活 `.venv` 再 `cd ai4s/weeks/week08`；或设 `$env:ZOTERO_MCP_CMD = "<仓库根>\.venv\Scripts\zotero-mcp.exe"` |
| 真实运行走兜底：`[兜底] Zotero MCP 不可用` | Zotero 桌面端没开 / 命令路径不对 / 授权失效（W3 第 6.1 节）；先打开 Zotero，再试 `python coding/zotero_mcp_tools.py "silicon samples"` |
| `[兜底] 零命中` 或回填「零命中」文本 | 检索词太长或用了中文；关键词检索是元数据子串匹配（多词收窄），让 critic 换短的英文关键词或 `zotero_semantic_search` |
| `zotero_semantic_search` 报错 / 无结果 | 语义索引没建（W3 需跑 `zotero-mcp update-db`）；代码把错误回填给 LLM，模型可退回 `zotero_search_items` 或方法学兜底 |
| `[兜底] Zotero MCP 调用失败：PermissionError` | 模型返回了白名单外的工具名（如 `zotero_add_item`）；`call_zotero_tool` 二次校验拒绝并回填 `role:"tool"`，属正常防线 |
| `工具调用失败：JSONDecodeError` | 模型给的 `arguments` 不是合法 JSON；错误回填给 LLM 重新决策，不崩 |
| 日志出现「检索轮数已用尽」 | 模型连续 2 轮都要调工具，达到 `MAX_TOOL_ROUNDS` 上限；代码不带 `tools` 强制最终裁决 |
| `RuntimeError: asyncio.run() cannot be called from a running event loop` | 同步节点在已有事件循环的环境（如 Jupyter 的 async 单元）里调了 `asyncio.run`；在 `.py` 脚本里跑，或把节点改成 `async def` + `await` |
| 终端中文乱码 / emoji 报错 | Windows 需 `PYTHONUTF8=1`（脚本已设 stdout 为 UTF-8；启动 MCP server 的 env 里也传了） |
| 终端刷 FastMCP banner / update 提示 | server 的 stderr 噪音，不影响结果；可忽略（或 `2>$null`） |
| `is_error` / `isError` 属性名 | Python SDK 2.x 是 `res.is_error`；线协议 JSON 是 `isError` |
| `401` / 连接错误 | LLM key 没设或网络不通，回第 1 节环境配置；`coding/test_task2_mcp.py` 也需要 LLM key（只测 MCP 层加 `--mcp-only`） |

## 附：本实验文件清单

| 文件 | 作用 |
|---|---|
| `langgraph-tool-mcp-lab.md` | 本实验文档 |
| `coding/play_run_agent.py` | 前置：手写工具调用循环 `run_agent`（工具 = 函数 + JSON Schema；需 LLM key） |
| `coding/play_mcp_server.py` | play 案例：玩具 MCP 服务器（FastMCP，`roll_dice` / `draw_lot`，stdio） |
| `coding/play_mcp_client.py` | play 案例：裸 `mcp` SDK 客户端（`initialize` → `tools/list` → `tools/call`） |
| `coding/play_tool_graph.py` | play 案例：把 MCP 工具装进最小 StateGraph（`roll → draw → verdict`） |
| `coding/play_toolnode.py` | 对照：真实 LLM 决策 + `@tool` + `ToolNode` 框架封装（需 LLM 配置） |
| `coding/zotero_mcp_tools.py` | 进阶：把 `zotero-mcp` 包成同步函数 `get_tools_for_task()`（白名单 2 个只读工具 schema）+ `call_zotero_tool()`（二次校验 + 裁剪）；CLI 可自检 |
| `coding/task2_mcp.py` | 进阶：第 1 节 `coding/task2.py` 的按需工具版（`generate → critic → 条件边`；critic 内按需调 Zotero MCP、回填 `role:"tool"`、兜底） |
| `coding/test_task2_mcp.py` | 可选验收：真实集成测试（真实 Zotero MCP 工具发现/白名单/检索/截断 + 真实 LLM `tool_calls` 与完整图；需 Zotero + LLM key） |
| `coding/task1.py` / `coding/task2.py` / `coding/test_task2.py` | 第 1 节前置材料（内容不变） |
