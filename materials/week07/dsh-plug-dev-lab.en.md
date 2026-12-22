# Week 07 · dsh Plugin-Development Lab: write your own social-simulation tool plugin (dsh-plug-dev-lab)

> This document is the **development volume (the provider's side)** of the plugin lab: in `dsh-plugin-install-lab.md` you were a plugin **consumer** (installing the third-party plugin dsh-cite into the `web` profile); in this one you become a **provider** — you direct the agent in a dsh web session to create a mini social-simulation tool plugin dsh-segregation (a Schelling segregation dynamics simulator), register a tool for the model, and have the agent call it in a GUI session. **All experiments run on the `web` (GUI) profile.**
>
> *Translator's note: all code blocks in this document are the teacher-verified verbatim source and are intentionally kept byte-identical to the Chinese edition (including Chinese comments and strings), because the lab discipline is "write it verbatim, change nothing" — do not retype or "clean up" the code.*

## Lab objectives

- Be able to say what each of the three dsh plugin files (`package.json` manifest / `cordis.patch.yml` / `index.js`) declares to dsh
- Be able to say where dsh's two plugin types (host tool / Client-UI) run and whom they serve, plus the division of labor and relationship between this lab's two plugins
- Be able to direct the agent in a dsh web session through the full create → install → invoke → uninstall loop of a plugin, and accept the on-disk results
- Be able to read the `ctx.tools.register` way of registering a tool for the model, including the `output: { schema, render }` declaration required by dsh 0.3.0rc2
- Know how to install a plugin from a local path (link mode) and verify "installed = mounted" at three observation points
- Be able to make the agent call your registered tool in a GUI session
- Be able to develop a second plugin yourself (the dsh-schelling-ui workbench): direct the agent to implement an interactive workbench to a functional spec, do parameter exploration, and cross-check against the host tool
- Be able to explain "two implementations of the same model": why the qualitative conclusions on both sides should agree, why verbatim agreement is not promised, and where differences may come from
- Be able to understand the dynamic evolution of the Schelling model: unhappy agents move step by step, and residential segregation "emerges" from the interaction rules — nobody ever gave an order to segregate
- Be able to understand two engineering points of simulation: seeded randomness (same seed → reproducible results) and convergence truncation (maxSteps, honestly reporting "not converged")

## Prerequisites (three)

1. You have read Sections 1 and 2 of `dsh-plugin-install-lab.md` (the profile mechanism); on **your own machine** deepseek-harness is installed (the `dsh` command works inside the venv), and you have agreed on `$env:DSH_HOME="C:\dsh-work\dsh-home-w7"` — machines differ but the path name is the same, so every command in this document works as-is
2. You know that the agent in a dsh web session can write files and run commands for you — the "hands-on" part of this lab is done by it; you are responsible for instructions, acceptance and understanding (VS Code / Cursor optional, for browsing and checking files; for why UTF-8 without BOM matters so much, see the pit at the end of this document)
3. The course repository is local and you know where `ai4s/weeks/week07/` is — the repo also contains the course-version workbench `dsh-schelling-ui` and its test script, for comparison in the "advanced reading" of Step 7 only (this lab does not install it)

---

## Section 1 · What is a dsh plugin: essence and composition

**The essence in one sentence**: a dsh plugin is a **package that declares itself to dsh** — the manifest declares "who I am, what I declare", the patch layer declares "where to mount me in the plugin tree at startup", and the code body is what actually runs. Every dsh startup synthesizes the patch layers of all packages, in list order, into a plugin tree, on which plugins are mounted and activated. In `dsh-plugin-install-lab.md` you were the consumer (installing a third-party plugin into a profile); in this document you switch to the provider's identity: build one yourself.

**Composition: the three-file kit** (the official tutorial structure; host plugin ① of this lab is exactly these three; the Client-UI workbench ② is a two-sided variant of the trio — four files, see Step 5):

| File | Role | What it declares to dsh |
|---|---|---|
| `package.json` | manifest, the identity declaration | Package name/version/entry; `dsh.bundle.patch` points at the patch file — **the passport for "installed and mountable"** |
| `cordis.patch.yml` | patch layer, the mounting blueprint | Which entries to insert into the plugin tree at startup (syntax identical to the profile's patch file) |
| `index.js` | the code body | The `apply(ctx)` called at startup — this is where you contribute services to dsh (e.g. register a tool for the model) |

**Two plugin types** — this is why this lab builds two plugins (expanded in Section 4):

| Type | Where it runs | Whom it serves | How it's declared | Corresponds to in this lab |
|---|---|---|---|---|
| **Host plugin** | The dsh server process | The model | Injects services via `ctx.tools.register` etc. | ① dsh-segregation (you develop it) |
| **Client-UI plugin** | The browser | The human | The `dsh.client` declaration in `package.json` declares the browser bundle | ② dsh-schelling-ui (you develop it) |

The `ctx.tools.register` on the host-plugin row is the plugin's entry point for handing a tool to the model: once registered inside `apply(ctx)`, the model in the chat can see it and call it — the plugin's capability is thereby wired into the deepseek harness (unpacked in Section 3 and Step 1).

## Section 2 · The Schelling segregation model: from the 1971 paper to this lab

**The model**: on a residential grid, two types of agent (denoted `"A"` and `"B"` in this lab) coexist with empty cells. Each agent looks only at its own four-neighbors (up/down/left/right, the von Neumann neighborhood): if the share of same-type neighbors among occupied ones falls below a tolerance threshold, the agent is "unhappy"; unhappy agents one by one move to an empty cell where they "would be happy after moving", until everyone is happy (converged) or a step limit maxSteps truncates the run. That is the entire rule set to implement — simple enough to explain on one page, yet enough to let "segregation" grow by itself. The tool (`run_schelling`) returns initial/final grid snapshots, a step-by-step trace and an interpretation.

**The paper**: Thomas C. Schelling, "Dynamic Models of Segregation", *Journal of Mathematical Sociology*, 1971, 1(2): 143–186. Research from his Harvard years, funded by RAND (first issued in 1969 as report RM-6014-RC), cited about 5,000 times. The abstract of the core conclusion says it more forcefully than most textbooks:

> "The systemic effects are found to be overwhelming: there is no simple correspondence of individual incentive to collective results. Exaggerated separation and patterning result from the dynamics of movement."
> (The systemic effects are overwhelming: there is no simple correspondence between individual incentives and collective results. Exaggerated separation and patterning arise from the dynamics of movement.)

Two points especially worth the attention of social-science PhD students: first, the paper's analysis is "abstract enough" — the A/B dichotomy can be substituted with any identifiable dichotomy (race, income, language, teacher–student...), leaving the model structure unchanged; second, the paper also provides a "tipping point" analysis for neighbors, and the tipping concept thereby entered urban segregation research and has been cited repeatedly.

**The person**: Thomas C. Schelling (1921–2016). Economist; BA from UC Berkeley, PhD from Harvard; served the Marshall Plan and the Truman White House; a RAND consultant; joined the Harvard Economics Department in 1958 and helped found the Harvard Kennedy School (one of its "founding fathers"); moved to the University of Maryland in 1990, teaching until retirement. Awarded the Nobel Memorial Prize in Economic Sciences in 2005 (shared with Robert Aumann, citation: "for having enhanced our understanding of conflict and cooperation through game-theory analysis"). His *The Strategy of Conflict* (1960), written against the backdrop of nuclear arms competition, turned game theory into a full-framework book for social science, leaving counter-intuitive insights like "the power of commitment" and "cutting off your own options can strengthen your negotiating position"; *Micromotives and Macrobehavior* (1978) made "deriving macro social patterns from individual micro motives" a consistent method. This 1971 paper is widely regarded as the earliest prototype of agent-based modeling (ABM) in the social sciences — decades before the word "ABM" appeared. He was known for arguing in "plain and elegant English" and rejecting mathematical piling-on.

**Why we chose it as a course experiment**: it is the most classic micro-model of social simulation, and one experiment gives you three things —

1. **Emergence**: starting from a mixed layout, a few steps later A and B each form contiguous patches — nobody gave the order to "segregate"; segregation is the group-level consequence of the local rule "move if unhappy"
2. **Schelling's core conclusion**: when the tolerance threshold is mild (e.g. 0.4: 40% same-type neighbors is enough to be happy), strong segregation still emerges — mild individual preference ≠ mild group outcome
3. **Reproducibility**: fix the random seed and two runs of the same simulation are byte-for-byte identical — the bottom line for auditable simulation results

These three map exactly onto the three fundamental skills of social-simulation research: mechanism design, conclusion interpretation, and result auditing.

## Section 3 · The minimal plugin case: one complete, running plugin

Before building anything, first make a **minimal complete plugin**. This time no code is given — only a prompt: paste the instruction below into a dsh web session and let the agent create it for you. It has nothing to do with the Schelling model; its only job is to show you the complete shape of a plugin clearly: the three-file-kit table of Section 1 is redeemed one row at a time here.

The plugin lands under this lab's working directory `C:\dsh-work\dsh-segregation-demo\` (the ① of Steps 1–4 and the ② of Step 5 all land in its subdirectories):

> 帮我做一个最小的 dsh 插件，功能是在聊天里跟指定的人打招呼：用三件套结构创建在 `C:\dsh-work\dsh-segregation-demo\dsh-mini-hello\` 目录下。插件要注册一个叫 `say_hello` 的工具——它有一个 `name` 参数（要打招呼的人的名字），调用时传入，它返回一句对这个人的友好问候（比如「你好，张三！」）。做好之后，我在 dsh web 聊天里说「跟张三打个招呼」，agent 应该能认出「张三」是要打招呼的人、调 `say_hello` 把问候回给我。创建完把做出来的文件给我看看。

(English gloss of the prompt — in class the Chinese original above is what you send: "Make me a minimal dsh plugin whose function is to greet a specified person in chat: create it with the three-file structure under `C:\dsh-work\dsh-segregation-demo\dsh-mini-hello\`. The plugin must register a tool called `say_hello` — it takes one `name` parameter (the name of the person to greet), passed at call time, and returns a friendly greeting to that person (e.g. 'Hello, Zhang San!'). Afterwards, when I say 'say hello to Zhang San' in dsh web chat, the agent should recognize 'Zhang San' as the person to greet, call `say_hello`, and give me the greeting back. When done, show me the files you created.")

The agent will generate the plugin on the spot. Note: **the code the agent generates is different every time** — that's fine; what you need from this step is not "that piece of code" but "that structure".

### After it's done, do three things

**One. Ask what files it created.** Send in the session:

> 你刚才创建了哪些文件？把所有路径列给我。

("Which files did you just create? List me all the paths.")

Check against the three-file-kit table of Section 1 — a minimal complete plugin should have exactly three files, no more, no less.

**Two. Have the agent echo each file, and read along yourself.** Send:

> 把每个文件的完整内容显示给我，并各用一句话说明它向 dsh 声明了什么。

("Show me the complete content of each file, and explain in one sentence each what it declares to dsh.")

Read along and check three places (corresponding to the three rows of the Section 1 table):

- `package.json`: you can find the `"dsh": { "bundle": ... }` declaration — the passport for "installed and mountable"
- `cordis.patch.yml`: which entry it inserted into the plugin tree — what the id is, which package it points at
- `index.js`: the three elements `export const name` / `export const inject` / `export function apply(ctx)`; how `ctx.tools.register` is written inside apply — `parameters` is the JSON Schema the model reads (the model uses it to decide how to pass arguments), and `output: { schema, render }` is mandatory in dsh 0.3.0rc2

**Three. Install it and run it.** Same command as Step 2; run the full flow once on the mini plugin first:

1. Send in the session:
   > 请执行 `dsh plugin --profile web add C:\dsh-work\dsh-segregation-demo\dsh-mini-hello`，把命令输出原样给我。

   ("Please run `dsh plugin --profile web add C:\dsh-work\dsh-segregation-demo\dsh-mini-hello` and give me the command output verbatim.")
2. **You restart `dsh web` yourself in the terminal** (the plugin tree is synthesized at process start, no hot reload — the restart warning of Step 2). After restarting, first ask the agent "which line of the startup log is your load message", then compare with the startup log to confirm the plugin was really loaded.
3. Say in chat "**say hello to Zhang San**" — the agent should call `say_hello`, and you should see a greeting in the reply. That is "it runs": the model sees the tool → calls it → `execute` returns data → `output.render` renders it into text.

If it doesn't run (no log, tool not callable), send the symptom back to the agent and have it check and fix against the three places above — this is itself a practice in "directing an agent to debug". When done, have the agent remove it per Step 8; don't leave it in the profile.

### Startup sequence (tying the three files together)

dsh starts → reads `package.json` (finds the patch file) → the patch layer is synthesized into the plugin tree (inserting one entry) → `apply(ctx)` is called → the `say_hello` tool is registered → from then on the model can call it in chat ("say hello to Zhang San") → `execute` returns a data object → `output.render` renders it into text for the model to see.

**Contrast with the real plugin**: the dsh-segregation you build in Steps 1–4 has exactly the same three-file structure and `apply(ctx)` shape as here — the only differences are the tool name changing from `say_hello` to `run_schelling`, `execute` changing from "return a greeting" to "run a simulation", and the code body growing from a few lines to 200+. Read the structure first and run it once; the long version is just "filling in the details".

## Section 4 · This lab's two plugins: division of labor and relationship

In this lab you direct the agent to develop **two plugins** (corresponding to the two plugin types of Section 1):

| | ① dsh-segregation | ② dsh-schelling-ui |
|---|---|---|
| Type | host tool plugin | Client-UI plugin |
| How to develop | **You**: direct the agent to write the three-file kit and land it on disk (Steps 1–4) | **You**: direct the agent to develop the workbench to spec (Step 5) |
| Where it runs | The dsh server process | The browser |
| Whom it serves | **The model**: registers the `run_schelling` tool, called by the agent in chat | **You**: an interactive workbench with adjustable parameters and clickables |
| Positioning | **Audit tool**: arbitrary grids (≤40×40), fixed seed, JSON in/out, structured results | **Exploration workbench**: big grids, rich parameters, watch emergence |

**Why two, not one**: the two plugin types run in different places and serve different objects, and learning this model requires exactly two perspectives — the model needs a pair of "hands" (a tool: pass a JSON grid, get structured results, do audit checks), and the human needs a pair of "eyes and sliders" (a workbench: drag the threshold, adjust density, watch thousands of individuals self-organize into patches).

**The relationship: two implementations of the same model**. They implement the same Schelling rules of Section 2, but independently: ① is seeded, accepts any JSON grid, returns structured results, for audit review; ② initializes randomly by density, has rich parameters, for intuitive exploration. This relationship determines the methodology of Step 6's experiments —

- **Qualitative conclusions should agree**: on small grids (≤40×40) with the same parameters, both sides should show emergent segregation and both should converge — if they don't match, one side has a bug
- **Verbatim agreement is not promised**: the two implementations' rng usage, moving order and initial-grid generation may differ, so traces need not be step-identical — the differences themselves are discussion material
- The course repository has an **engineering-grade reference implementation** of ②: an isomorphic port of the host CORE + 18 port-test assertions, locking "same seed, same trace" down to verbatim cross-verification (see "advanced reading" in Step 7). This lab does not require it, but it shows how far "two implementations" can be locked down

**Division of labor in one sentence**: **the GUI is responsible for fast exploration and intuition; the agent tool is responsible for auditing and arbitrary grids.**

## Step 1 · Create the three-file kit

Create three files under `C:\dsh-work\dsh-segregation-demo\dsh-segregation\`. You don't need to type code yourself — paste the following three pieces of **verified source code** into a dsh web session and have the agent write them to disk verbatim. Send this instruction first:

> 请在 `C:\dsh-work\dsh-segregation-demo\dsh-segregation\` 目录下创建三个文件：`package.json`、`cordis.patch.yml`、`index.js`。内容以我接下来贴给你的代码为准，**一字不改、原样写入**，保存为 UTF-8 无 BOM。三个文件都写完后，把每个文件的完整内容回显给我核对。

("Create three files under `C:\dsh-work\dsh-segregation-demo\dsh-segregation\`: `package.json`, `cordis.patch.yml`, `index.js`. The content is defined by the code I paste next — **write it verbatim, change nothing**, save as UTF-8 without BOM. After all three files are written, echo the complete content of each file back to me for checking.")

Then paste the three code blocks in order (prefacing each with "this is the content of xxx"):

`package.json` — the manifest declares `dsh.bundle`, the passport for "installed and mountable":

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

`cordis.patch.yml` — the patch layer this package contributes: insert one entry into the plugin tree (syntax identical to the profile's `cordis.patch.yml`, see `dsh-plugin-install-lab.md` Section 1):

```yaml
- insert:
    - id: segregation
      name: dsh-segregation
```

`index.js` — the plugin code body (line-by-line tested by the teacher, 2026-12-17):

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
  for (const [dr, dc] of [[-1, 0], [1, 0], [0, -1], [0, 1]]) {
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

**Acceptance and understanding** (must-do after the agent lands the files — the learning goal is here, not in the keyboard work):

1. **Check**: the three files the agent echoed match the code you pasted character for character, and the directory has no extra files (if it wrote them with PowerShell, watch for BOM — see the pit at the end)
2. **Recite**: close the document and say what each of the three files declares to dsh — `package.json` = the identity declaration and the `dsh.bundle` passport; `cordis.patch.yml` = the mounting blueprint that inserts an entry into the plugin tree; `index.js` = the code body, whose `apply(ctx)` is called at startup to register a tool for the model. If you can't say it, re-read the guide below

**Code structure guide** (understand each part before moving on):

- `export const name` / `export const inject = ['tools']` / `export function apply(ctx)` — the three elements of a cordis plugin: declare the name, declare which services to inject, get called at startup
- **Seeded randomness** `mulberry32(seed)`: a classic seeded pseudo-random number generator. "Randomness" is therefore no longer a black box — same seed, same trace; this is the bottom line of auditable simulation results
- **Per-frame metrics** `segregationIndex()`: computes a "health report" for one frame (same-type ratio, happy/unhappy counts); a pure function that can be unit-tested independently of dsh; the main loop calls it every step to record the trace. The teacher's tests came with 14 assertions: an all-same grid converges in 0 steps, a mixed grid converges with agent count conserved, same seed is byte-identical, different seeds diverge, a full checkerboard is truncated by maxSteps, 6 kinds of illegal input raise errors — all passing
- **Single-step evolution** `step()`: find unhappy agents → seeded shuffle (decides who moves first) → move one by one. Note the "probe-and-retract" writing: tentatively place the agent in an empty cell, compute whether moving there would be happy, retract, collect all "happy-after-moving" candidate cells and pick one at random
- **Main loop** `runSchelling()`: loop `step` until "nobody is unhappy" (converged) or `maxSteps` truncates, recording the trace of each step
- **The tool-registration part** `ctx.tools.register({...})`: `parameters` is the JSON Schema the model reads (it uses this description to decide how to pass arguments); `output` is **mandatory in dsh 0.3.0rc2** — `execute` returns a structured data object, and `output.render` renders the data into text for the model to see (this shape follows the dsh-cite source `lib/tools.js`). The teacher's first version missed `output` and got an error of the form `tool "<your registered tool name>" must declare output { schema, render, presentationMeta? }`, with the plugin entry failing to activate (`1 entry did not activate` in stderr) — an error is also information; record it in your deliverables

## Step 2 · Install (link mode)

Same command as Section 3 of `dsh-plugin-install-lab.md`, only the package is replaced with a local path. Send in a dsh web session:

> 请执行 `dsh plugin --profile web add C:\dsh-work\dsh-segregation-demo\dsh-segregation`，把命令输出原样给我。

("Please run `dsh plugin --profile web add C:\dsh-work\dsh-segregation-demo\dsh-segregation` and give me the command output verbatim.")

The agent runs the command for you while you watch the execution output — that is the living teaching material for the "four-step black box" of install-lab Section 3. The command still walks the four steps described there behind the scenes, with one difference: the package source is a local path rather than npm — pnpm doesn't download or copy the source, but places a **directory junction pointing at your source directory** in `node_modules\dsh-segregation` (measured `LinkType: Junction`). The manifest is your own source file: change the code, restart dsh, and it takes effect — the standard posture for plugin development.

> **The restart warning (the most important discipline of this lab)**: after installing a plugin you must restart `dsh web` for it to take effect (the plugin tree is synthesized at startup, no hot reload). **The restart can only be done by you in the terminal**: go to the terminal window running `dsh web`, Ctrl+C to stop, and re-run the startup command. **Never let the agent restart it for you** — what it restarts is the very service you are connected to, and your session will drop on the spot (a drop is not a failure; see "Stuck?" at the end for handling).

## Step 3 · Verify (three observation points, all measured)

1. `profiles\web\package.json`: dependencies shows `link:C:/dsh-work/dsh-segregation-demo/dsh-segregation`, and bundles was likewise auto-appended (because the manifest declares `dsh.bundle`)
2. **A new layer in the plugin tree**: send in a GUI session — "Run `<your-venv>\Scripts\dsh.exe --profile web --dump-config` and list me every layer title in the output that starts with `# ==`" (replace the venv path with the one on your own machine; same question as evidence point 2 of `dsh-plugin-install-lab.md` Section 3, and the three-part command breakdown is there too). You should see `# == dsh-segregation`, with the patch-inserted `- id: segregation` entry below it
3. **The plugin really ran**: restart `dsh web` (**you do it in the terminal**, see the restart warning of Step 2); the startup terminal should print `[segregation] plugin loaded!` — direct evidence that the code you directed the agent to write to disk executes at dsh startup (measured: clean startup, zero errors in stderr)

## Step 4 · Have the agent call your tool

Send in a GUI session (a 10-row × 9-column grid with 33 empty cells):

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

(English gloss: "Please use the run_schelling tool to simulate the segregation dynamics of this grid, with tolerance 0.4 and seed 42: [...]")

The agent will call the tool you registered; the returned text is (the execute→render pipeline output measured by the teacher, 2026-12-17):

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

(English gloss of the output: "Tolerance 0.4, seed 42: evolved 3 steps, converged (everyone happy). Initial grid: [...] Final grid: [...] Final: average same-type neighbor ratio 85.1%; happy 57, unhappy 0 (isolated 0). Trace (step:unhappy): 0:40 → 1:10 → 2:1 → 3:0. Interpretation: the evolution has converged — no agent wants to move any more. Note: even with a mild threshold, residential segregation emerges by itself — this is the core conclusion of the Schelling model.")

Look at three places: ① the trace `0:40 → 1:10 → 2:1 → 3:0` — 40 unhappy at the start, zeroed in 3 steps; ② compare the two grids: initially mixed, at the end the top half clusters into an A patch and the bottom half into a B patch — **nobody ordered "segregation"; segregation is the group-level consequence of the local rule "move if unhappy"**; ③ tolerance is only 0.4 (40% same-type neighbors is enough to be happy), yet the final average same-type ratio reaches 85.1% — this is exactly Schelling's 1971 original thesis: **mild individual preferences are enough to produce strong group segregation**.

(Verification status note: plugin registration, the startup print, and the tool's returned content are all teacher-tested (execute→render pipeline called directly from node); if the agent doesn't call the tool as prompted, first restart `dsh web` and check the grid format — see "Stuck?" at the end.)

**(Bridge)** The model you just had the agent run doesn't only live in the chat — Step 5 introduces a second plugin, an **interactive workbench you develop yourself**, turning it into an adjustable, clickable browser panel. Develop it in Step 5, and use it for the graded E1–E5 experiments in Step 6.

## Step 5 · The interactive workbench: develop your own second plugin (dsh-schelling-ui)

The three-file kit of Steps 1–4 is the **host tool** you directed the agent to write to disk (for the model to call in chat). This step develops the second plugin mentioned in Section 4 — the **interactive workbench**: a dsh Client-UI plugin, package name `dsh-schelling-ui`, landing in `C:\dsh-work\dsh-segregation-demo\dsh-schelling-ui\`. It runs in the browser and serves you, not the model.

### 5.1 Functional spec: what the workbench should look like

Before building, look at two public reference implementations (open in the browser, play with each for 5 minutes):

- **elysiatools "Schelling Segregation"**: https://elysiatools.com/zh/visualizations/schelling-segregation — large-scale interactive visualization (thousands of individuals); look at its **stats panel**: steps / total moves / segregation index / happy ratio / unhappy count / total individuals (example: 4172 total individuals, segregation index 87.5%, happy ratio 100.0%)
- **Nifty School (McCown) classroom version**: https://nifty.stanford.edu/2014/mccown-schelling-model-segregation/ — the classic teaching implementation; look at its **parameter design** (similarity threshold, red/blue ratio, empty-cell ratio, grid size, animation delay) and the organization of the Reset / Start buttons

Combining the two, your workbench must implement the following spec:

| Category | Item | Requirement |
|---|---|---|
| Parameters | Grid size | Adjustable (e.g. 20×20 / 50×50 / 100×100 presets, or free input) |
| Parameters | Similarity tolerance threshold | 0–1, slider or input box |
| Parameters | Population density | The fraction of occupied cells (the rest empty), adjustable |
| Parameters | Steps per frame | Animation speed: how many steps per frame advance (or inter-frame delay) |
| Parameters | Random seed | Integer; same seed → same initial layout — the bottom line of reproducibility |
| Controls | Reset distribution | Regenerate a random mixed layout by current density and seed |
| Controls | Start simulation | Start / pause; if you have capacity, add "Run to convergence" |
| Stats | Stats panel | Six items: steps / total moves / segregation index / happy ratio / unhappy count / total individuals |

Two convention agreements (so the two sides line up in the E5 cross-check):

- **Segregation index** = average same-type neighbor ratio — same measure as ①'s `avgRatio` (see `segregationIndex()` in the Step 1 code)
- **Happy ratio** = happy count / total individuals

### 5.2 First make it installable: the minimal mountable skeleton

The mounting contract of a dsh Client-UI plugin is hard — the `dsh.client` declaration in `package.json`, the `window.__ModuleLoader__.load` contract in `lib/client.js`, React injected by the runtime, `ctx.slots.inject` slot registration — get one wrong and it won't install. So this step gives you a **minimal skeleton** (four files) first. It has nothing to do with the Schelling model and proves only one thing — **this package installs, mounts, and the React interaction path is alive**.

Direct the agent to write the following four files **verbatim, change nothing** into `C:\dsh-work\dsh-segregation-demo\dsh-schelling-ui\` (UTF-8 without BOM; note the `lib\` subdirectory). Send this instruction first:

> 请在 `C:\dsh-work\dsh-segregation-demo\dsh-schelling-ui\` 目录下创建四个文件：`package.json`、`cordis.patch.yml`、`lib\index.js`、`lib\client.js`。内容以我接下来贴给你的代码为准，**一字不改、原样写入**，保存为 UTF-8 无 BOM。四个文件都写完后，把每个文件的完整内容回显给我核对。

("Create four files under `C:\dsh-work\dsh-segregation-demo\dsh-schelling-ui\`: `package.json`, `cordis.patch.yml`, `lib\index.js`, `lib\client.js`. The content is defined by the code I paste next — **write it verbatim, change nothing**, save as UTF-8 without BOM. After all four files are written, echo the complete content of each file back to me for checking.")

Then paste the four code blocks in order (prefacing each with "this is the content of xxx"):

`package.json` — note the `dsh.client` declaration: this is the Client-UI plugin's passport; without it the browser side can't discover the package:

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

`cordis.patch.yml` — same shape as ①'s patch layer:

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

`lib\client.js` — the browser-side bundle: minimal panel (just a counter button, proving the React path and slot mounting are both alive):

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

Install (same command as Step 2, only the package changes):

> 请执行 `dsh plugin --profile web add C:\dsh-work\dsh-segregation-demo\dsh-schelling-ui`，把命令输出原样给我。

("Please run `dsh plugin --profile web add C:\dsh-work\dsh-segregation-demo\dsh-schelling-ui` and give me the command output verbatim.")

**Restart** `dsh web` (you do it in the terminal; the restart warning of Step 2), then verify the three observation points (same as Step 3):

1. `profiles\web\package.json`: dependencies shows `link:C:/dsh-work/dsh-segregation-demo/dsh-schelling-ui`, and bundles was likewise appended
2. `--dump-config` shows the `# == dsh-schelling-ui` layer
3. The startup log prints `[dsh-schelling-ui] host plugin loaded!`; in the GUI sidebar a **red square "S" icon** appears, labeled "**谢林模型**" (Schelling Model); clicking it opens a panel titled "Schelling Segregation · Interactive Workbench" (skeleton version), and the "Clicked n times" button is clickable and counts — **React interaction is alive**

If all three pass, the "can it install" gate is cleared. The point of the skeleton: the mounting contract has been validated by the course and locked down, so all your development energy goes into **functional implementation**.

### 5.3 Then make it: direct the agent to implement the spec

On top of the skeleton, have the agent implement the 5.1 spec item by item. Reference instruction template (send in a dsh web session):

> 在现有 `C:\dsh-work\dsh-segregation-demo\dsh-schelling-ui\` 插件上，实现谢林隔离模型交互工作台。仿真规则从 `C:\dsh-work\dsh-segregation-demo\dsh-segregation\index.js` 的 host CORE 移植（mulberry32 / validateGrid / sameRatioAt / step / runSchelling，与 ① 相同的四邻域规则）。功能规格：[paste the 5.1 spec table here]。保持现有挂载契约（`dsh.client` 声明、ModuleLoader 契约、槽位注册）不变。每次改动后把文件落盘，并回显你改动的完整内容。

(English gloss: "On the existing `C:\dsh-work\dsh-segregation-demo\dsh-schelling-ui\` plugin, implement the Schelling segregation interactive workbench. Port the simulation rules from the host CORE of `C:\dsh-work\dsh-segregation-demo\dsh-segregation\index.js` (mulberry32 / validateGrid / sameRatioAt / step / runSchelling, the same four-neighborhood rules as ①). Functional spec: [...]. Keep the existing mounting contract (`dsh.client` declaration, ModuleLoader contract, slot registration) unchanged. After each change, write the files to disk and echo the complete changed content back to me.")

Three key points in the instruction (acceptance discipline):

1. **The mounting contract must not be touched**: the `dsh.client` in `package.json`, the `window.__ModuleLoader__.load` shape in `lib\client.js`, the slot registration — touch them and it won't install (see "Stuck?" at the end)
2. **Reuse the model**: have the agent read and port ①'s CORE — the two implementations share a source, which is what makes the E5 cross-check meaningful
3. **One feature at a time**: parameter controls first, then the simulation loop, then the stats panel; for each feature added, **you restart yourself**, verify in the browser, then propose the next — this is the normal rhythm of "directing agent development", not one-shot generation

### 5.4 Acceptance checklist

When your workbench reaches the following state, Step 5 is complete:

- [ ] All 5.1 parameter items are adjustable; "Reset distribution" regenerates the layout by density + seed
- [ ] The "Start simulation" button: click to start evolving, click again to pause; the grid is visible and updates frame by frame
- [ ] The stats panel has all six items: steps / total moves / segregation index / happy ratio / unhappy count / total individuals
- [ ] With a fixed seed, "Reset distribution" produces exactly the same initial layout (reproducible)
- [ ] Default parameters run to convergence: A and B each form patches (emergence)

(You don't have to get everything right in one pass — using this checklist to direct the agent to fill gaps is itself a legitimate acceptance loop.)

## Step 6 · The graded experiment route (E1–E5)

Design principle: **from following along to designing your own** — E1 follow along (baseline run), E2–E3 parameter exploration, E4 predict-then-verify (chat tool), E5 cross-check of two implementations. Each proceeds as "operate → observe → record (write into your own deliverables)"; E2–E5 give only observation questions — you run the answers yourself.

### E1 · Baseline run (~5 minutes)

Operate: open the workbench → use default parameters (or a set you define yourself, but write them down clearly) → click "Start simulation" → watch the evolution until convergence (or enough steps).

Record the six stats-panel items: steps / total moves / segregation index / happy ratio / unhappy count / total individuals.

Observation questions:

- Starting from a mixed layout, after how many steps do A/B begin to form same-color patches?
- What is the final happy ratio? Does the final segregation index support the Schelling conclusion "mild preference → strong segregation"?
- Total moves vs total individuals: on average, how many times did each individual move?

### E2 · Threshold exploration

Operate: leave other parameters untouched; lower the threshold (e.g. 0.3) and run once, raise it (e.g. 0.6) and run again (change parameters → reset distribution → start simulation).

Observation questions:

- How many steps to converge in each case? Which threshold converges faster?
- Which threshold ends with a higher segregation index?
- "Mild individual preference ≠ mild group outcome" — under which threshold is segregation more "extreme"?

### E3 · Density and scale exploration

Operate: raise the population density close to full (e.g. 0.9), open the grid size to the large preset (thousands of individuals), and run once; then lower the density (e.g. 0.5) and run again.

Observation questions:

- As density rises, how do convergence steps change? What happens when empty cells are scarce (hint: recall ①'s checkerboard case — what happens when there is nowhere to move)?
- From dozens to thousands in scale, do the time-to-emerge and the final pattern change?
- This is the scale the workbench can carry but ① (≤40×40) cannot — what does that say about the division of labor between the two plugins?

### E4 · Prediction before verification (done in chat, with tool ①)

The workbench is for exploration; the chat tool is for verification. **This is the use of "arbitrary grids"**: run_schelling's `grid` parameter accepts any "array of arrays" up to 40×40 (each cell `"A"`/`"B"`/`"."`) — just write it into the chat prompt —

1. **The checkerboard doesn't converge**: first **write down your prediction** — what happens to this 6×6 full checkerboard (A/B alternating, no empty cells) + tolerance 0.8? Then send the grid to run_schelling to verify:
   > 请用 run_schelling 工具模拟这个网格，tolerance 用 0.8，seed 用 42：
   > [["A","B","A","B","A","B"],
   > ["B","A","B","A","B","A"],
   > ["A","B","A","B","A","B"],
   > ["B","A","B","A","B","A"],
   > ["A","B","A","B","A","B"],
   > ["B","A","B","A","B","A"]]

   ("Please use the run_schelling tool to simulate this grid, with tolerance 0.8 and seed 42: [...]")

   Observe: no empty cells, nobody can move anywhere → it reports "reached maxSteps without converging", truncated honestly.
2. **maxSteps=1 truncation**: rerun the Step 4 mixed grid with maxSteps=1 and read the "not converged" report and interpretation.

Observation question: what information does the "not converged" report give users that a "silent freeze" cannot? (Why simulation needs a patience limit and why it must report honestly.)

### E5 · Cross-check of two implementations

Operate: pick a small grid (≤40×40, e.g. the Step 4 10×9 grid or one of your own), fix the same tolerance and seed:

1. Write the grid as JSON and send it to run_schelling in chat; record the trace and final statistics
2. Reproduce the same layout in the workbench (click it in manually, or have the agent add an "Import JSON grid" feature), run with the same parameters, and record the six stats-panel items

Judgment criteria (note: **verbatim agreement is not required**):

- **Qualitative conclusions should agree**: both sides should show emergent segregation and both should converge (or both fail to converge)
- **Step-by-step divergent traces are expected**: the two implementations' rng usage, moving order and initial-grid generation may differ — write "which implementation differences you think cause the trace to diverge" into your deliverables
- **If one side has a bug** (e.g. ① clearly converges while the workbench never does): first check whether parameters are aligned, then check the workbench's ported rules

What you learn: "two implementations of the same model" is a feature, not a bug — independent implementations cross-verifying qualitative conclusions is the norm in social-simulation research; the engineering-grade reference implementation in the course repository (Step 7) is the one that locks "same seed, same trace" down to verbatim agreement.

## Step 7 · Extensions and challenges

In link mode, change code → restart → it takes effect; no reinstall needed.

- **Student exercise · only 1 unhappy agent may choose per step** (change "parallel update" to "sequential update"): in Step 1's `step()`, all agents judged unhappy at the start of the step each make one "move or not" choice in random order — this is a variant of "parallel update"; real-world individual decisions are often sequential: at any moment only a few (even one) person is moving. Direct the agent to change ①'s `step()`:
   > 请把 `C:\dsh-work\dsh-segregation-demo\dsh-segregation\index.js` 里 `step()` 的规则改成：每一步只允许 1 个不满意者做选择——从本步的不满意者里随机挑一个，把它搬到一个"搬后会满意"的空格，其余不满意者本步不动；其余规则（四邻域、阈值判定、试探-撤回、种子随机、maxSteps 截断）全部保持不变。改完把 `step()` 的完整代码回显给我。

   ("Change the rule in `step()` in `C:\dsh-work\dsh-segregation-demo\dsh-segregation\index.js` as follows: each step allows only 1 unhappy agent to make a choice — randomly pick one of this step's unhappy agents and move it to an empty cell where it 'would be happy after moving'; the other unhappy agents stay put this step; all other rules (four-neighborhood, threshold judgment, probe-and-retract, seeded randomness, maxSteps truncation) remain unchanged. After the change, echo the complete `step()` code back to me.")

   After the change, **restart `dsh web` yourself**, rerun the Step 4 gold standard (tolerance 0.4, seed 42, the same grid), and compare against the teacher's measurements (2026-12-18):

   | | Old rule: every unhappy agent moves once | New rule: only 1 unhappy agent moves per step |
   |---|---|---|
   | Trace | 0:40 → 1:10 → 2:1 → 3:0 | 0:40 → 1:38 → … → 31:0 (long and slow, with back-and-forth in between) |
   | Steps to converge | 3 | 31 |
   | Final segregation index | 85.1% | 88.8% |

   (Also tested with tolerance 0.3/0.6 and other seeds: the old rule converges in 2–5 steps, the new rule in 19–50 steps, and the final segregation index is high on both sides — **the qualitative conclusion is unchanged; only the process changes**.)

   Observation questions (write into your deliverables):
  - Does convergence get faster or slower? By how much? Why?
  - Did the shape of the unhappy-count decline curve change? The new rule has reversals (e.g. at step 9 the unhappy count climbs back from 26 to 27) — why can "well-intentioned" moves temporarily make things worse?
  - Did the final segregation pattern change? Does this exercise change the "process" or the "outcome"?
  - Which social-simulation concept does this correspond to? (Hint: parallel vs sequential/asynchronous update — the time scale of individual decisions.)

   When done, don't forget: ② the workbench is an independent implementation and won't follow ①'s change — this verifies Section 4's "two implementations of the same model" exactly. If you later do an E5-type comparison, first restore ① to the original rule, or make sure the two sides use the same measure.
- **Free exploration · the "Create your plugin" button** (teacher-tested 2026-12-17): the dsh web sidebar has a "Create your plugin" entry — clicking it presets the prompt "创建一个带左侧栏入口的 DSH 插件。" ("Create a DSH plugin with a sidebar entry.") in the chat input; sending it hands over to the session's agent, which freely generates plugin code. Note the contrast with the formal path: code freely generated by the agent **is different every time**, and whether the mounting contract is right is up to luck — so it suits after-class free exploration (see what other structures the agent comes up with, whether it installs or not), while **the formal experiments still go the "skeleton + spec" route**. Controlled reproduction vs free generation — the division of labor between the two is exactly what this lab wants you to feel
- **Advanced reading · the course-version workbench** (course repository `ai4s\weeks\week07\dsh-schelling-ui\`, an engineering-grade reference implementation, not installed by this lab): to see how far "two implementations of the same model" can be locked down, read it —
  - The two-sided structure: `lib/index.js`, the host-side half (a no-op that prints one log line, proving the package is loaded as a Loader entry — its key role is to let the client-modules scan discover the package in the plugin tree at startup, which then mounts the browser bundle per the `package.json` `dsh.client` declaration); `lib/client.js`, the browser-side bundle
  - Its CORE is an **isomorphic port** of ①'s CORE (same four-neighborhood, same Fisher–Yates order, same rng consumption order), with a built-in `runSelfCheck()` (auto-runs the Step 4 gold-standard comparison at load) — achieving verbatim cross-verification of "same seed, same trace"
  - `port-test.mjs`: a Node-side comparison test — it materializes the bundle in a stub environment (fake `window.__ModuleLoader__` + React stub), then compares the browser CORE's output against the host CORE's: 7 grids deep-compared, single-step interaction paths, reproducibility/divergence, error messages verbatim-identical, component-render smoke tests — 18 assertions in total. Send in a dsh web session: > Please run `node <course-repo-path>\ai4s\weeks\week07\dsh-schelling-ui\port-test.mjs` and give me the output verbatim (the host path defaults to your `C:\dsh-work\dsh-segregation-demo\dsh-segregation\index.js`; no arguments needed). Have the agent run it once and experience "how port fidelity is locked down by machine"

## Step 8 · Uninstall and cleanup

Have the agent execute in a dsh web session:

```powershell
dsh plugin --profile web remove dsh-segregation
dsh plugin --profile web remove dsh-schelling-ui
```

(Students who never installed the workbench can skip the second one.) After uninstalling, **you restart `dsh web` yourself in the terminal** for it to take effect. The web profile directory itself is **not deleted** (it is the course's web profile; this lab only installs/uninstalls packages inside it; the unified cleanup list is at the end of Section 5 of `dsh-plugin-install-lab.md`).

> **The BOM pit when writing JSON/YAML** (stepped on in 2026-12 testing): PowerShell's `Set-Content -Encoding UTF8` writes a BOM header, and dsh's manifest parsing reports `SyntaxError: Unexpected token`, rejecting the installation. When having the agent write files, the instruction must state "UTF-8 without BOM" (the Step 1 instruction template already includes it); if writing files manually with PowerShell, use `[System.IO.File]::WriteAllText($path, $text, (New-Object System.Text.UTF8Encoding($false)))`.

## Mechanics summary (development side)

- **The roles of the three-file kit**: manifest (`package.json`) = the identity declaration, the `dsh.bundle` field is the "installed and mountable" passport; `cordis.patch.yml` = the mounting blueprint, `insert` puts an entry into the plugin tree; `index.js` = the code body, whose `apply(ctx)` is called at startup to register a tool for the model
- The four-step black box of `dsh plugin add` holds equally for self-made packages (see `dsh-plugin-install-lab.md` Section 3); the only difference is that a local path goes through a junction — change the source, restart, done, no reinstall
- `ctx.tools.register` requires `output: { schema, render }`: `execute` returns a structured data object, `render` renders it into text for the model (a hard constraint of dsh 0.3.0rc2; missing it reports `must declare output` and the entry fails to activate)
- **Seeded randomness is the bottom line of auditable simulation**: `mulberry32(seed)` makes "randomness" reproducible — same seed, same trace. In simulation writing, fix the seed first, then talk about results
- **Convergence truncation is an engineering necessity**: the Schelling model does not guarantee convergence in finite steps (a full checkerboard never converges); `maxSteps` is the patience limit, and "not converged" must be reported honestly — this is also the embryo of "quality control embedded in simulation"
- **Two implementations of the same model**: ① the host tool (feeding the model: seeded randomness, arbitrary JSON grids ≤40×40, structured results) and ② the browser workbench (feeding the human: big grids, density-based initialization, rich parameters) are two independent implementations of the same rules — qualitative conclusions should agree, verbatim agreement is not promised (rng usage / moving order / initial grid are all legitimate reasons for difference). The course repository's reference implementation shows the other end: an isomorphic port + 18 port-test assertions lock "two implementations" into "one core", achieving verbatim cross-verification of same seed, same trace
- **The division-of-labor principle**: the GUI is responsible for fast exploration and intuition (drag sliders, adjust density, watch thousands of individuals emerge), the agent tool for auditing and arbitrary grids (≤40×40); the two implementations cross-verify qualitative conclusions on small grids (E5)
- **The agent as executor**: creating files, installing, uninstalling are all done by the agent in the dsh web session; you are responsible for instructions, acceptance and understanding; but **the restart right is always in your own hands** — an agent restarting dsh web = killing the session you are connected to (a drop is expected behavior, not a failure)
- The plugin you wrote has **the same permissions as a first-party plugin** — if you share/publish it to others, the installer faces the same supply-chain issues (the red lines of `dsh-plugin-install-lab.md` Section 5); when publishing, remember to declare the compatible dsh version range with `engines.dsh`

## Stuck? (development side)

- **Tool registration fails** `must declare output { schema, render, presentationMeta? }` → `ctx.tools.register` in dsh 0.3.0rc2 requires `output`: `execute` returns a structured data object, `output.render` renders it into text for the model (the Step 1 skeleton already has this shape; you'll see `1 entry did not activate` in stderr)
- **The agent says it can't find the run_schelling tool** → ① restart `dsh web` (the plugin tree is synthesized at startup, no hot reload); ② confirm the `# == dsh-segregation` layer exists in `--dump-config`; ③ check that the grid you gave is an "array of arrays" with cells only `"A"`, `"B"`, `"."`
- **No "Schelling Model" in the sidebar** → ① restart `dsh web` (the plugin tree is synthesized at startup, no hot reload); ② confirm the `# == dsh-schelling-ui` layer exists in `--dump-config`; ③ confirm the install path is `C:\dsh-work\dsh-segregation-demo\dsh-schelling-ui` (the one you developed yourself)
- **The panel won't open / opens blank / has a sidebar icon but no panel** → the host half loaded but the browser bundle didn't mount: check three things — is the `dsh.client` declaration in `package.json` there, does the `window.__ModuleLoader__.load` contract in `lib\client.js` match the skeleton (id, factory(require), returning { inject, apply }), and did you restart after changes. Compare segment by segment against the course repository reference implementation (`ai4s\weeks\week07\dsh-schelling-ui\lib\client.js`)
- **GUI and chat results don't match** → ① first check whether parameters are consistent: grid, threshold, seed, density; ② parameters consistent but results differ — expected: the two plugins are two implementations of the same model (rng usage / moving order / initial-grid generation may differ); verbatim agreement is not promised; what should agree is the qualitative conclusions (segregation emerges, converged or not) — write the differences into your deliverables (E5); ③ only the chat side with the same grid + same seed requires reproducibility — if it can't be reproduced, check whether the seed is fixed
- **Every run gives a different result** → the seed isn't fixed: confirm you gave a seed in the prompt (or the code default seed=42); same seed necessarily means same trace — that is `mulberry32`'s design purpose
- **Reports "reached maxSteps without converging"** → not necessarily a bug: when the grid is full with no empty cells nobody can move (see the E4 checkerboard experiment in Step 6); or the tolerance is too high. Increase maxSteps, lower tolerance, and retry
- **Grid too big / trace too long** → grid limit is 40×40; when the trace exceeds 12 steps, render automatically omits the middle (showing the first 8 and the last 3)
- **Changed the code but it doesn't take effect** → in link mode you must **restart** `dsh web` (the plugin tree is synthesized at startup, no hot reload); confirm you edited the source directory `C:\dsh-work\dsh-segregation-demo\dsh-segregation\` (host) or `...\dsh-schelling-ui\` (workbench) — the ones in node_modules are junctions pointing at them, not copies
- **Install rejected** `Cannot validate installed package ... SyntaxError` → BOM header (see the pit above); rewrite the file without BOM
- **The files the agent wrote to disk won't install / report** `SyntaxError` → most likely the encoding went wrong (BOM header) or characters were altered: have the agent re-save as UTF-8 without BOM and check character by character against the verified source you pasted
- **The session suddenly drops / the page can't connect** → you had the agent restart `dsh web` — what it restarted is the very service you are connected to. Expected behavior: go back to the terminal, re-run the startup command, refresh the browser and log in again
- Installation-type problems (`'pnpm' 不是内部或外部命令`, compression conflicts, port occupied, etc.) → see "Stuck?" at the end of `dsh-plugin-install-lab.md`
- Stuck → ask AI (attach the error) → help each other → raise your hand for the teacher

**Completion check**: you have seen with your own eyes the `console.log` you directed the agent to write to disk printed at dsh startup; you have seen your registered tool called by the agent in a GUI session; you can point at the three-file kit and say what each file declares to dsh; you can independently direct the agent in a dsh web session through the full create → install → invoke → uninstall loop; **the workbench is one you developed yourself**: parameters adjustable (grid size / threshold / density / steps per frame / seed), "Start simulation" runs, the stats panel has all six items; you can independently complete E1–E5; you can state the division of labor between the two plugins, and "why two implementations of the same model don't promise verbatim agreement".