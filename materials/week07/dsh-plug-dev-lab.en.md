# Week 07 · dsh Plugin Development Lab: Write Your Own Social Simulation Tool Plugin (dsh-plug-dev-lab)

> This document is the **development half (the provider side)** of the plugin lab: in `dsh-plugin-install-lab.md` you were the plugin's **consumer** (installing the third-party plugin dsh-cite into the `web` profile); in this one you take on the role of a **provider** — directing the agent in a dsh web session to create a mini social-simulation tool plugin, dsh-segregation (a Schelling segregation dynamics simulator), registering one tool for the model, and having the agent call it in a GUI session. **All experiments are performed on the `web` (GUI) profile.**
>
> **How you work**: the instructor presents and demos on the projector; students complete every task **inside a dsh web (deepseek harness) session on their own machine** — creating files, installing plugins, and invoking tools are all done by directing the agent in the session; no external editor is needed. The division of labor in one sentence: **you are responsible for the instructions, the acceptance checks, and the understanding; the agent is responsible for the typing; and the restart right is always in your own hands** (see the restart warning in Step 2).

## Lab objectives

- Be able to state what each of the three files of the dsh plugin triad (`package.json` manifest / `cordis.patch.yml` / `index.js`) declares to dsh
- Be able to state where the two kinds of dsh plugins (host tools / Client-UI) run and whom they serve, as well as the division of labor and the relationship between the two plugins in this lab
- Be able to direct the agent in a dsh web session through the full plugin lifecycle — creation, installation, invocation, and uninstallation — and to verify the files it writes to disk
- Be able to read the `ctx.tools.register` code that registers a tool for the model, including the `output: { schema, render }` declaration that dsh 0.3.0rc2 requires
- Be able to install a plugin from a local path (link mode) and verify the three observation points that prove "installed = mounted"
- Be able to have the agent call the tool you registered inside a GUI session
- Be able to develop a second plugin yourself (the dsh-schelling-ui workbench): direct the agent to implement an interactive workbench from a functional spec, do parameter exploration, and cross-check against the host tool
- Be able to explain "the same model, two implementations": why the qualitative conclusions should agree, why verbatim agreement is not promised, and where differences may come from
- Be able to understand the dynamic evolution of the Schelling model: dissatisfied agents move one by one, and residential segregation "emerges" from the interaction rules — no one ever issued an order to segregate
- Be able to understand two engineering essentials of simulation: seeded randomness (same seed → reproducible results) and convergence cutoff (maxSteps, reporting "not converged" honestly)

## Prerequisites (three)

1. You have read Section 1 (the profile mechanism) and Section 2 of `dsh-plugin-install-lab.md`; deepseek-harness is installed **on your own machine** (the `dsh` in the venv works), and you have agreed on `$env:DSH_HOME="C:\dsh-work\dsh-home-w7"` — the path differs from person to person but the name is the same, so every command in this document works verbatim
2. You know that the agent in a dsh web session can write files and run commands for you — in this lab the "hands-on work" is done by it, while you are responsible for the instructions, the acceptance checks, and the understanding (VS Code / Cursor are optional, for browsing and cross-checking files; for why UTF-8 without BOM matters so much, see the pit at the end of this document)
3. The course repository is already local and you know where `ai4s/weeks/week07/` is — the repository also contains the course-version workbench `dsh-schelling-ui` and its test script, for comparison in the "advanced reading" of Step 7 only (this lab does not install it)

---

## Section 1 · What a dsh plugin is: essence and composition

**The essence in one sentence**: a dsh plugin is simply **a package that declares itself to dsh** — the manifest declares "who I am and what I declare", the patch layer declares "where to hook me into the plugin tree at startup", and the code body is the thing that actually runs. At every startup dsh composes the patch layers of all packages, in manifest order, into one plugin tree; plugins are mounted and activated on this tree. In `dsh-plugin-install-lab.md` you were the consumer (installing a third-party plugin into a profile); in this document you switch to the provider's identity: build one yourself.

**Composition: the plugin triad** (the official tutorial structure; the host plugin ① of this lab is exactly these three files; the Client-UI workbench ② is a two-sided variant of the triad — four files, see Step 5):

| File | Role | What it declares to dsh |
|---|---|---|
| `package.json` | the manifest, the identity declaration | package name/version/entry; `dsh.bundle.patch` points at the patch file — **the passport that makes "installed = mountable" work** |
| `cordis.patch.yml` | the patch layer, the mounting blueprint | which entries to insert into the plugin tree at startup (the syntax is exactly the same as the profile's patch file) |
| `index.js` | the code body | the `apply(ctx)` that is invoked at startup — this is where you contribute services to dsh (e.g., registering a tool for the model) |

**The two plugin kinds** — this is why this lab builds two plugins (expanded in Section 4):

| Type | Where it runs | Whom it serves | How it is declared | In this lab |
|---|---|---|---|---|
| **Host plugin** | the dsh server process | the model | injected services such as `ctx.tools.register` | ① dsh-segregation (you develop it) |
| **Client-UI plugin** | the browser | the human | the `dsh.client` declaration in `package.json` names a browser bundle | ② dsh-schelling-ui (you develop it) |

## Section 2 · The Schelling segregation model: from the 1971 paper to this lab

**The model**: on a residential grid, two kinds of agents (denoted `"A"` and `"B"` in this lab) coexist with empty cells. Each agent looks only at its four neighbors (up/down/left/right, the von Neumann neighborhood): if the share of same-kind neighbors falls below a tolerance threshold, the agent is "unhappy"; unhappy agents move one by one to an empty cell where "they would be happy after the move", until everyone is satisfied (convergence) or the step limit maxSteps is reached and the run is cut off. That is the entire rule set to implement — simple enough to fit on one page, yet enough to let "segregation" grow on its own. The tool (`run_schelling`) returns the initial/final grid snapshots, the step-by-step trace, and an interpretation.

**The paper**: Thomas C. Schelling, "Dynamic Models of Segregation", *Journal of Mathematical Sociology*, 1971, 1(2): 143–186. Research from his Harvard years, funded by RAND (first issued in 1969 as report RM-6014-RC), cited about 5,000 times. The core conclusion is stated in the abstract more starkly than in most textbooks:

> "The systemic effects are found to be overwhelming: there is no simple correspondence of individual incentive to collective results. Exaggerated separation and patterning result from the dynamics of movement."

Two points are particularly worth the attention of social-science doctoral students: first, the paper's analysis is "abstract enough" — the A/B dichotomy can be filled with any identifiable dichotomy (race, income, language, teacher–student…), and the model structure stays unchanged; second, the paper also provides the "neighborhood tipping point" analysis, and the tipping concept thereby entered urban segregation research and has been cited repeatedly since.

**The man**: Thomas C. Schelling (1921–2016). Economist; undergraduate at UC Berkeley, PhD at Harvard; served the Marshall Plan and the Truman White House and was a RAND consultant; joined the Harvard economics department in 1958 and helped found the Harvard Kennedy School of Government (one of its "founding fathers"); moved to the University of Maryland in 1990 and taught until retirement. He received the 2005 Nobel Memorial Prize in Economic Sciences (shared with Robert Aumann, "for having enhanced our understanding of conflict and cooperation through game-theory analysis"). His *The Strategy of Conflict* (1960), written against the backdrop of the nuclear arms race, turned game theory into an overarching framework for the social sciences, leaving behind counterintuitive insights such as "the power of commitment" and "voluntarily burning your own bridges can strengthen your negotiating position"; *Micromotives and Macrobehavior* (1978) made "deriving macro social patterns from individual micro-motives" a consistent method. The 1971 paper is widely regarded as the earliest prototype of agent-based modeling (ABM) in the social sciences — decades before the very word "ABM" appeared. He was known for arguing in "plain yet elegant English" and for refusing to pile up mathematics.

**Why we chose it for the course lab**: it is the most classic micro-model of social simulation, and one experiment gives you three things —

1. **Emergence**: starting from a mixed layout, after a few steps A and B each form their own clusters — no one ever issued an order to "segregate"; segregation is the collective consequence of the single local rule "move if unhappy"
2. **Schelling's core conclusion**: when the tolerance threshold is mild (e.g., 0.4: satisfied with only 40% same-kind neighbors), strong segregation still emerges — an individual's mild preference ≠ a mild collective outcome
3. **Reproducibility**: with a fixed random seed, two runs of the same simulation are byte-for-byte identical — this is the baseline that makes simulation results auditable

These three correspond exactly to the three fundamental skills of social-simulation research: mechanism design, interpretation of conclusions, and auditing of results.

## Section 3 · A minimal plugin example: one complete, working plugin

Before you start building, let's first make a **minimal complete plugin**. This time no code is given — only a prompt: paste the instruction below into a dsh web session and let the agent create it for you. It has nothing to do with the Schelling model; its only purpose is to let you see the complete shape of a plugin clearly: the triad table from Section 1 is fulfilled item by item here.

The plugin lands under this lab's working directory `C:\dsh-work\dsh-segregation-demo\` (the ① of Steps 1–4 below and the ② of Step 5 all land in its subdirectories):

> Please build me a minimal dsh plugin whose function is to greet a specified person in chat: use the triad structure and create it under `C:\dsh-work\dsh-segregation-demo\dsh-mini-hello\`. The plugin should register a tool called `say_hello` — it has one `name` parameter (the name of the person to greet), passed in at call time, and it returns a friendly greeting to that person (e.g., "Hello, Zhang San!"). Once it is built, when I say "say hello to Zhang San" in the dsh web chat, the agent should be able to recognize that "Zhang San" is the person to greet, call `say_hello`, and return the greeting to me. After you finish creating it, show me the files you made.

The agent will generate the plugin on the spot. Note: **the code the agent generates is different every time** — that is fine. What you should take away from this step is not "that piece of code" but "that structure".

### After it is done, do three things

**First, ask what files it created.** Send in the session:

> Which files did you just create? List every path for me.

Check against the triad table in Section 1 — a minimal complete plugin should have exactly three files, no more and no fewer.

**Second, have the agent echo each file back, and read along yourself.** Send:

> Show me the complete content of each file, and in one sentence for each, explain what it declares to dsh.

Read along and check three places (corresponding to the three rows of the Section 1 table):

- **`package.json`**: find the `"dsh": { "bundle": ... }` declaration — the passport that makes "installed = mountable" work
- **`cordis.patch.yml`**: which entry it inserts into the plugin tree — what the id is and which package it points at
- **`index.js`**: the three elements `export const name` / `export const inject` / `export function apply(ctx)`; how `ctx.tools.register` is written inside apply — `parameters` is the JSON Schema the model reads (the model uses it to decide how to pass arguments), and `output: { schema, render }` is required in dsh 0.3.0rc2

**Third, install it and run it.** The same single command as in Step 2 — first walk through the complete flow on the mini plugin:

1. Send in the session:

   > Please run `dsh plugin --profile web add C:\dsh-work\dsh-segregation-demo\dsh-mini-hello` and give me the command output verbatim.

2. **Restart `dsh web` yourself in the terminal** (the plugin tree is composed at process startup; there is no hot reload — see the restart warning in Step 2). After the restart, first ask the agent "which line in your load log is it", then compare against the startup log to confirm the plugin really loaded.

3. Say "**say hello to Zhang San**" in the chat — the agent should call `say_hello`, and you should see a greeting in the reply. That is "it works": the model sees the tool → calls it → `execute` returns data → `output.render` renders it into text.

If it does not run (no log line, the tool cannot be invoked), send the symptoms back to the agent and have it check and fix against the three places above — that in itself is an exercise in "directing an agent to debug". When you are done playing, have the agent remove it as in Step 8; do not leave it in the profile.

### Startup sequence (tying the three files together)

dsh starts → reads `package.json` (finds the patch file) → the patch layer is composed into the plugin tree (inserts one entry) → `apply(ctx)` is invoked → the `say_hello` tool is registered → from then on the model can call it in chat ("say hello to Zhang San") → `execute` returns the data object → `output.render` renders it into text for the model to read.

**Comparison with the real plugin**: the dsh-segregation you build in Steps 1–4 has exactly the same triad structure and `apply(ctx)` shape as here — the only differences are that the tool name changes from `say_hello` to `run_schelling`, `execute` changes from "returning a greeting" to "running a simulation", and the code body grows from a few lines to over 200. Read the structure first and run it once; what grows later is only "filling in the details".

## Section 4 · The two plugins of this lab: division of labor and relationship

In this lab you will direct the agent to develop **two plugins** (corresponding to the two plugin kinds of Section 1):

| | ① dsh-segregation | ② dsh-schelling-ui |
|---|---|---|
| Type | host tool plugin | Client-UI plugin |
| How you develop it | **You**: direct the agent to write the triad and write it to disk (Steps 1–4) | **You**: direct the agent to develop the workbench from a functional spec (Step 5) |
| Where it runs | the dsh server process | the browser |
| Whom it serves | **the model**: registers the `run_schelling` tool, which the agent calls in chat | **the human**: an interactive workbench with adjustable parameters and clickable controls |
| Positioning | **the audit tool**: arbitrary grid (≤40×40), fixed seed, JSON input/output, structured results | **the exploration workbench**: large grids, rich parameters, watching emergence |

**Why two, and not one**: the two plugin kinds run in different places and serve different audiences, and learning this model happens to require both perspectives — the model needs a pair of "hands" (a tool: pass in a JSON grid, get structured results back, do audit checks), and the human needs a pair of "eyes and sliders" (a workbench: drag the threshold, adjust the density, watch thousands of individuals cluster on their own).

**The relationship between the two: the same model, two implementations.** They implement the same set of Schelling rules from Section 2, but independently: ① comes with a seed, accepts arbitrary JSON grids, and returns structured results for audit checks; ② initializes randomly by density and has rich parameters for intuitive exploration. This relationship determines the methodology of the Step 6 experiments —

- **Qualitative conclusions should agree**: run the same parameters once on a small grid (≤40×40); both sides should show segregation emerge and both should converge — if they do not match, one side has a bug
- **Verbatim agreement is not promised**: the two implementations may differ in rng usage, move ordering, and initial-grid generation, so the traces need not be step-for-step identical — the differences themselves are discussion material
- The course repository also contains an **engineering-grade reference implementation** of ②: an isomorphic port of the host CORE + 18 assertions in port-test, locking "same seed, same trace" down to verbatim cross-validation (see "advanced reading" in Step 7). This lab does not require you to achieve that, but it shows how far "two implementations" can be locked down

**The division of labor in one sentence**: **the GUI is responsible for fast exploration and intuition; the agent tool is responsible for auditing and arbitrary grids.**

## Step 1 · Create the plugin triad

Create three files under `C:\dsh-work\dsh-segregation-demo\dsh-segregation\`. You do not need to type the code yourself — paste the following three pieces of **verified canonical source code** into the dsh web session and have the agent write them to disk verbatim. Send this instruction first:

> Please create three files under `C:\dsh-work\dsh-segregation-demo\dsh-segregation\`: `package.json`, `cordis.patch.yml`, and `index.js`. The content is exactly the code I will paste next — **write it in verbatim, not one character changed**, saved as UTF-8 without BOM. After all three files are written, echo the complete content of each file back to me so I can check.

Then paste in the three code blocks in order (prefacing each with "this is the content of xxx"):

`package.json` — the manifest declaring `dsh.bundle`, the passport that makes "installed = mountable" work:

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

`cordis.patch.yml` — the patch layer this package contributes: inserting one entry into the plugin tree (the syntax is exactly the same as the profile's `cordis.patch.yml`; see Section 1 of `dsh-plugin-install-lab.md`):

```yaml
- insert:
    - id: segregation
      name: dsh-segregation
```

`index.js` — the plugin code body (the instructor has tested it line by line, 2026-12-17):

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

**Acceptance and understanding** (mandatory after the agent writes the files to disk — the learning objective is here, not in the typing):

1. **Cross-check**: the three files the agent echoed back must match the code you pasted character for character, and there must be no extra files in the directory (if it wrote the files with PowerShell, watch out for the BOM — see the pit at the end of this document)
2. **Recite**: close the document and say what each of the three files declares to dsh — `package.json` = the identity declaration and the `dsh.bundle` passport; `cordis.patch.yml` = the mounting blueprint that inserts an entry into the plugin tree; `index.js` = the code body, whose `apply(ctx)` is invoked at startup to register a tool for the model. If you cannot say it, go back to the walkthrough below and read again

**Code-structure walkthrough** (understand each piece before moving on):

- `export const name` / `export const inject = ['tools']` / `export function apply(ctx)` — the three elements of a cordis plugin: declare the name, declare which services to inject, and be invoked at startup
- **Seeded randomness** `mulberry32(seed)`: the classic seeded pseudo-random number generator. "Random" is therefore no longer a black box — same seed, same trace; this is the baseline that makes simulation results auditable
- **Per-frame metrics** `segregationIndex()`: computes the "health report" of one frame (same-kind ratio, happy/unhappy counts); a pure function that can be unit-tested independently of dsh; the main loop calls it at every step to record the trace. The instructor tested it with 14 assertions: an all-same grid converges in 0 steps, a mixed grid converges with the agent count conserved, same seed is byte-for-byte identical, different seeds give different traces, a full checkerboard is cut off by maxSteps, 6 kinds of illegal input raise errors — all passed
- **Single-step evolution** `step()`: find the unhappy agents → seeded random shuffle (deciding who moves first) → move one by one. Note the "probe-and-retract" technique: temporarily place the agent in an empty cell, check whether it would be happy there, then retract, collecting all cells where "the move would bring satisfaction" and picking one at random
- **Main loop** `runSchelling()`: loop `step` until "no one is unhappy" (convergence) or `maxSteps` cuts the run off, recording the trace of every step
- **The tool-registration part** `ctx.tools.register({...})`: `parameters` is the JSON Schema the model reads (it relies on this description to decide how to pass arguments); **`output` is required in dsh 0.3.0rc2** — `execute` returns a structured data object, and `output.render` is responsible for rendering the data into text for the model to read (this shape follows the dsh-cite source `lib/tools.js`). The instructor's first version omitted `output` and the measured error looked like `tool "<your registered tool name>" must declare output { schema, render, presentationMeta? }`, with the plugin entry failing to activate (`1 entry did not activate` in stderr) — an error message is also information; record it in your deliverable

## Step 2 · Install (link mode)

The same single command as in Section 3 of `dsh-plugin-install-lab.md`, except the package is now a local path. Send in the dsh web session:

> Please run `dsh plugin --profile web add C:\dsh-work\dsh-segregation-demo\dsh-segregation` and give me the command output verbatim.

The agent runs the command for you while you watch the execution output — it is a live teaching case of the "four-step black box". The command still walks through the four steps explained there in secret, with one difference: the package source is a local path rather than npm — pnpm neither downloads nor copies the source; instead it places a **directory junction in `node_modules\dsh-segregation` pointing at your source directory** (measured: `LinkType: Junction`). The manifest is your own source file: change the code, restart dsh, and it takes effect — this is the standard posture for plugin development.

> **Restart warning (the single most important discipline of this lab)**: after installing a plugin you must restart `dsh web` for it to take effect (the plugin tree is composed at startup; there is no hot reload). **The restart can only be done by you, yourself, in the terminal**: go to the terminal window running `dsh web`, stop it with Ctrl+C, and run the startup command again. **Never let the agent restart it for you** — what it would restart is this very service you are connected to, and your session will drop on the spot (a drop is not a malfunction; for how to handle it, see "Stuck" at the end of this document).

## Step 3 · Verify (three observation points, all measured in practice)

1. `profiles\web\package.json`: `link:C:/dsh-work/dsh-segregation-demo/dsh-segregation` appears in dependencies, and bundles is likewise automatically appended (because the manifest declares `dsh.bundle`)
2. **A new layer appears in the plugin tree**: send in the GUI session — "Run `<your-venv>\Scripts\dsh.exe --profile web --dump-config` and list every layer heading in the output that starts with `# == `" (replace the venv path with the one on your own machine; same phrasing as evidence point 2 in Section 3 of `dsh-plugin-install-lab.md`, where the three components of the command are also broken down). You should see `# == dsh-segregation`, with the `- id: segregation` entry inserted by the patch underneath
3. **The plugin really runs**: restart `dsh web` (**do it yourself in the terminal**; see the restart warning in Step 2); the startup terminal should print `[segregation] plugin loaded!` — this is direct evidence that the code you directed the agent to write to disk executes at dsh startup (measured: clean startup, zero errors in stderr)

## Step 4 · Have the agent call your tool

Send in the GUI session (a 10-row × 9-column grid, with 33 empty cells):

> Please use the run_schelling tool to simulate the segregation dynamics of this grid, with tolerance 0.4 and seed 42:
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

The agent will call the tool you registered; the returned text is (the execute→render pipeline output measured by the instructor, 2026-12-17):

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

Look at three things: ① the trace `0:40 → 1:10 → 2:1 → 3:0` — 40 unhappy agents at the start, zeroed out in 3 steps; ② compare the two grids: initially mixed, in the end the top half clusters into an A patch and the bottom half into a B patch — **no one ordered "segregation"; segregation is the collective consequence of the local rule "move if unhappy"**; ③ tolerance is only 0.4 (satisfied with 40% same-kind neighbors), yet the final average same-kind ratio reaches 85.1% — this is exactly Schelling's original 1971 argument: **mild individual preferences are sufficient to produce strong collective segregation**.

(Verification status note: plugin registration, the startup print, and the tool's returned content were all measured by the instructor (calling the execute→render pipeline directly with node); if the agent does not call the tool as prompted, first restart `dsh web` and then check the grid format — see "Stuck" at the end of this document.)

**(Bridge)** The model you just had the agent run does not live only in the chat — Step 5 introduces a second plugin: an **interactive workbench you develop yourself**, turning it into a parameter-adjustable, clickable browser panel. You develop it in Step 5 and use it for the tiered experiments E1–E5 in Step 6.

## Step 5 · The interactive workbench: develop your own second plugin (dsh-schelling-ui)

The triad from Steps 1–4 is the **host tool** you directed the agent to write to disk (for the model to call in chat). This step develops the second plugin mentioned in Section 4 — the **interactive workbench**: a dsh Client-UI plugin, package name `dsh-schelling-ui`, written to disk under `C:\dsh-work\dsh-segregation-demo\dsh-schelling-ui\`. It runs in the browser and serves you, not the model.

### 5.1 Functional spec: what the workbench should look like

Before you start, look at two public reference implementations (open them in the browser and play with each for 5 minutes):

- **elysiatools "Schelling segregation model"**: https://elysiatools.com/zh/visualizations/schelling-segregation — a large-scale interactive visualization (thousands of individuals); look at its **statistics panel**: step count / total moves / isolation index / satisfied fraction / unhappy count / total population (example: total population 4172, isolation index 87.5%, satisfied fraction 100.0%)
- **Nifty School (McCown) classroom version**: https://nifty.stanford.edu/2014/mccown-schelling-model-segregation/ — the classic teaching implementation; look at its **parameter design** (similarity threshold, red/blue ratio, empty-cell ratio, grid size, animation delay) and the organization of the Reset / Start buttons

Combining the two, your workbench must implement the following spec:

| Category | Item | Requirement |
|---|---|---|
| Parameters | grid size | adjustable (e.g., 20×20 / 50×50 / 100×100 presets, or free input) |
| Parameters | similarity tolerance threshold | 0–1, slider or input box |
| Parameters | population density | the fraction of occupied cells (the rest empty), adjustable |
| Parameters | steps per frame | animation speed: how many steps to advance per frame (or the delay between frames) |
| Parameters | random seed | integer; same seed → same initial layout — the baseline of reproducibility |
| Controls | reset distribution | regenerate a random mixed layout from the current density and seed |
| Controls | start simulation | start / pause; if you have energy left, add "run to convergence" |
| Statistics | statistics panel | six items: step count / total moves / isolation index / satisfied fraction / unhappy count / total population |

Two convention agreements (so the two sides match up in the E5 cross-check):

- **Isolation index** = average same-kind neighbor ratio — the same definition as `avgRatio` in ① (see `segregationIndex()` in the Step 1 code)
- **Satisfied fraction** = number satisfied / total population

### 5.2 First make it installable: a minimal mountable skeleton

The mounting contract of a dsh Client-UI plugin is hard — the `dsh.client` declaration in `package.json`, the `window.__ModuleLoader__.load` contract in `lib/client.js`, React injected by the runtime, `ctx.slots.inject` slot registration — get one of them wrong and it will not install. So this step first gives you a **minimal skeleton** (four files): it has nothing to do with the Schelling model and proves only one thing — **this package installs, mounts, and the React interaction path is alive**.

Direct the agent to write the following four files **verbatim, not one character changed**, into `C:\dsh-work\dsh-segregation-demo\dsh-schelling-ui\` (UTF-8 without BOM; note the `lib\` subdirectory). Send this instruction first:

> Please create four files under `C:\dsh-work\dsh-segregation-demo\dsh-schelling-ui\`: `package.json`, `cordis.patch.yml`, `lib\index.js`, and `lib\client.js`. The content is exactly the code I will paste next — **write it in verbatim, not one character changed**, saved as UTF-8 without BOM. After all four files are written, echo the complete content of each file back to me so I can check.

Then paste in the four code blocks in order (prefacing each with "this is the content of xxx"):

`package.json` — note the `dsh.client` declaration: this is the Client-UI plugin's passport; without it the browser side cannot discover this package:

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

`lib\index.js` — the host-side half-body, a no-op:

```js
// dsh-schelling-ui —— host 侧半身：no-op，只打一行日志。
// 它的作用：让 dsh 的 client-modules 扫描在启动时于插件树里发现本包，
// 进而按 package.json 的 dsh.client 声明挂载浏览器 bundle lib/client.js。
export const name = 'schelling-ui'

export function apply(ctx) {
  console.log('[dsh-schelling-ui] host plugin loaded!')
}
```

`lib\client.js` — the browser-side bundle: a minimal panel (just one counter button, proving that both the React path and the slot mounting are alive):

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

Install (the same single command as in Step 2, only the package changes):

> Please run `dsh plugin --profile web add C:\dsh-work\dsh-segregation-demo\dsh-schelling-ui` and give me the command output verbatim.

**Restart `dsh web`** (do it yourself in the terminal; see the restart warning in Step 2), then verify the three observation points (same as Step 3):

1. `profiles\web\package.json`: `link:C:/dsh-work/dsh-segregation-demo/dsh-schelling-ui` appears in dependencies, and bundles is likewise appended
2. `--dump-config` shows the `# == dsh-schelling-ui` layer
3. The startup log prints `[dsh-schelling-ui] host plugin loaded!`; a **red square "S" icon** labeled "**谢林模型**" appears in the GUI sidebar; clicking it opens a panel titled "谢林隔离模型 · 交互工作台", and the "点击了 n 次" button is clickable and counts — **the React interaction is alive**

If all three pass, the "installable" checkpoint is passed. The point of the skeleton: the mounting contract has been verified and locked down by the course, so all of your development energy goes into **the feature implementation**.

### 5.3 Then build it out: direct the agent to implement the spec

On top of the skeleton, have the agent implement the 5.1 spec item by item. A reference instruction template (send in the dsh web session):

> On the existing plugin at `C:\dsh-work\dsh-segregation-demo\dsh-schelling-ui\`, implement the Schelling segregation interactive workbench. Port the simulation rules from the host CORE of `C:\dsh-work\dsh-segregation-demo\dsh-segregation\index.js` (mulberry32 / validateGrid / sameRatioAt / step / runSchelling, the same four-neighbor rules as ①). Functional spec: [paste the 5.1 spec table here]. Keep the existing mounting contract (`dsh.client` declaration, ModuleLoader contract, slot registration) unchanged. After each change, write the files to disk and echo the complete content of what you changed.

Three key points in the instruction (acceptance discipline):

1. **The mounting contract must not be touched**: the `dsh.client` in `package.json`, the `window.__ModuleLoader__.load` shape in `lib\client.js`, the slot registration — touch them and it will not install (see "Stuck" at the end of this document)
2. **Model reuse**: have the agent port from ①'s CORE — the two implementations share a source, which is what makes the E5 cross-check meaningful
3. **One feature at a time**: first the parameter controls, then the simulation loop, then the statistics panel; for each feature added, **restart yourself**, verify in the browser, then propose the next — this is the normal rhythm of "directing an agent to develop", not a one-shot generation

### 5.4 Acceptance checklist

Your workbench counts as finished for Step 5 when it reaches the following state:

- [ ] All the parameter items from 5.1 are adjustable; "reset distribution" regenerates the layout from density + seed
- [ ] The "start simulation" button: click to start the evolution, click again to pause; the grid is visible and updates frame by frame
- [ ] The statistics panel has all six items: step count / total moves / isolation index / satisfied fraction / unhappy count / total population
- [ ] With a fixed seed, clicking "reset distribution" produces exactly the same initial layout (reproducible)
- [ ] With default parameters it runs to convergence: A and B each form their own clusters (emergence)

(You do not have to get everything right in one pass — using this checklist to direct the agent to fill in the gaps is itself a legitimate acceptance loop.)

## Step 6 · Tiered experiment route (E1–E5)

Design principle: **from following along to designing yourself** — E1 is follow-along (the baseline run), E2–E3 are parameter exploration, E4 is predict-then-verify (the chat tool), and E5 is the cross-check of the two implementations. Each experiment proceeds as "action → observation → record (write it into your own deliverable)"; for E2–E5 only observation questions are given — you produce the answers by running them.

### E1 · Baseline run (about 5 minutes)

Action: open the workbench → use the default parameters (or a set of your own, just record them clearly) → click "start simulation" → watch the evolution until it converges (or for enough steps).

Record the six statistics-panel items: step count / total moves / isolation index / satisfied fraction / unhappy count / total population.

Observation questions:

- Starting from a mixed layout, after how many steps do A and B begin to form their own clusters?
- What is the final satisfied fraction? Does the final isolation index support Schelling's "mild preferences → strong segregation" conclusion?
- Total moves vs. total population: on average, how many times did each individual move?

### E2 · Threshold exploration

Action: leave the other parameters untouched; run once with the threshold lowered (e.g., 0.3) and once with it raised (e.g., 0.6) (change parameters → reset distribution → start simulation).

Observation questions:

- How many steps did each take to converge? Which threshold converges faster?
- Which final isolation index is higher?
- "A mild individual preference ≠ a mild collective outcome" — under which threshold is the segregation more "extreme"?

### E3 · Density and scale exploration

Action: raise the population density to near full (e.g., 0.9), set the grid size to the large preset (on the order of thousands of individuals), and run once; then lower the density (e.g., 0.5) and run once more.

Observation questions:

- As density rises, how does the number of steps to convergence change? What happens when empty cells are scarce (hint: recall ①'s checkerboard case — what happens when there is nowhere to move)?
- As scale grows from dozens to thousands, does the time to emergence and the final pattern change?
- This is a scale the workbench can handle but ① (≤40×40) cannot — what does that tell you about the division of labor between the two plugins?

### E4 · Prediction before verification (done in chat, using ①'s tool)

The workbench is responsible for exploration; the chat tool is responsible for verification. **This is the use case for "arbitrary grids"**: the `grid` parameter of run_schelling accepts any "array of arrays" no larger than 40×40 (each cell `"A"`/`"B"`/`"."`) — just write it into the chat prompt —

1. **The checkerboard does not converge**: first **write down** your prediction — what will happen to the following full 6×6 checkerboard (A/B alternating, no empty cells) with tolerance 0.8? Then send the grid to run_schelling to verify empirically:

   > Please use the run_schelling tool to simulate this grid, with tolerance 0.8 and seed 42:
   > [["A","B","A","B","A","B"],
   > ["B","A","B","A","B","A"],
   > ["A","B","A","B","A","B"],
   > ["B","A","B","A","B","A"],
   > ["A","B","A","B","A","B"],
   > ["B","A","B","A","B","A"]]

   Observation: with no empty cells, no one can move anywhere → it reports "reached maxSteps without converging" and cuts off honestly.
2. **maxSteps=1 cutoff**: rerun the mixed grid from Step 4 with maxSteps=1 and read the "not converged" report and interpretation.

Observation question: what information does the "not converged" report give the user that a "silent freeze" cannot? (Why should a simulation have a patience limit, and why should it report honestly.)

### E5 · Cross-check of the two implementations

Action: pick a small grid (≤40×40, e.g., the 10×9 grid from Step 4 or one of your own), fixing the same tolerance and seed:

1. Write the grid as JSON and send it to run_schelling in chat; record the trace and the final statistics
2. Reproduce the same layout in the workbench (enter it by hand, or have the agent add an "import JSON grid" feature), run with the same parameters, and record the six statistics-panel items

Judgment criteria (note: **verbatim agreement is not required**):

- **Qualitative conclusions should agree**: both sides should show segregation emerge and both should converge (or both fail to converge)
- **Step-for-step different traces are expected**: the two implementations may differ in rng usage, move ordering, and initial-grid generation — write into your deliverable which implementation differences you think cause the traces to diverge
- **If one side has a bug** (e.g., ① clearly converges while the workbench never converges): first check whether the parameters are aligned, then check the rules ported into the workbench

The lesson: "the same model, two implementations" is a feature, not a defect — independent implementations cross-validating qualitative conclusions is the norm in social-simulation research; the engineering-grade reference implementation in the course repository (Step 7) is the kind that locks "same seed, same trace" down to verbatim agreement.

## Step 7 · Extensions and challenges

In link mode, after changing the code **a restart is enough for it to take effect** — no reinstall needed.

- **Student exercise · allow only 1 unhappy agent to choose per step** (change "parallel update" to "sequential update"): in the `step()` of Step 1, all the agents judged unhappy at the start of the step each make one "move or stay" choice in random order — this is a variant of "parallel update"; real-world individual decisions are often sequential: at any moment only a few people (or even one) are moving. Direct the agent to modify ①'s `step()`:

   > Please change the rule in `step()` in `C:\dsh-work\dsh-segregation-demo\dsh-segregation\index.js` so that only 1 unhappy agent is allowed to choose per step — pick one of this step's unhappy agents at random, move it to an empty cell where "the move would bring satisfaction", and leave the other unhappy agents put for this step; all other rules (four neighbors, threshold check, probe-and-retract, seeded randomness, maxSteps cutoff) stay exactly the same. After the change, echo the complete code of `step()` back to me.

   After the change, **restart `dsh web` yourself** and rerun the Step 4 gold standard (tolerance 0.4, seed 42, the same grid), comparing against the instructor's measured run (2026-12-18):

   | | Original rule: every unhappy agent moves once | New rule: only 1 unhappy agent moves per step |
   |---|---|---|
   | Trace | 0:40 → 1:10 → 2:1 → 3:0 | 0:40 → 1:38 → … → 31:0 (long and slow, with back-and-forth along the way) |
   | Steps to converge | 3 steps | 31 steps |
   | Final isolation index | 85.1% | 88.8% |

   (Also tested with tolerance 0.3/0.6 and different seeds: the original rule converges in 2–5 steps, the new rule in 19–50 steps, and the final isolation index is high on both sides — **the qualitative conclusion does not change; only the process changes**.)

   Observation questions (write into your deliverable):
   - Did convergence get faster or slower? By how much? Why?
   - Did the shape of the unhappy-count decline curve change? The new rule has setbacks (e.g., at step 9 the unhappy count rises back from 26 to 27) — why can a "well-intentioned" move make the situation briefly worse?
   - Did the final segregation pattern change? Does this exercise change the "process" or the "outcome"?
   - Which social-simulation concept does this correspond to? (Hint: parallel update vs. sequential/asynchronous update — the time scale of individual decisions)

   When you are done, do not forget: ② the workbench is an independent implementation and will not change along with ① — which is exactly the "same model, two implementations" of Section 4. If you later want to do an E5-style comparison, first revert ① to the original rule, or make sure both sides use the same conventions explicitly.
- **Free exploration · the "create your own plugin" button** (instructor-tested 2026-12-17): the dsh web sidebar has a "create your own plugin" entry — clicking it pre-fills the chat input with the prompt "创建一个带左侧栏入口的 DSH 插件。" ("Create a DSH plugin with a left sidebar entry."), and after you send it the agent in the session takes over and freely generates the plugin code. Note the contrast with the formal path: the code the agent freely generates **is different every time**, and whether the mounting contract is correct is pure luck — so it is suitable for after-class free exploration (seeing what structures the agent can still assemble, and whether they install or not); **the formal lab still follows the "skeleton + spec" route**. Controlled reproduction vs. free generation — the division of labor between the two is exactly what this lab wants you to appreciate
- **Advanced reading · the course-version workbench** (course repository `ai4s\weeks\week07\dsh-schelling-ui\`, an engineering-grade reference implementation, not installed by this lab): if you want to see how far "the same model, two implementations" can be locked down, read it —
   - The two-sided structure: `lib/index.js`, the host-side half-body (a no-op that prints one log line, proving this package is loaded as a Loader entry — its key role is to let the client-modules scan discover this package in the plugin tree at startup and then mount the browser bundle according to the `dsh.client` declaration in `package.json`); `lib/client.js`, the browser-side bundle
   - Its CORE is an **isomorphic port** of ①'s CORE (the same four-neighbor rules, the same Fisher–Yates ordering, the same rng consumption order), with a built-in `runSelfCheck()` self-check (automatically cross-checks against the Step 4 gold standard at load time) — achieving verbatim cross-validation of "same seed, same trace"
   - `port-test.mjs`: a Node-side differential test — it materializes the bundle in a stub environment (a fake `window.__ModuleLoader__` + React stubs), then compares the outputs of the browser CORE and the host CORE: deep comparison over 7 grids, the single-step interaction path, reproducibility/divergence, verbatim-identical error messages, and a component-rendering smoke test — 18 assertions in total. Send in the dsh web session: > Please run `node <course-repo-path>\ai4s\weeks\week07\dsh-schelling-ui\port-test.mjs` and give me the output verbatim (the host path defaults to your `C:\dsh-work\dsh-segregation-demo\dsh-segregation\index.js`, so no argument is needed). Have the agent run it once and appreciate "how porting fidelity is locked down by a machine"

## Step 8 · Uninstall and cleanup

In the dsh web session, have the agent run:

```powershell
dsh plugin --profile web remove dsh-segregation
dsh plugin --profile web remove dsh-schelling-ui
```

(Students who never installed the workbench can skip the second line.) After uninstalling, likewise **you yourself must restart `dsh web` in the terminal** for it to take effect. Do **not delete** the web profile directory itself (it is the GUI recipe the course uses; this lab only installs and unloads packages within it — see the unified cleanup checklist at the end of Section 5 of `dsh-plugin-install-lab.md`).

> **The BOM pit for writing JSON/YAML** (stepped on in practice, 2026-12): PowerShell's `Set-Content -Encoding UTF8` writes a BOM header, and dsh then reports `SyntaxError: Unexpected token` when parsing the manifest and rejects the installation. When having the agent write files to disk, the instruction must state "UTF-8 without BOM" (the instruction template in Step 1 already includes it); if you write files manually with PowerShell, use `[System.IO.File]::WriteAllText($path, $text, (New-Object System.Text.UTF8Encoding($false)))`.

## Mechanism summary (dev-oriented)

- **The roles of the triad**: the manifest (`package.json`) = the identity declaration, whose `dsh.bundle` field is the passport that makes "installed = mountable" work; `cordis.patch.yml` = the mounting blueprint, whose `insert` puts an entry into the plugin tree; `index.js` = the code body, whose `apply(ctx)` is invoked at startup to register a tool for the model
- The four-step black box of `dsh plugin add` applies equally to your own package (see Section 3 of `dsh-plugin-install-lab.md`); the only difference is that a local path goes through a junction — change the source, restart, and it takes effect, with no reinstall
- `ctx.tools.register` requires `output: { schema, render }`: `execute` returns a structured data object and `render` renders it into text for the model to read (a hard constraint of dsh 0.3.0rc2; omit it and you get `must declare output` and the entry fails to activate)
- **Seeded randomness is the baseline of an auditable simulation**: `mulberry32(seed)` makes "random" reproducible — same seed, same trace. In writing a simulation, fix the seed first, then talk about results
- **The convergence cutoff is an engineering necessity**: the Schelling model does not guarantee convergence in finitely many steps (a full checkerboard never converges); `maxSteps` is the patience limit, and "not converged" must be reported honestly — this is also the embryo of "embedding quality control into the simulation"
- **The same model, two implementations**: ① the host tool (feeding the model: seeded randomness, arbitrary JSON grids ≤40×40, structured results) and ② the browser workbench (feeding the human: large grids, initialization by density, rich parameters) are two independent implementations of the same rules — qualitative conclusions should agree, verbatim agreement is not promised (rng usage / move ordering / initial grid are all legitimate reasons for differences). The course repository's reference implementation shows the other end: an isomorphic port + 18 port-test assertions lock the "two implementations" into "one core", achieving verbatim cross-validation of same seed, same trace
- **The division-of-labor principle**: the GUI is responsible for fast exploration and intuition (dragging sliders, adjusting density, watching thousands of individuals emerge), the agent tool is responsible for auditing and arbitrary grids (≤40×40); the two implementations cross-validate qualitative conclusions on small grids (E5)
- **The agent as executor**: file creation, installation, and uninstallation are all done by the agent in the dsh web session, while you are responsible for the instructions, the acceptance checks, and the understanding; but **the restart right is always in your own hands** — the agent restarting dsh web = killing your own session (a drop is expected behavior, not a malfunction)
- The plugin you write has **the same permissions as a first-party plugin** — if you share/publish it to others, the installing side faces the same supply-chain issues (the red lines in Section 5 of `dsh-plugin-install-lab.md`); when publishing, remember to declare the compatible dsh version range with `engines.dsh`

## Stuck (dev-oriented)

- **Tool registration fails with `must declare output { schema, render, presentationMeta? }`** → `ctx.tools.register` in dsh 0.3.0rc2 requires `output`: `execute` returns a structured data object and `output.render` renders it into text (the skeleton in Step 1 already has this shape; you will see `1 entry did not activate` in stderr)
- **The agent says it cannot find the run_schelling tool** → ① restart `dsh web` (the plugin tree is composed at startup; no hot reload); ② confirm the `# == dsh-segregation` layer exists in `--dump-config`; ③ check that the grid you gave is an "array of arrays" with cells only `"A"`/`"B"`/`"."`
- **The sidebar has no "谢林模型"** → ① restart `dsh web` (the plugin tree is composed at startup; no hot reload); ② confirm the `# == dsh-schelling-ui` layer exists in `--dump-config`; ③ confirm the installation path is `C:\dsh-work\dsh-segregation-demo\dsh-schelling-ui` (the one you developed yourself)
- **The panel will not open / opens blank / there is a sidebar icon but no panel** → the host half-body loaded but the browser bundle did not mount: check three things — whether the `dsh.client` declaration is in `package.json`, whether the `window.__ModuleLoader__.load` contract in `lib\client.js` matches the skeleton (id, factory(require), returning { inject, apply }), and whether you restarted after the change. Compare paragraph by paragraph against the course repository reference implementation (`ai4s\weeks\week07\dsh-schelling-ui\lib\client.js`)
- **The GUI and the chat results do not match** → ① first check whether the parameters match: grid, threshold, seed, density; ② parameters match but results differ — this is expected: the two plugins are two implementations of the same model (rng usage / move ordering / initial-grid generation may differ); verbatim agreement is not promised — what should agree is the qualitative conclusions (segregation emerges, converged or not) — write the differences into your deliverable (E5); ③ only the chat side requires reproducibility for the same grid + same seed; if it cannot reproduce, check whether the seed is fixed
- **Every run gives a different result** → the seed is not fixed: confirm the prompt includes a seed (or use the code's default seed=42); the same seed necessarily gives the same trace — that is the design purpose of `mulberry32`
- **The report says "reached maxSteps without converging"** → not necessarily a bug: when the grid is full with no empty cells, no one can move (see the E4 checkerboard experiment in Step 6); or the tolerance is too high. Increase maxSteps, lower tolerance, and retry
- **The grid is too large / the trace is too long** → the grid limit is 40×40; when the trace exceeds 12 steps, render automatically omits the middle (showing the first 8 steps and the last 3)
- **Changed the code but it does not take effect** → in link mode you must **restart** `dsh web` (the plugin tree is composed at startup; no hot reload); confirm you edited the source directory `C:\dsh-work\dsh-segregation-demo\dsh-segregation\` (host) or `...\dsh-schelling-ui\` (the workbench) — the two entries in node_modules are junctions pointing at them, not copies
- **Installation rejected with `Cannot validate installed package ... SyntaxError`** → a BOM header (see the pit above); rewrite the file without BOM
- **The files the agent wrote to disk will not install / report `SyntaxError`** → most likely the encoding went wrong (a BOM header) or characters were altered: have the agent re-save as UTF-8 without BOM and cross-check character by character against the canonical source code you pasted
- **The session suddenly drops / the page cannot connect** → you let the agent restart `dsh web` — what it restarted is this very service you are connected to. Expected behavior: go back to the terminal, run the startup command again, refresh the browser, and log in again
- Installation-type problems (`'pnpm' 不是内部或外部命令`, compression conflicts, port already in use, etc.) → see "Stuck" at the end of `dsh-plugin-install-lab.md`
- Stuck → ask an AI (attach the error) → help each other → raise your hand to the instructor

**Completion marker**: you have seen with your own eyes the `console.log` of the code you directed the agent to write to disk printed at dsh startup; you have seen your registered tool called by the agent in a GUI session; you can point at the triad and say what each file declares to dsh; you can direct the agent in a dsh web session through the full create→install→invoke→uninstall flow; **the workbench is one you developed yourself**: parameters adjustable (grid size / threshold / density / steps per frame / seed), "start simulation" runs, the statistics panel has all six items; you can independently complete E1–E5; you can state the division of labor between the two plugins, and why "the same model, two implementations" does not promise verbatim agreement.