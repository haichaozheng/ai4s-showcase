# Week 07 · dsh 插件开发实验：亲手写一个社会仿真工具插件（dsh-plug-dev-lab）

> 本文档是插件实验的**开发篇（提供者篇）**：在 `dsh-plugin-install-lab.md` 里你是插件的**消费者**（把第三方插件 dsh-cite 装进 `web` profile），这一份你当一次**提供者**——指挥 dsh web 会话里的 agent 创建迷你社会仿真工具插件 dsh-segregation（谢林隔离动态模拟器），给模型注册一个工具，并让 agent 在 GUI 会话里调用它。**全部实验都在** `web`**（GUI）profile 上进行**。

## 实验目标

- 能说出 dsh 插件三件套（`package.json` manifest / `cordis.patch.yml` / `index.js`）各自向 dsh 声明了什么
- 能说出 dsh 两类插件（host 工具 / Client-UI）各跑在哪、服务谁，以及本实验两个插件的分工与关系
- 能在 dsh web 的模型下拉菜单里切到 Creator 模式（创造模式），指挥 agent 生成最小插件，并逐语句读懂生成的 `index.js` 与 dsh 的关系
- 能在 dsh web 会话里指挥 agent 完成插件的创建、安装、调用与卸载全流程，并对落盘结果做验收
- 能看懂 `ctx.tools.register` 给模型注册工具的写法，含 dsh 0.3.0rc2 必填的 `output: { schema, render }` 声明
- 会用本地路径安装插件（link 模式）并验证"装了 = 挂上了"的三个观察点
- 能让 agent 在 GUI 会话里调用你注册的工具
- 能自己开发第二个插件（dsh-schelling-ui 工作台）：指挥 agent 按功能规格实现可交互工作台，做参数探索、与 host 工具交叉对照
- 能解释"同一模型的两套实现"：为什么两边定性结论应当一致、逐字一致为什么不承诺、差异可能来自哪里
- 能理解谢林模型的动态演化：不满意的 agent 逐步搬迁，居住隔离如何从交互规则中"涌现"——没有人下达过隔离的命令
- 能理解仿真的两个工程要点：种子随机（同 seed 结果可复现）与收敛截断（maxSteps，如实报告"未收敛"）

## 前置（三条）

1. 已读 `dsh-plugin-install-lab.md` 第1节（profile 机制）与第2节；**自己机器**上已装好 deepseek-harness（venv 里的 `dsh` 可用），并约定 `$env:DSH_HOME="C:\dsh-work\dsh-home-w7"`——每人机器不同、路径同名即可，本文档所有命令原样可用
2. 知道 dsh web 会话里的 agent 能替你写文件、跑命令——本实验的"动手"由它完成，你负责指令、验收与理解（VS Code / Cursor 可选，用于浏览与核对文件；为什么 UTF-8 无 BOM 这么重要，见本文档末尾的坑）
3. 课程仓库已在本地，知道 `ai4s/weeks/week07/` 的位置——仓库里另有课程版工作台 `dsh-schelling-ui` 与其测试脚本，仅供第七步"进阶阅读"对照（本实验不安装）

---

## 第1节 · dsh 插件是什么：本质与构成

**本质一句话**：dsh 插件就是一个**向 dsh 声明自己的包**——manifest 声明"我是谁、我声明什么"，补丁层声明"启动时把我挂到插件树的哪个位置"，代码本体是真正跑起来的东西。dsh 每次启动都按清单顺序把各包的补丁层合成一棵插件树，插件在这棵树上被挂载、激活。你在 `dsh-plugin-install-lab.md` 里当的是消费者（把第三方插件装进 profile），这份文档你换到提供者身份：亲手造一个。

**构成：三件套**（官方教程结构；本实验的 host 插件①就是这三件；Client-UI 工作台②是三件套的双面变体——四个文件，见第五步）：

| 文件 | 角色 | 向 dsh 声明什么 |
|---|---|---|
| `package.json` | manifest，身份声明书 | 包名/版本/入口；`dsh.bundle.patch` 指向补丁文件——**"装了能挂上"的通行证** |
| `cordis.patch.yml` | 补丁层，挂载图纸 | 启动时往插件树插入哪些条目（语法与 profile 的补丁文件完全一样） |
| `index.js` | 代码本体 | 启动时被调用的 `apply(ctx)`——在这里向 dsh 贡献服务（如给模型注册工具） |

**两类插件**——这是本实验要做两个插件的原因（第4节展开）：

| 类型 | 跑在哪 | 服务谁 | 怎么声明 | 本实验对应 |
|---|---|---|---|---|
| **host 插件** | dsh 服务器进程 | 模型 | `ctx.tools.register` 等注入服务 | ① dsh-segregation（你开发） |
| **Client-UI 插件** | 浏览器 | 人 | `package.json` 的 `dsh.client` 声明浏览器 bundle | ② dsh-schelling-ui（你开发） |

其中 host 插件那行的 `ctx.tools.register`，是插件把工具递给模型的入口：在 `apply(ctx)` 里注册之后，聊天里的模型才看得见、调得动它——插件的能力由此接进 deepseek harness（第3节与第一步会拆开讲）。

## 第2节 · 谢林隔离模型：从 1971 年的论文到本实验

**模型**：一个居住网格上，两类 agent（本实验记作 `"A"`、`"B"`）与空格共存。每个 agent 只看自己的四邻域（上下左右，von Neumann 邻域）：邻居里同类比例低于容忍阈值（tolerance）就算"不满意"；不满意者逐个搬到一个"搬后会满意"的空格，直到全员满意（收敛）或达到步数上限 maxSteps 截断。这就是要实现的全部规则——简单到一页纸讲完，却足以让"隔离"自己长出来。工具（`run_schelling`）返回初始/终局网格快照、逐步轨迹与解读。

**论文**：Thomas C. Schelling, "Dynamic Models of Segregation", *Journal of Mathematical Sociology*, 1971, 1(2): 143–186。哈佛时期货的研究，RAND 资助（1969 年先以报告 RM-6014-RC 发行），被引约 5000 次。核心结论摘要里说得比多数教科书都狠：

> "The systemic effects are found to be overwhelming: there is no simple correspondence of individual incentive to collective results. Exaggerated separation and patterning result from the dynamics of movement."
> （系统性效果是压倒性的：个体激励与集体结果之间没有简单的对应。夸大的分离与格局由迁移动力学产生。）

两点特别值得社科博士生注意：其一，论文的分析"足够抽象"——A/B 二分可以代入任何可识别的二分（种族、收入、语言、师生……），模型结构不变；其二，论文还给出"邻居临界点"（tipping）分析，tipping 概念由此进入城市隔离研究并被反复引用。

**其人**：Thomas C. Schelling（1921–2016）。经济学家，加州大学伯克利分校本科、哈佛 PhD；曾服务马歇尔计划与杜鲁门白宫，是 RAND 顾问；1958 年加入哈佛经济系任教，参与创建哈佛肯尼迪政府学院（"创始国父"之一）；1990 年转任马里兰大学，执教至退休。2005 年获诺贝尔经济学奖（与 Robert Aumann 共享，授奖词 "for having enhanced our understanding of conflict and cooperation through game-theory analysis"——因通过博弈论分析增进了我们对冲突与合作的理解）。他的《冲突的战略》（*The Strategy of Conflict*, 1960）在核军备竞赛背景下把博弈论写成社会科学的全书框架，留下"承诺的力量""主动自断退路反而增强谈判地位"等反直觉洞察；《微观动机与宏观行为》（*Micromotives and Micromobility*, 1978）把"从个体微观动机推演宏观社会格局"做成一贯方法。1971 年这篇论文被普遍视为社会科学中基于主体的建模（agent-based modeling, ABM）的最早雏形——比"ABM"这个词出现早了几十年。他以"朴素而优雅的英语"说理、拒绝数学堆砌著称。

**为什么选它做课程实验**：它是社会仿真最经典的微型模型，一次实验给你三样东西——

1. **涌现**：从混居布局起步，几步之后 A/B 各自成片——没有人下达过"隔离"的命令，隔离是"不满意就搬"这条局部规则的群体后果
2. **谢林的核心结论**：容忍阈值很温和（比如 0.4：邻居里四成同类就满意）时，强烈的隔离依然会涌现——个体温和偏好 ≠ 群体温和结果
3. **可复现性**：固定随机种子，两次运行同一次仿真逐字节一致——这是仿真结果可审计的底线

这三样正对应社会仿真研究的三个基本功：机制设计、结论解读、结果审计。

## 第3节 · 最小插件案例：一个能跑的完整插件

动手之前，先做出一个**最小的完整插件**。这一次不给代码，只给提示词——在 dsh web 聊天界面打开**模型下拉菜单**、选中**创造模式（Creator 模式）**，再把下面这段指令贴进会话，让 agent 替你创建。Creator 是 dsh 四种 agent 模式（Standard/Code/Minimal/Creator）之一、面向插件创建场景——第七步「创建你的插件」入口就是它的入口。它与谢林模型无关，只为让你把插件的完整样子看个清楚：第1节的三件套表格在这里逐一兑现，生成的 `index.js` 每个语句与 dsh 的关系则在下文「读懂生成的 index.js」小节逐条讲清。

插件落在本实验的工作目录 `C:\dsh-work\dsh-segregation-demo\` 下（后面第一~四步的 ①、第五步的 ② 都落在它的子目录里）：

> 帮我做一个最小的 dsh 插件，功能是在聊天里跟指定的人打招呼：用三件套结构创建在 `C:\dsh-work\dsh-segregation-demo\dsh-mini-hello\` 目录下。插件要注册一个叫 `say_hello` 的工具——它有一个 `name` 参数（要打招呼的人的名字），调用时传入，它返回一句对这个人的友好问候（比如「你好，张三！」）。做好之后，我在 dsh web 聊天里说「跟张三打个招呼」，agent 应该能认出「张三」是要打招呼的人、调 `say_hello` 把问候回给我。创建完把做出来的文件给我看看。

agent 会现场生成插件。注意：**agent 生成的代码每次都不一样**——这没关系，这一步你要拿到的不是“那段代码”，而是“那个结构”。下文「读懂生成的 index.js」小节给了教师机器上 Creator 模式实际生成的一个样例，供你对照着读。

### 做完之后，做三件事

**一、问它创建了什么文件。** 在会话里发：

> 你刚才创建了哪些文件？把所有路径列给我。

对照第1节的三件套表格核对——一个最小完整插件应当正好三个文件，不多不少。

**二、让 agent 逐文件回显，你自己跟着读。** 发：

> 把每个文件的完整内容显示给我，并各用一句话说明它向 dsh 声明了什么。

跟着读，核对三处（对应第1节表格的三行）：

- `package.json`：找得到 `"dsh": { "bundle": ... }` 声明——“装了能挂上”的通行证
- `cordis.patch.yml`：往插件树插入了哪个条目——id 是什么、指向哪个包
- `index.js`：`export const name` / `export const inject` / `export function apply(ctx)` 三要素；apply 里 `ctx.tools.register` 怎么写的——`parameters` 是给模型看的 JSON Schema（模型靠它决定怎么传参），`output: { schema, render }` 是 dsh 0.3.0rc2 的必填项。每个语句与 dsh 的关系，见下文「读懂生成的 index.js」小节

**三、装上它，跑一把。** 与第二步同一条命令，先在迷你插件上走一遍完整流程：

1. 在会话里发：
   > 请执行 `dsh plugin --profile web add C:\dsh-work\dsh-segregation-demo\dsh-mini-hello`，把命令输出原样给我。
2. **你自己在终端重启** `dsh web`（插件树在进程启动时合成，无热重载——第二步的重启警告）。重启后先问 agent“你写的加载日志是哪一行”，再对照启动日志，确认插件真的被加载。
3. 在聊天里说“**跟张三打个招呼**”——agent 应当调用 `say_hello`，你在回复里看到一句问候。这就是“能跑”：模型看见工具 → 调用 → `execute` 返回数据 → `output.render` 渲染成文本。

跑不通（日志没有、工具调不动）就把现象发回给 agent，让它对照上面三处核对修正——这本身就是一次“指挥 agent 调试”的练习。玩完按第八步让 agent remove 掉，不要留在 profile 里。

### 读懂生成的 index.js：每个语句与 dsh 的关系

三件套核对完、也装上跑通了，现在回头把代码读懂。下面是**教师机器上 Creator 模式实际生成的** dsh-mini-hello 的 `index.js`（三件套完整落盘在 `C:\dsh-work\dsh-segregation-demo\dsh-mini-hello\`；`package.json` 与 `cordis.patch.yml` 对应第1节表格的前两行，不在此重复）：你生成的细节可以不同，但结构与 dsh 契约应当与它一致——你也可以生成出一模一样的。

```js
/**
 * dsh-mini-hello
 *
 * 注册 say_hello 工具：用户要求跟某人打招呼时，模型把对方名字传给 name，
 * 工具返回一句友好的问候。
 */

import z from '@deepseek-ai/schemastery';

export const name = 'dsh-mini-hello';
export const inject = ['tools'];

export const Config = z.object({
  template: z.string().default('你好，{name}！'),
});

function createSayHelloTool(template) {
  return {
    name: 'say_hello',
    description:
      '向指定的人打招呼。当用户要求跟某个人打招呼或问好时调用，例如用户说“跟张三打个招呼”。返回一句给这个人的友好问候。',
    parameters: {
      type: 'object',
      properties: {
        name: {
          type: 'string',
          description: '要打招呼的人的名字，例如“张三”。',
        },
      },
      required: ['name'],
    },
    output: {
      schema: {
        type: 'object',
        properties: {
          greeting: { type: 'string' },
        },
        required: ['greeting'],
        additionalProperties: false,
      },
      render: (_args, value) => [{ type: 'text', text: value.greeting }],
    },
    async execute(args) {
      const name = typeof args?.name === 'string' ? args.name.trim() : '';
      if (name === '') {
        throw new Error('name 必须是非空字符串');
      }
      return { greeting: template.replaceAll('{name}', name) };
    },
  };
}

export function apply(ctx, config) {
  const tool = createSayHelloTool(config.template);
  return ctx.effect(() => ctx.tools.register(tool));
}
```

**总关系：基础平台之上的能力扩展。** dsh 的核心主张是"万物皆可插件"——插件加载器、依赖注入（`inject`）、配置管理（schemastery）、工具注册表（`ctx.tools`）、生命周期管理（`ctx.effect`）都是 dsh 提供的基础设施；这个插件本身不实现任何核心功能，它唯一的目的，是向模型暴露一个具体的、可调用的"打招呼"能力。代码与 dsh 的关系是**声明—调用**：index.js 里所有 `export` 都是向 dsh 的声明，dsh 启动时按契约读取、在合适的时机调用 `apply`；你"做"的一切，都通过 dsh 交给你的 `ctx`（服务容器）完成——

```text
你写的（index.js）                        dsh 做的事
──────────────────────────────────────────────────────────
export const name        →  记入插件树节点名、启动日志里的身份
export const inject      →  声明依赖 tools 服务：就绪了才调用 apply
export const Config      →  配置 schema：校验并合并用户配置 → apply 第二参 config
                             （启动时插件树合成到这个条目 → 激活本插件）
export function apply    ←  插件激活时被 dsh 调用（ctx = dsh 注入的服务容器）
  └─ ctx.tools.register  →  把工具交给 dsh 的工具注册表：从此模型的工具列表里有 say_hello
```

一句话：**export 是声明，apply 是被调用，ctx 是接口。** 下面按四块代码逐条讲清每个语句与 dsh 的关系。

**① 插件元数据：身份与依赖**

| 语句 | 与 dsh 的关系 |
|---|---|
| `export const name = 'dsh-mini-hello'` | **三要素之一**：插件的唯一标识——插件树节点与启动日志里的身份 |
| `export const inject = ['tools']` | **三要素之一**：声明依赖 `tools` 服务——dsh 会等工具注册表就绪后才调用 `apply`（官方表述：inject 让 Cordis 等待工具注册表），确保注册时环境已备好。这就是 apply 里能直接用 `ctx.tools` 的原因 |

**② 配置定义：`Config`**

`import z from '@deepseek-ai/schemastery'` 引入的是 dsh 用来描述 schema 的库；`export const Config = z.object({ template: ... })` 声明插件的可配置项：`template`（字符串，默认 `你好，{name}！`）。dsh 按这个 schema 校验、合并用户配置，作为第二参 `config` 传给 `apply`——`createSayHelloTool(config.template)` 用的模板就是从这来的；用户不配置时就用默认值。

**③ 核心逻辑：`createSayHelloTool` 组装出模型可调用的工具**

先定位：这个函数是**普通工厂函数、不是 dsh 契约**——它只负责把工具对象组装出来交给 `register`。真正面向 dsh 与模型的是返回对象里的各字段：

| 字段 | 给谁看 | 与 dsh 的关系 |
|---|---|---|
| `name: 'say_hello'` | 模型 | 工具的身份——模型调用它时用的名字 |
| `description` | 模型 | **何时**调用——用户说「跟张三打个招呼」时，模型据此认出该调 say_hello |
| `parameters` | 模型 | **怎么传参**——参数的 JSON Schema（参数名 `name`、类型 string、必填 `['name']`）；直接注册这种写法，参数校验由你在 execute 里自己负责（本代码正是：name 非空才放行，否则抛错） |
| `output.schema` | dsh | **dsh 0.3.0rc2 必填**：返回值的"契约"——dsh 按它校验 execute 的返回值，不符即按工具错误处理（本例必须返回 `{ greeting }`，`additionalProperties: false` 不许夹带多余字段） |
| `output.render` | dsh | **dsh 0.3.0rc2 必填**：dsh 拿着 execute 的返回值调用它，由你决定把它渲染成模型可读的内容块 `[{ type: 'text', ... }]` |
| `execute(args)` | dsh 调用 | 真正的逻辑：模型调用工具时 dsh 调它，接参数 → 返回数据对象；抛错即成为工具错误结果 |

**④ 生命周期管理：`apply` 与自动清理**

`export function apply(ctx, config)` 是**三要素之三**：插件激活时被 dsh 调用——`ctx` 是 dsh 注入的服务容器（`ctx.tools` 来自 inject 声明），`config` 是按 Config schema 合并好的配置。核心动作一行：`ctx.tools.register(tool)` 把工具交给 dsh 的中央工具注册表，使其对模型可见。用 `ctx.effect` 包裹并从 apply 返回，是把生命周期绑定显式化：经 ctx 的注册都是生命周期 effect——**插件被卸载（移除/热重载）时，dsh 自动回收注册**，工具随插件一起从注册表移除，不留残余。

**一次调用长什么样**：从「跟张三打个招呼」到「你好，张三！」的完整管线——每一步都对应代码里的一个具体字段：

```text
用户：「跟张三打个招呼」
  │
  ▼
[模型] 看见工具列表：say_hello + description + parameters
  │    （dsh 自动把这三个字段写进系统提示；execute/output 不给模型看）
  │    模型靠 description 判断「该不该调」、靠 parameters（JSON Schema）判断「怎么传参」
  │    模型组出参数：{ name: '张三' }
  ▼
dsh 调用你的 execute(args)
  │    你的逻辑：校验 name 非空 → 模板里替换 {name}
  │    返回 { greeting: '你好，张三！' }   ← 必须符合 output.schema 的形状，否则按工具错误处理
  ▼
dsh 调用你的 output.render(_args, value)
  │    你把数据渲染成模型可读的内容块：[{ type: 'text', text: ... }]
  ▼
[模型] 看到「你好，张三！」→ 组织成给用户的回复
```

注意分工：**模型只看见 `name` / `description` / `parameters`**（dsh 组装请求时按白名单过滤，`execute` / `output` 从不进入模型请求）——模型决定"调不调、怎么传参"，你的代码决定"调用后发生什么、模型看到什么"。

**不变的骨架**：不管 agent 怎么生成，细节可以变，但三要素（`name` / `inject` / `apply`）与 `ctx.tools.register` 的必填字段（尤其 `output: { schema, render }`）不会变——这就是你要拿到的"结构"。对照第一步的 dsh-segregation 代码：三要素与 register 形状完全同形，只是工具名与 execute 的逻辑不同。再配合下面的「启动时序」看：那里讲"什么按什么顺序发生"，这里讲"哪个语句负责什么"。

### 启动时序（把三个文件串起来）

dsh 启动 → 读 `package.json`（找到补丁文件）→ 补丁层合成进插件树（插入一个条目）→ 调用 `apply(ctx, config)` → 注册 `say_hello` 工具 → 此后模型就能在聊天里调用它（“跟张三打个招呼”）→ `execute` 返回数据对象 → `output.render` 把它渲染成文本给模型看。

**与真插件对照**：第一~四步你要做的 dsh-segregation，三件套结构、`apply(ctx)` 形态与这里完全一样——区别只在工具名从 `say_hello` 换成 `run_schelling`、`execute` 从“返回一句问候”换成“跑一场仿真”、代码本体从几行长到 200 多行。三要素（`name` / `inject` / `apply`）与 `ctx.tools.register` 的必填字段（含 `output: { schema, render }`）在第一步的 dsh-segregation 代码里完全同形——先把这份短的读懂，再去那份长的里找同样的语句，互相印证。先读懂结构、跑通一遍，长的只是“把细节填满”。

## 第4节 · 本实验的两个插件：分工与关系

本实验你要指挥 agent 开发**两个插件**（对应第1节的两类插件）：

| | ① dsh-segregation | ② dsh-schelling-ui |
|---|---|---|
| 类型 | host 工具插件 | Client-UI 插件 |
| 怎么开发 | **你**：指挥 agent 写三件套并落盘（第一~四步） | **你**：指挥 agent 按功能规格开发工作台（第五步） |
| 跑在哪 | dsh 服务器进程 | 浏览器 |
| 服务谁 | **模型**：注册 `run_schelling` 工具，agent 在聊天里调用 | **人**：可调参、可点击的交互工作台 |
| 定位 | **审计工具**：任意网格（≤40×40）、固定种子、JSON 输入输出、结构化结果 | **探索工作台**：大网格、参数丰富、看涌现 |

**为什么是两个，而不是一个**：两类插件跑在不同位置、服务不同对象，而学习这个模型恰好需要两种视角——模型需要一双"手"（工具：传 JSON 网格、拿结构化结果、做审计复核），人需要一双"眼睛和滑块"（工作台：拖阈值、调密度、看数千个个体自发成片）。

**两者的关系：同一模型的两套实现**。它们实现的是第2节同一套谢林规则，但彼此独立：① 带种子、接受任意 JSON 网格、返回结构化结果，供审计复核；② 按密度随机初始化、参数丰富，供直觉探索。这个关系决定第六步实验的方法论——

- **定性结论应当一致**：小网格（≤40×40）上同参数各跑一次，两边都应涌现隔离、都应收敛——对不上就是有一边有 bug
- **逐字一致不承诺**：两套实现的 rng 用法、搬迁顺序、初始网格生成方式可能不同，轨迹不必逐步相同——差异本身就是讨论素材
- 课程仓库另有 ② 的一个**工程级参考实现**：host CORE 同构移植 + port-test 18 项断言，把"同 seed 同轨迹"锁定到逐字互证（见第七步"进阶阅读"）。本实验不要求做到，但它展示了"两套实现"能被锁定到什么程度

**分工一句话**：**GUI 负责快速探索与直觉，agent 工具负责审计与任意网格。**

## 第一步 · 创建三件套

在 `C:\dsh-work\dsh-segregation-demo\dsh-segregation\` 下创建三个文件。你不需要亲手敲代码——把下面三段**已验证的正源代码**贴进 dsh web 会话，让 agent 原样落盘。先发这段指令：

> 请在 `C:\dsh-work\dsh-segregation-demo\dsh-segregation\` 目录下创建三个文件：`package.json`、`cordis.patch.yml`、`index.js`。内容以我接下来贴给你的代码为准，**一字不改、原样写入**，保存为 UTF-8 无 BOM。三个文件都写完后，把每个文件的完整内容回显给我核对。

然后按顺序贴入三段代码（每段前面注明"这是 xxx 的内容"）：

`package.json`——manifest 声明 `dsh.bundle`，这是"装了能挂上"的通行证：

```json
{
  "name": "dsh-segregation",
  "version": "0.1.0",
  "type": "module",
  "main": "index.js",
  "files": ["index.js", "cordis.patch.yml"],
  "dsh": { "bundle": { "patch": "./cordis.patch.yml" } }
}
```

`cordis.patch.yml`——这个包贡献的补丁层：往插件树里插入一个条目（语法与 profile 的 `cordis.patch.yml` 完全一样，见 `dsh-plugin-install-lab.md` 第1节）：

```yaml
- insert:
    - id: segregation
      name: dsh-segregation
```

`index.js`——插件代码本体（教师已逐行实测，2026-12-17）：

```js
// dsh-segregation —— 迷你社会仿真工具插件：谢林隔离模型 · 迷你动态模拟器

export const name = 'segregation-plugin'

// cordis 服务注入：apply 里要用 ctx.tools（与 dsh-cite 同款）
export const inject = ['tools']

// ===== 带种子的伪随机数（mulberry32）：同 seed → 演化轨迹完全一致，结果可复现 =====
function mulberry32(seed) {
  let a = seed >>> 0
  return function () {
    a = (a + 0x6d2b79f5) >>> 0
    let t = a
    t = Math.imul(t ^ (t >>> 15), t | 1)
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61)
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296
  }
}

function validateGrid(grid) {
  if (!Array.isArray(grid) || grid.length === 0) throw new Error('grid 必须是非空二维数组')
  const rows = grid.length
  const cols = grid[0].length
  if (rows > 40 || cols > 40) throw new Error('网格最大 40×40')
  for (const row of grid) {
    if (!Array.isArray(row) || row.length !== cols) throw new Error('grid 各行长度必须一致')
    for (const cell of row) {
      if (cell !== 'A' && cell !== 'B' && cell !== '.') throw new Error(`格子只能取 "A"、"B"、"."，发现：${cell}`)
    }
  }
  return { rows, cols }
}

// von Neumann 四邻域同类比例；返回 null 表示孤立（无同类异类邻居）
function sameRatioAt(grid, r, c, rows, cols) {
  const cell = grid[r][c]
  let same = 0
  let total = 0
  for (const [dr, dc] of [[-1, 0], [1, 0], [0, 1], [0, -1]]) {
    const nr = r + dr
    const nc = c + dc
    if (nr < 0 || nr >= rows || nc < 0 || nc >= cols) continue
    const nb = grid[nr][nc]
    if (nb === '.') continue
    total++
    if (nb === cell) same++
  }
  return total === 0 ? null : same / total
}

// ===== 单帧指标：谢林规则的"体检报告"，纯函数、可独立单测 =====
// grid：二维数组，每格取 "A" / "B" / "."（空）；tolerance：容忍阈值 0–1
export function segregationIndex(grid, tolerance = 0.3) {
  const { rows, cols } = validateGrid(grid)
  let occupied = 0
  let isolated = 0
  let happy = 0
  let ratioSum = 0
  let ratioCount = 0
  for (let r = 0; r < rows; r++) {
    for (let c = 0; c < cols; c++) {
      const cell = grid[r][c]
      if (cell === '.') continue
      occupied++
      const ratio = sameRatioAt(grid, r, c, rows, cols)
      if (ratio === null) {
        isolated++
        happy++ // 孤立无邻居：没有搬迁理由，计为满意
        continue
      }
      ratioSum += ratio
      ratioCount++
      if (ratio >= tolerance) happy++
    }
  }
  return {
    rows,
    cols,
    occupied,
    isolated,
    happy,
    unhappy: occupied - happy,
    avgRatio: ratioCount > 0 ? ratioSum / ratioCount : null,
  }
}

// ===== 单步演化：不满意者按种子随机序，逐个搬到"搬后会满意"的随机空格 =====
export function step(grid, tolerance, rng) {
  const { rows, cols } = validateGrid(grid)
  const g = grid.map((row) => row.slice())
  const unhappy = []
  for (let r = 0; r < rows; r++) {
    for (let c = 0; c < cols; c++) {
      if (g[r][c] === '.') continue
      const ratio = sameRatioAt(g, r, c, rows, cols)
      if (ratio !== null && ratio < tolerance) unhappy.push([r, c])
    }
  }
  for (let i = unhappy.length - 1; i > 0; i--) {
    // Fisher–Yates 洗牌（种子随机）：决定本步内谁先搬
    const j = Math.floor(rng() * (i + 1))
    ;[unhappy[i], unhappy[j]] = [unhappy[j], unhappy[i]]
  }
  let moved = 0
  for (const [r, c] of unhappy) {
    const agent = g[r][c]
    const candidates = []
    for (let rr = 0; rr < rows; rr++) {
      for (let cc = 0; cc < cols; cc++) {
        if (g[rr][cc] !== '.') continue
        g[rr][cc] = agent // 试探性放入
        const ratio = sameRatioAt(g, rr, cc, rows, cols)
        g[rr][cc] = '.' // 撤回
        if (ratio !== null && ratio >= tolerance) candidates.push([rr, cc])
      }
    }
    if (candidates.length === 0) continue // 无处可去：原地留下
    const [nr, nc] = candidates[Math.floor(rng() * candidates.length)]
    g[r][c] = '.'
    g[nr][nc] = agent
    moved++
  }
  return { grid: g, moved, stats: segregationIndex(g, tolerance) }
}

// ===== 主循环：跑到无人不满意（收敛）或 maxSteps 截断 =====
export function runSchelling(grid, tolerance = 0.3, { maxSteps = 100, seed = 42 } = {}) {
  validateGrid(grid)
  if (typeof tolerance !== 'number' || Number.isNaN(tolerance) || tolerance < 0 || tolerance > 1) {
    throw new Error('tolerance 必须是 0–1 之间的数字')
  }
  if (!Number.isInteger(maxSteps) || maxSteps < 1 || maxSteps > 500) {
    throw new Error('maxSteps 必须是 1–500 的整数')
  }
  if (!Number.isInteger(seed)) throw new Error('seed 必须是整数')
  const rng = mulberry32(seed)
  let g = grid.map((row) => row.slice())
  const trace = [{ step: 0, unhappy: segregationIndex(g, tolerance).unhappy }]
  let steps = 0
  let converged = trace[0].unhappy === 0
  while (!converged && steps < maxSteps) {
    const res = step(g, tolerance, rng)
    g = res.grid
    steps++
    converged = res.stats.unhappy === 0
    trace.push({ step: steps, unhappy: res.stats.unhappy, moved: res.moved })
  }
  return {
    initialGrid: grid.map((row) => row.slice()),
    finalGrid: g,
    converged,
    steps,
    trace,
    finalStats: segregationIndex(g, tolerance),
    tolerance,
    seed,
  }
}

// ===== 插件本体：启动时给模型注册 run_schelling 工具 =====
export function apply(ctx) {
  console.log('[segregation] plugin loaded!') // 你的代码在 dsh 启动时执行的直接证据
  ctx.tools.register({
    name: 'run_schelling',
    description:
      '谢林隔离模型迷你动态模拟器：给定居住网格（"A"/"B"/"."），同类邻居比例低于容忍阈值的不满意 agent 会逐步搬迁到"搬后会满意"的空格，直到全员满意或达到 maxSteps；返回初始/终局网格、逐步轨迹与解读。用于社会仿真教学：观察居住隔离如何涌现。',
    parameters: {
      type: 'object',
      properties: {
        grid: {
          type: 'array',
          description:
            '初始网格：数组的数组，每格为 "A"、"B" 或 "."（空），最大 40×40。例：[["A","B"],["B","A"]]',
          items: { type: 'array', items: { type: 'string', enum: ['A', 'B', '.'] } },
        },
        tolerance: {
          type: 'number',
          description: '谢林容忍阈值（0–1）：同类邻居比例达到该值即"满意"。默认 0.3',
        },
        maxSteps: {
          type: 'number',
          description: '最大演化步数（1–500）。默认 100',
        },
        seed: {
          type: 'number',
          description: '随机种子（整数）：同种子演化轨迹完全一致。默认 42',
        },
      },
      required: ['grid'],
    },
    output: {
      // schema 只要求是对象即可（最简写法，同 dsh-cite 的 cite_health）；渲染交给 render
      schema: { type: 'object', additionalProperties: true },
      render: (_args, value) => {
        const v = value ?? {}
        const fmt = (grid) => (grid ?? []).map((row) => row.join('')).join('\n')
        const f = v.finalStats ?? {}
        const pct =
          f.avgRatio === null || f.avgRatio === undefined
            ? '无（所有 agent 都孤立）'
            : (f.avgRatio * 100).toFixed(1) + '%'
        const tr = v.trace ?? []
        const shown = tr.length > 12 ? [...tr.slice(0, 8), null, ...tr.slice(-3)] : tr
        const traceText = shown.map((t) => (t === null ? '…' : `${t.step}:${t.unhappy}`)).join(' → ')
        const lines = [
          `容忍阈值 ${v.tolerance}，随机种子 ${v.seed}：演化 ${v.steps} 步，${
            v.converged ? '已收敛（全员满意）' : '达到 maxSteps 仍未收敛'
          }`,
          '',
          '初始网格：',
          fmt(v.initialGrid),
          '',
          '终局网格：',
          fmt(v.finalGrid),
          '',
          `终局：平均同类邻居比例 ${pct}；满意 ${f.happy}，不满意 ${f.unhappy}（孤立 ${f.isolated}）`,
          `轨迹（步数:不满意数）：${traceText}`,
          v.verdict,
        ]
        return [{ type: 'text', text: lines.join('\n') }]
      },
    },
    async execute(rawArgs) {
      const args = rawArgs ?? {}
      const result = runSchelling(args.grid, args.tolerance ?? 0.3, {
        maxSteps: args.maxSteps ?? 100,
        seed: args.seed ?? 42,
      })
      return {
        ...result,
        verdict: result.converged
          ? '解读：演化已收敛——没有 agent 还想搬家。注意：即使阈值很温和，居住隔离也会自己涌现出来，这正是谢林模型的核心结论。'
          : '解读：maxSteps 内没找到"全员满意"的布局——可加大 maxSteps 或调低 tolerance 再试。',
      }
    },
  })
}
```

**验收与理解**（agent 落盘后必做——学习目标在这里，不在敲键盘）：

1. **核对**：agent 回显的三个文件与你贴的代码逐字符一致、目录里没有多余文件（它若用 PowerShell 落盘，警惕 BOM——见文末坑）
2. **复述**：合上文档，说出三件套各自向 dsh 声明了什么——`package.json` = 身份声明书与 `dsh.bundle` 通行证；`cordis.patch.yml` = 往插件树插条目的挂载图纸；`index.js` = 代码本体，启动时 `apply(ctx)` 被调用、给模型注册工具。说不出口就回下面的导读再读一遍

**代码结构导读**（理解每段再往下走）：

- `export const name` / `export const inject = ['tools']` / `export function apply(ctx)`——cordis 插件的三要素：声明名字、声明需要注入哪些服务、启动时被调用
- **种子随机** `mulberry32(seed)`：经典的带种子伪随机数生成器。"随机"因此不再是黑箱——同 seed 同轨迹，这是仿真结果可审计的底线
- **单帧指标** `segregationIndex()`：算某一帧的"体检报告"（同类比例、满意/不满意计数），纯函数、可脱离 dsh 独立单测；主循环每一步都调用它记录轨迹。教师实测配了 14 条断言：全同网格 0 步收敛、混居网格收敛且 agent 数守恒、同 seed 逐字节一致、不同 seed 轨迹不同、满棋盘格被 maxSteps 截断、6 种非法输入报错——全部通过
- **单步演化** `step()`：找出不满意 agent → 种子随机洗牌（决定谁先搬）→ 逐个搬迁。注意"试探-撤回"的写法：把 agent 临时放进空格、算搬过去是否满意、再撤回，收集所有"搬后会满意"的候选格随机挑一个
- **主循环** `runSchelling()`：循环 `step` 直到"无人不满意"（收敛）或 `maxSteps` 截断，记录每一步轨迹
- **工具注册部分** `ctx.tools.register({...})`：`parameters` 是给模型看的 JSON Schema（它靠这段描述决定怎么传参）；`output` **是 dsh 0.3.0rc2 的必填项**——`execute` 返回结构化数据对象，`output.render` 负责把数据渲染成给模型看的文本（这个形态参照 dsh-cite 源码 `lib/tools.js`）。教师第一版漏了 `output`，实测报错形如 `tool "<你注册的工具名>" must declare output { schema, render, presentationMeta? }`、插件条目激活失败（stderr 里 `1 entry did not activate`）——报错也是信息，记入交付物

## 第二步 · 安装（link 模式）

与 `dsh-plugin-install-lab.md` 第3节同一条命令，只是包换成本地路径。在 dsh web 会话里发：

> 请执行 `dsh plugin --profile web add C:\dsh-work\dsh-segregation-demo\dsh-segregation`，把命令输出原样给我。

agent 替你跑命令，你盯着执行输出看——那就是"四步暗箱"的活教材。命令暗地里走的还是那里讲的四步，只有一处不同：包源是本地路径而非 npm——pnpm 不下载、不复制源码，而是在 `node_modules\dsh-segregation` 放一个**目录联接（junction）指向你的源目录**（实测 `LinkType: Junction`）。manifest 就是你自己那份源文件：改完代码重启 dsh 即生效，这是开发插件的标准姿势。

> **重启警告（本实验最重要的一条纪律）**：装完插件必须重启 `dsh web` 才生效（插件树启动时合成，无热重载）。**重启只能你自己在终端做**：到运行 `dsh web` 的那个终端窗口 Ctrl+C 停掉、重新运行启动命令。**绝不能让 agent 替你重启**——它重启的就是你自己正连着的这个服务，你的会话会当场断线（断线不是故障，处置见文末"卡住了"）。

## 第三步 · 验证（三个观察点，全部实测）

1. `profiles\web\package.json`：dependencies 出现 `link:C:/dsh-work/dsh-segregation-demo/dsh-segregation`，bundles 同样被自动追加（因为 manifest 声明了 `dsh.bundle`）
2. **插件树里出现新层**：在 GUI 会话里发——"运行 `<你的venv>\Scripts\dsh.exe --profile web --dump-config`，把输出里所有以 `# ==`  开头的层标题列给我"（venv 路径换成你自己机器上的；与 `dsh-plugin-install-lab.md` 第3节证据点 2 同一条问法，命令三部件拆解也在那里）。应看到 `# == dsh-segregation`，下面是 patch 插入的 `- id: segregation` 条目
3. **插件真的跑了**：重启 `dsh web`（**你自己在终端做**，见第二步的重启警告），启动终端应打印 `[segregation] plugin loaded!`——这是你指挥 agent 落盘的代码在 dsh 启动时执行的直接证据（实测：启动干净、stderr 零错误）

## 第四步 · 让 agent 调用你的工具

在 GUI 会话里发（网格 10 行 × 9 列，含 33 个空格）：

> 请用 run_schelling 工具模拟这个网格的隔离演化，tolerance 用 0.4，seed 用 42：
> [["A","A","B",".",".","B","B","A","."],
> ["A","B",".","B","A",".","A","B","."],
> [".","B","A","A","B",".","B","A","."],
> ["A",".","B",".",".","B","A","B","."],
> [".","B","A","B",".","A",".","B","A"],
> ["A","B",".","A","A","B",".","B","."],
> ["B",".","A",".","B","A",".","A","B"],
> [".","A","B",".","B",".","A","B","."],
> ["A",".","B","B",".","A",".","B","."],
> ["B","B",".","A",".",".","B","A","B"]]

agent 会调用你注册的工具，返回的文本是（execute→render 管线教师实测输出，2026-12-17）：

```
容忍阈值 0.4，随机种子 42：演化 3 步，已收敛（全员满意）

初始网格：
AAB..BBA.
AB.BA.AB.
.BAAB.BA.
A.B..BAB.
.BAB.A.BA
AB.AAB.B.
B.A.BA.AB
.AB.B.AB.
A.BB.A.B.
BB.A..BAB

终局网格：
A.AAAABB.
AAAA...B.
A.AAA..B.
A..AAAB..
ABB..ABB.
AB.A..BB.
.B.AA...B
.B.BBA..B
BBBBBAAB.
BB.BBB.BB

终局：平均同类邻居比例 85.1%；满意 57，不满意 0（孤立 0）
轨迹（步数:不满意数）：0:40 → 1:10 → 2:1 → 3:0
解读：演化已收敛——没有 agent 还想搬家。注意：即使阈值很温和，居住隔离也会自己涌现出来，这正是谢林模型的核心结论。
```

看三处：① 轨迹 `0:40 → 1:10 → 2:1 → 3:0`——开局 40 个不满意，3 步清零；② 对比两张网格：初始混居、终局上半张聚成 A 片、下半张聚成 B 片——**没有人下令"隔离"，隔离是"不满意就搬"这条局部规则的群体后果**；③ tolerance 只有 0.4（邻居四成同类就满意），终局平均同类比例却到了 85.1%——这正是谢林 1971 年的原论点：**温和的个体偏好足以产生强烈的群体隔离**。

（验证状态说明：插件注册、启动打印、工具返回内容均为教师实测（node 直调 execute→render 管线）；若 agent 没有按提示调用工具，先重启 `dsh web` 再检查网格格式，见文末"卡住了"。）

**（桥接）** 你刚让 agent 跑的模型，不止活在聊天里——第五步引入第二个插件：一个**由你自己开发的交互工作台**，把它变成可调参、可点击的浏览器面板。第五步开发它，第六步用它做 E1–E5 分级实验。

## 第五步 · 交互工作台：开发你自己的第二个插件（dsh-schelling-ui）

第一~四步的三件套是你指挥 agent 落盘的 **host 工具**（给模型在聊天里调用）。这一步开发第4节说过的第二个插件——**交互工作台**：一个 dsh Client-UI 插件，包名 `dsh-schelling-ui`，落盘在 `C:\dsh-work\dsh-segregation-demo\dsh-schelling-ui\`。它跑在浏览器里，服务的是你，不是模型。

### 5.1 功能规格：工作台要做成什么样

动手前先看两个公开参考实现（浏览器打开，各玩 5 分钟）：

- **elysiatools「谢林隔离模型」**：https://elysiatools.com/zh/visualizations/schelling-segregation ——大规模交互可视化（数千个体），看它的**统计面板**：步数 / 总迁移次数 / 隔离指数 / 满意比例 / 不满意数量 / 总个体数（示例：总个体数 4172、隔离指数 87.5%、满意比例 100.0%）
- **Nifty School（McCown）课堂版**：https://nifty.stanford.edu/2014/mccown-schelling-model-segregation/ ——经典教学实现，看它的**参数设计**（相似阈值、红蓝比例、空格比例、网格尺寸、动画延时）与 Reset / Start 按钮的组织

综合两者，你的工作台要实现以下规格：

| 类别 | 项 | 要求 |
|---|---|---|
| 参数 | 网格大小 | 可调（如 20×20 / 50×50 / 100×100 预设档，或自由输入） |
| 参数 | 相似性容忍阈值 | 0–1，滑块或输入框 |
| 参数 | 人口密度 | 被占据格子的比例（其余为空格），可调 |
| 参数 | 每步帧数 | 动画速度：每帧推进几步（或帧间延时） |
| 参数 | 随机种子 seed | 整数；同 seed → 同初始布局——可复现的底线 |
| 控制 | 重置分布 | 按当前密度与 seed 重新生成随机混居布局 |
| 控制 | 开始仿真 | 开始 / 暂停；有余力再加「跑到收敛」 |
| 统计 | 统计面板 | 六项：步数 / 总迁移次数 / 隔离指数 / 满意比例 / 不满意数量 / 总个体数 |

两个口径约定（E5 交叉对照时两边要对得上）：

- **隔离指数** = 平均同类邻居比例——与 ① 的 `avgRatio` 同口径（见第一步代码 `segregationIndex()`）
- **满意比例** = 满意数 / 总个体数

### 5.2 先装得上：最小可挂载骨架

dsh Client-UI 插件的挂载契约是硬的——`package.json` 的 `dsh.client` 声明、`lib/client.js` 的 `window.__ModuleLoader__.load` 契约、React 由运行时注入、`ctx.slots.inject` 槽位注册——错一处就装不上。所以这一步先给你一个**最小骨架**（四个文件）：它与谢林模型无关，只证明一件事——**这个包装得上、挂得上、React 交互通路是活的**。

指挥 agent 把下面四个文件**一字不改、原样写入** `C:\dsh-work\dsh-segregation-demo\dsh-schelling-ui\`（UTF-8 无 BOM；注意 `lib\` 子目录）。先发这段指令：

> 请在 `C:\dsh-work\dsh-segregation-demo\dsh-schelling-ui\` 目录下创建四个文件：`package.json`、`cordis.patch.yml`、`lib\index.js`、`lib\client.js`。内容以我接下来贴给你的代码为准，**一字不改、原样写入**，保存为 UTF-8 无 BOM。四个文件都写完后，把每个文件的完整内容回显给我核对。

然后按顺序贴入四段代码（每段前面注明"这是 xxx 的内容"）：

`package.json`——注意 `dsh.client` 声明：这是 Client-UI 插件的通行证，没有它浏览器侧发现不了这个包：

```json
{
  "name": "dsh-schelling-ui",
  "version": "0.1.0",
  "description": "谢林隔离模型 · 交互工作台（Client-UI 插件，学生开发版）",
  "type": "module",
  "main": "lib/index.js",
  "exports": {
    ".": "./lib/index.js",
    "./client": "./lib/client.js",
    "./cordis.patch.yml": "./cordis.patch.yml",
    "./package.json": "./package.json"
  },
  "files": ["lib", "cordis.patch.yml"],
  "dsh": {
    "client": {
      "platform": "web",
      "inject": [
        "@deepseek-ai/dsh-client-ui-settings",
        "@deepseek-ai/dsh-client-ui-layout",
        "@deepseek-ai/dsh-client-ui-sidebar"
      ]
    },
    "bundle": {
      "patch": "./cordis.patch.yml"
    }
  },
  "engines": {
    "dsh": ">=0.2.2-rc.3"
  }
}
```

`cordis.patch.yml`——与 ① 的补丁层同形状：

```yaml
- insert:
    - id: schelling-ui
      name: 'dsh-schelling-ui'
```

`lib\index.js`——host 侧半身，no-op：

```js
// dsh-schelling-ui —— host 侧半身：no-op，只打一行日志。
// 它的作用：让 dsh 的 client-modules 扫描在启动时于插件树里发现本包，
// 进而按 package.json 的 dsh.client 声明挂载浏览器 bundle lib/client.js。
export const name = 'schelling-ui'

export function apply(ctx) {
  console.log('[dsh-schelling-ui] host plugin loaded!')
}
```

`lib\client.js`——浏览器侧 bundle：最小面板（只有一个计数按钮，证明 React 通路与槽位挂载都活着）：

```js
// dsh-schelling-ui —— 浏览器侧 bundle（骨架版）。
// 挂载契约（课程仓库 ai4s\weeks\week07\dsh-schelling-ui\ 实证）：
//   window.__ModuleLoader__.load({ id, factory })
//   factory(require) 里 require('react') 是唯一基线模块（React 由运行时注入，不打包）
//   返回 { inject, apply }；apply(ctx) 里用 ctx.slots.inject 挂面板与侧栏图标
// 骨架与谢林模型无关：一个计数按钮，证明"装得上、挂得上、React 是活的"。
// 你的任务（5.3）：把这个面板换成实现功能规格的工作台。
(function () {
  window.__ModuleLoader__.load({
    id: 'dsh-schelling-ui',
    factory: function (require) {
      const React = require('react')
      const h = React.createElement
      const { useState } = React

      function Workbench() {
        const [count, setCount] = useState(0)
        return h('div', { style: { padding: 16, fontFamily: 'sans-serif' } },
          h('h3', null, '谢林隔离模型 · 交互工作台'),
          h('p', { style: { fontSize: 13, opacity: 0.75 } },
            '骨架面板：如果下面的按钮可点、能计数，说明 React 交互通路是活的。'),
          h('button', { onClick: function () { setCount(count + 1) } },
            '点击了 ' + count + ' 次')
        )
      }

      function apply(ctx) {
        ctx.slots.inject('main', function () {
          return ctx.slots.register(
            {
              name: 'main',
              key: 'schelling-workbench',
              inject: function () { return { workbench: true } }
            },
            Workbench
          )
        })
        ctx.slots.inject('sidebar.panellist', function () {
          return ctx.slots.register(
            {
              name: 'sidebar.panellist',
              id: 'schelling-workbench',
              order: 60,
              label: function () { return '谢林模型' }
            },
            function WorkbenchIcon(props) {
              const size = (props && props.size) || 16
              return h('span', {
                style: {
                  display: 'inline-flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  width: size,
                  height: size,
                  borderRadius: 3,
                  background: '#d9534f',
                  color: '#fff',
                  fontSize: Math.max(9, Math.round(size * 0.62)),
                  fontWeight: 700,
                  fontFamily: 'sans-serif'
                }
              }, 'S')
            }
          )
        })
      }

      return { inject: ['slots'], apply: apply }
    }
  })
})()
```

安装（与第二步同一条命令，只换包）：

> 请执行 `dsh plugin --profile web add C:\dsh-work\dsh-segregation-demo\dsh-schelling-ui`，把命令输出原样给我。

**重启** `dsh web`（你自己在终端做，第二步的重启警告），然后验证三个观察点（同第三步）：

1. `profiles\web\package.json`：dependencies 出现 `link:C:/dsh-work/dsh-segregation-demo/dsh-schelling-ui`，bundles 同样被追加
2. `--dump-config` 出现 `# == dsh-schelling-ui` 层
3. 启动日志打印 `[dsh-schelling-ui] host plugin loaded!`；GUI 侧栏出现**红色方形「S」图标**、标签「**谢林模型**」；点开是标题「谢林隔离模型 · 交互工作台」的面板，「点击了 n 次」按钮可点、能计数——**React 交互是活的**

三条都过，"装得上"这一关就算过了。骨架的意义：挂载契约已被课程实证并锁定，你的开发精力全部放进**功能实现**。

### 5.3 再做出来：指挥 agent 实现规格

在骨架之上，让 agent 把 5.1 的规格一项一项实现出来。参考指令模板（在 dsh web 会话里发）：

> 在现有 `C:\dsh-work\dsh-segregation-demo\dsh-schelling-ui\` 插件上，实现谢林隔离模型交互工作台。仿真规则从 `C:\dsh-work\dsh-segregation-demo\dsh-segregation\index.js` 的 host CORE 移植（mulberry32 / validateGrid / sameRatioAt / step / runSchelling，与 ① 相同的四邻域规则）。功能规格：[把 5.1 的规格表贴在这里]。保持现有挂载契约（`dsh.client` 声明、ModuleLoader 契约、槽位注册）不变。每次改动后把文件落盘，并回显你改动的完整内容。

指令里的三个要点（验收纪律）：

1. **挂载契约不许动**：`package.json` 的 `dsh.client`、`lib\client.js` 的 `window.__ModuleLoader__.load` 形状、槽位注册——动了就装不上（见文末"卡住了"）
2. **模型复用**：让 agent 读 ① 的 CORE 移植——两套实现同源，E5 的交叉对照才有意义
3. **一次一个功能**：先参数控件、再仿真循环、再统计面板；每加一项功能，**你自己重启**、浏览器里验证，再提下一项——这是"指挥 agent 开发"的正常节奏，不是一次生成完事

### 5.4 验收清单

你的工作台做到下面这些状态，第五步就算完成：

- [ ] 5.1 的参数项全部可调；「重置分布」能按密度 + seed 重新生成布局
- [ ] 「开始仿真」按钮：点击开始演化、再点暂停；网格可见、按帧更新
- [ ] 统计面板六项齐全：步数 / 总迁移次数 / 隔离指数 / 满意比例 / 不满意数量 / 总个体数
- [ ] 固定 seed 点「重置分布」，初始布局完全一致（可复现）
- [ ] 默认参数跑到收敛：A/B 各自成片（涌现）

（不必一次全对——用这张清单指挥 agent 补漏，也是一次合法的验收循环。）

## 第六步 · 分级实验路线（E1–E5）

设计原则：**从照着做到自己设计**——E1 照着做（基线运行），E2–E3 参数探索，E4 预测-验证（聊天工具），E5 两套实现交叉对照。每条按「操作 → 观察 → 记录（写进你自己的交付物）」推进；E2–E5 只给观察问句，答案由你跑出来。

### E1 · 基线运行（约 5 分钟）

操作：打开工作台 → 用默认参数（或你自己设定的一组参数，记清楚即可）→ 点「开始仿真」→ 观察演化直到收敛（或足够多的步数）。

记录统计面板六项：步数 / 总迁移次数 / 隔离指数 / 满意比例 / 不满意数量 / 总个体数。

观察问句：

- 从混居布局起步，几步之后 A/B 开始各自成片？
- 终局满意比例是多少？终局隔离指数支持"温和偏好 → 强隔离"的谢林结论吗？
- 总迁移次数 vs 总个体数：平均每个个体搬了几次家？

### E2 · 阈值探索

操作：其他参数不动，把阈值调低（如 0.3）跑一次、调高（如 0.6）再跑一次（改参数 → 重置分布 → 开始仿真）。

观察问句：

- 各用了多少步收敛？哪个阈值收敛更快？
- 终局隔离指数哪个更高？
- "温和的个体偏好 ≠ 温和的群体结果"——哪个阈值下隔离更"极端"？

### E3 · 密度与规模探索

操作：把人口密度调到接近满员（如 0.9）、网格大小开到大档（数千个体量级），跑一次；再把密度调低（如 0.5）跑一次。

观察问句：

- 密度升高，收敛步数怎么变？空格稀缺时发生了什么（提示：回想 ① 的棋盘格案例——无处可搬时会怎样）？
- 规模从几十到几千，涌现所需时间与终局格局变了吗？
- 这是工作台能扛、而 ①（≤40×40）扛不住的规模——它对两个插件的分工说明了什么？

### E4 · 预测先于验证（在聊天里做，用 ① 的工具）

工作台负责探索，聊天工具负责验证。**这就是"任意网格"的用法**：run_schelling 的 `grid` 参数接受任何不超过 40×40 的"数组的数组"（每格 `"A"`/`"B"`/`"."`），把它写进聊天提示就行——

1. **棋盘格不收敛**：先把你的预测**写下来**——下面这个 6×6 满棋盘格（A/B 交替、无空格）+ tolerance 0.8 会发生什么？再把网格发给 run_schelling 实测验证：
   > 请用 run_schelling 工具模拟这个网格，tolerance 用 0.8，seed 用 42：
   > [["A","B","A","B","A","B"],
   > ["B","A","B","A","B","A"],
   > ["A","B","A","B","A","B"],
   > ["B","A","B","A","B","A"],
   > ["A","B","A","B","A","B"],
   > ["B","A","B","A","B","A"]]

   观察：没有空格，谁也想搬不动 → 报告「达到 maxSteps 仍未收敛」，如实截断。
2. **maxSteps=1 截断**：把第四步的混居网格用 maxSteps=1 重跑，读"未收敛"的报告与解读。

观察问句：「未收敛」报告给了用户哪些"静默卡死"给不了的信息？（仿真为什么要设耐心上限、为什么要如实报告。）

### E5 · 两套实现交叉对照

操作：选一个小网格（≤40×40，如第四步的 10×9 网格或你自拟的），固定同一组 tolerance 与 seed：

1. 网格写成 JSON 发给聊天里的 run_schelling，记录轨迹与终局统计
2. 在工作台里复现同一布局（手工点入，或让 agent 加一个「导入 JSON 网格」功能），同参数跑，记录统计面板六项

判定标准（注意：**不要求逐字一致**）：

- **定性结论应当一致**：两边都应涌现隔离、都应收敛（或都未收敛）
- **轨迹逐步不同属预期**：两套实现的 rng 用法、搬迁顺序、初始网格生成方式可能不同——把"你认为哪些实现差异会导致轨迹分叉"写进交付物
- **若一边有 bug**（如 ① 明确收敛而工作台完全不收敛）：先查参数是否对齐，再查工作台移植的规则

学到："同一模型的两套实现"不是缺陷而是特性——独立实现互证定性结论，是社会仿真研究的常态；课程仓库的工程级参考实现（第七步）才是把"同 seed 同轨迹"锁定到逐字一致的那一种。

## 第七步 · 扩展与挑战

link 模式下改完代码**重启即生效**，无需重装。

- **学生练习 · 每步只允许 1 个不满意者做选择**（把"同步更新"改成"序贯更新"）：第一步的 `step()` 里，本步开始时判定的全部不满意者会按随机顺序各做一次"搬或不搬"的选择——这是"同步更新"（parallel update）的变体；现实里的个体决策往往是序贯的：一个时刻只有少数人（甚至一个人）在搬家。指挥 agent 改 ① 的 `step()`：
  > 请把 `C:\dsh-work\dsh-segregation-demo\dsh-segregation\index.js` 里 `step()` 的规则改成：每一步只允许 1 个不满意者做选择——从本步的不满意者里随机挑一个，把它搬到一个"搬后会满意"的空格，其余不满意者本步不动；其余规则（四邻域、阈值判定、试探-撤回、种子随机、maxSteps 截断）全部保持不变。改完把 `step()` 的完整代码回显给我。

   改完**自己重启** `dsh web`，重跑第四步金标准（tolerance 0.4、seed 42、同一张网格），对照教师实测（2026-12-18）：
   | | 原规则：全部不满意者各动一次 | 新规则：每步只允许 1 个不满意者动 |
   |---|---|---|
   | 轨迹 | 0:40 → 1:10 → 2:1 → 3:0 | 0:40 → 1:38 → … → 31:0（长而慢，中间有反复） |
   | 收敛步数 | 3 步 | 31 步 |
   | 终局隔离指数 | 85.1% | 88.8% |

   （换 tolerance 0.3/0.6、换 seed 也测过：原规则 2–5 步收敛、新规则 19–50 步收敛，终局隔离指数两边都高——**定性结论不变，变的只是过程**。）

   观察问句（写进交付物）：
  - 收敛变快还是变慢？慢了多少？为什么？
  - 不满意数的下降曲线形状变了吗？新规则里有反复（如第 9 步不满意数从 26 回升到 27）——为什么"好意"的搬迁可能让局面短暂变糟？
  - 终局隔离格局变了吗？这条练习改的是"过程"还是"结果"？
  - 这对应社会仿真的哪个概念？（提示：同步更新 vs 序贯/异步更新——个体决策的时间尺度）

   做完别忘了：② 工作台是独立实现，不会跟着 ① 变——这正验证第4节"同一模型的两套实现"。之后若要做 E5 类对照，先把 ① 改回原规则，或明确两边口径一致。
- **自由探索 · 「创建你的插件」按钮**（教师实测 2026-12-17）：dsh web 侧栏有「创建你的插件」入口——点击后聊天输入框会预置一句提示词「创建一个带左侧栏入口的 DSH 插件。」，发送后由会话里的 agent 接管、自由生成插件代码。注意与正式路径的对照：agent 自由生成的代码**每次都不一样**，挂载契约对不对也全靠运气——所以它适合课后自由探索（看看 agent 还会搭出什么结构、装得上装不上），**正式实验仍走"骨架 + 规格"这条路**。受控复现 vs 自由生成，两种方式的分工正是本实验想让你体会的
- **进阶阅读 · 课程版工作台**（课程仓库 `ai4s\weeks\week07\dsh-schelling-ui\`，工程级参考实现，本实验不安装）：想看看"同一模型的两套实现"能被锁定到什么程度，读它——
  - 双面包结构：`lib/index.js` host 侧半身（no-op，只打一行日志，证明本包作为 Loader entry 被加载——它的关键作用是让 client-modules 扫描在启动时于插件树里发现本包，进而按 `package.json` 的 `dsh.client` 声明挂载浏览器 bundle）；`lib/client.js` 浏览器侧 bundle
  - 它的 CORE 是 ① 的 CORE 的**同构移植**（同样的四邻域、同样的 Fisher–Yates 顺序、同样的 rng 消耗次序），并内置 `runSelfCheck()` 自检（加载时自动对拍第四步金标准）——做到"同 seed 同轨迹"的逐字互证
  - `port-test.mjs`：Node 侧对拍测试——用 stub 环境（伪 `window.__ModuleLoader__` + React 桩）物化 bundle，然后对拍浏览器 CORE 与 host CORE 的输出：7 组网格深对比、单步交互路径、可复现性/发散性、报错消息逐字一致、组件渲染冒烟，共 18 项断言。在 dsh web 会话里发：> 请运行 `node <课程仓库路径>\ai4s\weeks\week07\dsh-schelling-ui\port-test.mjs`，把输出原样给我（host 路径缺省即你的 `C:\dsh-work\dsh-segregation-demo\dsh-segregation\index.js`，无需带参数）。让 agent 跑一遍，体会"移植保真度如何被机器锁定"

## 第八步 · 卸载与清理

在 dsh web 会话里让 agent 执行：

```powershell
dsh plugin --profile web remove dsh-segregation
dsh plugin --profile web remove dsh-schelling-ui
```

（没装过工作台的同学第二条可省。）卸完同样要**你自己在终端重启** `dsh web` 才生效。web profile 目录本身**不删**（它是课程在用的 web profile；本实验只在其内装卸包，`dsh-plugin-install-lab.md` 第5节末尾有统一清理清单）。

> **写 JSON/YAML 的 BOM 坑**（2026-12 实测踩过）：PowerShell 的 `Set-Content -Encoding UTF8` 会写入 BOM 头，dsh 解析 manifest 时报 `SyntaxError: Unexpected token`、安装被拒绝。让 agent 落盘时，指令里要注明「UTF-8 无 BOM」（第一步的指令模板已含）；若用 PowerShell 手工写，用 `[System.IO.File]::WriteAllText($path, $text, (New-Object System.Text.UTF8Encoding($false)))`。

## 机制小结（开发向）

- **三件套的角色**：manifest（`package.json`）= 身份声明书，`dsh.bundle` 字段是"装了能挂上"的通行证；`cordis.patch.yml` = 挂载图纸，`insert` 往插件树插条目；`index.js` = 代码本体，`apply(ctx)` 在启动时被调用、给模型注册工具
- `dsh plugin add` 的四步暗箱对自制包同样成立（见 `dsh-plugin-install-lab.md` 第3节）；唯一区别是本地路径走 junction，改源码重启即生效、无需重装
- `ctx.tools.register` 必填 `output: { schema, render }`：`execute` 返回结构化数据对象、`render` 渲染成给模型看的文本（dsh 0.3.0rc2 的硬约束，漏了会报 `must declare output`、条目激活失败）
- **种子随机是仿真可审计的底线**：`mulberry32(seed)` 让"随机"可复现——同 seed 同轨迹。写仿真先固定种子，再谈结果
- **收敛截断是工程必需**：谢林模型不保证有限步收敛（满棋盘格永远不收敛），`maxSteps` 是耐心上限，"未收敛"要如实报告——这也是"质量控制嵌入仿真"的雏形
- **同一模型的两套实现**：① host 工具（喂模型：种子随机、任意 JSON 网格 ≤40×40、结构化结果）与 ② 浏览器工作台（喂人：大网格、按密度初始化、参数丰富）是同一规则的两套独立实现——定性结论应当一致，逐字一致不承诺（rng 用法/搬迁顺序/初始网格不同都是正当原因）。课程仓库的参考实现展示了另一端：同构移植 + port-test 18 项断言把"两套实现"锁定成"同核"，做到同 seed 同轨迹逐字互证
- **分工原则**：GUI 负责快速探索与直觉（拖滑块、调密度、看数千个个体涌现），agent 工具负责审计与任意网格（≤40×40）；两套实现在小网格上互证定性结论（E5）
- **agent 作为执行者**：创建文件、安装、卸载都由 dsh web 会话里的 agent 代劳，你负责指令、验收与理解；但**重启权永远在你自己手里**——agent 重启 dsh web = 把你自己的会话杀掉（断线是预期行为，不是故障）
- 你写的插件与第一方插件**权限相同**——若把它共享/发布给别人，安装方面对的是同一套供应链问题（`dsh-plugin-install-lab.md` 第5节红线）；发布时记得用 `engines.dsh` 声明兼容的 dsh 版本范围

## 卡住了（开发向）

- **工具注册失败** `must declare output { schema, render, presentationMeta? }` → dsh 0.3.0rc2 的 `ctx.tools.register` 必填 `output`：`execute` 返回结构化数据对象、`output.render` 渲染成文本（第一步的骨架即此形态；stderr 里会看到 `1 entry did not activate`）
- **agent 说找不到 run_schelling 工具** → ① 重启 `dsh web`（插件树启动时合成，无热重载）；② `--dump-config` 里确认有 `# == dsh-segregation` 层；③ 检查给你的网格是"数组的数组"、格子只取 `"A"`/`"B"`/`"."`
- **侧栏没有「谢林模型」** → ① 重启 `dsh web`（插件树启动时合成，无热重载）；② `--dump-config` 里确认有 `# == dsh-schelling-ui` 层；③ 确认安装路径是 `C:\dsh-work\dsh-segregation-demo\dsh-schelling-ui`（你自己开发的那个）
- **面板打不开 / 打开是空白 / 有侧栏图标但没面板** → host 半身加载了、浏览器 bundle 没挂上：核对三件事——`package.json` 的 `dsh.client` 声明在不在、`lib\client.js` 的 `window.__ModuleLoader__.load` 契约是否与骨架一致（id、factory(require)、返回 { inject, apply }）、改完是否重启过。对照课程仓库参考实现（`ai4s\weeks\week07\dsh-schelling-ui\lib\client.js`）逐段比
- **GUI 与聊天结果对不上** → ① 先核对参数是否一致：网格、阈值、seed、密度；② 参数一致而结果不同——属预期：两个插件是同一模型的两套实现（rng 用法/搬迁顺序/初始网格生成可能不同），不承诺逐字一致，应当一致的是定性结论（隔离涌现、收敛与否）——把差异写进交付物（E5）；③ 只有聊天侧同网格 + 同 seed 才要求可复现，复现不了就查 seed 是否固定
- **每次跑结果都不一样** → seed 没固定：确认提问里给了 seed（或用代码默认 seed=42）；同 seed 必然同轨迹，这是 `mulberry32` 的设计目的
- **报告"达到 maxSteps 仍未收敛"** → 不一定是 bug：网格满员无空格时谁也想不动（见第六步 E4 棋盘格实验）；或 tolerance 太高。加大 maxSteps、调低 tolerance 再试
- **网格太大 / 轨迹太长** → 网格上限 40×40；轨迹超过 12 步时 render 会自动省略中段（显示前 8 步与后 3 步）
- **改了代码不生效** → link 模式下必须**重启** `dsh web`（插件树启动时合成，无热重载）；确认你改的是源目录 `C:\dsh-work\dsh-segregation-demo\dsh-segregation\`（host）或 `...\dsh-schelling-ui\`（工作台）——node_modules 里那两个是指向它们的 junction，不是副本
- **安装被拒** `Cannot validate installed package ... SyntaxError` → BOM 头（见上面的坑）；用无 BOM 方式重写文件
- **agent 落盘的文件装不上 / 报** `SyntaxError` → 多半是编码走了样（BOM 头）或字符被改动：让 agent 重新以 UTF-8 无 BOM 保存，并与你贴的正源代码逐字符核对
- **会话突然断线 / 页面连不上了** → 你让 agent 重启了 `dsh web`——它重启的就是你自己连着的这个服务。预期行为：回到终端重新运行启动命令、刷新浏览器重新登录即可
- 安装类问题（`'pnpm' 不是内部或外部命令`、compression 冲突、端口被占用等）→ 见 `dsh-plugin-install-lab.md` 文末"卡住了"
- 卡住 → 问 AI（附报错）→ 同学互助 → 举手教师

**完成标志**：亲眼看到自己指挥 agent 落盘的 `console.log` 在 dsh 启动时打印出来；在 GUI 会话里看到自己注册的工具被 agent 调用；能指着三件套说出每个文件向 dsh 声明了什么；能在 dsh web 会话里指挥 agent 完成 创建→安装→调用→卸载 全流程；**工作台是你自己开发出来的**：参数可调（网格大小/阈值/密度/每步帧数/seed）、「开始仿真」能跑、统计面板六项齐全；能独立完成 E1–E5；能说出两个插件的分工，以及"同一模型的两套实现为什么不承诺逐字一致"。