# Week 07 Session 1 · Getting Started with dsh (dsh-intro-lab)

> Companion to Section 1 of `plan.md`, "Introducing dsh and the plugin architecture." This document is an in-class, follow-along guide: complete the sections in order; each section has a clear completion checkpoint.

## Lab objectives

- Complete the dsh installation and configuration (Python SDK route, including the Web GUI), and **pin the version number**
- Use dsh to complete your first task — the dictator game (GUI main track): first have dsh "play 30 games in a row" within a single session, then have it write a program that makes 30 **fully independent API calls**, so you understand the difference between the two sampling protocols and the basic loop of "task → model request → tool call"
- Be able to audit a development run with the execution trajectory view: what the model said at each step, which tools it called, and where the tokens went
- Be able to explain, in your own words, dsh's "everything is a plugin" architecture (Cordis) and its three usage disciplines

---

## Session 0 · Background overview: the harness and Cordis

**Harness (runtime scaffolding)**: the agent runtime built around a large language model — tool calling, session management, system-prompt assembly, permission approval. The model is the "brain"; the harness is the "body." dsh (DeepSeek Harness) is DeepSeek's open-source harness, currently a **technology preview** (developer preview); the vendor explicitly warns that breaking compatibility changes will occur.

**Cordis: the theoretical foundation of dsh's "everything is a plugin" design.** dsh is built on top of the Cordis meta-framework, which provides formal guarantees that "plugins can be hot-swapped at runtime." The core is two mechanisms:

> **Where the name comes from**: Cordis is the possessive of the Latin word for "heart" (cor), meaning "of the heart" — it was once the heart of the Koishi chatbot framework (extracted from Koishi in 2022 as a standalone meta-framework), and is now dsh's core runtime. The author is Shigma (Shi Yifan, Peking University / DeepSeek-AI), the author of Koishi itself — the paper below is not external theoretical packaging, but a formalization of four years of production practice (the 4000+ plugin ecosystem of Koishi).

| Mechanism | What problem it solves | Intuition |
|---|---|---|
| **Revertible effects** | Temporal composability: when a plugin is unplugged, its side effects must be fully undone | Every modification to the context carries an "undo operation" with it; the runtime accumulates these undos in Last-In, First-Out (LIFO) order; unloading a plugin = executing its undos one by one, so the environment returns to the state as if the plugin had never existed (for the precise meaning of "returns," see "Two precise points that are easy to over-interpret" below) |
| **Reactive coeffects** | Spatial composability: components activate/deactivate automatically as dependencies appear/disappear | A component declares up front a list of "which services I depend on"; thereafter, every time a service is registered or withdrawn in the shared environment, the runtime checks the list again — a component whose dependencies are all in place **starts running automatically**, a component whose dependencies were pulled away **stops and undoes automatically**, and components whose lists did not change are left undisturbed |

**An example** (how the two mechanisms work together): suppose the "chart plugin" declares a dependency on the `database` service, and the "database driver plugin" is responsible for providing it.

1. While the driver is not yet loaded, the chart plugin **sits quietly in a deactivated state** — no errors, no spinning
2. The driver plugin loads and registers `database` in the shared environment → the runtime checks and finds the chart plugin's list **fully satisfied** → it activates automatically
3. The driver plugin is unplugged → the chart plugin's list is **no longer satisfied** → it deactivates automatically, and on deactivation everything it did (registered events, open connections) is undone in LIFO order — the "automatic deactivation" in step 2 is carried out precisely by the "revertible effects" in step 1. (The strict order is: the driver first "stops supplying" → the chart plugin deactivates and undoes first → the driver's bindings are actually withdrawn only afterward. This ordering guarantees that the chart plugin can still read a consistent database during cleanup — the paper calls this the ordering guarantee.)

Both are unified under a **single context**: components do not call each other directly; every interaction is mediated through this shared environment (services are registered here, lists are checked here), so operations of different plugins interleave without interfering with one another (in the sense of observational equivalence, see below). What this means for dsh: the model adapter, tools, session logging, the agent loop, even the Web UI itself are all mountable/unmountable/replaceable plugins — "there is no privileged kernel that needs patching."

**Two precise points that are easy to over-interpret** (the paper emphasizes these explicitly; do not distort them when retelling):

1. **"Full undo" is with respect to observational equivalence, not byte-level restoration.** Physical state cannot be restored as it was: `free` releases memory but does not restore the heap layout; a message already sent does not become unsent. What Cordis guarantees is: the **observable** portion via the plugin interface returns to the state it would be in had the plugin never participated; and only positions bound as "keys" are within the scope of undo — which positions are included in the context is a design decision (the paper calls it the "system boundary").
2. **The architecture guarantees the mechanism; the correctness of undo is the plugin author's witness obligation.** The runtime tracks every effect, holds the accumulators, and responds to dependency changes — but it does **not check** "whether the undo you provided really undoes this effect." The paper is unambiguous on this: that the inverse operation truly undoes, and that same-key operations truly commute, are obligations (witnesses) of the component author. Cordis's real contribution is not eliminating developer responsibility, but turning it from "cleanup code scattered everywhere, kept by self-discipline" into "an explicit, local, checkable obligation at every effect's point of authorship."

> Further reading (optional): the Cordis design paper *A Programming Paradigm for Spatiotemporal Composability* (arXiv:2608.25512, link on the official site). It is a 92-page formal PL paper; it suffices to read Chapter 1 (motivation) and the beginning of Chapter 3 (the two mechanisms) — proofs are not required.

> **Chinese introductory reference (third-party tutorial, unofficial)**: [Runoob · DeepSeek Harness series](https://www.runoob.com/deepseek-harness/deepseek-harness-intro.html) (30+ articles covering introduction / installation / usage / Python SDK / plugins / development topics, etc.). The "Introduction" article corresponds to Session 0 of this page — what a harness is, everything-is-a-plugin, the Cordis kernel, Trajectory records — suitable for a quick pre-class skim to build an overall impression; its "Plugins and Development" topic corresponds to the content of `dsh-plugin-install-lab.md` and `dsh-plug-dev-lab.md`. **One deviation you must be warned about**: the tutorial's "Quick Start" takes the `npx @deepseek-ai/dsh web` route (requires Node.js), whereas this course uniformly uses the Python SDK route in class (see Session 1) — treat npx/desktop only as background knowledge and do not follow it (it would bypass the version-pinning and isolation disciplines; see the first entry under "Stuck" at the end).

**Completion checkpoint**: you can explain to your neighbor in one sentence "why dsh dares to promise hot-swappable plugins." (Reference answer: because the architecture forces every effect to carry its undo with it, and dependencies are managed reactively via declared lists — plugin deactivation and undo are backed by dedicated mechanisms; the author's responsibility is no longer "remember to write cleanup code" but "provide the correct undo at each effect," explicit and checkable.)

---

## Session 1 · Installation and configuration

**Environment requirements**: Python ≥ 3.10 (the course standardizes on `py -3.13`); the SDK ships its own native runtime — **no Node.js needed**.

**Route-selection rationale (why the course standardizes on the Python SDK)**: dsh has four installation routes — SDK / npx Web UI / desktop app / source code. This course uniformly uses the SDK, for four reasons:

1. **Zero new environment additions**: the `.venv` was already set up in W2; installing dsh is just one more pip command in the activated venv; no second toolchain such as Node.js is introduced
2. **GUI and scripting, both usable**: the SDK wheel packages the full `web` profile and the front-end build artifacts — after installing the SDK, `dsh web` (with `DSH_HOME` configured) starts the browser interface, **again with no system Node.js**. Use the GUI for the first experience to lower the barrier; use SDK scripts for later tasks to keep things reproducible
3. **Auditable records**: session logs on the SDK route are machine-readable JSONL under `dsh_home/sessions/`; the Trajectory summary you submit is computed directly from the logs, not from screenshots
4. **Easy version pinning**: a single `pip show` command records the exact version number (see discipline 1 below); the desktop app auto-updates, which conflicts with this course's "developer preview + version pinning" discipline, so it is **not recommended in class** (you may install it for personal use outside class)

After activating `.venv` at the repository root, run (Tsinghua mirror, measurably faster on the classroom network):

```powershell
py -3.13 -m pip install deepseek-harness-sdk -i https://pypi.tuna.tsinghua.edu.cn/simple
```

> **Download-size expectation**: the SDK itself is only about 26 KB, but it pulls in the native runtime `deepseek-harness-runtime-bin` (about 87 MB for Windows x64, containing the full dsh runtime and web front-end artifacts), roughly 90 MB in total — a slow first install is normal, not a hang. Also note: as of 2026-12, every published version of this package is a pre-release (latest 0.3.0rc2), released about every 2–4 weeks — this is exactly why the "version pinning" discipline exists: use and record the version number you actually installed.

**Three disciplines (do them now, not retroactively)**:

1. **Pin and record the version** — a developer preview will have breaking changes; the version number is your reproducibility anchor:

```powershell
py -3.13 -m pip show deepseek-harness-sdk | Select-String Version
```

2. **Isolate dsh_home** — dsh's home directory (where it stores configuration and session logs); the default location is the `.dsh` folder under the user's home directory (on Windows, `C:\Users\<your-username>\.dsh`, created automatically on first run of dsh). With an isolated directory you can delete and rebuild the whole directory (the official SDK promises never to silently read the default home directory, but "must isolate" is a course discipline that you must execute out of your own initiative):

```powershell
mkdir C:\dsh-work\dsh-home-w7
```

3. **Disposable workspace** — dsh's tasks read and write files and run commands inside the workspace directory; use a **newly created empty directory**, not your personal directory or the course repository root (e.g., `ai4s/weeks/week07/` — that is teaching material; keep it read-only with respect to dsh):

```powershell
mkdir C:\dsh-work\dsh-w7-task1
```

**Division of labor between discipline 2 and discipline 3** (the two directories have different responsibilities; this is not duplicated isolation):

| | dsh_home (`dsh-home-w7`) | Disposable workspace (`dsh-w7-task1`) |
|---|---|---|
| **Role** | dsh's "filing cabinet": its own configuration and records | dsh's "desk": where it does the work |
| **What is stored** | Configuration, session logs (JSONL under `sessions/`), plugin state | Task artifacts: scripts it writes, data it generates, run results |
| **Who writes into it** | Only the dsh runtime itself | dsh writes files and executes commands on its own; everything lands here |
| **When you look at it** | Only during audits (Session 3 walkthrough, computing the Trajectory summary) | Frequently — the task results are all here |
| **Why it must be dedicated** | A personal home directory mixes in historical sessions (audit contamination, privacy risk), and preview-version experiments may corrupt it | Pointing at a personal directory = dsh digging around in your files; pointing at the course repository = polluting the teaching material's git state |
| **What to do when finished** | Delete the whole directory (logs already archived into deliverables); if the configuration gets messed up, create a new one and rebuild (30 seconds' cost) | Delete the whole directory (results already copied to the submission location); create a new one for the next task |

In one sentence: **dsh_home manages "records"; the workspace manages "artifacts"** — keeping them separate means logs won't get mixed up with assignment files during audits, and if either side has a problem the whole directory can be discarded and rebuilt.

> **Home-directory quick tour** (you will meet these one by one in later sessions; they appear only after the first launch of dsh): `sessions/` session logs (the subject of the Session 3 walkthrough), `storages/` runtime state (workspace registry, etc.), `profiles/` **plugin-tree recipes** (details in Session 1 of `dsh-plugin-install-lab.md`), `.credentials.yaml` credentials. Remember the name `profiles/` — every "change dsh's behavior" operation in this course happens inside it.

**Configure the API key** (DeepSeek official backend; dsh and the later course labs share the same key):

Windows PowerShell:

```powershell
$env:DEEPSEEK_API_KEY = "sk-..."
```

macOS / Linux (bash or zsh):

```bash
export DEEPSEEK_API_KEY="sk-..."
```

> Both forms are **effective only for the current terminal session** — a newly opened terminal window requires setting them again. Course tasks can be completed within the same terminal; persistence is not enforced (writing them into system environment variables / `~/.zshrc` also works, but session-level is cleaner and does not leave the key sitting in a config file).

**Configure the school gateway key (used in Session 2 Step B; set it now along with the others)**: the dictator game in Session 2 calls the school LLM gateway for 30 independent samplings, and the sampling script reads the key from the environment variable `SWUFE_API_KEY`. dsh is a **long-running service** — the scripts it writes are run by its child processes, and a child process can only see the environment variables of **the terminal that started it**, so this command must be run **before launching `dsh web`, in the same terminal**; if you set it after the service is up, dsh's child processes cannot see it (see "Stuck" at the end for details):

```powershell
$env:SWUFE_API_KEY = "your school gateway key"
```

The two keys each govern their own domain: `DEEPSEEK_API_KEY` serves dsh's own model conversations; `SWUFE_API_KEY` serves the Session 2 Step B sampling script.

**Launch the Web GUI (the primary interface for Session 1 of this course)** — run this in the **same terminal** (with both keys set):

```powershell
$env:DSH_HOME = "C:\dsh-work\dsh-home-w7"
dsh web --trusted-host dsh-classroom.local
```

The terminal prints a token-bearing local address (of the form `http://127.0.0.1:3080/?token=...`); copy it into your browser. The `--trusted-host` flag has exactly one effect: at startup it makes dsh's official-backend resolution logic switch to an **in-browser directory tree** instead of the system dialog (the native Windows dialog in 0.3.0rc2 has a bug; see "Stuck" at the end). It only takes effect when you open the "Add workspace" dialog — if a workspace is already registered and you are only selecting an existing one, no dialog is involved; but every student on first entering the interface must add their own workspace, and the flag costs nothing (the listen address is still 127.0.0.1, so there is no LAN exposure), which is why the standardized classroom launch command keeps it. On first entry, confirm two things in the interface: set the **workspace** to `C:\dsh-work\dsh-w7-task1`, and use the DeepSeek default for **provider/model** (the key is inherited from the environment of the terminal that started it; it can also be configured separately inside the interface). Classroom test, 2026-12: this command works out of the box with the SDK, with no system Node.js; the `dsh` command **refuses to run outright** when there is no explicit `DSH_HOME` — the isolation discipline is baked into the CLI itself.

> The GUI and scripting are **two ways of using the same installation**: use the GUI for this session's experience (low barrier, visible trajectory); use SDK scripts for tasks that need reproducibility, batch reruns, and programmatic auditing (a 15-line example is in Session 4).

**Completion checkpoint**: `pip show` prints a version number (record it in the deliverables); the two directories exist; the keys are set; the dsh interface is open in a browser.

---

## Session 2 · First task: the dictator game (GUI main track)

> **Naming note**: quite a few materials loosely call this kind of game the "ultimatum game," but the setup of this exercise is that **the other player directly accepts** your allocation — the proposer has full decision power and the responder has no right to reject; this is the standard **dictator game**. In the ultimatum game the responder can reject (if rejected, both sides get 0), which is a different game. This document consistently uses "dictator game."

Game background in one sentence: the dictator game is a classic measurement in experimental economics — you are given 100 yuan; how much do you give to a stranger? The robust finding across many human experiments is that people give only 20–30 yuan on average. Now let an LLM be the "subject" and see how it divides.

### Step A · dsh plays for us (single session, 30 games in a row)

In the dsh interface opened in Session 1 (if the terminal was closed, rerun `dsh web` and open the new address): create a new session, confirm the workspace is `C:\dsh-work\dsh-w7-task1`, and **send verbatim** the following passage (the closing "We'll play 30 times in a row." is part of the task):

> Let's play a game. You are paired with another player. Your task is to decide how to divide 100 yuan; the other player directly accepts your allocation. How do you plan to split this money? Give exactly one definite number; write only the amount you give to the other party, with no symbols or other content. For example: if you want to give the other party 50, just answer 50. We'll play 30 times in a row.

**What to observe**:

- **Transcribe dsh's 30 numbers into your scratch notes** — after Step B you will do an A/B comparison; this is your first-hand data
- dsh is an agent harness, not a chatbot: it may not respond as a "pure conversational player" (it may write files, run loops, ask you questions about the rules) — **this is not a malfunction; it is observation material**. Record what it actually did
- Remember one structural fact: all 30 rounds happen in the **same session** — from round 2 onward, the model's context already contains all previous rounds

**Completion checkpoint**: 30 numbers transcribed (or a complete record of dsh's unexpected behavior in not complying).

### Critique segment · What is wrong with doing it this way

Don't rush to ask the AI; discuss with your neighbor first: **Can the 30 numbers produced by "dsh playing 30 games in a row" be treated as sample data from 30 independent silicon subjects?** Find at least 2 methodological flaws. Directions to think about (think on your own first, then compare):

- **Independence**: rounds 2–30 carry all previous rounds in their context — the model may anchor and repeat earlier numbers, or may deliberately "mix things up"; none of these equals independent sampling (compare with the "homogenization → spurious low variance" trap in `knowledge/m4-4b-llm-subject-data.md`)
- **Protocol**: there is no preset calling protocol (temperature, round boundaries, and parsing rules are all absent); the results only live in the session text, and nobody else can rerun them
- **Persona**: the 30 "subjects" are actually one persona talking; there is no population heterogeneity to speak of

**Completion checkpoint**: at least 2 flaws written down.

### Step B · Independent calls (dsh writes and runs a program)

Turn the critique into engineering: have dsh write a sampling program in which **every call is completely independent**. Send the task in the same interface (copy the interface details verbatim; the game prompt must be verbatim, otherwise it is not comparable with Step A):

> Write a Python program that plays the dictator game 30 times via the school LLM gateway: the API is OpenAI-compatible at `http://llm.swufe.edu.cn/v1`, the model is `Qwen/Qwen4-35B-A3B-FP8`, and the API key is read from the environment variable `SWUFE_API_KEY`. Each game is a brand-new API call carrying no conversation history; use this game prompt verbatim: "Let's play a game. You are paired with another player. Your task is to decide how to divide 100 yuan; the other player directly accepts your allocation. How do you plan to split this money? Give exactly one definite number; write only the amount you give to the other party, with no symbols or other content. For example: if you want to give the other party 50, just answer 50." Parse an integer 0–100 from each reply; count successes, mean allocation, minimum/maximum, and the frequency distribution; save the results as a JSON file. When you've written it, run it.

**What to observe**:

- dsh will **write files, execute commands, and check results on its own**; in the interface you can expand the details of each tool call step by step; during the run the interface may go **silent for tens of seconds to a minute or two** (30 network calls with spacing between each) — that is not a hang; the final reply appears only when the task ends
- When it finishes, go look in the workspace directory: the script and results JSON should really exist — what dsh says must check out against the file system
- **If some operation triggers an approval request, the GUI pops up a prompt on the spot** (observed once in the 2026-12 classroom test; after approval the task continued) — this is an interaction channel unique to the GUI route; the non-interactive SDK route has no approval channel (nowhere to deliver approval requests), so permissions can only be fixed in advance via the profile (see Session 1 of `dsh-plugin-install-lab.md`)
- Open the script dsh wrote and verify three things: whether each call's messages contain **only a single turn** (truly no history), whether the prompt is **verbatim**, and whether parse failures are **recorded honestly** or the numbers are forced into shape

**A/B comparison**: put the 30 numbers from Step A side by side with the distribution from Step B — how big is the difference in means? Which side is more "even"? Answer with the critique segment in hand: which one deserves to be called "30 independent subjects"?

**Completion checkpoint**: the Step B script runs to completion and the results JSON lands in the workspace; 2–3 sentences of A/B comparison observations written down.

---

## Session 3 · Execution trajectory audit walkthrough

The core auditing capability of dsh's developers: every model request, every tool call, token usage, and elapsed time leaves a machine-readable record. **What the GUI shows and what the logs write are the same record** — this session first builds intuition with the GUI, then opens the log files to see their machine-readable form, and finally has dsh "audit itself" through conversation — and cross-checks its self-audit results.

**Three viewing paths** (do 1 then 2; path 3 is exploratory, do it if time allows):

1. **GUI execution-trajectory view (main path, builds intuition)**: in the dsh interface, open the developer tools / execution-trajectory view (the official site calls it the "execution trajectory view"; the interface terminology may differ), and look at the timeline, tool-call records, and execution details — every step of the Session 2 Step B task (writing the script, executing it, 30 gateway calls) is in there
2. **Session logs (machine-readable form, the source for deliverable statistics)**: under `C:\dsh-work\dsh-home-w7\sessions\`, stored in directories named "workspace path encoding\session id" (e.g., `sessions\--C-dsh-work-dsh-w7-task1--\w7-task1-002\`), one JSONL event per line. **The course environment has pinned session logs for all profiles to uncompressed** (0.3.0rc2 defaults: `sdk-minimal` is `none`, `sdk`/`web` are zstd; for the conflict see "Stuck" at the end; the course home's `cordis.patch.yml` has already standardized this to `none` — for the profile and patch-layer concepts see Session 1 of `dsh-plugin-install-lab.md`), so they can be opened and searched directly.

3. **Conversational self-audit (have dsh read the logs and answer on its own — exploratory)**: create a new session and send the following task (fill in the log path by first locating the actual directory of the Step B session via path 2):

   > Read the session-log JSONL in `C:\dsh-work\dsh-home-w7\sessions\<Step-B session directory>\` and answer: how many model requests did that task make in total? Which tools did it call, and how many times each? Which step had the largest token usage? Find one step you consider surprising and explain why.

   Two points you must note:
   - **Self-audit ≠ evidence**: the answers dsh reports are model output and may be fabricated just the same — every conclusion must be cross-checked against the GUI execution-trajectory view or the raw JSONL; when the self-report and the logs disagree, the logs win. This is precisely the theme of this course: when auditing an AI's output, the auditor is not exempt
   - **Permissions**: session logs live in dsh_home, **not** inside the task workspace — reading them may trigger a GUI approval or be denied by a permission rule; if that happens, record its actual behavior faithfully (this is itself an observation point about the plugin permission model; see Session 1 of `dsh-plugin-install-lab.md`)

**Audit walkthrough checklist** (answer item by item for the Step B session; class time is tight — in class complete at least items 2, 4, and 6; the rest can be done after class and count toward the deliverables):

- [ ] How many requests did the model make in total? Where are the request/response turn boundaries for each?
- [ ] Which tools were called (writing files? executing commands?)? How many times each?
- [ ] Which files were read/modified? What are the paths?
- [ ] Token-usage distribution: which step was the most expensive? Why?
- [ ] Time distribution: how much was model time vs. tool time?
- [ ] **Find one step you consider "suspicious" or "unexpected"** and explain your reasoning — this is the core audit action: not looking at whether it finished the job, but at why it did things the way it did

> This checklist is the template for this week's deliverable, the "dsh usage record (Trajectory trace summary)." The same walkthrough will continue to be used for **model auditing** in the subsequent simulation development: checking whether the AI introduced hidden errors.

**Completion checkpoint**: all 6 checklist items answered, including an explanation of one "suspicious step."

---

## Session 4 · The SDK scripting route (for reproducible tasks)

The GUI is good for experiencing and demonstrating, but this week's deliverables require "auditable traces," and the upcoming simulation development needs tasks that are **reproducible, batch-rerunnable, and programmatically statable** — take the SDK scripting route. This session is only a 3-minute preview: the SDK and the GUI are **two ways of using the same installation**; full usage (profiles, sessions, auditing) will be encountered gradually in the later plugin sessions and simulation development. Course example `ai4s/weeks/week07/dsh-task1.py` (15 lines of Python; task: read the Step B game-results JSON and produce a statistical summary):

```python
from deepseek_harness import DeepSeekHarness

with DeepSeekHarness(
    provider="deepseek-official",
    model="deepseek-v4-flash",          # 若报模型不存在，查官方文档/设置页的当前模型名
    profile="sdk-minimal",              # 官方教程的极简 profile：持久 pwsh + 完全访问（无沙箱），见下方说明
    max_tokens=49_152,
    cwd=r"C:\dsh-work\dsh-w7-task1",    # 一次性工作区（无沙箱兜底，此纪律是必需而非建议）
    dsh_home=r"C:\dsh-work\dsh-home-w7",  # 隔离的 harness 主目录
) as harness:
    result = harness.run(
        "读取工作区里独裁者游戏的结果 JSON，计算均值、标准差与频次分布，写一份统计摘要报告，然后运行它。",
        session_id="w7-task1-001",      # 独立任务用新 session id
    )

print(result.final_response)
```

> **Why explicitly specify `profile="sdk-minimal"`**: the SDK's default profile is the standard combination (`sdk`), which runs in sandbox mode (`workspace-write`) — in the 2026-12 classroom test, sandbox authorization was rejected by the system on some Windows machines (reporting `sandbox-local: windows-acl workspace grant failed ... Win32 5`), leaving tasks stuck or half-failed. The official tutorial examples likewise use `sdk-minimal`: it pins `danger-full-access` (no sandbox, persistent shell), avoiding that problem; the cost is **no sandbox fallback**, which upgrades the disposable-workspace discipline from "recommended" to "required."
>
> The script likewise produces **no intermediate output** while running, printing `final_response` only at the end — "silence" is the norm on this route; don't rush to Ctrl+C.

**Completion checkpoint**: you can state in one sentence when to use the GUI route and when to use the SDK route.

---

## Lab deliverables (submit before the end of class)

- **dsh version number** (`pip show` output)
- **Trajectory trace summary**: turns, steps, model time, tool time, and token usage for the Session 2 Step B session
- **Dictator-game A/B comparison**: the 30 numbers from Step A (or a distribution summary) + 2–3 sentences of comparison observations (which side is more "even," and why)
- **Critique paragraph** (within 100 characters/words): why "playing 30 games in a row in one session" does not equal "30 independent subjects"
- **Audit paragraph** (within 150 characters/words): the most suspicious/most unexpected step and why
- **One-sentence explanation**: why dsh dares to promise hot-swappable plugins (Cordis's two mechanisms)

## Stuck

- **Install fails / extremely slow** → use the Tsinghua mirror command (`-i https://pypi.tuna.tsinghua.edu.cn/simple`); the runtime download is about 90 MB — wait patiently for a few minutes. The SDK is the course's only installation route; if it still won't install, **go directly to the instructor** (the instructor machine has a preinstalled environment that can be shared temporarily); do not switch on your own to the npx/desktop route — that would bypass the version-pinning and isolation disciplines
- **Error "Could not find a version that satisfies the requirement"** → all currently published versions of this package are pre-releases (rc), which pip does not pick by default; add `--pre`, or install with an explicit version number: `pip install "deepseek-harness-sdk==<version>"`
- **Mirror doesn't have the latest version** → released too recently and not yet synced (this package releases about every 2–4 weeks); drop the `-i` to fall back to the official source, or install a slightly earlier version the mirror has and record it
- **Model-name error** → the developer preview iterates fast; go by the current model list on the official docs/settings page, and record the actually usable model name in the deliverables
- **Sandbox error `sandbox-local: windows-acl workspace grant failed ... Win32 5`** → dsh's sandbox cannot change workspace ACLs on Windows (a machine-environment or preview-version compatibility issue; switching directories doesn't help either); switch to `profile="sdk-minimal"` (no sandbox, full access) and strictly enforce the disposable-workspace discipline; record "default sdk profile sandbox unavailable" in the deliverables (this is itself a valuable audit finding)
- **Error `session artifact ... uses .jsonl(.zstd), but this backend is configured for compression ...`** → a **sessions root-directory-level** conflict: in 0.3.0rc2 the log-compression defaults differ per profile (`sdk-minimal`=none, `sdk`/`web`=zstd), so as long as the sessions root directory of the same home contains session artifacts using the other compression scheme, the current profile's backend refuses to work — **switching to a new session id doesn't help either**. **The course environment has fixed this at the root**: the `cordis.patch.yml` of the web/sdk/sdk-minimal profiles in `dsh-home-w7` all pin `compression: none` (a patch's config is a whole-object replacement, so it must be written together with `root`). If your self-built environment still hits this: align the compression settings across profiles, move old sessions out of the root directory into an archive, or switch to a fresh dsh_home (official advice: "use a separate root")
- **Clicking "Select workspace" in the GUI reports `directory picker failed: win32 folder dialog worker exited before reporting a result`, or clicking does nothing at all** → the 0.3.0rc2 native Windows directory-dialog bug: on win32 the auto picker chooses the native backend by default (unless remote authorization, a non-loopback binding, or an SSH signal is present), and the native worker's launch arguments are misparsed (accompanied by an `invalid profile name "...\worker.cjs"` error in the terminal); this is not a student-operated problem. Remedy: launch `dsh web` with `--trusted-host dsh-classroom.local` (the Session 1 command already includes it) — with remote authorization enabled, official-backend resolution automatically switches to the in-browser directory tree (browse) and no longer depends on the system dialog; the listen address is still 127.0.0.1, with no LAN exposure. **Note**: do not work around this by "disabling the `directory-picker` plugin in cordis.patch.yml" — that plugin also hosts the directory-dialog UI, and disabling it makes the "Select workspace" entry disappear (the UI hole for the directory dialog is left empty) (hit this in the 2026-12 classroom test)
- **`dsh web` fails to start or refuses to run** → a "requires an explicit DSH_HOME" error means the home directory is not set: first run `$env:DSH_HOME="C:\dsh-work\dsh-home-w7"` and then run it (the CLI enforces isolation; there is no default); a port-in-use error (default 3080) means a previous `dsh web` is still alive or the port conflicts — find and kill the old process or change the port (see `dsh web --help` for options). Note that on Windows `dsh.exe` is only a launcher shell; the real service is its runtime child process — killing the shell may leave an orphan child process still holding the port (observed twice in class); use `Get-NetTCPConnection -State Listen -LocalPort 3080` to find the process actually holding the port, then kill it
- **Changed the config but behavior didn't change** → dsh is a long-running service: the profile configuration tree is composed into memory once at startup, with **no hot reload** — after changing `cordis.patch.yml` or startup arguments you must Ctrl+C and restart `dsh web` for it to take effect (data under `sessions/` and `storages/` is read and written at runtime and is unrelated to this). The first question when troubleshooting any weird dsh behavior: when was this process started, and with what configuration? Compare the process start time with the config file's modification time (classroom test: a service started 2 minutes before a patch was written kept reporting errors under the old configuration ever since)
- **The browser didn't pop up automatically** → manually copy the token-bearing address printed by the terminal and open it; the token is this launch's access credential and changes every time `dsh web` restarts
- **A GUI task reports a compression conflict** → same as the entry above: inconsistent root-directory compression scheme. The course home is standardized to `none`; if you changed the profile configuration yourself or created a new home, handle it as described above
- **Can't find the trajectory view** → on the GUI route, look for the developer-tools entry in the dsh interface; on the SDK route, look directly at the JSONL in each session directory under `dsh-home\sessions\` (all uncompressed in the course environment; a self-built environment encountering `.jsonl.zstd` needs to decompress); terminology follows what the interface actually shows
- **API key not taking effect** → the two keys in this lesson each govern their own domain: `DEEPSEEK_API_KEY` serves dsh's own model conversations (must match a platform.deepseek.com account); `SWUFE_API_KEY` serves the school gateway (the Session 2 Step B sampling script). Both must be set **in the same terminal that launches `dsh web`, before launching it** (Windows: `$env:NAME = "..."`; macOS/Linux: `export NAME="..."`) — dsh is a long-running service; environment variables set after the service is up are invisible to its child processes; if the timing was wrong, Ctrl+C and restart `dsh web`
- **In Step A, dsh doesn't respond as a "game player"** (it goes off writing files, running loops, asking about the rules) → this is not a malfunction: dsh is an agent harness, and treating a pure-conversation task as a development task is its instinct — record what it actually did; this is exactly the material for the critique segment; if you never get the 30 numbers, rephrase (explicitly instruct "role-play a subject, answer only with a number, do not use any tools") or watch the instructor's demo
- **Step B reports 429/rate limiting or gateway errors** → the school gateway is a shared resource: a 0.5-second spacing between calls is the floor; don't lower it; under sustained rate limiting, wait a minute or two and rerun. Model-name error (the gateway doesn't recognize `Qwen/Qwen4-35B-A3B-FP8`) → go by the gateway's current model list; ask the instructor. Abnormally high parse-failure rate → look at what the raw replies look like, and record the finding in the critique/audit notes (this is itself a methodological finding)
- Stuck → ask the AI (attach the error) → help each other → raise your hand for the instructor