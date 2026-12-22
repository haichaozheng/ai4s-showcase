# Week 07 教学计划

## 本周主题

AI 研究工具栈专题——DeepSeek Harness（dsh）：从使用者到提供者

> Phase 3: Implementation 第2周。本周聚焦第二个编程智能体 harness——DeepSeek Harness（dsh），与 opencode 形成双 harness 对比；主线是插件生态的三种角色递进：**使用者**（GUI 会话与 Trajectory 审计）→ **消费者**（安装第三方插件）→ **提供者**（亲手写插件）。提供者角色的落点是**两个**迷你社会仿真插件——host 工具 dsh-segregation（学生写的工具被模型在会话中调用）与 Client-UI 交互工作台 dsh-schelling-ui（浏览器里调参探索），"同一模型的两套实现"；本周主实验是开发轨（`dsh-plug-dev-lab.md`）：两个插件都由学生指挥 agent 从零开发；学生不能完成开发时改走运行轨（`dsh-plug-schelling-run-lab.md`）：安装教师预制的两个插件（课程平台压缩包 `dsh-segregation-demo.zip`），同样跑通 E1–E5——两条路线在同一实验路线上收束，差别只在工作台是自制还是教师预制。学生亲眼看着居住隔离从局部规则中"涌现"——AI 工具栈如何延伸进社会仿真，本周先走通这一步。质量控制（可复现性、收敛截断、供应链红线）嵌入各步验证。本周不单独教经济学建模，理论抽象体现在模型的规则与交互设计中。

## 学习目标

- 能说明双 harness 对比的意义：harness 是**可替换的类别而非单一产品**（dsh 的 model-agnostic 与"一切皆插件"——模型、工具、界面、agent loop 都是可热替换的插件）
- 能用 dsh 完成首个任务，并用 **Trajectory 视图**逐步检视开发过程中的模型响应、工具调用、token 用量与耗时——"每一次 LLM 调用可审计"的现成教具
- 能通过独裁者游戏 A/B 对比（单会话连玩 30 次 vs 30 次独立 API 调用），说出 LLM 硅样本对独立性、协议留痕与 persona 控制的要求（呼应 m4-4b）
- 能解释 profile = 插件树的命名配置，说出 `dsh plugin add` 四步暗箱与"装了 ≠ 挂上"的分界
- 能说出 dsh 插件三件套（`package.json` manifest / `cordis.patch.yml` / `index.js`）各自向 dsh 声明了什么
- 会用 `ctx.tools.register` 给模型注册工具（含 dsh 0.3.0rc2 必填的 `output: { schema, render }`），会用 link 模式安装自制插件并验证"装了 = 挂上了"
- 能让 agent 在 GUI 会话里调用自己注册的工具，理解种子随机（同 seed 可复现）与收敛截断（maxSteps，如实报告"未收敛"）两个仿真工程要点
- 能用自然语言向 agent 描述需求、创建并回读一个最小插件（dsh-mini-hello 案例，"描述需求 → 验收产出"），并自己开发第二个插件（dsh-schelling-ui Client-UI 工作台）：指挥 agent 按功能规格实现交互工作台，沿 E1–E5 分级实验路线做参数探索与交叉对照
- 能解释"同一模型的两套实现"：为什么两边定性结论应当一致、逐字一致为什么不承诺、差异可能来自哪里
- （替代路线 · run-lab）能独立完成教师预制两个插件的安装（解压 → 本地路径 add → 重启 → 三个验证点），跑通 E1–E5，并解释"细步 / 全体一轮"两种步数口径与交叉对照前对齐口径的必要性
- 能识别自制插件与第一方插件的同等权限带来的供应链问题，说出安全红线

## 教学步骤（3节课）

**第1节 · 认识 dsh：使用者（`dsh-intro-lab.md`）（45 分钟）**

1. 双 harness 对比：引入 dsh——安装统一走 Python SDK 路线（`pip install deepseek-harness-sdk`，自带运行时与 Web GUI，无需 Node.js）；核心主张"一切皆插件"、model-agnostic；与 opencode 对比——harness 是可替换的类别；纪律：developer preview，锁版本 + 隔离 DSH_HOME + 一次性工作区
2. dsh 首个任务：独裁者游戏（GUI 主线）：A——让 dsh 在单会话里"连玩 30 次"独裁者游戏，抄录 30 个数字；批判——单会话采样为什么 ≠ 30 个独立被试（独立性/协议/persona，呼应 m4-4b 硅样本的"同质化→伪低方差"）；B——让 dsh 写程序走 DeepSeek API（`DEEPSEEK_API_KEY` + `https://api.deepseek.com/v1` + `deepseek-v4-flash`）做 30 次完全独立的 API 调用并统计分布；A/B 分布对比上白板；触发审批时 GUI 当场弹问
3. Trajectory 审计走查：走查对象是步骤 B 会话（写文件 + 执行 + 30 次独立 API 调用，工具轨迹最丰富）；课上完成 6 项清单中的第 2、4、6 项（工具调用/最贵 token 步骤/可疑步骤），JSONL 统计与其余项课后完成计入交付物——审计的核心动作不是看它做完了没有，而是看它为什么这样做；时间富余时探索"对话式自审"：新建会话让 dsh 自己读日志代答清单，再拿它的自述与日志交叉核对——自审不是证据，审计 AI 输出时审计者没有豁免权
4. SDK 脚本路线预告：可复现、可批量重跑、可编程统计的任务走 SDK 脚本路线（`dsh-task1.py`，16 行 Python，任务：读取游戏结果 JSON 产出统计摘要）；`sdk-minimal` profile 与一次性工作区纪律

> **开课前实测（教师）**：① 用步骤 A 的 prompt 在 dsh 实测能否稳定产出 30 个数字（dsh 是 agent harness，可能不按纯对话回应——若不稳定，准备"扮演被试、只回答数字、不要使用工具"的改写版）；② 测 DeepSeek API 连通性与模型名 `deepseek-v4-flash`；③ 跑一遍 `dictator-game-reference.py` 确认 B 步参考实现可用。

**第2节 · 安装插件：消费者（`dsh-plugin-install-lab.md`）（45 分钟）**

5. profile 机制：插件树的命名配置、profile 与 home 的分界、自己动手检查 profile（`--dump-config` 看插件树层结构）；四层合成顺序与"装了 ≠ 挂上"的分水岭
6. 安装与试用第三方插件：dsh-cite 实操演示（`dsh plugin add` 四步暗箱、"装了 ≠ 挂上"的三个观察点）；dsh-ai4scholar 当堂练习——三步核实 → 安装 → 三证据点 → 免费通道搜一次走完整流程；插件发现渠道与装前核实工作流（含编造包反例）
7. 机制小结与安全红线：插件权限模型、供应链风险、git 安装 `allowBuilds` 授权、统一清理清单

**第3节 · 写插件：提供者（`dsh-plug-dev-lab.md`，主实验）（45 分钟）**

8. 三件套与最小插件案例：manifest / 补丁层 / 代码本体各自声明什么；第3节 dsh-mini-hello 案例——只给提示词、让 agent 现场生成插件（不给代码、每次都不一样），问"创建了什么文件"、逐文件回显对照三件套表格——体验"描述需求 → 验收产出"；`ctx.tools.register` 与 `output: { schema, render }` 硬约束（漏了会报 `must declare output`、条目激活失败——报错也是信息）
9. 迷你动态谢林模拟器实操：指挥 agent 落盘三件套 → link 模式安装自制插件 → 三个观察点验证"装了 = 挂上了" → 让 agent 调用 `run_schelling` 工具——看隔离如何从"不满意就搬"的局部规则中涌现，体会"温和的个体偏好足以产生强烈的群体隔离"（谢林 1971）
10. 工作台开发与实验路线：第五步——自己开发第二个插件（dsh-schelling-ui 工作台）：功能规格课程锁定、最小可挂载骨架保证"装得上"，课后指挥 agent 逐项实现并通过验收清单；第六步 E1–E5 分级实验；第七步学生练习——把每步改成只允许 1 个不满意者做选择（同步更新 → 序贯更新，教师实测：金标准案例 3 步收敛 vs 31 步收敛，定性结论不变）；机制小结：种子随机 = 可审计底线、收敛截断 = 工程必需、同一模型的两套实现；下周进入仿真专题深化

> **替代路线（run-lab）**：不能完成开发轨的学生改走 `dsh-plug-schelling-run-lab.md`——安装教师预制的两个插件（课程平台压缩包 `dsh-segregation-demo.zip`：解压 → 本地路径 add → 重启 → 三个验证点），同样跑通 E1–E5（文档附教师实测数值供对照），提交 E1–E5 实验记录表 + 三个反思问句。两条路线在 E1–E5 收束，差别只在工作台是自制还是教师预制。

## 交付物

- **dsh 使用记录**（评分锚点，对应 milestones §3.2）：版本号（`pip show` 输出）+ Trajectory 留痕摘要（步骤 B 会话的 turns、steps、模型时间、工具时间、token 用量）+ 独裁者游戏 A/B 对比（步骤 A 的 30 个数字 + 对比观察）+ 批判一段话（单会话连玩 ≠ 独立被试）+ 一个"可疑步骤"说明 + 一句话解释 dsh 为何敢承诺插件热替换（Cordis 的两个机制）
- **插件安装与自查记录**：dsh-cite 安装验证的三个观察点 + dsh-ai4scholar"三步核实 → 安装 → 三证据点 → 免费通道搜一次"完整流程 + 插件发现自查工作流跑通一次
- **自制两个插件与实验记录（主实验 · 开发轨）**：① dsh-segregation——三件套源码 + 验证输出（插件树新层、启动打印、agent 调用工具的完整返回文本）；② dsh-schelling-ui 工作台——验收清单通过 + E1–E5 实验记录（至少 E1 基线、一次参数探索、E5 交叉对照）+ 第七步学生练习（每步只允许 1 人）的运行对照
- **安装与实验记录（替代路线 · 运行轨）**：两个插件安装的三个验证点 + E1–E5 实验记录表（对照教师实测数值）+ 三个反思问句

## 课后自学

- **模型阅读**：Schelling, T. C. (1971). "Dynamic models of segregation." *Journal of Mathematical Sociology*, 1(2), 143–186. DOI: 10.1080/0022250X.1971.9989794（Zotero 库已收录，按标题检索即可；锚点：dev-lab 谢林模拟器的原始文献——E1–E3 观察到的"温和的个体偏好 → 强烈的群体隔离"结论与"tipping"分析均出自此文，读摘要与临界点部分）
- **方法论阅读**：Lazer, D. et al. (2020). "Computational social science: Obstacles and opportunities." *Science*, 369(6507), 1060-1062（锚点：数据质量、伦理、可复现性——本周的种子随机与 Trajectory 审计正是可复现性纪律的两次落地）

## 参考资料

- 理念：harness 与插件生态——[DeepSeek Harness](https://github.com/deepseek-ai/deepseek-harness)、[dsh 文档](https://deepseek-harness.github.io/deepseek-harness/)
- 模型：Schelling, T. (1971). "Dynamic models of segregation." *Journal of Mathematical Sociology*, 1(2), 143-186（dev-lab 谢林模拟器的原始文献）
- 本周实验文档：`dsh-intro-lab.md`（第1节）、`dsh-plugin-install-lab.md`（第2节）、`dsh-plug-dev-lab.md`（第3节 · 主实验）、`dsh-plug-schelling-run-lab.md`（第3节 · 替代路线）；运行轨分发压缩包 `dsh-segregation-demo.zip`（课程平台）