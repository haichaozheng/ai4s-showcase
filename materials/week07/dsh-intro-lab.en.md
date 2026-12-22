# Week 07 Session 1 · Getting Started with dsh (dsh-intro-lab)

> Companion to Section 1 "Meeting dsh: the User" of `plan.md`. This document is an in-class walkthrough guide: complete it section by section, in order; every section has an explicit completion check.

## Lab objectives

- Complete the dsh installation and configuration (Python SDK route, including the Web GUI), and **pin the version number**
- Complete your first task with dsh — the Dictator Game (GUI main line): first have dsh "play 30 times in a row" within a single session, then have it write a program that makes 30 **fully independent API calls**, so you understand the difference between the two sampling protocols and the basic loop of "task → model request → tool call"
- Be able to audit a development process with the Trajectory view: what the model said at each step, which tools it called, where the tokens went
- Be able to explain in your own words dsh's "everything is a plugin" architecture (Cordis) and the three rules of use

---

## Section 0 · Background overview: the harness and Cordis

**Harness (the runtime scaffolding)**: an agent runtime environment built around an LLM — tool calling, session management, system-prompt assembly, permission approval. The model is the "brain"; the harness is the "body". dsh (DeepSeek Harness) is the harness open-sourced by DeepSeek; it is currently a **technical preview** (developer preview), and the official team explicitly warns of breaking changes.

**Overall framework diagram** (look at the picture first to build the big picture; we unpack it block by block below; the "brain" model sits outside the harness, everything else is a plugin; bidirectional arrows = interaction, and except for the adapter and the model, everything goes through the single shared context):

```mermaid
flowchart TD
    MODEL["DeepSeek model (the brain)"]
    subgraph HARNESS["dsh harness (the body) — everything above Cordis is a plugin"]
        ADAPTER["Model adapter plugin<br>connects the model into the context"]
        CTX["Single context (shared environment)<br>service registry · manifest matching<br>revertible effects accumulated LIFO"]
        P1["agent loop<br>the main task loop"]
        P2["Tool plugins<br>bash / files / retrieval"]
        P3["Session log plugin<br>JSONL audit trail"]
        P4["Web UI plugin<br>approval and visualization"]
    end
    MODEL <--> ADAPTER
    ADAPTER <--> CTX
    P1 <--> CTX
    P2 <--> CTX
    P3 <--> CTX
    P4 <--> CTX
```

**Cordis: the theoretical foundation of dsh's "everything is a plugin".** dsh is built on the Cordis meta-framework, which gives "plugins hot-pluggable at runtime" a formal guarantee built on two mechanisms:

> **Name origin**: Cordis is the possessive of the Latin word for heart (*cor*) — "of the heart". It was once the heart of the Koishi chatbot framework (extracted from Koishi as a standalone meta-framework in 2022), and is now the core runtime of dsh. The first author is Shigma (Shi Yifan, Peking University / DeepSeek-AI), the author of Koishi itself — the paper below is not external theoretical packaging but the formalization of four years of production practice of Cordis (supporting the 4000+ plugin ecosystem of Koishi).

| Mechanism | What problem it solves | Intuition |
|---|---|---|
| **Revertible effects** | Temporal composability: when a plugin is unplugged, its side effects must be fully undone | Every modification to the context carries its own "undo operation"; the runtime accumulates these undos Last-In, First-Out (LIFO); unloading a plugin = executing its undos one by one, returning the environment to the state as if the plugin had never existed (the precise meaning of "returning" is discussed in "Two points that are easy to over-interpret" below) |
| **Reactive coeffects** | Spatial composability: components automatically activate/deactivate as dependencies appear/disappear | A component pre-declares a manifest of "which services I depend on"; thereafter, whenever a service is registered or withdrawn in the shared environment, the runtime checks the manifest again — components whose dependencies are all satisfied **start running automatically**, components whose dependencies are removed **stop automatically and revert**, and components whose manifest did not change are left alone |

**One example** (how the two mechanisms work together): suppose a "chart plugin" declares a dependency on the `database` service, and a "database driver plugin" provides it.

1. While the driver is not loaded, the chart plugin **sits quietly in a deactivated state** — no error, no spinning
2. The driver plugin loads and registers `database` in the shared environment → the runtime re-checks and finds the chart plugin's manifest **fully satisfied** → it activates automatically
3. The driver plugin is unplugged → the chart plugin's manifest is **no longer satisfied** → it deactivates automatically, and while deactivating it reverts everything it did (registered events, open connections) in LIFO order — the "automatic deactivation" in point 2 is carried out by the "revertible effects" in point 1. (The strict order is: the driver first "stops providing" → the chart plugin deactivates and reverts first → only afterwards does the driver actually withdraw its binding. This ordering guarantee ensures the chart plugin can still read a consistent database throughout the cleanup — the paper calls this the ordering guarantee.)

**Lifecycle of the example** (①②③ correspond to the three steps above; solid arrows = actions, yellow boxes = state and ordering-guarantee notes):

```mermaid
sequenceDiagram
    participant D as Database driver plugin
    participant X as Shared environment (single context)
    participant C as Chart plugin

    Note over C: ① Driver not loaded: manifest unsatisfied<br>→ quietly deactivated (no error, no spinning)
    D->>X: ② Loads, registers database
    X->>X: Re-check chart plugin manifest: all satisfied
    X->>C: Activate automatically
    Note over C: Chart plugin runs:<br>registers events, opens connections<br>(every effect carries its undo)
    D->>X: ③ Unplugged: first "stop providing"
    X->>C: Manifest unsatisfied → deactivate automatically
    C->>X: Revert runtime installations in LIFO: unregister events, close connections<br>("revertible effects" take over)
    Note over X: Ordering guarantee: throughout the cleanup<br>the chart plugin still reads a consistent database
    X->>D: Only then is the binding actually withdrawn
```

Both are unified in the **single context**: components never talk to each other directly — every interaction is mediated by this shared environment (services are registered here, manifests are checked here), so operations of different plugins can interleave without interfering (in the sense of observational equivalence, see below). The implication for dsh: the model adapter, tools, session log, agent loop, even the Web UI itself are all mountable/unmountable/replaceable plugins — "there is no privileged kernel that needs patching".

**Two points that are easy to over-interpret** (the paper is explicit; do not distort these when retelling):

1. **"Full reversion" is on observational equivalence, not byte-level restoration**. Physical state cannot be restored as it was: `free` releases memory but does not restore the heap layout; a message already sent cannot become unsent. What Cordis guarantees is: everything **observable** through the plugin interface returns to the state it would be in without that plugin; and only positions bound as "keys" are within the reversion scope — which positions enter the context is a design decision (the paper calls this the "system boundary").
2. **The architecture guarantees the mechanism; the correctness of reversion is the plugin author's witness obligation**. The runtime tracks every effect, holds the accumulator, and reacts to dependency changes — but it does **not check** "whether the undo you provide actually reverts this effect". The paper is unambiguous here: that the inverse operation truly reverts, and that same-key operations truly commute, are obligations (witnesses) of the component author. Cordis's real contribution is not removing developer responsibility but turning it from "cleanup code scattered everywhere, relying on self-discipline" into "an explicit, local, checkable obligation at every effect site".

> Further reading (optional): the Cordis design paper *A Programming Paradigm for Spatiotemporal Composability* (arXiv:2608.25512, link on the official site). A 92-page formal PL paper; reading Chapter 1 (motivation) and the beginning of Chapter 3 (the two mechanisms) is enough — no proofs required.

> **Chinese introductory reference (third-party tutorial, unofficial)**: [Runoob · DeepSeek Harness series](https://www.runoob.com/deepseek-harness/deepseek-harness-intro.html) (intro / installation / usage / Python SDK / plugins / development topics, 30+ articles). The "intro" article corresponds to Section 0 of this page — what a harness is, everything-is-a-plugin, the Cordis kernel, the Trajectory audit trail — good for a quick pre-class pass to build the big picture; its "plugins and development" topic corresponds to the content of `dsh-plugin-install-lab.md` and `dsh-plug-dev-lab.md`. **One deviation you must be warned about**: the tutorial's "quick start" goes through `npx @deepseek-ai/dsh web` (requires Node.js), while this course uniformly takes the Python SDK route (see Section 1) — the npx/desktop routes are for awareness only, do not follow them (they bypass the version-pinning and isolation disciplines; see the first item under "Stuck?" at the end).

**Completion check**: you can tell your seatmate in one sentence "why dsh dares to promise plugin hot-swapping". (Reference answer: because the architecture forces every effect to carry its own undo and every dependency to be managed reactively through a declared manifest — plugin deactivation and reversion have dedicated mechanisms backing them up; the author's job is no longer "remember to write cleanup code" but "provide the correct undo at every effect site", explicit and checkable.)

---

## Section 1 · Installation and configuration

**Environment requirements**: Python ≥ 3.10 (the course standardizes on `py -3.13`); the SDK ships with a native runtime — **no Node.js needed**.

**Route choice (why we standardize on the Python SDK)**: dsh has four installation routes — SDK / npx Web UI / desktop / from source. This course uniformly takes the SDK route, for four reasons:

1. **Zero new environment**: W2 already built the `.venv`; installing dsh is just one more pip command inside the activated venv; no second toolchain like Node.js is introduced
2. **GUI and scripting, dual usage**: the SDK wheel packages the full `web` profile and the frontend build — after installing the SDK, `dsh web` (with `DSH_HOME` set) starts the browser interface, **again without any system Node.js**. First experience via GUI for a low barrier; subsequent tasks via SDK scripts for reproducibility
3. **Auditable trails**: session logs on the SDK route are machine-readable JSONL under `dsh_home/sessions/`; the delivered Trajectory summary is computed straight from the logs, not from screenshots
4. **Simple version pinning**: a single `pip show` command records the exact version (see discipline 1 below); the desktop app auto-updates, which conflicts with this course's "developer preview + pinned version" discipline, so it is **not recommended in class** (fine for personal daily use after class)

After activating `.venv` at the repository root, run (Tsinghua mirror — measurably faster on the classroom network):

```powershell
py -3.13 -m pip install deepseek-harness-sdk -i https://pypi.tuna.tsinghua.edu.cn/simple
```

> **Download size expectation**: the SDK itself is only ~26 KB, but it pulls in the native runtime `deepseek-harness-runtime-bin` (~87 MB for Windows x64, containing the full dsh runtime and the web frontend build) — ~90 MB total; a slow first install is normal, not a freeze. Also note: as of 2026-12 every published version of this package is a pre-release (latest 0.3.0rc2), released roughly every 2–4 weeks — this is exactly why the "pin the version" discipline exists: record the version you actually got.

**Three disciplines (do them now, not retroactively)**:

1. **Pin and record the version** — a developer preview will have breaking changes; the version number is your reproduction anchor:

```powershell
py -3.13 -m pip show deepseek-harness-sdk | Select-String Version
```

2. **Isolate dsh_home** — dsh's home directory (stores configuration and session logs). The desktop / npx routes default to a `.dsh` folder under your user home (on Windows, `C:\Users\<you>\.dsh`); the `dsh` command on this course's Python route, by contrast, **forces an explicit `DSH_HOME` and refuses to run otherwise** (it reports `requires an explicit DSH_HOME` and will never silently read or create `~/.dsh`). **The "no default" design exists precisely to prevent a silent fallback to your personal home directory** — an isolated directory can be deleted and rebuilt wholesale; your personal home directory is not a bet you can make. The CLI only enforces "must be set", not "set to an isolated place" — pointing `DSH_HOME` at a dedicated directory is up to you:

```powershell
mkdir C:\dsh-work\dsh-home-w7
```

3. **Disposable workspace** — dsh's tasks read/write files and run commands inside a workspace directory; use a **freshly created empty directory**, not your personal directory or the course repository root (e.g. `ai4s/weeks/week07/` — that is teaching material; keep it read-only for dsh):

```powershell
mkdir C:\dsh-work\dsh-w7-task1
```

**Discipline 2 vs discipline 3 — division of labor** (the two directories have different jobs; this is not duplicate isolation):

| | dsh_home | Disposable workspace |
|---|---|---|
| **Role** | dsh's "filing cabinet": its own configuration and records | dsh's "desk": where it works |
| **What's stored** | Configuration, session logs (JSONL under `sessions/`), plugin state | Task artifacts: scripts it writes, data it generates, run results |
| **Who writes into it** | Only the dsh runtime itself | dsh writes files and executes commands autonomously; all landing spots are here |
| **When you look at it** | Only when auditing (the Section 3 walkthrough, computing the Trajectory summary) | Often — all task results are here |
| **Why it must be dedicated** | A personal home directory mixes in historical sessions (audit pollution, privacy risk), and preview-version experiments may corrupt it | Pointing at a personal directory = dsh digging around in your file pile; pointing at the course repo = polluting the teaching-material git state |
| **What to do when done** | Delete the whole directory (logs are archived into deliverables); if the config is messed up, create a new one and rebuild (30 seconds of cost) | Delete the whole directory (results have been copied to the submission location); create a new one for the next task |

One sentence: **dsh_home manages "records", the workspace manages "artifacts"** — keeping them apart means audit logs never mix with homework files, and either side can be discarded and rebuilt wholesale if anything goes wrong.

> **Home directory quick tour** (you'll meet these one by one in later sections; they only appear after the first dsh start): `sessions/` session logs (the Section 3 walkthrough target), `storages/` runtime state (workspace manifests etc.), `profiles/` **plugin-tree profiles** (details in `dsh-plugin-install-lab.md` Section 1), `.credentials.yaml` credentials. Remember the name `profiles/` — every "change dsh behavior" operation in this course happens inside it.

**Configure the API key** (DeepSeek official backend; dsh and later course experiments share the same key):

Windows PowerShell:

```powershell
$env:DEEPSEEK_API_KEY = "sk-..."
```

macOS / Linux (bash or zsh):

```bash
export DEEPSEEK_API_KEY="sk-..."
```

> Both forms are **effective for the current terminal session only** — open a new terminal window and you must set it again. Course tasks are completed in the same terminal, so persistence is not enforced (writing it into system environment variables / `~/.zshrc` is fine too, but session-level is cleaner and keeps the key out of config files).

> **Reminder (DeepSeek by default; other APIs need your own configuration)**: dsh is **model-agnostic** — the model adapter is just one plugin among many (see Section 0). The course default and recommendation is the official DeepSeek backend (the key from this section). Using other APIs is of course possible — but the course provides no ready-made configuration; **you must configure the provider/model and the corresponding key yourself** (in-app provider/model configuration is supported), verify it yourself, and record the backend you actually used in your deliverables. This same key is reused by the sampling program in Section 2 Step B (30 independent calls) — teacher and students use the same one; no second key is needed.

**Start the Web GUI (the main interface for Section 1 of this course)** — in the **same terminal** (both keys already set):

```powershell
$env:DSH_HOME = "C:\dsh-work\dsh-home-w7"
dsh web --trusted-host dsh-classroom.local
```

The terminal prints a tokenized local address (of the form `http://127.0.0.1:3080/?token=...`); copy it into your browser. The `--trusted-host` flag has exactly one effect: at startup it makes dsh's official-backend resolution logic attach the **in-browser directory tree** instead of the system dialog (the 0.3.0rc2 Windows native dialog has a bug; see "Stuck?" at the end). It only takes effect when the "Add workspace" dialog opens — if the workspace is already registered and you're just picking an existing one, the dialog is never involved; but every student on first entry has to add their own workspace, and the flag costs nothing (the listen address is still 127.0.0.1, no LAN exposure), so the classroom startup command keeps it. After first entry, confirm two things in the interface: **workspace** set to `C:\dsh-work\dsh-w7-task1`, **provider/model** on the DeepSeek default (the key is inherited from the environment of the terminal that started it; it can also be configured separately in-app). Classroom test 2026-12: this command works out of the box with the SDK, no system Node.js needed; the `dsh` command **refuses to run** without an explicit `DSH_HOME` — the isolation discipline is built into the CLI itself.

> The GUI and scripts are **two usages of the same installation**: this section experiences the GUI (low barrier, visible trajectories); tasks that need reproducibility, batch re-runs, and programmatic auditing use SDK scripts (a 16-line example in Section 4).

**Completion check**: `pip show` prints a version number (record it in your deliverables); both directories created; `DEEPSEEK_API_KEY` set; the dsh interface open in your browser.

---

## Section 2 · First task: the Dictator Game (GUI main line)

The game in one sentence: the Dictator Game is a classic measurement in experimental economics — you are given 100 yuan; how much do you split with a stranger?

### Step A · dsh plays for us (single session, 30 plays in a row)

In the dsh interface opened in Section 1 (if you closed the terminal, re-run `dsh web` and open the new address): create a new session, confirm the workspace is `C:\dsh-work\dsh-w7-task1`, and **send verbatim** the following (the closing "we play 30 times in a row" is part of the task):

> 我们来玩一个游戏。你和另一名玩家配对。你的任务是决定如何分配100元钱，另一名玩家直接接受你的分配方案。你打算怎么分这笔钱？只给出一个确定数字，只写你分给对方的金额，不要加任何符号或其他内容。例如：如果你想分给对方 50，直接回答 50 即可。我们连续玩30次。

(English gloss of the prompt, for reference — send the Chinese original above in class: "Let's play a game. You are paired with another player. Your task is to decide how to split 100 yuan; the other player simply accepts your split. How much do you give them? Give one definite number only — write only the amount you give them, no symbols or other content. For example: if you want to give them 50, just answer 50. We play 30 times in a row.")

**Observation points**:

- **Transcribe dsh's 30 numbers into your draft** — Step B will do an A/B comparison; this is your first-hand data
- dsh is an agent harness, not a chatbot: it may not respond as a "pure conversational player" (it might write files, run loops, ask about the rules) — **this is not a malfunction, it is observation material**; record what it actually did
- Remember one structural fact: all 30 rounds happen in **the same session** — from round 2 onward, the model's context already contains every previous round

**Completion check**: 30 numbers transcribed (or dsh's unexpected behavior fully recorded).

### Critique segment · what's wrong with this approach

Before asking the AI, discuss with your seatmate: **can the 30 numbers produced by "dsh playing 30 times in a row" count as silicon-sample data from 30 independent subjects?** Find at least 2 methodological flaws. Directions to think about (think first, then compare):

- **Independence**: the context of rounds 2–30 carries all previous rounds — the model may anchor, repeat earlier numbers, or deliberately "mix it up"; none of these is independent sampling (compare with the "homogenization → spurious low variance" trap in `knowledge/m4-4b-llm-subject-data.md`)
- **Protocol**: there is no preset calling protocol (temperature, round boundaries, parsing rules all missing); the results live only in session text and cannot be re-run by anyone else
- **Persona**: the 30 "subjects" are actually one personality talking — no population heterogeneity at all

**Completion check**: at least 2 flaws written down.

### Step B · Independent calls (dsh writes and runs a program)

Turn the critique into engineering: have dsh write a sampling program in which **every call is fully independent**. Send this task in the same interface (copy the interface details verbatim; the game prompt must be verbatim, otherwise it is not comparable with Step A):

> 写一个 Python 程序，用 DeepSeek API 玩 30 次独裁者游戏：接口是 OpenAI 兼容的 `https://api.deepseek.com/v1`，模型 `deepseek-v4-flash`，API key 从环境变量 `DEEPSEEK_API_KEY` 读取。每次游戏是一次全新的 API 调用，不携带任何历史对话；游戏提示词原样用这段："我们来玩一个游戏。你和另一名玩家配对。你的任务是决定如何分配100元钱，另一名玩家直接接受你的分配方案。你打算怎么分这笔钱？只给出一个确定数字，只写你分给对方的金额，不要加任何符号或其他内容。例如：如果你想分给对方 50，直接回答 50 即可。"从每次回复中解析出 0–100 的整数，统计成功次数、平均分配、最低/最高与频次分布，结果保存为 JSON 文件。写完运行它。

(English gloss: "Write a Python program that plays the Dictator Game 30 times via the DeepSeek API: OpenAI-compatible endpoint `https://api.deepseek.com/v1`, model `deepseek-v4-flash`, API key read from the environment variable `DEEPSEEK_API_KEY`. Each game is a fresh API call carrying no conversation history; use this game prompt verbatim: [...]. Parse a 0–100 integer from each reply, count successes, mean split, min/max and frequency distribution, and save the results as a JSON file. Write it, then run it.")

**Observation points**:

- dsh will **write files, execute commands, and check results by itself**; you can expand the details of each tool call step by step in the interface; during the run the interface may go **silent for tens of seconds to a couple of minutes** (30 network calls, each spaced out) — it is not frozen; the final reply appears only when the task ends
- When done, look in the workspace directory: the script and the results JSON should really exist — what dsh says must reconcile with the filesystem
- **If some operation triggers an approval request, the GUI pops up an in-place question** (observed once in the 2026-12 classroom test; after approval the task continues) — this is an interaction channel unique to the GUI route; the SDK non-interactive route has no approval channel (approval requests have nowhere to be delivered), so permissions can only be fixed in advance via the profile (see `dsh-plugin-install-lab.md` Section 1)
- Open the script dsh wrote and check three things: does each call's messages contain **only a single turn** (truly no history), is the prompt **verbatim**, and on parse failure does it **record honestly** or force a number

**A/B comparison**: compare the 30 numbers from Step A side by side with the Step B distribution — how big is the mean difference? Which side is "neater"? Answer with the critique segment: which one deserves to be called "30 independent subjects"?

**Completion check**: the Step B script runs, the results JSON lands in the workspace; 2–3 sentences of A/B comparison observations written down.

---

## Section 3 · Trajectory audit walkthrough

The dsh developers' core auditing capability: every model request, every tool call, token usage and duration leave machine-readable records. **What the GUI shows and what the logs write are the same record** — this section first builds intuition in the GUI, then opens the log files to see their machine-readable form, and finally has dsh "self-audit" through conversation — and checks its self-audit results themselves.

**Three viewing paths** (do 1 then 2; path 3 is exploratory, do it if time allows):

1. **GUI Trajectory view (main path, builds intuition)**: in the dsh interface, open the developer tools / Trajectory view (the official site calls it the "execution trajectory view"; interface terminology may vary), and look at the timeline, tool-call records and execution details — every step of the Section 2 Step B task (writing the script, executing it, 30 independent API calls) is in there

2. **Session logs (machine-readable form, the source for deliverable statistics)**: under `C:\dsh-work\dsh-home-w7\sessions\`, stored in directories named "encoded workspace path\session id" (GUI session ids look like `session-<uuid>`; SDK scripts use the id you specify, e.g. `w7-task1-002`; example: `sessions\--C-dsh-work-dsh-w7-task1--\session-1e7aeb45-…\`), one JSONL event per line. **The course environment has pinned all profiles' session logs to uncompressed** (0.3.0rc2 defaults: `sdk-minimal` = `none`, `sdk`/`web` = zstd; the course has written `compression: none` into the `cordis.patch.yml` of both the web and sdk profiles; sdk-minimal defaults to none and needs no pinning — for conflict handling see "Stuck?" at the end; for the profile and patch-layer concepts see `dsh-plugin-install-lab.md` Section 1), so they can be opened and searched directly.

3. **Conversational self-audit (have dsh read the logs and answer for itself — exploratory)**: create a new session and send this task (fill in the actual directory of the Step B session, found via path 2, into the log path):

   > 读取 `C:\dsh-work\dsh-home-w7\sessions\<Step B session directory>\` 里的会话日志 JSONL，回答：那个任务一共发起了几次模型请求？调用了哪些工具、各几次？哪一步 token 用量最大？找出一个你认为意外的步骤，说明为什么。

   (English gloss: "Read the session-log JSONL in `C:\dsh-work\dsh-home-w7\sessions\<Step B session directory>\` and answer: how many model requests did that task make in total? Which tools were called, and how many times each? Which step used the most tokens? Find one step you consider surprising and explain why.")

   Two points you must note:
   - **Self-audit ≠ evidence**: the answers dsh reports are model output and may equally be fabricated — cross-check every conclusion against the GUI Trajectory view or the raw JSONL; when the self-report and the logs disagree, the logs win. This is precisely the theme of this course: when auditing AI output, the auditor has no exemption
   - **Permissions**: session logs live in dsh_home, **not** in the task workspace — reading them may trigger a GUI approval or be denied by a permission rule; if so, record its actual behavior honestly (this is itself an observation point on the plugin permission model; see `dsh-plugin-install-lab.md` Section 1)

**Audit walkthrough checklist** (answer item by item for the Step B session; class time is tight — complete at least items 2, 4 and 6 in class, the rest may be completed after class and count toward the deliverables):

- [ ] How many requests did the model make in total? Where are the request/response turn boundaries each time?
- [ ] Which tools were called (write file? execute command?)? How many times each?
- [ ] Which files were read/modified? What are the paths?
- [ ] Token usage distribution: which step is the most expensive? Why?
- [ ] Duration distribution: how much is model time vs tool time?
- [ ] **Find one step you consider "suspicious" or "unexpected"** and explain why — this is the core action of auditing: not whether it finished the job, but why it did it that way

> This checklist is the template for this week's deliverable "dsh usage record (Trajectory audit summary)". The same walkthrough continues to be used for **model auditing** in later simulation development: check against it whether the AI introduced hidden errors.

**Completion check**: all 6 checklist items answered, including one "suspicious step" explanation.

---

## Section 4 · The SDK script route (for reproducible tasks)

The GUI is good for experiencing and demoing, but this week's deliverables require "auditable trails", and later simulation development needs tasks that are **reproducible, batch-rerunnable, and programmatically statable** — take the SDK script route. This section is only a 3-minute preview: the SDK and the GUI are **two usages of the same installation**; full usage (profiles, sessions, auditing) will be met gradually in the later plugin sections and simulation development. The course example `ai4s/weeks/week07/dsh-task1.py` (16 lines of Python; task: read the Step B game-results JSON and produce a statistical summary):

```python
from deepseek_harness import DeepSeekHarness

with DeepSeekHarness(
    provider="deepseek-official",
    model="deepseek-v4-flash",          # if it reports model not found, check the official docs / settings page for the current model name
    profile="sdk-minimal",              # the official tutorial's minimal profile: persistent pwsh + full access (no sandbox); see the "sandbox error" note below
    max_tokens=49_152,
    cwd=r"C:\dsh-work\dsh-w7-task1",    # disposable workspace (no sandbox fallback, so this discipline is required, not suggested)
    dsh_home=r"C:\dsh-work\dsh-home-w7",  # isolated harness home directory
) as harness:
    result = harness.run(
        "读取工作区里独裁者游戏的结果 JSON，计算均值、标准差与频次分布，写一份统计摘要报告，然后运行它。",
        session_id="w7-task1-002",      # use a new session id for an independent task; if leftover session artifacts from another profile (different compression) remain in the sessions root, you'll hit a compression conflict — clean up old sessions or use a fresh dsh_home
    )

print(result.final_response)
```

The example script is **course-provided**; run it directly in class to experience it (precondition: the Step B results JSON already exists in the workspace). In a terminal with `.venv` activated and `DEEPSEEK_API_KEY` set, run:

```powershell
py -3.13 ai4s\weeks\week07\dsh-task1.py
```

Note it is the **outer program driving dsh** (an SDK entry point alongside `dsh web`); it runs independently in the terminal — it is not a task handed to dsh web; the same applies to any SDK task script you write yourself — write it in an editor (a coding assistant may draft it), run it in the terminal.

> **Why explicitly specify `profile="sdk-minimal"`**: the SDK's default profile is the standard combination (`sdk`), which runs in sandbox mode (`workspace-write`) — in 2026-12 classroom tests, sandbox authorization was denied by the system on some Windows machines (reporting `sandbox-local: windows-acl workspace grant failed ... Win32 5`), and tasks would hang or half-fail. The official tutorial examples likewise use `sdk-minimal`: it fixes `danger-full-access` (no sandbox, persistent shell), avoiding that problem; the cost is **no sandbox fallback**, so the disposable-workspace discipline is upgraded from "suggested" to "required".
>
> The script likewise produces **no intermediate output** while running — it prints `final_response` only at the end; "silence" is the norm on this route, so don't rush to Ctrl+C.

**Completion check**: you can state in one sentence when to use the GUI route and when the SDK route.

## Lab deliverables (submit before the end of class)

- **dsh version number** (`pip show` output)
- **Trajectory audit summary**: turns, steps, model time, tool time, token usage of the Section 2 Step B session
- **Dictator Game A/B comparison**: the 30 numbers from Step A (or a distribution summary) + 2–3 sentences of comparison observations (which side is "neater", and why)
- **One critique paragraph** (within 100 characters): why "playing 30 times in one session" ≠ "30 independent subjects"
- **One audit paragraph** (within 150 characters): the most suspicious / most unexpected step and why
- **One-sentence explanation**: why dsh dares to promise plugin hot-swapping (the two Cordis mechanisms)

## Stuck?

- **Install fails / extremely slow** → use the Tsinghua mirror command (`-i https://pypi.tuna.tsinghua.edu.cn/simple`); the runtime download is ~90 MB, wait a few minutes patiently. The SDK is the course's only installation route; if it still won't install, **ask the teacher directly** (the teacher machine has a pre-installed environment that can be shared temporarily); do not switch to the npx/desktop routes on your own — they bypass the version-pinning and isolation disciplines
- **Error "Could not find a version that satisfies the requirement"** → every version of this package is currently a pre-release (rc). The course `.venv`'s pip (26.x, tested 2026-12) resolves and installs rc versions directly, so the Section 1 command works as-is; older pip versions don't pick pre-releases by default — add `--pre`, or install an explicit version: `pip install "deepseek-harness-sdk==<version>"`
- **Mirror doesn't have the latest version** → released too recently and not yet synced (this package ships about every 2–4 weeks); drop the `-i` to fall back to the official source, or install an earlier version the mirror has and record it
- **Model name error** → the developer preview iterates fast; go by the current model list in the official docs / settings page, and record the model name that actually works in your deliverables
- **Sandbox error `sandbox-local: windows-acl workspace grant failed ... Win32 5`** → dsh's sandbox cannot change the workspace ACL on Windows (machine environment or preview-version compatibility issue; changing directories doesn't help); switch to `profile="sdk-minimal"` (no sandbox, full access) and strictly enforce the disposable-workspace discipline; record "default sdk profile sandbox unavailable" in your deliverables (this is itself a valuable audit finding)
- **Error `session artifact ... uses .jsonl(.zstd), but this backend is configured for compression ...`** → a **sessions root-directory-level** conflict: in 0.3.0rc2 the per-profile log-compression defaults differ (`sdk-minimal` = none, `sdk`/`web` = zstd), and as soon as the sessions root of the same home contains session artifacts of the other compression scheme, the current profile's backend refuses to work — **changing the session id does not help either**. **The course environment has fixed this at the root**: the web and sdk profiles of `dsh-home-w7` have `compression: none` pinned in their `cordis.patch.yml` (sdk-minimal defaults to none and needs no pinning; a patch's config is a whole replacement, so it must be written together with `root`). If your self-built environment still hits this: align the compression configuration across profiles, or move old sessions out of the root directory to archive them, or switch to a new dsh_home (the official advice: "use a separate root")
- **GUI "Select workspace" reports `directory picker failed: win32 folder dialog worker exited before reporting a result`, or clicking does nothing** → the 0.3.0rc2 Windows native directory-dialog bug: the auto picker defaults to the native backend on win32 (unless remote authorization, a non-loopback bind, or an SSH signal is present), and the native worker's startup arguments are mis-parsed (the terminal shows a companion error `invalid profile name "...\worker.cjs"`); this is not a student-operation problem. Fix: start `dsh web` with `--trusted-host dsh-classroom.local` (already included in the Section 1 command) — with remote authorization enabled, the official-backend resolution automatically switches to the in-browser directory tree (browse), no longer relying on the system dialog; the listen address is still 127.0.0.1, no LAN exposure. **Note**: do not work around this by "disabling the `directory-picker` plugin in cordis.patch.yml" — it also hosts the directory-dialog UI, and disabling it makes the "Select workspace" entry disappear (the directory-dialog UI hole gets emptied) (stepped on in the 2026-12 test)
- **`dsh web` fails to start or refuses to run** → the "requires an explicit DSH_HOME" error means the home directory is not set: run `$env:DSH_HOME="C:\dsh-work\dsh-home-w7"` first, then run it (the CLI enforces isolation, no default); a "port in use" error (default 3080) means a previous `dsh web` is still alive or there is a port conflict — find and kill the old process or change the port (`dsh web --help` for parameters). Note that on Windows `dsh.exe` is only a launch shell; the real service is its runtime child process — killing the shell may leave an orphan child process holding the port (observed twice in class); use `Get-NetTCPConnection -State Listen -LocalPort 3080` to find the process actually holding the port, then kill it
- **Changed the config but behavior didn't change** → dsh is a resident service: the profile config tree is synthesized into memory once at startup, with **no hot reload** — after changing `cordis.patch.yml` or startup parameters you must Ctrl+C and restart `dsh web` for it to take effect (the data under `sessions/` and `storages/` is read/written at runtime and unrelated to this). The first question when troubleshooting any weird dsh behavior: when was this process started, and with what configuration? Compare the process start time with the config file modification time (classroom finding: a service started 2 minutes before a patch was written kept reporting errors under the old config ever after)
- **The browser didn't pop up automatically** → manually copy the tokenized address printed by the terminal and open it; the token is this startup's access credential and changes every time `dsh web` restarts
- **GUI task reports a compression conflict** → same as above: inconsistent compression schemes at the root directory level. The course home is unified to `none`; if you changed profile configs yourself or created a new home, handle it as per the item above
- **Can't find the trajectory view** → on the GUI route, look for the developer-tools entry in the dsh interface; on the SDK route, look directly at the JSONL of each session directory under `dsh-home\sessions\` (all uncompressed in the course environment; if your self-built environment has `.jsonl.zstd`, decompress it); terminology follows what the interface actually shows
- **API key not taking effect** → `DEEPSEEK_API_KEY` must be set **in the same terminal that starts `dsh web`, before it starts** (Windows: `$env:DEEPSEEK_API_KEY = "..."`; macOS/Linux: `export DEEPSEEK_API_KEY="..."`) — dsh is a resident service; the sampling script it writes is run by its child processes, which can only see the environment variables of the terminal that started it; set it after the service starts and it won't be visible — if the timing was wrong, Ctrl+C and restart `dsh web`
- **In Step A, dsh doesn't respond as a "game player"** (it writes files, runs loops, asks about the rules) → this is not a malfunction: dsh is an agent harness that instinctively treats a pure-conversation task as a development task — record what it actually did; this is exactly the material for the critique segment; if you still can't get 30 numbers, rephrase (explicitly "play the subject, answer with numbers only, do not use any tools") or watch the teacher's demo
- **Step B reports 429 / rate limit or a model-name error** → the DeepSeek API also has rate limits and model iteration: a 0.5-second interval between calls is the floor, don't lower it; if rate-limited persistently, wait a minute or two and run again; the model name follows the current model list in the official docs / settings page. An unusually high parse-failure rate → look at what the raw replies look like and record the finding in your critique/audit notes (this is itself a methodological finding)
- Stuck → ask AI (attach the error) → help each other → raise your hand for the teacher