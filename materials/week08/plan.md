# Week 08 教学计划

## 本周主题

大模型智能体设计 — 基于 LangGraph

> 研究实施延伸周。W4-W7 的多智能体（gap 分析、假设生成、仿真决策）都是"用 prompt 纪律拼出来的角色"；本周把它们升级为**用框架严肃实现的智能体系统**——基于 LangGraph 的 StateGraph：显式共享状态、可控流程（边与条件边）、按需工具调用与失败兜底、多智能体编排。课程主线「人判断、AI 执行」本周落点为「人设计状态、流程与兜底，AI 填充节点」——断点设计（关键节点人工裁决）在 W9 写作-审计工作流中整合。本周围绕实验文档展开：`langgraph-intro-lab.md`（第1节：StateGraph 与生成-批评循环）、`langgraph-tool-mcp-lab.md`（第2节：工具调用与 Zotero MCP）、`langgraph-multiagent-lab.md`（第3节：Subagents 多智能体）、`langgraph-sim-app-lab.md`（课后：仿真系统设计与实现）、`github-lab.md`（课后：个人工具仓库）；末节引入 Mesa + Streamlit 仿真案例（`week08/polarization-sim-case/`，设计文档 `design-polarization-sim.md`）。ReAct 论文（`week08/REACT.pdf`）为本周方法论阅读。

## 学习目标

- 能说明智能体的基本盘：LLM + 工具调用 + 共享状态 + 循环；ReAct（推理-行动交替）为何是工具调用智能体的默认执行范式，以及它的失败模式（循环、幻觉观察）
- 能用 LangGraph 的 StateGraph 定义状态、节点、边与条件边，把一条角色流水线实现为图
- 能手写工具调用 ReAct 循环（LLM 决策 → 工具执行 → 结果回填 → 最大步数兜底），并说明它与 `create_react_agent` 等框架封装的对应关系
- 能实现「研究目标 → 生成假设 → 批评 → 修订」的多智能体循环，并说明它对 Co-Scientist 式流程（W4）与假设精炼（W5）的框架化复现
- 能在节点内实现按需工具调用（LLM 决策 → MCP 执行 → 结果回填 → 白名单与兜底），并说明 Subagents 多智能体编排与显式 StateGraph 编排的分工与选型
- 能读懂一个「Mesa 仿真世界 + LangGraph 智能体决策 + Streamlit 界面」的完整案例，说明三者的分工与衔接点
- 能说明何时值得上框架、何时 prompt 纪律就够：框架的代价（复杂度、调试、token 成本）与收益（状态显式、流程可控、失败可兜底）
- 能为自己的科研项目设计一个 LangGraph 智能体方案：状态字段、节点、条件边与失败兜底及理由

## 环境与配置

- 运行环境：仓库根 `.venv`（Python 3.13）。已装 `langgraph`、`openai`、`python-dotenv`、`mcp`、`fastmcp`、`zotero-mcp`、`langchain`、`langchain-openai`、`mesa`、`streamlit`、`pandas` 等——第 1、2 节实验只用 `langgraph` + 裸 `openai` SDK（零 langchain 依赖），第 3 节 Subagents 实验用 `langchain` / `langchain-openai`；第 2、3 节需 Zotero 桌面端打开（Zotero MCP）
- LLM 调用约定：第 1、2 节用裸 `openai` SDK，第 3 节用 LangChain `ChatOpenAI`（均为 OpenAI 兼容端点，与 polarization-sim-case 同一套），配置全走 `.env`，代码零改动切换：
  - 教师演示：`LLM_BASE_URL=http://llm.swufe.edu.cn/v1`、`LLM_MODEL=Qwen/Qwen4-35B-A3B-FP8`（**必须带** `Qwen/` **前缀**，裸名会 503）、`LLM_API_KEY=<校园网关 key>`
  - 学生实操：`LLM_BASE_URL=https://api.deepseek.com`、`LLM_MODEL=deepseek-flash`、`LLM_API_KEY=<自己的 key>`
- 仿真案例（末节）：`polarization-sim-case/` 自带 `requirements.txt`；课前确认 8501 端口 Streamlit 服务可起、测试全过
- 文档查询（建议、非必需）：LangChain 官方两个公开 docs MCP（`docs-langchain` = 指南教程，`reference-langchain` = API 参考；URL 与接法见 `langgraph-intro-lab.md` 第 0 节），课前接入自己的编码助手，学生做实验时可实时查最新 LangGraph 文档

## 教学步骤（3节课）

**第1节 · LangGraph 入门（主实验：**`langgraph-intro-lab.md`**）**

1. 从 prompt 角色到框架智能体：opencode agents + prompt 纪律，够用但不可控；框架化带来什么——显式状态、可控流程（边与条件边）、失败可兜底；何时不需要框架（单次任务、一次性脚本）
2. ReAct 范式：Yao et al. (2022)（`week08/REACT.pdf`）——thought→action→observation 循环，推理与行动交替为何优于单纯链式推理；失败模式与兜底（最大步数、循环检测）——本周方法论阅读
3. 💡 课堂实验：`langgraph-intro-lab.md`——零配置热身（mock 节点，不需 API key）→ 任务一生成节点流水线（裸 openai SDK）→ 任务二批评节点 + 条件边（`MAX_ROUNDS` 轮次上限兜底）；课后补全任务二（先跑零成本冒烟测试 `coding/test_task2.py` 再真实运行），任务三心智图（`coding/mind_graph_simple.py`，对照极化案例的心智图设计）可选
4. W4/W5 框架化复现：「研究目标 → 生成假设 → 批评 → 修订」是 W4 Co-Scientist「生成→批评→锦标赛」与 W5 假设精炼的框架化复现——任务二就是它的最小循环，为第 3 节多智能体编排铺垫

**第2节 · 工具与 MCP（主实验：**`langgraph-tool-mcp-lab.md`**）**

5. 工具 = 函数 + JSON Schema：手写工具调用循环（`coding/play_run_agent.py`）——LLM 决策 → 代码执行 → 结果回填 → 最大步数兜底；与框架封装（`create_react_agent` / `ToolNode`）的对应关系，`coding/play_toolnode.py` 作对照——先看清循环里有什么，再看框架包了什么
6. MCP 协议与 play 案例：host / client / server 三角色、stdio 传输、tools/list 发现 → tools/call 调用；play MCP 三件套（`coding/play_mcp_server.py` / `play_mcp_client.py` / `play_tool_graph.py`，全部离线可跑）；LangGraph 的「节点 = 普通函数，函数里可以调 MCP」——工具不需要框架级特殊对象
7. 💡 课堂实验：`langgraph-tool-mcp-lab.md` §1–2 play 案例；课后 §3 `task2_mcp.py`——把任务二升级：critic 按需调用 Zotero MCP 的 2 个只读工具检索你自己的文献库拿证据（`coding/zotero_mcp_tools.py`：任务白名单 + 二次校验 + 结果裁剪，写/删类工具绝不进入循环）；MCP 挂了 / 零命中 / 轮数用尽都有兜底——对治 W3「凭记忆编文献」的幻觉点，W5「证据先行」的框架化复现

**第3节 · 多智能体编排与收束（主实验：**`langgraph-multiagent-lab.md`**）**

8. 多智能体编排：Subagents 模式（`hypothesis-gen-multiagent/task2_multiagent.py`）——主智能体 `research_lead` 把 3 个子智能体封装成工具（hypothesis_generator / literature_scout / hypothesis_critic），共享工作区 + 预算常量收口；子智能体无状态（上下文隔离），主智能体必须通过工具参数把指示说清楚；与显式 StateGraph 编排对照——何时用哪种
9. 💡 课堂实操：运行 `task2_multiagent.py` 并读委派时间线（`▶ 步骤 NN` 横幅 / `└─` 子动作 / `↳ 结果` 摘要）；归纳智能体设计模式：路由、生成-批评、按需工具、多智能体编排；每种模式的适用科研场景与风险（失控循环、token 成本、可审计性——每次 LLM 调用留痕，呼应 W7）
10. 案例引入：从智能体到仿真应用：`polarization-sim-case/`——Mesa 仿真世界（舆论场）+ LangGraph 智能体决策（reflect/decide）+ Streamlit 交互界面三者如何分工衔接；对照设计文档 `design-polarization-sim.md` 看智能体设计（状态、节点、记忆）；学生可现场改话题/参数运行观察。**课上只演示与浏览**；`langgraph-sim-app-lab.md` 作为课后主作业：完成一个基础仿真系统的设计文档，并沿三条实现路线之一做出最小实现（§4）
11. 工具栈衔接与收束：LangGraph 智能体如何进入个人 AI4S 工具栈——与 opencode / dsh 双 harness、Mesa-LLM 的分工：何时用现成 harness、何时自己造图
12. 布置 AI 工具作业：`我做社科研究中用到的AI工具-作业.md`（详见课后作业）；`github-lab.md` 课后完成（约 40 分钟）——建好阶段成果二的起点仓库 `individual-project-*`

## 交付物

- **科研智能体设计方案 + 运行记录**（LangGraph 图定义 + 状态字段、节点、条件边与失败兜底的设计说明 + 运行输出；可由完成 `langgraph-sim-app-lab.md` §4 的设计文档与最小实现承载；课堂实操完成、课后完善）

## 课后自学

- [LangGraph 文档](https://docs.langchain.com/oss/python/langgraph/overview)（StateGraph / tools / multi-agent）
- `github-lab.md` 完整走一遍——建好阶段成果二的起点仓库（约 40 分钟）
- **方法论阅读**：Yao, S. et al. (2022). "ReAct: Synergizing Reasoning and Acting in Language Models." arXiv:2210.03629（`week08/REACT.pdf`；推理-行动交替为何成为智能体执行范式，对照你自己的科研环节想一处「LLM 决策最容易跑偏、需要最强兜底」的位置）
- **工具论文选读**：ter Hoeven, E. et al. (2025). "Mesa 3: Agent-based modeling with Python in 2025." *Journal of Open Source Software*, 10(107), 7668（[PDF 直链](https://www.theoj.org/joss-papers/joss.07668/10.21105.joss.07668.pdf)；末节仿真案例所用引擎的官方论文——重点读设计动机与 AgentSet 调度模型，为 `langgraph-sim-app-lab.md` §4 设计你自己的仿真系统打底）

## 课后作业

整理「我做社科研究中用到的AI工具」清单——你设计的工具 + 他人开发的工具——逐个介绍（下载地址 / 使用方法 / 经验总结），导出 PDF 上传超星作业系统：提交开放 **2026年12月30日 16:00**，截止 **2027年1月5日（周二）20:00**；下周三（12月30日）课堂邀请 10 名左右同学分享，每人 10–15 分钟，重点演示新发现或自研的工具。详细要求见 [`我做社科研究中用到的AI工具-作业.md`](./我做社科研究中用到的AI工具-作业.md)。这次盘点正是 W9 工具栈整合与公开（阶段成果二）的起点。

## 参考资料

- 论文：Yao, S. et al. (2022). "ReAct: Synergizing Reasoning and Acting in Language Models." arXiv:2210.03629（`week08/REACT.pdf`）
- 工具：[LangGraph 文档](https://docs.langchain.com/oss/python/langgraph/overview)
- Streamlit（末节仿真案例 UI 层）：[官网](https://streamlit.io/)、[文档](https://docs.streamlit.io)（`st.session_state` / `st.components.v1.html` / AppTest 测试，入门见 `langgraph-sim-app-lab.md` §1）
- Mesa（末节仿真案例用，案例锁 `mesa>=3.0,<4`）：[文档·3.x 稳定版](https://mesa.readthedocs.io/stable/)、[3.x 迁移指南](https://mesa.readthedocs.io/stable/migration_guide.html)、[示例模型库](https://mesa.readthedocs.io/stable/examples.html)、[入门教程](https://mesa.readthedocs.io/stable/getting_started.html)；官方论文引用：ter Hoeven et al. (2025). "Mesa 3: Agent-based modeling with Python in 2025." *JOSS*, 10(107), 7668
