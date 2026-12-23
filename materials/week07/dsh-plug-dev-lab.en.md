# Week 07 · dsh Plugin-Dev Lab: Write a Social-Simulation Tool Plugin Yourself (dsh-plug-dev-lab)

> This document is the **development volume (provider volume)** of the plugin lab: in `dsh-plugin-install-lab.md` you were the **consumer** of plugins (installing the third-party plugin dsh-cite into the `web` profile); in this one you act as a **provider** — commanding the agent in a dsh web session to create the mini social-simulation tool plugin dsh-segregation (a Schelling segregation dynamic simulator), registering a tool for the model, and having the agent call it in a GUI session. **All experiments are done on the `web` (GUI) profile.**

## Lab objectives

- Be able to state what each part of the dsh plugin three-file kit (`package.json` manifest / `cordis.patch.yml` / `index.js`) declares to dsh
- Be able to state where the two dsh plugin types (host tool / Client-UI) run, whom they serve, and the division of labor and relationship between this lab's two plugins
- Be able to switch to Creator mode in the dsh web model dropdown, command the agent to generate a minimal plugin, and read the generated `index.js` statement by statement to understand its relationship to dsh
- Be able to command the agent in a dsh web session through the full flow of plugin creation, installation, invocation and uninstallation, and to accept the results on disk
- Be able to understand how `ctx.tools.register` registers a tool for the model, including the `output: { schema, render }` declaration required by dsh 0.3.0rc2
- Be able to install a plugin from a local path (link mode) and verify the three observation points of "installed = mounted"
- Be able to have the agent call the tool you registered in a GUI session
- Be able to develop the second plugin (the dsh-schelling-ui workbench) yourself: commanding the agent to implement an interactive workbench per a functional spec, doing parameter exploration and cross-checking against the host tool
- Be able to explain "two implementations of the same model": why the qualitative conclusions on both sides should agree, why verbatim agreement is not promised, and where differences may come from
- Be able to understand the dynamic evolution of the Schelling model: unhappy agents move step by step, and residential segregation "emerges" from the interaction rules — nobody ever gave an order to segregate
- Be able to understand two engineering points of simulation: seeded randomness (same seed → reproducible results) and convergence cutoff (maxSteps, honestly reporting "not converged")

## Prerequisites (three items)

1. You have read Section 1 (profile mechanics) and Section 2 of `dsh-plugin-install-lab.md`; **on your own machine** deepseek-harness is installed (the `dsh` in your venv works), and you have agreed on `$env:DSH_HOME="C:\dsh-work\dsh-home-w7"` — machines differ per person, the path name just has to match; every command in this document works as-is
2. You know that the agent in a dsh web session can write files and run commands for you — the "hands-on" part of this lab is done by it; you are responsible for instructions, acceptance and understanding (VS Code / Cursor optional, for browsing and checking files; why BOM-free UTF-8 matters so much — see the pit at the end of this document)
3. The course repository is available locally and you know where `ai4s/weeks/week07/` is — the repository also contains the course-version workbench `dsh-schelling-ui` and its test script, for comparison in the "further reading" of Step 7 only (this lab does not install them)

---

## Section 1 · What a dsh plugin is: essence and composition

**The essence in one sentence**: a dsh plugin is simply **a package that declares itself to dsh** — the manifest declares "who I am and what I declare", the patch layer declares "where to mount me in the plugin tree at startup", and the code body is what actually runs. At every startup dsh merges the patch layers of all packages, in manifest order, into one plugin tree; plugins are mounted and activated on this tree. In `dsh-plugin-install-lab.md` you were the consumer (installing third-party plugins into a profile); in this document you switch to the provider's identity: build one yourself.

**Composition: the three-file kit** (the official tutorial structure; this lab's host plugin ① is exactly these three; the Client-UI workbench ② is a two-sided variant of the kit — four files, see Step 5):

| File | Role | What it declares to dsh |
|---|---|---|
| `package.json` | manifest, the identity declaration | package name / version / entry; `dsh.bundle.patch` points at the patch file — **the passport for "installed = mountable"** |
| `cordis.patch.yml` | patch layer, the mounting blueprint | which entries to insert into the plugin tree at startup (the syntax is exactly the same as a profile's patch file) |
| `index.js` | the code body | the `apply(ctx)` called at startup — here you contribute services to dsh (e.g. registering a tool for the model) |

**The two plugin types** — this is why this lab builds two plugins (expanded in Section 4):

| Type | Runs where | Serves whom | Declared via | In this lab |
|---|---|---|---|---|
| **host plugin** | the dsh server process | the model | injected services such as `ctx.tools.register` | ① dsh-segregation (you develop it) |
| **Client-UI plugin** | the browser | the human | the `dsh.client` declaration in `package.json` declares the browser bundle | ② dsh-schelling-ui (you develop it) |

The `ctx.tools.register` in the host-plugin row is the entry through which a plugin hands a tool to the model: only after registration inside `apply(ctx)` can the model in chat see it and call it — this is how a plugin's capability is wired into the deepseek harness (Section 3 and Step 1 take it apart).

## Section 2 · The Schelling segregation model: from the 1971 paper to this lab

**The model**: on a residential grid, two types of agent (denoted `"A"` and `"B"` in this lab) coexist with empty cells. Each agent looks only at its own four-neighborhood (up/down/left/right, the von Neumann neighborhood): if the share of same-type agents among its neighbors falls below the tolerance threshold, it is "unhappy"; unhappy agents one by one move to an empty cell where they "would be happy after moving", until everyone is happy (converged) or the step limit maxSteps is reached and the run is cut off. That is the entire rule set to implement — simple enough to fit on one page, yet enough for "segregation" to grow by itself. The tool (`run_schelling`) returns the initial/final grid snapshots, the step-by-step trace, and an interpretation.

**The paper**: Thomas C. Schelling, "Dynamic Models of Segregation", *Journal of Mathematical Sociology*, 1971, 1(2): 143–186. Research from his Harvard years, funded by RAND (first issued in 1969 as report RM-6014-RC), cited about 5,000 times. The core conclusion, stated in the abstract more bluntly than in most textbooks:

> "The systemic effects are found to be overwhelming: there is no simple correspondence of individual incentive to collective results. Exaggerated separation and patterning result from the dynamics of movement."

Two points especially worth the attention of social-science doctoral students: first, the paper's analysis is "abstract enough" — the A/B dichotomy can be filled with any recognizable dichotomy (race, income, language, teachers and students…), and the model structure does not change; second, the paper also gives a "neighborhood tipping point" analysis, and the tipping concept thereby entered urban segregation research and has been cited repeatedly.

**The person**: Thomas C. Schelling (1921–2016). Economist, BA from UC Berkeley, PhD from Harvard; served the Marshall Plan and the Truman White House, was a RAND consultant; joined the Harvard Economics Department in 1958 and helped found the Harvard Kennedy School (one of its "founding fathers"); moved to the University of Maryland in 1990, teaching until retirement. Received the 2005 Nobel Memorial Prize in Economic Sciences (shared with Robert Aumann, citation "for having enhanced our understanding of conflict and cooperation through game-theory analysis"). His *The Strategy of Conflict* (1960), written against the backdrop of the nuclear arms race, turned game theory into a whole-book framework for the social sciences, leaving counterintuitive insights such as "the power to commit" and "cutting off your own retreat can strengthen your bargaining position"; *Micromotives and Micromobility* (1978) made "deriving macro social patterns from individual micro-motives" a consistent method. The 1971 paper is widely regarded as the earliest prototype of agent-based modeling (ABM) in the social sciences — decades before the word "ABM" appeared. He was known for arguing in "plain and elegant English" and refusing piles of mathematics.

**Why it was chosen as a course lab**: it is the most classic micro-model of social simulation, and one lab gives you three things —

1. **Emergence**: starting from an integrated layout, after a few steps A and B each form clusters — nobody ever gave an order to "segregate"; segregation is the group consequence of the local rule "if unhappy, move"
2. **Schelling's core conclusion**: even when the tolerance threshold is mild (say 0.4: satisfied when 40% of neighbors are the same type), strong segregation still emerges — mild individual preferences ≠ mild group results
3. **Reproducibility**: fix the random seed and two runs of the same simulation are byte-identical — this is the baseline for auditable simulation results

These three correspond exactly to the three fundamental skills of social-simulation research: mechanism design, conclusion interpretation, and result auditing.

## Section 3 · The minimal plugin case: one complete plugin that runs

Before getting hands-on, first build a **minimal complete plugin**. This time no code is given — only a prompt: open the **model dropdown** in the dsh web chat interface, select **Creator mode**, paste the instruction below into the session, and let the agent create it for you. Creator is one of dsh's four agent modes (Standard/Code/Minimal/Creator), aimed at plugin-creation scenarios — the "Create your plugin" entry in Step 7 is its entry point. It has nothing to do with the Schelling model; its only purpose is to let you see the complete shape of a plugin clearly: the three-file kit table of Section 1 is fulfilled item by item here, and the relationship of every statement in the generated `index.js` to dsh is explained one by one in the "Reading the generated index.js" subsection below.

The plugin lands under this lab's working directory `C:\dsh-work\dsh-segregation-demo\` (① of Steps 1–4 and ② of Step 5 later all land in its subdirectories):

> 帮我做一个最小的 dsh 插件，功能是在聊天里跟指定的人打招呼：用三件套结构创建在 `C:\dsh-work\dsh-segregation-demo\dsh-mini-hello\` 目录下。插件要注册一个叫 `say_hello` 的工具——它有一个 `name` 参数（要打招呼的人的名字），调用时传入，它返回一句对这个人的友好问候（比如「你好，张三！」）。做好之后，我在 dsh web 聊天里说「跟张三打个招呼」，agent 应该能认出「张三」是要打招呼的人、调 `say_hello` 把问候回给我。创建完把做出来的文件给我看看。

("Build me a minimal dsh plugin whose function is to greet a specified person in chat: create it under `C:\dsh-work\dsh-segregation-demo\dsh-mini-hello\` with the three-file kit structure. The plugin should register a tool called `say_hello` — it has one `name` parameter (the name of the person to greet), passed in when called, and it returns a friendly greeting to that person (e.g. "Hello, Zhang San!"). After it is built, when I say in dsh web chat "greet Zhang San", the agent should recognize "Zhang San" as the person to greet, call `say_hello`, and return the greeting to me. When done, show me the files you created.")

The agent generates the plugin on the spot. Note: **the code the agent generates is different every time** — that is fine; what you should take away from this step is not "that code" but "that structure". The "Reading the generated index.js" subsection below gives a sample actually generated by Creator mode on the teacher's machine, for you to read alongside.

### After it is done, do three things

**One, ask what files it created.** Send in the session:

> 你刚才创建了哪些文件？把所有路径列给我。

("Which files did you just create? List me all the paths.")

Check against the three-file kit table of Section 1 — a minimal complete plugin should have exactly three files, no more, no fewer.

**Two, have the agent echo the files one by one and read along yourself.** Send:

> 把每个文件的完整内容显示给我，并各用一句话说明它向 dsh 声明了什么。

("Show me the complete content of each file, and explain in one sentence each what it declares to dsh.")

Read along and check three places (corresponding to the three rows of the Section 1 table):

- `package.json`: you can find the `"dsh": { "bundle": ... }` declaration — the passport for "installed = mountable"
- `cordis.patch.yml`: which entry was inserted into the plugin tree — what is the id, which package does it point to
- `index.js`: the three elements `export const name` / `export const inject` / `export function apply(ctx)`; how `ctx.tools.register` is written inside apply — `parameters` is the JSON Schema shown to the model (the model relies on it to decide how to pass arguments), `output: { schema, render }` is required by dsh 0.3.0rc2. For the relationship of each statement to dsh, see the "Reading the generated index.js" subsection below

**Three, install it and run it.** The same command as Step 2, only with the mini plugin — walk through the complete flow once first:

1. Send in the session:
   > 请执行 `dsh plugin --profile web add C:\dsh-work\dsh-segregation-demo\dsh-mini-hello`，把命令输出原样给我。

   ("Please run `dsh plugin --profile web add C:\dsh-work\dsh-segregation-demo\dsh-mini-hello` and give me the command output verbatim.")
2. **Restart `dsh web` yourself in the terminal** (the plugin tree is synthesized at process startup, no hot reload — the restart warning of Step 2). After restarting, first ask the agent "which line is the load log you wrote", then compare against the startup log to confirm the plugin really loaded.
3. Say in chat "**greet Zhang San**" — the agent should call `say_hello` and you should see a greeting in the reply. This is "it runs": the model sees the tool → calls it → `execute` returns data → `output.render` renders it into text.

If it doesn't run (no log, tool not callable), send the symptom back to the agent and have it check and fix against the three places above — that is itself an exercise in "commanding an agent to debug". When done playing, have the agent remove it per Step 8; don't leave it in the profile.

### Reading the generated index.js: every statement's relationship to dsh

The three-file kit has been checked and installed and it runs; now go back and read the code. Below is the `index.js` of dsh-mini-hello **actually generated by Creator mode on the teacher's machine** (the full three-file kit is on disk at `C:\dsh-work\dsh-segregation-demo\dsh-mini-hello\`; `package.json` and `cordis.patch.yml` correspond to the first two rows of the Section 1 table and are not repeated here): the details you generate may differ, but the structure and the dsh contract should match it — you can even generate exactly the same thing.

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

**The overall relationship: a capability extension on top of a base platform.** dsh's core claim is "everything is a plugin" — the plugin loader, dependency injection (`inject`), configuration management (schemastery), the tool registry (`ctx.tools`), and lifecycle management (`ctx.effect`) are all infrastructure provided by dsh; this plugin itself implements no core functionality — its only purpose is to expose one concrete, callable "greeting" capability to the model. The relationship between code and dsh is **declare-and-invoke**: every `export` in index.js is a declaration to dsh; dsh reads them per the contract at startup and calls `apply` at the right moment; everything you "do" is done through the `ctx` (service container) dsh hands you —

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

(What you write (index.js) → what dsh does: `export const name` → recorded as the plugin-tree node name, the identity in the startup log; `export const inject` → declares a dependency on the tools service: apply is called only once it is ready; `export const Config` → configuration schema: validates and merges user config → second argument config of apply (at startup the plugin tree is synthesized to this entry → this plugin is activated); `export function apply` ← called by dsh when the plugin is activated (ctx = the service container dsh injects); `ctx.tools.register` → hands the tool to dsh's tool registry: from now on say_hello is in the model's tool list.)

In one sentence: **export is declaration, apply is what gets called, ctx is the interface.** Below, the relationship of each statement to dsh is explained block by block across four code blocks.

**① Plugin metadata: identity and dependencies**

| Statement | Relationship to dsh |
|---|---|
| `export const name = 'dsh-mini-hello'` | **One of the three elements**: the plugin's unique identifier — the identity in the plugin-tree node and the startup log |
| `export const inject = ['tools']` | **One of the three elements**: declares a dependency on the `tools` service — dsh waits until the tool registry is ready before calling `apply` (official wording: inject makes Cordis wait for the tool registry), ensuring the environment is ready at registration. This is why `ctx.tools` can be used directly inside apply |

**② Configuration definition: `Config`**

`import z from '@deepseek-ai/schemastery'` imports the library dsh uses to describe schemas; `export const Config = z.object({ template: ... })` declares the plugin's configurable items: `template` (a string, default `你好，{name}！`). dsh validates and merges user config against this schema and passes it as the second argument `config` to `apply` — the template used by `createSayHelloTool(config.template)` comes from here; when the user configures nothing, the default is used.

**③ Core logic: `createSayHelloTool` assembles the tool the model can call**

First, positioning: this function is **an ordinary factory function, not a dsh contract** — it is only responsible for assembling the tool object and handing it to `register`. What actually faces dsh and the model are the fields of the returned object:

| Field | Shown to whom | Relationship to dsh |
|---|---|---|
| `name: 'say_hello'` | the model | the tool's identity — the name the model uses when calling it |
| `description` | the model | **when** to call — when the user says "greet Zhang San", the model recognizes from this that it should call say_hello |
| `parameters` | the model | **how to pass arguments** — the JSON Schema of the parameters (parameter name `name`, type string, required `['name']`); with this direct-registration style, argument validation is your own responsibility inside execute (this code indeed does: name must be non-empty to pass, otherwise it throws) |
| `output.schema` | dsh | **required by dsh 0.3.0rc2**: the "contract" of the return value — dsh validates execute's return value against it; non-conformance is treated as a tool error (this example must return `{ greeting }`; `additionalProperties: false` forbids carrying extra fields) |
| `output.render` | dsh | **required by dsh 0.3.0rc2**: dsh calls it with execute's return value, and you decide how to render it into model-readable content blocks `[{ type: 'text', ... }]` |
| `execute(args)` | called by dsh | the real logic: when the model calls the tool dsh calls it, receives arguments → returns a data object; throwing becomes a tool error result |

**④ Lifecycle management: `apply` and automatic cleanup**

`export function apply(ctx, config)` is **the third of the three elements**: called by dsh when the plugin is activated — `ctx` is the service container dsh injects (`ctx.tools` comes from the inject declaration), `config` is the configuration merged per the Config schema. The core action is one line: `ctx.tools.register(tool)` hands the tool to dsh's central tool registry, making it visible to the model. Wrapping it in `ctx.effect` and returning it from apply makes the lifecycle binding explicit: registrations through ctx are all lifecycle effects — **when the plugin is uninstalled (removed / hot-reloaded), dsh automatically reclaims the registrations**, and the tool is removed from the registry together with the plugin, leaving no residue.

**What one invocation looks like**: the complete pipeline from "greet Zhang San" to "Hello, Zhang San!" — every step corresponds to a concrete field in the code:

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

(User: "greet Zhang San" → [Model] sees the tool list: say_hello + description + parameters (dsh automatically writes these three fields into the system prompt; execute/output are never shown to the model); the model relies on description to judge "should I call it" and on parameters (JSON Schema) to judge "how to pass arguments"; the model assembles the arguments: { name: 'Zhang San' } → dsh calls your execute(args): your logic validates name is non-empty → replaces {name} in the template; returns { greeting: 'Hello, Zhang San!' } — this must match the shape of output.schema, otherwise it is treated as a tool error → dsh calls your output.render(_args, value): you render the data into model-readable content blocks: [{ type: 'text', text: ... }] → [Model] sees "Hello, Zhang San!" → composes the reply to the user.)

Note the division of labor: **the model only sees `name` / `description` / `parameters`** (dsh filters by whitelist when assembling the request; `execute` / `output` never enter the model request) — the model decides "whether to call, how to pass arguments", your code decides "what happens after the call, what the model sees".

**The unchanging skeleton**: no matter how the agent generates it, details may change, but the three elements (`name` / `inject` / `apply`) and the required fields of `ctx.tools.register` (especially `output: { schema, render }`) do not change — that is the "structure" you are to take away. Compare with the dsh-segregation code of Step 1: the three elements and the register shape are exactly isomorphic; only the tool name and the execute logic differ. Read it together with the "Startup sequence" below: that one describes "what happens in what order", this one describes "which statement is responsible for what".

### Startup sequence (stringing the three files together)

dsh starts → reads `package.json` (finds the patch file) → the patch layer is merged into the plugin tree (inserting one entry) → `apply(ctx, config)` is called → the `say_hello` tool is registered → from then on the model can call it in chat ("greet Zhang San") → `execute` returns the data object → `output.render` renders it into text for the model to see.

**Contrast with the real plugin**: the dsh-segregation you build in Steps 1–4 has exactly the same three-file kit structure and `apply(ctx)` shape as here — the only differences are the tool name from `say_hello` to `run_schelling`, `execute` from "return a greeting" to "run a simulation", and the code body growing from a few lines to 200+. The three elements (`name` / `inject` / `apply`) and the required fields of `ctx.tools.register` (including `output: { schema, render }`) are exactly isomorphic in the dsh-segregation code of Step 1 — first understand this short one, then look for the same statements in the long one, corroborating each other. Understand the structure and run it once first; the long one is just "filling in the details".

## Section 4 · The two plugins of this lab: division of labor and relationship

In this lab you will command the agent to develop **two plugins** (corresponding to the two plugin types of Section 1):

| | ① dsh-segregation | ② dsh-schelling-ui |
|---|---|---|
| Type | host tool plugin | Client-UI plugin |
| How it is developed | **You**: command the agent to write the three-file kit and put it on disk (Steps 1–4) | **You**: command the agent to develop the workbench per a functional spec (Step 5) |
| Runs where | the dsh server process | the browser |
| Serves whom | **the model**: registers the `run_schelling` tool, called by the agent in chat | **the human**: a parameter-adjustable, clickable interactive workbench |
| Positioning | **audit tool**: any grid (≤40×40), fixed seed, JSON input/output, structured results | **exploration workbench**: large grids, rich parameters, watching emergence |

**Why two and not one**: the two plugin types run in different places and serve different objects, and learning this model happens to need two perspectives — the model needs a pair of "hands" (a tool: pass a JSON grid, get structured results, do audit checks), and the human needs a pair of "eyes and sliders" (a workbench: drag the threshold, adjust the density, watch thousands of individuals form clusters by themselves).

**The relationship between the two: two implementations of the same model.** They implement the same Schelling rules of Section 2, but are independent of each other: ① is seeded, accepts any JSON grid, returns structured results, for audit review; ② initializes randomly by density, has rich parameters, for intuitive exploration. This relationship determines the methodology of the Step 6 experiments —

- **The qualitative conclusions should agree**: on a small grid (≤40×40) run each once with the same parameters; both sides should show emergent segregation and should converge — if they don't match, one side has a bug
- **Verbatim agreement is not promised**: the two implementations may differ in rng usage, moving order, and initial-grid generation; the traces need not be step-identical — the differences themselves are discussion material
- The course repository also contains an **engineering-grade reference implementation** of ②: an isomorphic port of the host CORE + 18 port-test assertions, locking "same seed, same trace" down to verbatim mutual verification (see the "further reading" of Step 7). This lab does not require you to achieve it, but it shows how far "two implementations" can be locked down

**The division of labor in one sentence**: **the GUI handles fast exploration and intuition; the agent tool handles auditing and arbitrary grids.**

## Step 1 · Create the three-file kit

Create three files under `C:\dsh-work\dsh-segregation-demo\dsh-segregation\`. You don't need to type code yourself — paste the following three pieces of **verified, canonical source code** into a dsh web session and let the agent write them to disk verbatim. First send this instruction:

> 请在 `C:\dsh-work\dsh-segregation-demo\dsh-segregation\` 目录下创建三个文件：`package.json`、`cordis.patch.yml`、`index.js`。内容以我接下来贴给你的代码为准，**一字不改、原样写入**，保存为 UTF-8 无 BOM。三个文件都写完后，把每个文件的完整内容回显给我核对。

("Please create three files under `C:\dsh-work\dsh-segregation-demo\dsh-segregation\`: `package.json`, `cordis.patch.yml`, `index.js`. The content is the code I will paste to you next; **write it in verbatim, without changing a single character**, saved as BOM-free UTF-8. After all three files are written, echo the complete content of each file back to me for checking.")

Then paste the three code blocks in order (label each one "this is the content of xxx"):

`package.json` — the manifest declares `dsh.bundle`, the passport for "installed = mountable":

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

`cordis.patch.yml` — the patch layer this package contributes: inserting one entry into the plugin tree (the syntax is exactly the same as a profile's `cordis.patch.yml`; see Section 1 of `dsh-plugin-install-lab.md`):

```yaml
- insert:
    - id: segregation
      name: dsh-segregation
```

`index.js` — the plugin code body (the teacher has tested it line by line, 2026-12-17):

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

**Acceptance and understanding** (must be done after the agent writes the files to disk — the learning objectives are here, not in typing on the keyboard):

1. **Check**: the three files echoed by the agent match the code you pasted character by character, and there are no extra files in the directory (if it wrote them to disk with PowerShell, beware of the BOM — see the pit at the end)
2. **Recite**: close the document and say what each part of the three-file kit declares to dsh — `package.json` = the identity declaration and the `dsh.bundle` passport; `cordis.patch.yml` = the mounting blueprint for inserting entries into the plugin tree; `index.js` = the code body, whose `apply(ctx)` is called at startup and registers a tool for the model. If you can't say it, go back to the reading guide below and read again

**Code-structure reading guide** (understand each block before moving on):

- `export const name` / `export const inject = ['tools']` / `export function apply(ctx)` — the three elements of a cordis plugin: declare the name, declare which services to inject, be called at startup
- **Seeded randomness** `mulberry32(seed)`: the classic seeded pseudo-random number generator. "Random" is therefore no longer a black box — same seed, same trace; this is the baseline for auditable simulation results
- **Single-frame metrics** `segregationIndex()`: computes a frame's "health report" (same-type ratio, happy/unhappy counts), a pure function that can be unit-tested independently of dsh; the main loop calls it at every step to record the trace. The teacher's testing came with 14 assertions: an all-same grid converges in 0 steps, an integrated grid converges with agent count conserved, same seed is byte-identical, different seeds give different traces, a full checkerboard is cut off by maxSteps, 6 kinds of illegal input raise errors — all passing
- **Single-step evolution** `step()`: find unhappy agents → seeded random shuffle (decides who moves first) → move one by one. Note the "try-and-retract" writing: temporarily place the agent in an empty cell, compute whether it would be happy there, then retract; collect all candidate cells where "moving would bring happiness" and pick one at random
- **Main loop** `runSchelling()`: loops `step` until "nobody is unhappy" (converged) or `maxSteps` cutoff, recording the trace at every step
- **Tool-registration part** `ctx.tools.register({...})`: `parameters` is the JSON Schema shown to the model (it relies on this description to decide how to pass arguments); `output` **is required by dsh 0.3.0rc2** — `execute` returns a structured data object, `output.render` is responsible for rendering the data into text shown to the model (this shape follows dsh-cite's source `lib/tools.js`). The teacher's first version omitted `output`; the measured error looked like `tool "<the tool name you registered>" must declare output { schema, render, presentationMeta? }`, and the plugin entry failed to activate (`1 entry did not activate` in stderr) — errors are also information; record them in the deliverable

## Step 2 · Install (link mode)

The same command as Section 3 of `dsh-plugin-install-lab.md`, only the package is replaced with a local path. Send in a dsh web session:

> 请执行 `dsh plugin --profile web add C:\dsh-work\dsh-segregation-demo\dsh-segregation`，把命令输出原样给我。

("Please run `dsh plugin --profile web add C:\dsh-work\dsh-segregation-demo\dsh-segregation` and give me the command output verbatim.")

The agent runs the command for you while you watch the execution output — that is the living teaching material for the "four-step black box". Under the hood the command still walks the four steps described there, with one difference: the package source is a local path rather than npm — pnpm doesn't download or copy the source, but places a **directory junction (junction) pointing at your source directory** in `node_modules\dsh-segregation` (measured: `LinkType: Junction`). The manifest is your own source file: change the code, restart dsh, and it takes effect — the standard posture for plugin development.

> **Restart warning (the most important discipline of this lab)**: after installing a plugin you must restart `dsh web` for it to take effect (the plugin tree is synthesized at startup, no hot reload). **The restart can only be done by you in the terminal**: go to the terminal window running `dsh web`, Ctrl+C to stop it, and re-run the startup command. **Never let the agent restart it for you** — what it restarts is the very service you are connected to, and your session will drop on the spot (a drop is not a failure; for handling see "Stuck?" at the end).

## Step 3 · Verify (three observation points, all measured)

1. `profiles\web\package.json`: dependencies shows `link:C:/dsh-work/dsh-segregation-demo/dsh-segregation`, and bundles is likewise automatically appended (because the manifest declares `dsh.bundle`)
2. **A new layer appears in the plugin tree**: send in a GUI session — "运行 `<你的venv>\Scripts\dsh.exe --profile web --dump-config`，把输出里所有以 `# ==`  开头的层标题列给我" ("Run `<your-venv>\Scripts\dsh.exe --profile web --dump-config` and list me every layer title in the output that starts with `# ==`") (replace the venv path with the one on your own machine; the same question as evidence point 2 of Section 3 of `dsh-plugin-install-lab.md`, where the three command parts are also broken down). You should see `# == dsh-segregation`, with the patch-inserted `- id: segregation` entry below it
3. **The plugin really ran**: restart `dsh web` (**you do it yourself in the terminal**; see the restart warning of Step 2); the startup terminal should print `[segregation] plugin loaded!` — direct evidence that the code you commanded the agent to write to disk executes at dsh startup (measured: clean startup, zero errors in stderr)

## Step 4 · Have the agent call your tool

Send in a GUI session (grid 10 rows × 9 columns, including 33 empty cells):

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

("Please use the run_schelling tool to simulate the segregation evolution of this grid, with tolerance 0.4 and seed 42: …")

The agent will call the tool you registered; the returned text is (the execute→render pipeline, teacher-measured output, 2026-12-17):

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

(Tolerance 0.4, random seed 42: evolved 3 steps, converged (everyone happy). Initial grid: … Final grid: … Final: average same-type neighbor ratio 85.1%; happy 57, unhappy 0 (isolated 0). Trace (step:unhappy count): 0:40 → 1:10 → 2:1 → 3:0. Interpretation: the evolution has converged — no agent wants to move anymore. Note: even with a mild threshold, residential segregation emerges by itself; this is exactly the core conclusion of the Schelling model.)

Look at three places: ① the trace `0:40 → 1:10 → 2:1 → 3:0` — 40 unhappy at the start, cleared in 3 steps; ② compare the two grids: initially integrated, in the end the upper half clusters into an A patch and the lower half into a B patch — **nobody ordered "segregation"; segregation is the group consequence of the local rule "if unhappy, move"**; ③ tolerance is only 0.4 (satisfied when 40% of neighbors are the same type), yet the final average same-type ratio reaches 85.1% — this is exactly Schelling's original 1971 thesis: **mild individual preferences are enough to produce strong group segregation**.

(Verification-status note: plugin registration, the startup print, and the tool's returned content are all teacher-measured (the execute→render pipeline called directly from node); if the agent does not call the tool as prompted, first restart `dsh web` and then check the grid format — see "Stuck?" at the end.)

**(Bridge)** The model you just had the agent run does not live only in chat — Step 5 introduces the second plugin: an **interactive workbench you develop yourself**, turning it into a parameter-adjustable, clickable browser panel. Step 5 develops it; Step 6 uses it for the tiered experiments E1–E5.

## Step 5 · The interactive workbench: develop your own second plugin (dsh-schelling-ui)

The three-file kit of Steps 1–4 is the **host tool** you commanded the agent to write to disk (called by the model in chat). This step develops the second plugin mentioned in Section 4 — the **interactive workbench**: a dsh Client-UI plugin, package name `dsh-schelling-ui`, landing in `C:\dsh-work\dsh-segregation-demo\dsh-schelling-ui\`. It runs in the browser and serves you, not the model.

### 5.1 Functional spec: what the workbench should look like

Before starting, look at two public reference implementations (open in a browser, play with each for 5 minutes):

- **elysiatools "Schelling Segregation Model"**: https://elysiatools.com/zh/visualizations/schelling-segregation — large-scale interactive visualization (thousands of individuals); look at its **statistics panel**: steps / total moves / segregation index / happy share / unhappy count / total individuals (example: total individuals 4172, segregation index 87.5%, happy share 100.0%)
- **Nifty School (McCown) classroom version**: https://nifty.stanford.edu/2014/mccown-schelling-model-segregation/ — the classic teaching implementation; look at its **parameter design** (similarity threshold, red/blue ratio, empty-cell ratio, grid size, animation delay) and the organization of the Reset / Start buttons

Combining the two, your workbench should implement the following spec:

| Category | Item | Requirement |
|---|---|---|
| Parameter | Grid size | adjustable (e.g. 20×20 / 50×50 / 100×100 presets, or free input) |
| Parameter | Similarity tolerance threshold | 0–1, slider or input box |
| Parameter | Population density | the share of occupied cells (the rest empty), adjustable |
| Parameter | Steps per frame | animation speed: how many steps to advance per frame (or inter-frame delay) |
| Parameter | Random seed | integer; same seed → same initial layout — the baseline of reproducibility |
| Control | Reset distribution | regenerate a random integrated layout per the current density and seed |
| Control | Start simulation | start / pause; add "run to convergence" if you have capacity |
| Statistics | Statistics panel | six items: steps / total moves / segregation index / happy share / unhappy count / total individuals |

Two measurement conventions (the two sides must line up for the E5 cross-check):

- **Segregation index** = average same-type neighbor ratio — the same measure as ①'s `avgRatio` (see `segregationIndex()` in the Step 1 code)
- **Happy share** = happy count / total individuals

### 5.2 First make it installable: the minimal mountable skeleton

The mounting contract of a dsh Client-UI plugin is hard — the `dsh.client` declaration in `package.json`, the `window.__ModuleLoader__.load` contract of `lib/client.js`, React injected by the runtime, slot registration via `ctx.slots.inject` — get one place wrong and it won't install. So this step first gives you a **minimal skeleton** (four files): it has nothing to do with the Schelling model and proves only one thing — **this package installs, mounts, and the React interaction path is alive**.

Command the agent to write the following four files **verbatim, without changing a single character** into `C:\dsh-work\dsh-segregation-demo\dsh-schelling-ui\` (BOM-free UTF-8; note the `lib\` subdirectory). First send this instruction:

> 请在 `C:\dsh-work\dsh-segregation-demo\dsh-schelling-ui\` 目录下创建四个文件：`package.json`、`cordis.patch.yml`、`lib\index.js`、`lib\client.js`。内容以我接下来贴给你的代码为准，**一字不改、原样写入**，保存为 UTF-8 无 BOM。四个文件都写完后，把每个文件的完整内容回显给我核对。

("Please create four files under `C:\dsh-work\dsh-segregation-demo\dsh-schelling-ui\`: `package.json`, `cordis.patch.yml`, `lib\index.js`, `lib\client.js`. The content is the code I will paste to you next; **write it in verbatim, without changing a single character**, saved as BOM-free UTF-8. After all four files are written, echo the complete content of each file back to me for checking.")

Then paste the four code blocks in order (label each one "this is the content of xxx"):

`package.json` — note the `dsh.client` declaration: this is the Client-UI plugin's passport; without it the browser side cannot discover the package:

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

`cordis.patch.yml` — the same shape as ①'s patch layer:

```yaml
- insert:
    - id: schelling-ui
      name: 'dsh-schelling-ui'
```

`lib\index.js` — the host-side half, a no-op:

```js
// dsh-schelling-ui —— host 侧半身：no-op，只打一行日志。
// 它的作用：让 dsh 的 client-modules 扫描在启动时于插件树里发现本包，
// 进而按 package.json 的 dsh.client 声明挂载浏览器 bundle lib/client.js。
export const name = 'schelling-ui'

export function apply(ctx) {
  console.log('[dsh-schelling-ui] host plugin loaded!')
}
```

`lib\client.js` — the browser-side bundle: a minimal panel (only a counter button, proving the React path and the slot mounting are both alive):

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

Install (the same command as Step 2, only the package is replaced):

> 请执行 `dsh plugin --profile web add C:\dsh-work\dsh-segregation-demo\dsh-schelling-ui`，把命令输出原样给我。

("Please run `dsh plugin --profile web add C:\dsh-work\dsh-segregation-demo\dsh-schelling-ui` and give me the command output verbatim.")

**Restart** `dsh web` (you do it yourself in the terminal; the restart warning of Step 2), then verify the three observation points (same as Step 3):

1. `profiles\web\package.json`: dependencies shows `link:C:/dsh-work/dsh-segregation-demo/dsh-schelling-ui`, and bundles is likewise appended
2. `--dump-config` shows the `# == dsh-schelling-ui` layer
3. The startup log prints `[dsh-schelling-ui] host plugin loaded!`; the GUI sidebar shows a **red square "S" icon** labeled "**Schelling Model**"; clicking it opens a panel titled "Schelling Segregation Model · Interactive Workbench", and the "clicked n times" button is clickable and counts — **the React interaction is alive**

All three pass, and the "installable" gate is cleared. The point of the skeleton: the mounting contract has been verified by the course and locked down; all your development energy goes into **feature implementation**.

### 5.3 Then build it: command the agent to implement the spec

On top of the skeleton, have the agent implement the 5.1 spec item by item. Reference instruction template (send in a dsh web session):

> 在现有 `C:\dsh-work\dsh-segregation-demo\dsh-schelling-ui\` 插件上，实现谢林隔离模型交互工作台。仿真规则从 `C:\dsh-work\dsh-segregation-demo\dsh-segregation\index.js` 的 host CORE 移植（mulberry32 / validateGrid / sameRatioAt / step / runSchelling，与 ① 相同的四邻域规则）。功能规格：[把 5.1 的规格表贴在这里]。保持现有挂载契约（`dsh.client` 声明、ModuleLoader 契约、槽位注册）不变。每次改动后把文件落盘，并回显你改动的完整内容。

("On the existing `C:\dsh-work\dsh-segregation-demo\dsh-schelling-ui\` plugin, implement the Schelling segregation interactive workbench. Port the simulation rules from the host CORE of `C:\dsh-work\dsh-segregation-demo\dsh-segregation\index.js` (mulberry32 / validateGrid / sameRatioAt / step / runSchelling, the same four-neighborhood rules as ①). Functional spec: [paste the 5.1 spec table here]. Keep the existing mounting contract (`dsh.client` declaration, ModuleLoader contract, slot registration) unchanged. After each change, write the files to disk and echo the complete content of what you changed.")

Three key points in the instruction (acceptance discipline):

1. **The mounting contract must not be touched**: `dsh.client` in `package.json`, the `window.__ModuleLoader__.load` shape in `lib\client.js`, slot registration — touch them and it won't install (see "Stuck?" at the end)
2. **Model reuse**: have the agent read ①'s CORE and port it — only when the two implementations share a source does the E5 cross-check make sense
3. **One feature at a time**: parameter controls first, then the simulation loop, then the statistics panel; for each feature added, **restart yourself**, verify in the browser, then propose the next — this is the normal rhythm of "commanding an agent to develop", not generating everything in one go

### 5.4 Acceptance checklist

When your workbench reaches the following states, Step 5 is complete:

- [ ] All parameter items of 5.1 are adjustable; "Reset distribution" regenerates the layout by density + seed
- [ ] The "Start simulation" button: click to start evolution, click again to pause; the grid is visible and updates frame by frame
- [ ] The statistics panel has all six items: steps / total moves / segregation index / happy share / unhappy count / total individuals
- [ ] With a fixed seed, clicking "Reset distribution" gives an exactly identical initial layout (reproducible)
- [ ] Running to convergence with default parameters: A/B each form clusters (emergence)

(It doesn't have to be all correct in one go — using this checklist to command the agent to fill gaps is also a legitimate acceptance loop.)

## Step 6 · The tiered experiment route (E1–E5)

Design principle: **from following along to designing yourself** — E1 follow along (baseline run), E2–E3 parameter exploration, E4 predict-then-verify (chat tool), E5 cross-check of the two implementations. Each proceeds as "operate → observe → record (write into your own deliverable)"; E2–E5 give only observation questions — you produce the answers by running them.

### E1 · Baseline run (~5 minutes)

Operate: open the workbench → use the default parameters (or a set of your own, clearly noted) → click "Start simulation" → watch the evolution until convergence (or enough steps).

Record the six items of the statistics panel: steps / total moves / segregation index / happy share / unhappy count / total individuals.

Observation questions:

- Starting from an integrated layout, after how many steps do A/B begin to form clusters?
- What is the final happy share? Does the final segregation index support Schelling's "mild preferences → strong segregation" conclusion?
- Total moves vs. total individuals: on average, how many times did each individual move?

### E2 · Threshold exploration

Operate: keep the other parameters unchanged, lower the threshold (e.g. 0.3) and run once, raise it (e.g. 0.6) and run again (change parameters → reset distribution → start simulation).

Observation questions:

- How many steps did each take to converge? Which threshold converges faster?
- Which final segregation index is higher?
- "Mild individual preferences ≠ mild group results" — under which threshold is segregation more "extreme"?

### E3 · Density and scale exploration

Operate: set the population density near full (e.g. 0.9), open the grid size to the large preset (thousands of individuals), and run once; then lower the density (e.g. 0.5) and run again.

Observation questions:

- As density rises, how does the convergence step count change? What happens when empty cells are scarce (hint: recall ①'s checkerboard case — what happens when there is nowhere to move)?
- From dozens to thousands in scale, did the time needed for emergence and the final pattern change?
- This is a scale the workbench can handle but ① (≤40×40) cannot — what does it say about the division of labor between the two plugins?

### E4 · Prediction before verification (done in chat, with ①'s tool)

The workbench handles exploration; the chat tool handles verification. **This is the use of "any grid"**: run_schelling's `grid` parameter accepts any "array of arrays" up to 40×40 (each cell `"A"`/`"B"`/`"."`) — just write it into the chat prompt —

1. **The checkerboard does not converge**: first **write down** your prediction — what will happen with the following 6×6 full checkerboard (A/B alternating, no empty cells) + tolerance 0.8? Then send the grid to run_schelling to verify:
   > 请用 run_schelling 工具模拟这个网格，tolerance 用 0.8，seed 用 42：
   > [["A","B","A","B","A","B"],
   > ["B","A","B","A","B","A"],
   > ["A","B","A","B","A","B"],
   > ["B","A","B","A","B","A"],
   > ["A","B","A","B","A","B"],
   > ["B","A","B","A","B","A"]]

   ("Please use the run_schelling tool to simulate this grid, with tolerance 0.8 and seed 42: …")

   Observe: no empty cells, nobody can move → the report says "reached maxSteps without converging", honestly cut off.
2. **maxSteps=1 cutoff**: rerun Step 4's integrated grid with maxSteps=1; read the "not converged" report and interpretation.

Observation question: what information does the "not converged" report give the user that a "silent freeze" cannot? (Why simulation should set a patience limit and report honestly.)

### E5 · Cross-check of the two implementations

Operate: pick a small grid (≤40×40, e.g. Step 4's 10×9 grid or one of your own), fixing the same tolerance and seed:

1. Write the grid as JSON and send it to run_schelling in chat; record the trace and final statistics
2. Reproduce the same layout in the workbench (click it in by hand, or have the agent add an "import JSON grid" feature), run with the same parameters, and record the six items of the statistics panel

Judgment criteria (note: **verbatim agreement is not required**):

- **The qualitative conclusions should agree**: both sides should show emergent segregation, both should converge (or both fail to converge)
- **Step-by-step differing traces are expected**: the two implementations may differ in rng usage, moving order, and initial-grid generation — write into the deliverable "which implementation differences you think would cause the traces to diverge"
- **If one side has a bug** (e.g. ① clearly converges while the workbench does not converge at all): first check whether the parameters are aligned, then check the rules ported into the workbench

What you learn: "two implementations of the same model" is a feature, not a defect — independent implementations corroborating qualitative conclusions is the norm in social-simulation research; the engineering-grade reference implementation in the course repository (Step 7) is the kind that locks "same seed, same trace" down to verbatim agreement.

## Step 7 · Extensions and challenges

In link mode, after changing code a **restart is enough** — no reinstall needed.

- **Student exercise · allow only 1 unhappy agent to choose per step** (change "parallel update" to "sequential update"): in Step 1's `step()`, all unhappy agents determined at the start of the step each make one "move or not" choice in random order — this is a variant of "parallel update"; real individual decisions are often sequential: at any moment only a few people (even one person) are moving. Command the agent to change ①'s `step()`:
  > 请把 `C:\dsh-work\dsh-segregation-demo\dsh-segregation\index.js` 里 `step()` 的规则改成：每一步只允许 1 个不满意者做选择——从本步的不满意者里随机挑一个，把它搬到一个"搬后会满意"的空格，其余不满意者本步不动；其余规则（四邻域、阈值判定、试探-撤回、种子随机、maxSteps 截断）全部保持不变。改完把 `step()` 的完整代码回显给我。

   ("Please change the rule of `step()` in `C:\dsh-work\dsh-segregation-demo\dsh-segregation\index.js` to: each step allows only 1 unhappy agent to make a choice — pick one at random from this step's unhappy agents, move it to an empty cell where it "would be happy after moving", and the other unhappy agents do not move this step; all other rules (four-neighborhood, threshold judgment, try-and-retract, seeded randomness, maxSteps cutoff) remain unchanged. After the change, echo the complete code of `step()` back to me.")

   After the change, **restart `dsh web` yourself** and rerun the Step 4 gold standard (tolerance 0.4, seed 42, the same grid), comparing against the teacher's measurements (2026-12-18):
   | | Original rule: every unhappy agent moves once | New rule: only 1 unhappy agent moves per step |
   |---|---|---|
   | Trace | 0:40 → 1:10 → 2:1 → 3:0 | 0:40 → 1:38 → … → 31:0 (long and slow, with reversals in between) |
   | Convergence steps | 3 steps | 31 steps |
   | Final segregation index | 85.1% | 88.8% |

   (Also tested with tolerance 0.3/0.6 and different seeds: the original rule converges in 2–5 steps, the new rule in 19–50 steps, and the final segregation index is high on both sides — **the qualitative conclusion is unchanged; only the process changes**.)

   Observation questions (write into the deliverable):
   - Does convergence get faster or slower? By how much? Why?
   - Did the shape of the unhappy-count decline curve change? The new rule has reversals (e.g. at step 9 the unhappy count rises from 26 back to 27) — why can a "well-meaning" move briefly make the situation worse?
   - Did the final segregation pattern change? Does this exercise change the "process" or the "result"?
   - Which social-simulation concept does this correspond to? (Hint: parallel update vs. sequential/asynchronous update — the time scale of individual decisions.)

   When done, don't forget: ② the workbench is an independent implementation and will not change along with ① — this is exactly what verifies Section 4's "two implementations of the same model". If you later want to do an E5-type comparison, first change ① back to the original rule, or make sure the two sides use the same measure.
- **Free exploration · the "Create your plugin" button** (teacher-tested 2026-12-17): the dsh web sidebar has a "Create your plugin" entry — clicking it presets the prompt "创建一个带左侧栏入口的 DSH 插件。" ("Create a DSH plugin with a left-sidebar entry.") in the chat input box; after sending, the agent in the session takes over and freely generates the plugin code. Note the contrast with the formal path: the code the agent freely generates **is different every time**, and whether the mounting contract is correct is up to luck — so it suits after-class free exploration (seeing what structures the agent can still build, whether it installs), while **the formal lab still takes the "skeleton + spec" route**. Controlled reproduction vs. free generation — the division of labor between the two is exactly what this lab wants you to appreciate
- **Further reading · the course-version workbench** (course repository `ai4s\weeks\week07\dsh-schelling-ui\`, engineering-grade reference implementation, not installed by this lab): if you want to see how far "two implementations of the same model" can be locked down, read it —
   - Two-sided package structure: `lib/index.js` the host-side half (a no-op, printing one log line, proving this package is loaded as a Loader entry — its key role is to let the client-modules scan discover this package in the plugin tree at startup, and thereby mount the browser bundle per the `dsh.client` declaration in `package.json`); `lib/client.js` the browser-side bundle
   - Its CORE is an **isomorphic port** of ①'s CORE (the same four-neighborhood, the same Fisher–Yates order, the same rng consumption order), with a built-in `runSelfCheck()` self-check (automatically comparing against the Step 4 gold standard at load time) — achieving verbatim mutual verification of "same seed, same trace"
   - `port-test.mjs`: a Node-side comparison test — it materializes the bundle with a stub environment (a fake `window.__ModuleLoader__` + a React stub), then compares the outputs of the browser CORE and the host CORE: 7 sets of grids deep-compared, single-step interaction paths, reproducibility/divergence, error messages verbatim-identical, component-rendering smoke — 18 assertions in total. Send in a dsh web session: > 请运行 `node <课程仓库路径>\ai4s\weeks\week07\dsh-schelling-ui\port-test.mjs`，把输出原样给我 ("Please run `node <course-repo-path>\ai4s\weeks\week07\dsh-schelling-ui\port-test.mjs` and give me the output verbatim") (the host path defaults to your `C:\dsh-work\dsh-segregation-demo\dsh-segregation\index.js`; no argument needed). Have the agent run it once and appreciate "how porting fidelity is locked down by machine"

## Step 8 · Uninstall and cleanup

Have the agent execute in a dsh web session:

```powershell
dsh plugin --profile web remove dsh-segregation
dsh plugin --profile web remove dsh-schelling-ui
```

(Those who never installed the workbench can skip the second line.) After uninstalling, you must likewise **restart `dsh web` yourself in the terminal** for it to take effect. The web profile directory itself is **not deleted** (it is the web profile used by the course; this lab only installs/uninstalls packages within it — there is a unified cleanup checklist at the end of Section 5 of `dsh-plugin-install-lab.md`).

> **The BOM pit when writing JSON/YAML** (stepped on in measurement, 2026-12): PowerShell's `Set-Content -Encoding UTF8` writes a BOM header, and dsh reports `SyntaxError: Unexpected token` when parsing the manifest, rejecting the installation. When having the agent write files to disk, the instruction must state "UTF-8 without BOM" (the Step 1 instruction template already includes it); if writing by hand with PowerShell, use `[System.IO.File]::WriteAllText($path, $text, (New-Object System.Text.UTF8Encoding($false)))`.

## Mechanism summary (development-oriented)

- **The roles of the three-file kit**: the manifest (`package.json`) = the identity declaration, the `dsh.bundle` field is the passport for "installed = mountable"; `cordis.patch.yml` = the mounting blueprint, `insert` inserts entries into the plugin tree; `index.js` = the code body, whose `apply(ctx)` is called at startup and registers a tool for the model
- The four-step black box of `dsh plugin add` holds equally for self-made packages (see Section 3 of `dsh-plugin-install-lab.md`); the only difference is that a local path goes through a junction — change the source, restart, done, no reinstall
- `ctx.tools.register` requires `output: { schema, render }`: `execute` returns a structured data object, `render` renders it into text shown to the model (a hard constraint of dsh 0.3.0rc2; omit it and you get `must declare output` and the entry fails to activate)
- **Seeded randomness is the baseline for auditable simulation**: `mulberry32(seed)` makes "random" reproducible — same seed, same trace. When writing a simulation, fix the seed first, then talk about results
- **Convergence cutoff is an engineering necessity**: the Schelling model does not guarantee finite-step convergence (a full checkerboard never converges); `maxSteps` is the patience limit, and "not converged" must be reported honestly — this is also the embryo of "quality control embedded in simulation"
- **Two implementations of the same model**: ① the host tool (feeding the model: seeded randomness, any JSON grid ≤40×40, structured results) and ② the browser workbench (feeding the human: large grids, density-based initialization, rich parameters) are two independent implementations of the same rules — the qualitative conclusions should agree, verbatim agreement is not promised (rng usage / moving order / initial grid differences are all legitimate reasons). The course repository's reference implementation shows the other end: an isomorphic port + 18 port-test assertions lock the "two implementations" into "one core", achieving verbatim mutual verification of same seed, same trace
- **The division-of-labor principle**: the GUI handles fast exploration and intuition (dragging sliders, adjusting density, watching thousands of individuals emerge), the agent tool handles auditing and arbitrary grids (≤40×40); the two implementations corroborate qualitative conclusions on small grids (E5)
- **The agent as executor**: file creation, installation, and uninstallation are all done by the agent in the dsh web session; you are responsible for instructions, acceptance, and understanding; but **the right to restart always stays in your own hands** — an agent restarting dsh web = killing your own session (a drop is expected behavior, not a failure)
- The plugin you write has **the same privileges as first-party plugins** — if you share/publish it to others, the installer faces the same supply-chain problems (the red lines of Section 5 of `dsh-plugin-install-lab.md`); when publishing, remember to declare the compatible dsh version range with `engines.dsh`

## Stuck? (development-oriented)

- **Tool registration fails** `must declare output { schema, render, presentationMeta? }` → `ctx.tools.register` in dsh 0.3.0rc2 requires `output`: `execute` returns a structured data object, `output.render` renders it into text (the Step 1 skeleton is exactly this shape; you will see `1 entry did not activate` in stderr)
- **The agent says it cannot find the run_schelling tool** → ① restart `dsh web` (the plugin tree is synthesized at startup, no hot reload); ② confirm the `# == dsh-segregation` layer in `--dump-config`; ③ check that the grid you gave is an "array of arrays" and each cell is only `"A"`/`"B"`/`"."`
- **No "Schelling Model" in the sidebar** → ① restart `dsh web` (the plugin tree is synthesized at startup, no hot reload); ② confirm the `# == dsh-schelling-ui` layer in `--dump-config`; ③ confirm the install path is `C:\dsh-work\dsh-segregation-demo\dsh-schelling-ui` (the one you developed yourself)
- **The panel won't open / opens blank / there is a sidebar icon but no panel** → the host half loaded but the browser bundle did not mount: check three things — whether the `dsh.client` declaration in `package.json` is there, whether the `window.__ModuleLoader__.load` contract in `lib\client.js` matches the skeleton (id, factory(require), returns { inject, apply }), and whether you restarted after the change. Compare section by section against the course repository reference implementation (`ai4s\weeks\week07\dsh-schelling-ui\lib\client.js`)
- **GUI and chat results don't match** → ① first check whether the parameters are aligned: grid, threshold, seed, density; ② parameters aligned but results differ — expected: the two plugins are two implementations of the same model (rng usage / moving order / initial-grid generation may differ); verbatim agreement is not promised, what should agree is the qualitative conclusions (segregation emerges, converged or not) — write the differences into the deliverable (E5); ③ only the chat side requires reproducibility with the same grid + same seed; if it can't reproduce, check whether the seed is fixed
- **Every run gives different results** → the seed is not fixed: confirm the prompt gave a seed (or use the code's default seed=42); the same seed necessarily gives the same trace — that is the design purpose of `mulberry32`
- **Reports "reached maxSteps without converging"** → not necessarily a bug: when the grid is full with no empty cells nobody can move (see the Step 6 E4 checkerboard experiment); or the tolerance is too high. Increase maxSteps, lower the tolerance, and try again
- **Grid too large / trace too long** → the grid cap is 40×40; when the trace exceeds 12 steps, render automatically elides the middle (showing the first 8 steps and the last 3)
- **Changed the code but it doesn't take effect** → in link mode you must **restart** `dsh web` (the plugin tree is synthesized at startup, no hot reload); confirm you edited the source directory `C:\dsh-work\dsh-segregation-demo\dsh-segregation\` (host) or `...\dsh-schelling-ui\` (workbench) — the two in node_modules are junctions pointing at them, not copies
- **Installation rejected** `Cannot validate installed package ... SyntaxError` → a BOM header (see the pit above); rewrite the file without BOM
- **The file the agent wrote to disk won't install / reports** `SyntaxError` → most likely the encoding went wrong (BOM header) or characters were altered: have the agent re-save as BOM-free UTF-8 and check it character by character against the canonical source you pasted
- **The session suddenly drops / the page can't connect** → you had the agent restart `dsh web` — what it restarted is the very service you are connected to. Expected behavior: go back to the terminal, re-run the startup command, refresh the browser and log in again
- Installation-type problems (`'pnpm' 不是内部或外部命令`, compression conflicts, port occupied, etc.) → see "Stuck?" at the end of `dsh-plugin-install-lab.md`
- Stuck → ask AI (attach the error) → help from classmates → raise your hand to the teacher

**Completion markers**: you saw with your own eyes the `console.log` you commanded the agent to write to disk printing at dsh startup; you saw your registered tool called by the agent in a GUI session; you can point at the three-file kit and say what each file declares to dsh; you can command the agent in a dsh web session through the full flow of create → install → invoke → uninstall; **the workbench was developed by you**: parameters adjustable (grid size / threshold / density / steps per frame / seed), "Start simulation" runs, the statistics panel has all six items; you can independently complete E1–E5; you can state the division of labor between the two plugins, and why "two implementations of the same model" do not promise verbatim agreement.