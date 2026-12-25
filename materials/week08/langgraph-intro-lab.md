# LangGraph 入门实验：亲手搭第一张 StateGraph

> 对应 Week 08 第 1 节课堂实验。开场先用一个**零配置的最小图**热身（不调 LLM，直觉感知「状态如何穿过图」）；随后任务一、二全程使用**真实 LLM 节点**（裸 openai SDK，配置走 `.env`）：跑通「生成 → 批评 → 修订」骨架；任务三再换一种图——把 agent 的认知拆成**感知 → 反思 → 决策**三节点（`mind_graph_simple.py`，对照 `polarization-sim-case` 的心智图设计）。跑通后，你就为第 2 节（给图装工具）与第 3 节（多智能体编排）备好了完整心智模型。

## 实验目标

完成后你应能：

- 用 `TypedDict` 定义共享状态，用 `add_node` / `add_edge` / `add_conditional_edges` 组装 StateGraph 并 `compile()` / `invoke()`
- 理解三个对应关系：**节点就是普通函数**（读状态、返回 dict 更新状态——内部调不调 LLM、调什么模型，图不管）、**边就是常量**、**条件边就是路由函数**（返回下一步节点名的字符串）
- 能区分两类节点：**角色层节点**（生成/批评——多个「人格」协作完成一件事）与**认知层节点**（感知/反思/决策——一个「人」怎么处理环境信息），并说明各自适用的场景
- 为第 2、3 节铺路：第 2 节给同一图拓扑装上按需工具调用（`coding/task2_mcp.py`），第 3 节把它扩展为 Subagents 多智能体编排（`task2_multiagent.py` 就是它的工程完整版）

## 0. 环境准备

在仓库根目录激活 `.venv` 后：

```powershell
cd ai4s/weeks/week08
python -c "import langgraph; print(langgraph.__version__)"
```

**配置 LLM 连接（任务一至三必须——全程真实 LLM 调用；热身小节不需要）**：最省事的是新建 `week08/.env` 写入以下三行（即下方「方式 A」）；不想让 key 落盘就改用环境变量（「方式 B」）：

```ini
# 学生实操（DeepSeek，便宜）：key 在 platform.deepseek.com 注册获取。
# deepseek-flash 为当前模型名（DeepSeek-V4.1-Flash）；旧名 deepseek-chat / deepseek-reasoner
# 已于 2026-07 停用——网上旧教程里若见到，请一并改掉。
LLM_BASE_URL=https://api.deepseek.com
LLM_MODEL=deepseek-flash
LLM_API_KEY=<你的 deepseek key>
```

### API key 怎么设置：两种方式任选其一（任务一至三必须）

**方式 A：写进** `.env`——即上面模板的第三行（把 `<你的 deepseek key>` 换成真实 key）。简单直观；`.env` 已被 `.gitignore` 覆盖，写进去也不会入库。

**方式 B：环境变量**——key 不落盘到任何文件（本仓库当前就是这么配的）。脚本的默认配置已经是 `https://api.deepseek.com` + `deepseek-flash`，所以**连** `.env` **都可以不建**，只需设一个 `LLM_API_KEY` 变量：

Windows PowerShell：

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

### 连接 LangChain 官方文档 MCP（建议，可课前完成；非实验必需）

LangGraph 官方文档提供两个**公开** MCP 服务器（无需注册、无需 API key）。把它们接入你自己在用的编码助手（Claude Code / Cursor / OpenCode / VS Code 等），做实验时就能随时查询最新的 LangChain / LangGraph / LangSmith 文档与 API 参考——助手不会再用旧记忆编造 API：

| 服务器 | URL | 覆盖内容 |
|---|---|---|
| `docs-langchain` | `https://docs.langchain.com/mcp` | 概念指南、教程、how-to（为什么、怎么做） |
| `reference-langchain` | `https://reference.langchain.com/mcp` | API 参考：类、方法、参数签名（Python / JS / Java / Go） |

常见客户端接法（详见[官方说明](https://docs.langchain.com/use-these-docs.md)）：

- **Claude Code**：`claude mcp add --transport http docs-langchain https://docs.langchain.com/mcp`（reference 同理再加一条）
- **Cursor / VS Code**：把两个 URL 加进 MCP 设置 JSON（字段名以官方页为准）
- **OpenCode**：在项目 `opencode.jsonc` 的 `mcp.servers` 下加两条 `"type": "remote"` 条目，保存即自动连接

> **本仓库已经配好**：克隆下这个项目就能直接用——根目录 `opencode.jsonc` 的 `mcp.servers` 里已有这两条 `"type": "remote"` 条目，无需手动添加。（该文件还含其他服务的 token，已在 `.gitignore` 中，**不要外发或贴进文档**。）只有在别的编辑器/客户端里做实验，才需要按上面手动接。

这一步**不影响本实验任何任务**——没装也能完整做完。装了之后，「改一改，观察」环节遇到不确定的 API 就直接问助手，例如：

> **问**：「LangGraph 条件边怎么返回多个节点名？」  
> `**docs-langchain` 答**（官方指南要点）：路由函数可以返回节点名、`END`、**名字列表**（这些节点在下一个超步并行执行，即 fan-out），或 `Send` 对象（map-reduce）；也可以传一个字典，把函数的输出映射到节点名。  
> `**reference-langchain` 答**：先 `search_api("add_conditional_edges")` 定位到 `langgraph.StateGraph.add_conditional_edges`，再用 `get_symbol` 取完整签名与参数说明（支持 Python / JS / Java / Go）。

### 热身：最小可运行图（30 秒，不调 LLM、不需要 `.env`）

正式任务之前，先用一个「固定输出」的节点把图的骨架搭起来，直觉感知**状态如何穿过图**。热身图同样是一条直线，只是节点不调 LLM、原样返回固定内容：

```mermaid
flowchart LR
    s([START]) --> m["mock_llm 节点<br/>（固定输出，不调 LLM）"]
    m --> f([END])
```

把下面代码存成 `week08/warmup.py` 运行（它不需要任何 API key）：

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

**观察三点**：

1. `MessagesState` 是 LangGraph 自带的现成状态（一个 `messages` 列表）——任务一会用 `TypedDict` 定义自己的状态，道理完全一样
2. 节点只做一件事：**收到状态 → 返回 dict 更新状态**。这个 `mock_llm` 不调 LLM、只返回固定内容，但图的组装方式（`add_node` / `add_edge` / `compile` / `invoke`）与真实 LLM 图毫无区别
3. 运行后 `result["messages"]` 里有两条：你的 `"hi!"` 和 AI 的 `"hello world"`——状态是**随图流动不断累加**的

**在终端中运行**（不需要 API key、不需要 `.env`）：

```powershell
cd ai4s/weeks/week08
python warmup.py    # 预期输出：hello world
```

从任务一开始，我们把这个 mock 节点换成真实 LLM 调用。任务一的代码新建 `week08/task1.py`；任务二把它复制为 `task2.py` 继续修改。仓库附有两者的参考实现（`coding/task1.py` / `coding/task2.py`），做完后对照核对。

## 1. 任务一：生成节点流水线（先跑通流程）

本任务的目标图结构——一条直线，两个端点：

```mermaid
flowchart LR
    s([START]) --> gen["generate 节点<br/>（LLM 依研究目标提假设）"]
    gen --> f([END])
```

目标：研究目标 →（LLM）生成假设 → 结束。新建 `task1.py`，把下面代码抄进去并运行（`python task1.py`）：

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

> 示例研究目标是一个**机理问句**（「课程论文写作中使用AI对学生成长的影响机理是什么」），适合推导可检验的假设。注意与任务三的议题同属一个主题域、但**输入形态不同**：任务一/二的「角色层」生成-批评循环以**研究问题**为输入；任务三的「认知层」感知-反思-决策心智图以**立场命题**为输入（议题仍是「研究生在课程论文写作中应该尽可能多地使用AI工具辅助」——立场演化需要可辩驳的命题，问句没有立场可言），可以直观对比两种图的分工。

**改一改，观察**：

1. 把研究目标换成你自己感兴趣的课题，重跑，看状态如何穿过整张图
2. 如何打印图的每一步工作？（见下方「想看清每个节点？」小节）

### 在终端中运行

把代码抄进 `task1.py` 后，在终端运行：

```powershell
cd ai4s/weeks/week08
python task1.py
```

预期输出：第一行 `轮数: 1`，随后 `假设:` 与 2 条编号的研究假设。若报 401 / 连接错误，回到第 0 节检查 API key 配置；「改一改，观察」里改了研究目标后，仍用同一条命令重跑。

### 想看清每个节点？把 `invoke` 换成 `stream`

`invoke` 只返回最终状态，看不到节点逐个执行的过程。把 `task1.py` 末尾的调用部分换成下面这样——跑图时把每一步收集起来，**先输出最终结果，再把整个工作过程从头到尾打印一遍**（仓库参考实现 `coding/task1.py` 已采用这种写法，可直接 `python coding/task1.py` 对照）：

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

回放输出正是「如何打印图的每一步工作」的答案：节点**收到**的是当前完整状态（ResearchState 逐字段展开），**返回**的是只含被改写字段的增量——标注`（未更新）`的字段本节点没碰，由图保留状态里的原值，这正是「返回 dict 而不直接改状态」的原因。做完任务二后，把 `task2.py` 里的 `invoke` 换成同一段（`FIELDS` 相应改为 `("research_goal", "hypotheses", "critique", "round", "passed")`），「生成 → 批评 → 修订」循环的每一轮都会留在回放里（`coding/task2.py` 的节点自带进度打印，运行时仍能实时看到每一轮）。

> 想要每步之后的**完整状态快照**，把 `stream_mode` 换成 `"values"`（每步产出合并后的整份状态），适合观察状态如何一步步累加。

## 2. 任务二：加批评节点与条件边（「生成 → 批评 → 修订」循环）

本任务的目标图结构——critic 之后多了一个**选择节点** `route_after_critic`（即条件边的路由函数，与下方代码同名）：它读取状态、决定下一步走哪条边——收工还是送回 generate 再修一轮（虚线为回修路径）：

```mermaid
flowchart TD
    s([START]) --> gen["generate<br/>第 1 轮：提假设<br/>后续轮：依批评修订"]
    gen --> cri["critic<br/>LLM 方法学批评<br/>VERDICT: PASS / REVISE"]
    cri --> route{"route_after_critic<br/>路由函数（选择节点）"}
    route -->|"passed 或轮次用尽（round >= MAX_ROUNDS）"| f([END])
    route -.->|"未通过且轮次未用尽"| gen
```

把任务一的 `task1.py` 另存为 `task2.py`，补全 TODO，形成带轮次上限的循环——这正是第 2 节多智能体例子的结构。修改 `task2.py`：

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

运行后观察真实 LLM 批评者的两种结局：**判 PASS → 一圈就收工**；**连续 REVISE → 送回 `generate` 再修一轮，直到 `MAX_ROUNDS` 上限**——这就是第 1 节讲的 ReAct 失控循环失败模式与兜底。

**改一改，观察**：

1. 在 `generate` 节点里加一行 `print(f"[第 {state.get('round', 0) + 1} 轮]")`，数一数循环实际跑了几轮
2. 给批评者加第 ④ 条标准「伦理可行性」，观察裁决变化（多跑两次，LLM 裁决有随机性）
3. 把 `MAX_ROUNDS` 改成 1 和 5，观察上限兜底的作用
4. （可选）临时把批评者的 system prompt 改成「无论假设质量如何，第一行永远输出 VERDICT: REVISE」，看循环跑满上限后收场——**观察完记得改回来**

> 不确定 API 时（如 `add_conditional_edges` 的第三个参数怎么传、路由函数能不能返回列表），直接问你的助手——本仓库已接 `docs-langchain` / `reference-langchain`（见第 0 节）。

### 如何测试（从便宜到贵，建议按顺序）

仓库里已备一个**零成本冒烟测试** `coding/test_task2.py`：它在 import 你新建的 `week08/task2.py` 之前把 `openai` 换成假客户端，于是能在**不联网、不烧 token** 的前提下断言「循环到底跑了几轮、何时停」。补全 TODO 后先跑它：

```powershell
cd ai4s/weeks/week08
python coding/test_task2.py
# [PASS]    round=1  passed=True   调用次数=2   ← 批评者永远PASS：1 轮收工
# [REVISE]  round=3  passed=False  调用次数=6   ← 批评者永远REVISE：靠 MAX_ROUNDS 兜底停下
# [小写]    round=3  passed=False  调用次数=6   ← 裁决小写匹配失败：退化为跑满上限（最隐蔽的坑）
# [OK] 图接线 / 条件边路由 / MAX_ROUNDS 兜底 / 裁决解析 均符合预期
```

### 在终端中运行

TODO 补全、`python coding/test_task2.py` 通过后，真实运行：

```powershell
cd ai4s/weeks/week08
python task2.py
```

预期：循环跑 1–3 轮（由批评者裁决与 `MAX_ROUNDS` 决定），最后打印修订后的假设。想看到每一轮的内部输出，就加上「改一改，观察」第 1 条的轮数打印——仓库参考实现内置了进度打印（`[第 N 轮] generate：…` / `critic：…` / 路由判定），可对照核对。

## 3. 任务三：一个人的心智图——感知、反思、决策

### 案例背景：舆论极化 / 信息茧房社会仿真

本任务对应的完整案例是 `polarization-sim-case/`（W7 仿真决策 / W8 智能体的延伸案例），回答一个社科经典问题：**社交网络结构与话语流通，如何塑造观点极化与信息茧房？**

案例分三层，各用一个小节本实验学过的东西：

| 层 | 技术 | 职责 |
|---|---|---|
| 配置台与可视化 | Streamlit | 定辩题、调网络/传播参数、看实时网络图与极化曲线 |
| 「世界」 | Mesa | agent 网络、逐轮调度、数据采集（`run.json`） |
| 每个 agent 的「心智」 | **LangGraph** | 共享模板图 `perceive → retrieve_memory → reflect → decide`——本任务要亲手极简复刻的就是这一层 |

仿真设定：若干带人格设定（`personas.yaml`）的 agent 围绕一个辩题多轮讨论，每人每轮**公开发布一条评论**（= 自己的决策理由），他人「刷到」的评论注入下一轮思考——立场随话语流通演化，极化是否涌现、如何演化，跑完看数据。

任务三把其中**一个 agent 的心智**抽出来做成极简版 `mind_graph_simple.py`：去掉检索记忆与多 agent 世界，只留「感知 → 反思 → 决策」核心环路，**你就是它的环境**——亲手输入邻居的立场和评论，看它怎么想、怎么表态。完整设计见 `design-polarization-sim.md`，案例用法见 `polarization-sim-case/README.md`。

任务一、二搭的是「**角色层**」的图：多个 LLM 人格（生成器、批评者）围绕一个任务协作。任务三换一种完全不同的图——「**认知层**」：一个「人」怎么处理环境信息。它是末节案例 `polarization-sim-case/src/mind/` 心智图（`perceive → retrieve_memory → reflect → decide`）的极简版。

目标图结构——注意 `perceive` 之后那个菱形：**「是否有邻居」正是一个选择节点**，和任务二的 `route_after_critic` 同一机制，只是它返回的不是 `END`，而是两个普通节点名：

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

`perceive` 是纯代码节点，它顺手算出 `has_neighbors`（有没有听到别人）写进状态；`route_after_perceive` 读这个字段决定下一步走哪条边——**路由函数不产生新信息，只读状态、选边**，这与任务二里 `route_after_critic` 读 `passed` / `round` 是一回事。

### 骨干代码：新建 `mind_graph_simple.py`，补全 3 处 TODO

导入与 `_chat` 和任务一完全相同（另需 `import json, re, statistics`），照抄即可。骨架给出状态定义、纯代码节点、路由、图的组装与主循环；留给你补的是三个 LLM 节点（`reflect` / `decide` / `hold`）：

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

> 仓库参考实现 `coding/mind_graph_simple.py` 在此骨架之上还有两处工程加固，做完对照核对：`--demo` 演示模式（内置 3 轮邻居剧本，课堂投影用）；`input()` 的 EOF 兜底（Ctrl+Z / 管道读完不崩）。设计差异一句话：案例的 `MindState` 有 20+ 字段、节点由 `make_nodes(llm)` 闭包工厂生成、还带 `retrieve_memory` 检索循环；本骨架砍到 12 个字段、模块级函数直调 `_chat`、记忆只滚动累积——**结构同源，规模教学化**。

### 在终端中运行

TODO 补全后，先跑交互模式（你就是外界环境）：

```powershell
cd ai4s/weeks/week08
python mind_graph_simple.py          # 交互模式：你就是外界环境
python mind_graph_simple.py --demo   # 演示模式：内置 3 轮剧本，课堂投影用（对照参考实现自行补上）
```

**交互模式 = 你扮演邻居**：每轮输入 ① 邻居立场（如 `-0.6, -0.4`）② 他们说的话（逐行输入，空行结束）。agent 据此感知、反思、决策，输出新立场与公开理由；**立场输入留空 = 本轮无邻居**，走 `hold` 分支（不调 LLM）。结束时打印跨轮累积的「记忆轨迹」，可以回看它每一轮为什么改变（或不改变）主意。建议第一轮的邻居立场刻意与你初始立场（+0.30）相反、评论言之有物，看它动不动、动多少。

**课堂玩法**：一人当「环境」输入邻居的话，其他人**先预测** agent 的立场会往哪边动、动多少，再看实际决策——预测与实际的偏差本身就是讨论素材（LLM 的中庸倾向、被说服的阈值在哪里）。

### 改一改，观察

1. 在 `decide` 的提示词里也注入 `memory`（现在只有 `reflect` 看了记忆），观察第 3 轮它是否「记得」第 1 轮的批评
2. 删掉 `hold` 节点、让无邻居也走 `reflect`，观察会发生什么（LLM 对着空信息编理由——兜底分支的价值）
3. 把「邻居立场均值与自己当前立场相差 > 0.5 才算被触动」这条规则加进 `route_after_perceive`（或让 `perceive` 多算一个字段供它读），不满足就直接 `hold`——体验**选择节点**如何用启发式省 LLM 调用
4. 思考：任务二的循环由 `MAX_ROUNDS` 兜底；任务三的循环上限在哪里？（提示：交互模式由你决定轮数；案例里是 `MAX_RETRIEVE`）

> 改图时若要查 `add_conditional_edges` 的路径映射写法等最新 API，直接问助手（`docs-langchain` 查概念，`reference-langchain` 查签名）；也可以对照 `polarization-sim-case/src/mind/graph.py` 的完整版写法。

## 4. 反思题（写进实验记录）

1. 你的图里，哪个环节对应「人判断」？如果要在那里设一个「暂停等人裁决」的断点，你会设在哪里、为什么？（断点设计 W9 落地，本周实验不涉及）
2. 去掉 `MAX_ROUNDS` 上限会发生什么？结合本实验或 ReAct 论文（`REACT.pdf`）举一个失控循环的例子。
3. 本实验的「生成 → 批评 → 修订」循环，与你自己科研中的哪个环节同构（如 W5 假设精炼、W6 数据清洗复核）？
4. （做了任务三再答）任务二的生成/批评是「角色层」节点，任务三的感知/反思/决策是「认知层」节点。结合 `design-polarization-sim.md` §10.3 想一想：如果要在任务三的图里加 `interrupt` 断点，应该设在哪个节点？为什么 agent 的**认知层**不该有人裁决？

## 5. 提交

- `task1.py`（任务一）
- `task2.py`（任务二最终版）
- `mind_graph_simple.py` 交互模式一轮完整记录（你输入了什么环境、agent 怎么反思、立场怎么动；做了任务三才交）
- 实验记录：各任务的运行输出 + 反思题答案

## 附：任务二参考答案

点开核对（先自己写）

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

组装：

```python
g = StateGraph(ResearchState)
g.add_node("generate", generate)
g.add_node("critic", critic)
g.add_edge(START, "generate")
g.add_edge("generate", "critic")
g.add_conditional_edges("critic", route_after_critic)
graph = g.compile()
```