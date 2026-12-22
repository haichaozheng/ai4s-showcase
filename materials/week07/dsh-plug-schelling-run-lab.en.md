# Week 07 · dsh Plugin-Run Lab: install the teacher-prebuilt Schelling model plugins and run E1–E5 (dsh-plug-schelling-run-lab)

> This document is the **run volume** of the Week 07 plugin lab — an alternative route to the development track: this week's main lab is `dsh-plug-dev-lab.md` (developing plugins from scratch); if a student cannot complete the development, they may switch to this route — install the two teacher-prebuilt plugins (the archive `dsh-segregation-demo.zip`, distributed via the course platform), run the same five Schelling segregation experiments E1–E5, and write the observations into the deliverables. The two routes converge on the same experiment line: the only difference is whether ② the workbench is teacher-prebuilt or self-developed (the development track also closes with E1–E5 — see Step 6 of plug-dev-lab). Prerequisite: `dsh-plugin-install-lab.md` completed (dsh works, the `web` profile works, the restart discipline is known).
>
> Testing note: all algorithm and trace values in this document were measured on the teacher's machine (2026-12-22, both plugin cores called directly from Node; the GUI animation loop was checked line-by-line for equivalence with the core); panel control names, value ranges and hint texts were checked item by item against ②'s source (`lib\client.js`); install commands and error appearances follow install-lab's 2026-12-17 measurements.

## Lab objectives

**Concepts**:

- Be able to state the division of labor between the two plugin types: host tools (for the model, called in chat) and Client-UI plugins (for the human, browser panels)
- Be able to explain in your own words the Schelling segregation model's core conclusion: mild individual preferences are enough to produce strong group segregation
- Be able to explain why the "step-count measure" must be aligned before cross-checking two implementations

**Hands-on**:

- Independently complete the installation, verification and restart of both plugins
- Independently run E1–E5, filling in the experiment record table and the three reflection questions
- Reproduce "verbatim agreement between two implementations" in E5, and explain why

---

## Section 1 · The model and the two plugins

### The model in one sentence

On a residential grid, two types of agent (denoted `"A"` and `"B"`) coexist with empty cells. Each agent looks only at its own four-neighborhood (up/down/left/right): if the share of same-type agents among occupied neighbors falls below the tolerance threshold, the agent is "unhappy"; unhappy agents one by one move to an empty cell where they "would be happy after moving", until everyone is happy (converged) or nowhere is left to move. **Nobody orders "segregation" — segregation grows by itself**: this is Schelling's 1971 original thesis — mild individual preferences are enough to produce strong group segregation.

### Two plugins, two roles

| | ① `dsh-segregation` | ② `dsh-schelling-ui` |
|---|---|---|
| Plugin type | **Host tool** — registered into the dsh runtime, a tool the model calls by itself in chat | **Client-UI plugin** — injects a browser-side panel into the dsh web interface |
| Serves whom | The model: the agent calls `run_schelling` in a GUI session | You: the "Schelling Model" workbench with the red-background white "S" icon in the sidebar |
| Input | Any hand-written grid (≤40×40) | Random initial layout (≤120×120) or an imported grid |
| Role | Auditing and arbitrary grids: step-by-step trace, final statistics | Parameter tuning, animation, fast exploration |

The two plugins share the same model core (same source, see Section 4), which is what makes the E5 cross-check meaningful. The division-of-labor principle: **the GUI is responsible for fast exploration and intuition; the chat tool is responsible for auditing and arbitrary grids**.

---

## Section 2 · Installation (unzip → add → restart → three verification points)

### 2.1 Unzip

Extract the archive distributed via the course platform to any path (the example uses `C:\dsh-work\`). After extraction you get `dsh-segregation-demo\`, containing two plugin folders:

```
dsh-segregation-demo\
├── dsh-segregation\        ← ① three-file kit: index.js, cordis.patch.yml, package.json
└── dsh-schelling-ui\       ← ② four files: lib\client.js, lib\index.js, cordis.patch.yml, package.json
```

Remember these two paths — the next step uses them.

### 2.2 Install the two plugins

Same command as install-lab Section 3, only the package is replaced with a local path. Send in a dsh web GUI session (replace the paths with your own):

> 请执行 `dsh plugin --profile web add C:\dsh-work\dsh-segregation-demo\dsh-segregation`，把命令输出原样给我。

("Please run `dsh plugin --profile web add C:\dsh-work\dsh-segregation-demo\dsh-segregation` and give me the command output verbatim.")

> 请执行 `dsh plugin --profile web add C:\dsh-work\dsh-segregation-demo\dsh-schelling-ui`，把命令输出原样给我。

("Please run `dsh plugin --profile web add C:\dsh-work\dsh-segregation-demo\dsh-schelling-ui` and give me the command output verbatim.")

The agent runs the commands for you while you watch the execution output — that is the living teaching material for install-lab Section 3's "four-step black box". The only difference: the package source is a local path rather than npm — pnpm doesn't download or copy the source, but places a **directory junction pointing at your source directory** in `node_modules`. The manifest is your own source file: change the code, restart dsh, and it takes effect (the standard posture for plugin development; used by the optional exercise in Section 4).

### 2.3 Restart dsh web (you do it yourself in the terminal)

After installing plugins you must restart `dsh web` for them to take effect (the plugin tree is synthesized at startup, no hot reload). **The restart can only be done by you in the terminal**: go to the terminal window running `dsh web`, Ctrl+C to stop, and re-run the startup command. **Never let the agent restart it for you** — what it restarts is the very service you are connected to, and your session will drop on the spot (a drop is not a failure; see "Stuck?" at the end for handling).

### 2.4 Three verification points

1. **① really ran**: the startup terminal should print `[segregation] plugin loaded!` — direct evidence that the plugin's code executes at dsh startup
2. **② is mounted**: the dsh web sidebar shows the "Schelling Model" with the red-background white "S" icon — clicking it opens the workbench
3. **Both layers are in the tree**: send in a GUI session (same question as install-lab Section 3 evidence point 2):

   > 运行 `<你的venv>\Scripts\dsh.exe --profile web --dump-config`，把输出里所有以 `# == ` 开头的层标题列给我。

   ("Run `<your-venv>\Scripts\dsh.exe --profile web --dump-config` and list me every layer title in the output that starts with `# ==`.)

   You should see both `# == dsh-segregation` and `# == dsh-schelling-ui` layers (teacher-machine measurement 2026-12-22: both layers present, with entries `- id: segregation` and `- id: schelling-ui` respectively)

---

## Section 3 · Getting to know the workbench

Open "Schelling Model" in the sidebar. The panel has two blocks: the parameter-control area and the "grid and statistics" area (A = blue, B = orange, empty = light).

### Control inventory

| Control | Values / default | What it does |
|---|---|---|
| Grid size | Presets 20×20 / 50×50 / 100×100, custom 5–120, default 50 | Side length of the square grid |
| Movers per step | **1 (fine step) / all in one round**, default 1 | The step-count measure; the difference between the two is the key to E5, see below |
| Similarity tolerance threshold | 0–1, step 0.01, default 0.30 | Happiness gate: an occupied agent is happy when the same-type share among its occupied up/down/left/right neighbors reaches this value |
| Population density | 0–100%, step 1%, default 80% | The fraction of cells occupied by A/B; the rest is empty land |
| Random seed | Integer, default 42 | Same seed = same initial layout and evolution trace |
| Steps per frame | 1–10, default 1 | How many steps are executed consecutively per screen refresh |
| Inter-frame delay | 20–500 ms, default 60 | Wait between two screen refreshes; larger = slower animation |

Buttons: **Reset distribution** (regenerate a random layout by current density and seed) / **Start simulation** (start or pause). Below the buttons there is also a collapsible **Import JSON grid** (paste an "array of arrays", click "Apply grid" — used by E4/E5).

### The six stats and the five states

The stats panel has six items: **steps / total moves / segregation index / happy ratio / unhappy count / total individuals**.

The status label has five states: **ready / running / paused / converged / not converged (nowhere to move)**.

### Fine step vs all-in-one-round: two step-count measures

- **1 (fine step)**: each step randomly picks one currently unhappy agent, which moves at most once. More steps, finer changes; good for watching individual movement
- **All in one round**: each step lets every currently unhappy agent move once. Converges faster; good for batch parameter sweeps. The workbench's built-in help text says: "consistent with the step-count measure of the host tool run_schelling" — remember this sentence; E5 uses it

Note: after changing size/density/seed the panel prompts you — it takes effect only after clicking "Reset distribution"; changing the threshold takes effect immediately (it pauses first if running).

---

## Section 4 · Two places to read in the code (read-only, no changes)

Open `dsh-schelling-ui\lib\client.js` and search inside it:

1. **Find `DEFAULT_PARAMS`**: what are the seven default parameters? Compare against the default-value column of the Section 3 table — all of the workbench's default parameters are written here
2. **Search for "每步搬迁人数" (movers per step)**: what measure does the help text for "all in one round" claim to be consistent with? (Answer: consistent with the step-count measure of the host tool `run_schelling` — this is exactly what E5 will verify.)

Also read the file-header comments along the way: ②'s browser-side core is **same-source** as ①'s `dsh-segregation\index.js` (same four-neighborhood, same shuffle order, same one-by-one moving rule). Remember "same source" — it is the answer to E5.

**Optional exercise (a small modification, do it only if you have capacity)**: change `tolerance: 0.3` to `tolerance: 0.5` in `DEFAULT_PARAMS`, save → restart `dsh web` yourself in the terminal → refresh the browser: the workbench's default threshold becomes 0.50. This is the direct benefit of local-path installation (junction): the source is in your hands — change it, restart, done, no reinstall needed. Note: after the change, the default values in the Section 3 table no longer match your copy — remember to change them back before E1/E5, or just skip the exercise.

---

## Section 5 · Experiments E1–E5

Design principle: **from following along to designing your own** — E1 follow along (baseline run), E2–E3 parameter exploration, E4 predict-then-verify (chat tool), E5 cross-check of two implementations. Each proceeds as "operate → observe → record (write into your own deliverables)"; E2–E5 give only observation questions — you run the answers yourself.

### E1 · Baseline run: watch segregation grow from zero (follow along)

**Operate**: keep everything at default (50×50 / threshold 0.30 / density 80% / seed 42 / 1-person fine step / steps per frame 1 / inter-frame delay 60 ms) → click "Reset distribution" → click "Start simulation", watching until the status turns "converged". Measured: 437 steps, about half a minute at default speed; to go faster, pull "steps per frame" up to 10.

**Observe**: blue and orange intermingled, same-color clusters grow and keep expanding; the stats panel's "unhappy count" falls from its peak to 0; the "segregation index" keeps rising.

**Record**: initial unhappy count / total steps / final segregation index / final happy ratio.

**Teacher measurement (2026-12-22)**: initial unhappy 477, same-type ratio 48.9%; converged in 437 steps; final segregation index 73.6%, happy ratio 100% (1971/1971 all happy). Same seed = same trace — your numbers should match it; if not, first check that every parameter is at its default.

### E2 · Density exploration: empty cells are the price of evolution

**Operate**: switch "movers per step" to **all in one round** (everyone moves once per step; converges fast, good for batch parameter sweeps); keep threshold 0.30 / seed 42; change density to 50% → "Reset distribution" → "Start simulation" and run to convergence; then change to 80%, 95%, 100% in turn (after each density change, "Reset distribution" first, then run).

**Teacher measurement (2026-12-22, all-in-one-round)**:

| Density | Result |
|---|---|
| 50% | Converged, 4 steps, final segregation index 80.9% |
| 80% | Converged, 5 steps, final 75.8% |
| 95% | Converged, 5 steps, final 76.2% |
| **100% (full)** | **0 steps, status directly shows "not converged (nowhere to move)"**, stuck at the initial 48.9% |

**Questions**: why doesn't the full grid converge? With empty cells available, does density change "whether it can converge"? How does the initial unhappy count vary with density (measured: 358 / 477 / 664 / 782)?

**Record**: four rows of data + one sentence explaining the 100% result.

### E3 · Threshold sweep: how much "tolerance" it takes for strong segregation

**Operate**: change density back to 80%, all-in-one-round, seed 42; thresholds in turn 0.10 → 0.30 → 0.50 → 0.70, clicking "Reset distribution" before each run (same seed + density + size → same initial layout, so the four runs are comparable).

**Teacher measurement (2026-12-22, all-in-one-round)**:

| Threshold | Steps | Final segregation index |
|---|---|---|
| 0.10 | 2 | 65.0% |
| 0.30 | 5 | 75.8% |
| 0.50 | 6 | 85.4% |
| **0.70** | 5 | **100.0%** (all non-isolated agents have exclusively same-type neighbors) |

**Questions**: at what threshold does "large-scale segregation" appear? What does this curve from 65% to 100% say about Schelling's 1971 thesis?

**Record**: four rows of data + one-sentence conclusion.

### E4 · Predict-then-verify: the checkerboard nobody can move (chat tool ①)

**First write down your prediction**: a 6×6 full checkerboard (A/B alternating, no empty cells) + threshold 0.8 + seed 42 — what will happen?

**Operate**: send in a GUI session (the grid can be copied directly):

> 请用 run_schelling 工具模拟这个网格的隔离演化，tolerance 用 0.8，seed 用 42：
> [["A","B","A","B","A","B"],["B","A","B","A","B","A"],["A","B","A","B","A","B"],["B","A","B","A","B","A"],["A","B","A","B","A","B"],["B","A","B","A","B","A"]]

("Please use the run_schelling tool to simulate the segregation dynamics of this grid, with tolerance 0.8 and seed 42: [...]")

**Teacher measurement (2026-12-22)**: it returns "reached maxSteps without converging", trace `0:36 → 1:36 → … → 100:36` — 100 steps, 36 unhappy from start to finish, zero moves.

**One-step comparison (optional)**: paste the same grid into ②'s "Import JSON grid" (set threshold to 0.80 first) → no need to press start; the status immediately shows "not converged (nowhere to move)".

**Questions**: both sides say "not converged" — why does ① say "reached maxSteps" while ② says "nowhere to move"? What does each wording emphasize? (Hint: ① has no concept of "stuck" and can only truncate by step count; ② detects "nobody can move this round" and stops early.)

**Record**: prediction vs measurement + the two wordings + one sentence of explanation.

### E5 · Cross-verification: two implementations, verbatim agreement (all-in-one-round)

**First write down your prediction**: ① is a chat tool, ② is a browser workbench — two implementations. Same grid, same threshold, same rng seed — will the results agree?

**Operate on the ② side**: set parameters — threshold 0.40, seed 42, switch "movers per step" to **all in one round**, steps per frame 1, inter-frame delay 500 ms (easy step-by-step recording; if you can't keep up you can pause and record — state is not lost) → expand "Import JSON grid" → paste the gold-standard grid below → click "Apply grid" → record the initial state → click "Start simulation" → record step by step.

Gold-standard grid (10 rows × 9 columns with 33 empty cells; copy directly into the import box):

```json
[["A","A","B",".",".","B","B","A","."],
["A","B",".","B","A",".","A","B","."],
[".","B","A","A","B",".","B","A","."],
["A",".","B",".",".","B","A","B","."],
[".","B","A","B",".","A",".","B","A"],
["A","B",".","A","A","B",".","B","."],
["B",".","A",".","B","A",".","A","B"],
[".","A","B",".","B",".","A","B","."],
["A",".","B","B",".","A",".","B","."],
["B","B",".","A",".",".","B","A","B"]]
```

**②-side measurement (2026-12-22)**: initial unhappy 40, total individuals 57 → step-by-step unhappy 40 → 10 → 1 → 0 → steps reach 3, status "converged", final segregation index 85.1%, happy ratio 100%.

**Operate on the ① side**: send the same prompt in a GUI session, with the grid replaced by the gold-standard grid above and tolerance changed to 0.4:

> 请用 run_schelling 工具模拟这个网格的隔离演化，tolerance 用 0.4，seed 用 42：
> (paste the gold-standard grid JSON above here)

("Please use the run_schelling tool to simulate the segregation dynamics of this grid, with tolerance 0.4 and seed 42: [...]")

**①-side measurement (2026-12-22)**: "Tolerance 0.4, random seed 42: evolved 3 steps, converged (everyone happy)", trace `0:40 → 1:10 → 2:1 → 3:0`, "Final: average same-type neighbor ratio 85.1%; happy 57, unhappy 0 (isolated 0)".

**Comparison**: do the steps agree? Do the final statistics agree? **Teacher measurement (2026-12-22, both plugin cores called directly from Node): trace, final grid and final statistics are all verbatim identical** — you should be able to reproduce it in the GUI and in chat.

**Why they agree**: ②'s source file-header comment says its core is "same source" as ① (Section 4); the "all in one round" help text says "consistent with the step-count measure of the host tool run_schelling". Same source → same rules → same random-number consumption order → same trace.

**Counter-question**: switch back to "1 (fine step)", re-import the grid and run again — still identical? Measured: ② becomes **29 steps**, final 86.4%; ① is still 3 steps. Fine step = one person moves per step; all-in-one-round = everyone moves once per step — different step-count measures, so traces necessarily differ — **the measure must be aligned before any cross-check**.

**Warning**: after importing a grid, **don't click "Reset distribution"** (it replaces your imported grid with a random layout); if you mess up the parameters midway, just paste the JSON again and click "Apply grid" (the simulation rebuilds from scratch and the random sequence returns to the seed).

**Record**: prediction + both sides' results + whether they agree + a one-sentence explanation of "why they agree / why switching modes doesn't".

---

## Section 6 · Deliverables

**Experiment record table** (one row per experiment, E1–E5):

| Experiment | Key parameters | Key results | One-sentence conclusion |
|---|---|---|---|
| E1 | | | |
| E2 | | | |
| E3 | | | |
| E4 | | | |
| E5 | | | |

**Three reflection questions** (answer in your own words):

1. Why can "mild individual preferences" produce "strong group segregation"? Explain with E3's curve.
2. What do the "fine step" and "all-in-one-round" measures mean? Why must the measure be aligned before a cross-check (E5)?
3. The same "not converged" fact — why do ① and ② word it differently (E4)? What does this suggest about "how tool design shapes observation"?

---

## Stuck?

- **The agent says it can't find the run_schelling tool** → ① restart `dsh web` (the plugin tree is synthesized at startup, no hot reload); ② check that the `# == dsh-segregation` layer exists in `--dump-config`; ③ check that the grid is an "array of arrays" with cells only `"A"`, `"B"`, `"."`
- **No "Schelling Model" in the sidebar** → ② isn't installed or wasn't restarted: check `profiles\web\package.json` dependencies and bundles for `dsh-schelling-ui`
- **Session drops after restart** → a drop is not a failure: go to the terminal, re-run `dsh web`, and reopen the tokenized address in the browser
- **Numbers after importing don't match the document** → first check the threshold (import generates statistics at the threshold of the moment of import), then check whether you accidentally clicked "Reset distribution" (the imported grid was replaced by a random layout)
- **Mess up the parameters midway through E5** → paste the grid JSON again, click "Apply grid", and start over from "set parameters"
- **GUI and chat results don't match** → first align the four-piece set: grid, threshold, seed, moveMode. **In all-in-one-round mode, if the four-piece set matches, results should be verbatim identical** (teacher measurement); if not, check in order: ① are the parameters really identical (including whether the Section 4 optional exercise was changed back) ② has it been restarted ③ is the grid character-for-character the same. Fine-step mode does not participate in comparison with ①
- Stuck → ask AI (attach the error) → help each other → raise your hand for the teacher

---

## Completion check

- You can independently complete E1–E5 and fill in the record table and the three reflection questions
- You can state the division of labor between ① and ②: whom they serve, grid limits, arbitrary grids vs random exploration
- You can explain why E5 is verbatim identical in all-in-one-round mode and why switching to fine step breaks it
- (Optional exercise) You completed the small modification and can explain "why a restart after the change is all it takes"