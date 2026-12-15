# Week 06 In-Class Lab: Plug StatsPAI into opencode — Installation, MCP Registration, Agent-Driven Empirical Analysis (statspai-lab)

> **This lab is the complete loop of "AI agents gaining real tool capability"**: install the econometrics library → register an MCP server so agents in opencode can invoke estimators directly → anchor validation with classic data (why should the numbers the AI reports be believable?) → audit trail (assumptions / audit) → switch to your own data. Everything happens in the conversation, and every call is logged — this conversation record itself is the scoring material for Milestone 3.1, "AI-assisted programming in-depth application conversation process."
>
> Official documentation: [StatsPAI: AI agents and MCP](https://brycewang-stanford.github.io/StatsPAI/tasks/ai-agents-mcp/), [opencode: MCP servers](https://opencode.ai/docs/mcp-servers/) — they are authoritative for field semantics; consult them first when you get stuck.

---

## 0. Why Plug StatsPAI In as MCP

We have now reached the empirical stage, and there are two ways for an agent to use econometric tools:

| Path | Approach | Suited to |
|---|---|---|
| **A. Agent writes code** | The agent generates and executes `import statspai as sp; sp.ivreg(...)` | Complex customization, nonstandard workflows, deep interaction with the pandas ecosystem |
| **B. MCP tool invocation** | The agent calls `tools.statspai.ivreg` directly through the `statspai` MCP server | Standard estimation + audit trail; structured output with provenance |

This week's lab takes Path B. Its value is not just "saving code":

1. **Structured, not text-parsing**: the agent reads JSON fields `estimate` / `se` / `ci` / `diagnostics` rather than parsing a printed regression table — no transcription errors;
2. **Built-in audit trail**: every fit returns a `result_id`, on which `audit_result` (assumption checklist) can be chained — the landing of W5's "which number can be trusted, and on what grounds";
3. **Data never leaves the machine**: the MCP server reads data locally, and only tool output goes to the model (compressible with `detail="minimal"`) — for sensitive data this is a critical boundary.

StatsPAI is **peer-reviewed open-source software** (published in JOSS in September 2026, by Stanford's Wang and Rozelle), not an anonymous script. When your paper uses it, cite the following — the proper form of a software citation is citing the paper + stating the version number, not vaguely writing "used some Python package":

> Wang, B. & Rozelle, S. (2026). StatsPAI: A Unified, Agent-Native Python Toolkit for Causal Inference and Applied Econometrics. *Journal of Open Source Software*, 11(125), 10604. https://doi.org/10.21105/joss.10604

---

## 1. Install StatsPAI into the Project `.venv`

Follow the course Python conventions (official Python 3.13, no Anaconda base), in the project root directory:

```powershell
cd C:\haichao\teaching\2026-fall
.\.venv\Scripts\activate
python -m pip install statspai
```

First confirm in Python that it installed:

```powershell
python -c "import statspai; print(statspai.__version__)"
```

> 💡 If your `python` lands on Anaconda 3.9 (a common trap on this machine), the virtual environment is not activated — go back to Step 1 of `weeks/week02/venv-setup.md`. This trap will reappear in another guise in the next section.

---

## 2. Register the StatsPAI MCP in opencode

The official StatsPAI documentation does not list an opencode client (it lists claude-code / cursor / claude-desktop / vscode / windsurf / codex), but it is **compatible with any stdio MCP client**, and opencode's local servers use exactly the stdio transport — so registering manually works. There are two equivalent paths for registration, both writing the same entry into the project's `opencode.jsonc`: **the config-file method (§2.1) is preferred**, since it is naturally immune to shell and CLI version differences; the CLI command (§2.2) is the faster shortcut, but on Windows PowerShell it has one trap you must know.

### 2.1 Main Path: Write the Config File Directly (Recommended)

`opencode mcp add` is merely a convenient entry point for writing an entry into the project config file — **bypassing the command and writing the file directly is completely equivalent, and the most robust**: unaffected by any shell or CLI version differences (the PowerShell trap in §2.2 is one example).

**Method 1: hand-write the JSONC**. Edit (or create) `opencode.jsonc` in the project root and add a block under `mcp.servers`. Note two things: Windows paths inside JSON strings need double backslashes `\\`; if the file already has other server entries, only add the `statspai` entry and leave the rest untouched:

```jsonc
{
  "$schema": "https://opencode.ai/config.json",
  "mcp": {
    "servers": {
      "statspai": {
        "type": "local",
        "command": ["C:\\your-project-path\\.venv\\Scripts\\python.exe", "-m", "statspai.agent.mcp_server"]
      }
    }
  }
}
```

There are two details in the `command` array, both best practices emphasized by the official docs:

- **Use the absolute path of the Python interpreter** (rather than the bare `statspai-mcp` command): if the client uses the bare command, it will follow `PATH` and find StatsPAI in **whoever-knows-which** environment — possibly an old version installed by another project. The absolute path nails down "what runs is exactly the one I just installed."
- **`-m statspai.agent.mcp_server`**: start the MCP server as a module (equivalent in effect to `statspai-mcp`, but bound to the interpreter).

Fill in the absolute path of the Python in **your** `.venv` (under your own project root). After saving, restart the opencode session (or reconnect under `/mcps`) and the config takes effect.

**Method 2: let opencode write it for you** (recommended; also practices "AI-assisted configuration"). In the opencode chat box, say (include the official doc link so the AI can look things up while writing — smaller chance of errors):

```text
First consult the official docs at https://opencode.ai/docs/mcp-servers/ to confirm how to write the MCP config fields,
then register the statspai MCP server for this project (project-level, written into opencode.jsonc):
a local stdio server whose command is the absolute path of this project's .venv Python interpreter,
with arguments -m statspai.agent.mcp_server.
After the change, show me the before/after diff and tell me how to verify the connection.
```

The agent will locate (or create) `opencode.jsonc`, merge in the `mcp.servers.statspai` entry, and preserve existing configuration — **this is the standard division of labor: let AI do the "mechanical merge" while the human reviews "diff and path correctness."** If the path it gives does not match the actual location of your local `.venv`, just correct it by hand.

> ⚠️ If your project path contains spaces or non-ASCII characters, the `command` array form (as above) is naturally immune — one more reason the config-file method is more robust than the CLI.

### 2.2 Shortcut: the opencode mcp add Command (Mind the PowerShell Trap)

If you want to get it done in one command, use the CLI shortcut:

```powershell
opencode mcp add statspai -- C:\haichao\teaching\2026-fall\.venv\Scripts\python.exe -m statspai.agent.mcp_server
```

> ⚠️ **Windows PowerShell trap**: when PowerShell passes arguments to npm's `.ps1` launcher scripts, it swallows the `--` separator; `opencode` never receives the `--`, treats the following `-m` as its own flag, and reports `Unrecognized flag: -m`. **Workaround**: run it as `cmd /c "opencode mcp add ..."` instead, or execute it in cmd / Git Bash. The config-file method (§2.1) does not have this problem — which is exactly why it is the main path.

### 2.3 Verify the Connection

```powershell
opencode mcp list
```

You should see:

```text
✓ statspai  connected
```

You can also type `/mcps` inside opencode to view and manage connections.

> Reading exercise: against the Local section of the [opencode MCP docs](https://opencode.ai/docs/mcp-servers/), answer — ① what is the difference between `type: "local"` and `type: "remote"`? ② if you want the server available globally to all projects, what CLI argument do you add? ③ what does the `disabled` field do?

### 2.4 What If It Won't Connect (Troubleshooting Checklist)

| Symptom | Cause | Fix |
|---|---|---|
| `mcp add` reports `Unrecognized flag: -m` | Windows PowerShell swallowed the `--` separator (§2.2) | Use `cmd /c "opencode mcp add ..."`, or run in cmd/Git Bash; or switch to the config-file method (§2.1) |
| `python` lands on Anaconda 3.9 (`statspai` not found) | Wrong absolute path / not installed in `.venv` | Check the path; go back to Step 1 and confirm `import statspai` succeeds in `.venv` |
| Connection timeout | Server starts slowly | Add `"timeout": {"startup": 60000}` to the config |
| Handshake anomaly | Protocol version probing issue | Add `"protocol": "legacy"` to the config (the protocol versions StatsPAI supports can be seen with `statspai-mcp --version`) |
| Want to reset | — | Delete the `statspai` entry in `opencode.jsonc` and add it again |

CLI or config file — different roads, same destination: **both write the same entry into `mcp.servers` of the project's `opencode.jsonc`**. When troubleshooting, open this file first and confirm the `command` path really exists and points to the interpreter where you installed statspai.

---

## 3. Anchor Validation: Card (1995) IV Regression

### 3.0 Look at the Data First, Then Talk About Models (Not Skippable)

Lesson one of empirical methodology: **before running descriptive statistics, you are not allowed to touch the estimator**. Whether a variable is the variable you think it is, whether its value range is sensible, whether there are absurd gaps — none of this is visible in a regression table, but all of it is obvious at a glance in `describe_data`. Likewise, before letting an agent run a regression, have it read the data first:

```text
Use StatsPAI's load_data to load the Card (1995) data (built-in dataset name: card_1995), then run describe_data.
Show me the data profile: row and column counts, the type of every variable, missingness, the first few rows, and a numeric summary.
Then separately report the educ means for the nearc4==1 and nearc4==0 groups.
```

Before running it, get to know what these 9 variables are — StatsPAI's `card_1995` is a reduced version of the full Card (1995) data (the original NLSYM extract has 30+ columns, including ability tests, parental education, region dummies, etc.); here only the core variables for this regression are kept:

| Variable | Meaning | Role in the model |
|---|---|---|
| `lwage` | Log of hourly wage (wage in natural log; original wage unit is cents/hour, 1976) | **Dependent variable** (outcome) |
| `educ` | Years of schooling (1976) | **Endogenous explanatory variable** (the "treatment" whose return we estimate) |
| `exper` | Years of work experience (= age − educ − 6) | Control variable |
| `expersq` | Experience squared (exper²) | Control variable (captures the nonlinear return to experience) |
| `black` | Black (=1) | Control variable |
| `south` | Lives in the South (=1, 1976) | Control variable |
| `smsa` | Lives in a Standard Metropolitan Statistical Area SMSA (=1, 1976) | Control variable |
| `nearc4` | Lived near a four-year college in 1966 (=1) | **Instrumental variable** (main instrument for educ) |
| `nearc2` | Lived near a two-year college in 1966 (=1) | Alternative instrument (for robustness) |

> 💡 The original Card data also includes ability tests (`IQ`, `KWW`) and parental education (`fatheduc`, `motheduc`) — Card (1995) uses exactly these to argue for the exogeneity of nearc4; StatsPAI's reduced version does not include them, which does not affect this lab's anchor validation.

Key points from an actual run (StatsPAI 1.48.0, 2026-12):

**Data profile** (`load_data` + `describe_data`):

| Check | Result | Note |
|---|---|---|
| Size | 3,010 rows × 9 columns | Matches the Card (1995) NLSYM original sample size |
| Data authenticity | `simulated: false` | Real data, not a simulated replica (StatsPAI labels this) |
| Missingness | All 0 | No missing values in any of the 9 columns; no imputation needed |
| Variable roles | `lwage`(float) / `educ`(int, 1–18) / `exper`(int, 0–23) / `expersq`(=exper²) | Sensibly operationalized: wage logged, experience-squared term modeled explicitly |
| Dummy variables | `black` / `south` / `smsa` / `nearc4` / `nearc2` all 0/1 | Each column has `n_unique: 2`; clean encoding, no cleaning needed |

Numeric summary (excerpt): `lwage` mean 6.26 (un-logging: e^6.26 ≈ 524 cents ≈ **$5.24/hour**, 1976 prices); `educ` mean 13.26 years (sd 2.68); `exper` mean 8.86 years (0–23).

**A "first-stage intuition" for the instrument** (`transform_data` grouping) — the data itself first tells you whether the IV relevance condition holds:

| | n | educ mean | lwage mean | exper mean | black share |
|---|---|---|---|---|---|
| nearc4 = 1 (lived near a 4-year college) | 2,053 | **13.53** | 6.31 | 8.68 | 21.2% |
| nearc4 = 0 | 957 | **12.70** | 6.16 | 9.23 | 28.0% |
| Difference | | **+0.83 years** | +0.16 | −0.55 | −6.8pp |

Three things are visible in this table — a complete rehearsal of the IV design:

1. **Relevance holds**: people living near a college read 0.83 more years of school on average — intuitive evidence that the instrument correlates with the endogenous variable (the formal version is the first-stage F=16.7 later);
2. **An imbalance warning**: the two groups are also unbalanced on `black` and `exper` — the instrument may not be "randomly assigned," which is precisely the core threat to IV validity (the exclusion restriction cannot be tested directly; it can only be argued in the paper);
3. **Consciousness about data roles**: why is `lwage` logged, why control for `expersq` (nonlinear returns to experience) — the logic of variable operationalization should be clear before modeling.

### 3.1 Background: Endogeneity and the Logic of 2SLS (Why educ Needs an "Instrument")

**Let's be clear first: what an endogenous variable is**. In regression language, "endogenous / exogenous" is not about the variable itself, but only about **its relationship with the error term ε**:

- **Exogenous variable**: `corr(x, ε) = 0` — its variation is unrelated to all factors not written into the equation. `exper`, `black`, `south`, `smsa` in the equation are approximately so (let's assume so for now);
- **Endogenous variable**: `corr(x, ε) ≠ 0` — it is entangled with the error term, and OLS's coefficient on it is **biased and inconsistent** (no sample size can rescue it).

**Why educ is endogenous**. What is the error term ε? All the factors affecting wages that are not written into the equation — ability, motivation, family background, luck... and **ability** among them happens to sit on two pathways at once:

```text
              Ability (in ε, unobserved)
             ↗                        ↕
  Years of schooling educ            Wage lwage
 (able people study longer,        (able people earn more)
  win scholarships)
```

educ is not a random number "thrown into" the sample — **people choose it themselves**, and the choice uses information inside ε (ability, family background). That is the substance of "endogeneity": **the value of the variable is determined by forces outside the model, and those same forces are also determining y**. Any variable arising from "self-selection" — years of schooling, whether one receives training, whether a firm does R&D, whether a city is livable — carries innate suspicion of endogeneity.

**A one-sentence test (for your own research)**: write down your explanatory variable of interest x and ask two questions — ① who chose the values of x? If the answer is "the sample chose them itself" (self-selection), or "x and y cause each other" (reverse causality), or "x shares a source with some unobserved factor" (omitted variable), then x is endogenous; ② does that common factor (ability / motivation / family background...) also affect y? If yes — then x's coefficient is necessarily contaminated. If both answers are "yes," you need the instrumental variable from the second half of §3.1, or a different identification strategy.

**Where the problem comes from**. Back to the wage equation:

```text
lwage = β₀ + β₁·educ + β₂·exper + β₃·expersq + β₄·black + β₅·south + β₆·smsa + ε
```

educ is correlated with ε (ability sits on both pathways), so OLS wrongly credits ability's contribution to educ — **ability bias** is the specific name of endogeneity in this example; its essence is one instance of omitted variable bias (OVB).

First, what OVB is in general: **Omitted Variable Bias** — if a variable is left out of the regression yet satisfies both ① it affects y and ② it is correlated with x, then x's coefficient gets contaminated: OLS wrongly books the omitted variable's contribution to x. Both conditions are indispensable — if the omitted variable does not affect y, or is uncorrelated with x, no bias arises. In this example, the omitted variable is ability.

The bias derivation takes only a few steps (focus on the coefficient β₁ of educ; set the other controls aside for now):

```text
① True model (ability written in explicitly):  lwage = β₀ + β₁·educ + γ·ability + ε,   E[ε | educ, ability] = 0
② OLS omits ability; the error term becomes u ≡ γ·ability + ε — correlated with educ
③ Probability limit of the OLS slope (OVB formula):  plim β̂₁ = β₁ + Cov(educ, u) / Var(educ)
④ Substitute u = γ·ability + ε, and Cov(educ, ε) = 0:  Cov(educ, u) = γ·Cov(educ, ability)
⑤ Substitute back into ③:  plim β̂₁ = β₁ + γ · Cov(educ, ability) / Var(educ)
⑥ Let δ ≡ Cov(educ, ability) / Var(educ) (i.e., the slope of "ability regressed on educ"):
     plim β̂₁ = β₁ + γ·δ        ← the ability bias formula
```

A term aside: β̂₁ is a random number that varies with the sample (redraw another sample and you get another value); plim (probability limit) asks "as the sample size n grows larger and larger, to which number does β̂₁ stably converge?" Convergence to β₁ is called **consistent**; convergence to β₁ + γ·δ is **inconsistent** — more data only makes it converge to the wrong answer more precisely. That is the rigorous meaning of "no sample size can rescue it" above.

**How to read the formula**: the sign of the bias term γ·δ is determined by sign(γ)·sign(δ) — able people both earn more (γ>0) and study longer (δ>0); two positives multiply → **OLS overstates the return to education**, which is the classic ability bias prediction. Two notes: ① substituting δ = corr(educ, ability)·sd(ability)/sd(educ), standard deviations are always positive, so the bias direction is determined solely by γ·corr(educ, ability); ② the real regression also includes controls such as exper and black — by the **Frisch–Waugh–Lovell theorem**, δ is then the **partial** coefficient of ability regressed on educ after partialling out the controls, and the formula plim β̂₁ = β₁ + γ·δ is unchanged.

That imbalance signal in the §3.0 grouping table (the nearc4 groups also differ on black and exper) is another face of the same problem: beyond observed confounders, there are unobserved ones.

**The two conditions under which an instrumental variable solves it**. Find a variable z (here nearc4: lived near a four-year college); it must simultaneously satisfy:

1. **Relevance**: z is correlated with educ — living nearby lowers the cost of college, so people study longer. **Testable**: §3.0 already showed the two groups' educ means differ by 0.83 years; the formal version is the first-stage F test (the F > 10 rule of thumb);
2. **Exogeneity / exclusion**: z affects lwage only through educ, does not affect wages directly, and is uncorrelated with ε. **Not testable** — living near a college also often means a more developed labor market and better family background, through which z may "leak" into wages. This can only be argued (Card mitigated it with controls for black, region, family background, etc.).

**Selection criteria for instruments (a checklist for finding a z for your own topic)**. The two conditions above are the "passing grade"; when actually picking an instrument for your research, go through this list item by item:

| Criterion | Question asked | How to check | How it shows up in the Card case |
|---|---|---|---|
| ① Relevance | Is z correlated enough with the endogenous variable | First-stage F (>10 rule of thumb; modern standard uses the Olea-Pflueger effective F, examining each potential disturbance level); grouped mean differences as an intuitive check | F=16.7, mean difference 0.83 years |
| ② Exclusion | Does z affect y only through the endogenous variable, with no "bypass"? | **Statistically untestable** — design argument + sensitivity analysis; ask yourself "through what other channels could z affect y" | nearc4 bypasses are possible: local labor markets, residential location preferences — mitigated with control variables |
| ③ Exogeneity | Is z uncorrelated with the error term (unobserved confounders)? | Like ②, not directly testable; overidentification tests (Hansen J) examine it indirectly **when there are multiple instruments** | This case is just-identified; the J test is not_applicable |
| ④ Plausibility/credibility | Will reviewers of this paper believe this z? | Look for precedent literature (has z been used, has it been challenged); can the source of z's "randomness" be told as a story | nearc4 is Card's original design: family residence is approximately exogenous over the schooling years |
| ⑤ Monotonicity (if discussing LATE) | Is z's effect direction on the endogenous variable the same for everyone | Untestable, argued by reasoning; if violated, the LATE interpretation fails | Assume "living nearby never makes anyone study less" |

Three pragmatic lessons (methodological awareness, not operational tricks):

- **Strong relevance is bought, not free**: a z strongly correlated with the endogenous variable is also more likely to be directly associated with y (relevance ① and exclusion ② trade off against each other) — a "thick pipe" and a "leaky pipe" often come together; don't just stare at the F value and celebrate;
- **The honesty of just-identification**: with one instrument for one endogenous variable (this case), exclusion is **completely untestable**, and the credibility of the conclusion rests entirely on argument; adding more instruments enables a J test, but every new instrument adds exclusion risk — "adding instruments" is not free insurance;
- **Explain the mechanism before running the regression**: the order for choosing z should be "I can articulate the mechanism by which z affects educ, and I cannot articulate a mechanism by which z directly affects lwage," not "as long as F comes out big." The `audit_result` in the §4 audit trail will lay out these check items one by one, but **the argumentation itself is your job and cannot be delegated to AI**.

**How two-stage least squares works**. Since educ = (the part of educ explained by z) + (the part entangled with ε), pull out the clean part separately:

```text
First stage:   educ = π₀ + π₁·nearc4 + π₂·exper + ... + v
                          → get the fitted values eduĉ (driven only by exogenous variables, uncorrelated with ε)
Second stage:  lwage = β₀ + β₁·eduĉ + β₂·exper + ... + ε
                          → the β₁ in front of eduĉ is the 2SLS estimate
```

Intuition: eduĉ varies only with nearc4 and the exogenous controls; using it in place of educ "filters out" the interference of ability. A first-stage F=16.7 means this "pipe" is thick enough (not a weak instrument) and the estimate stands — if F is small, eduĉ is nearly pure noise, and 2SLS will be badly biased with a distorted distribution.

Precisely: the first-stage F tests H₀: π₁ = 0 (nearc4 has no predictive power for educ): with a single instrument, F is exactly the square of the t statistic on π̂₁ (F=16.7 ↔ t≈4.1, p<0.001). The larger F, the higher the share of educ's variation that nearc4 systematically explains. The F>10 requirement can also be read off the 2SLS formula: the denominator is Var(eduĉ); when the instrument is weak, eduĉ is nearly pure noise and the denominator is tiny, so even slight contamination in the numerator gets amplified — the finite-sample bias is roughly proportional to 1/F and shifts toward OLS, and the distribution is no longer normal.

**Connecting to the formula above: why the bias term disappears**. The ability bias formula says the problem reduces to one thing — the regressor is correlated with ability. Now apply the same OVB formula to the second stage (regressing on eduĉ):

```text
① Second-stage regression:  lwage = β₀ + β₁·eduĉ + controls + u,   u = γ·ability + ε
② OVB formula applied to eduĉ:  plim β̂₂ₛₗₛ = β₁ + Cov(eduĉ, u) / Var(eduĉ)
③ Look at the composition of eduĉ: it = π₀ + π₁·nearc4 + π̂₂·exper + …, a linear combination of exogenous variables only
④ Exogeneity means nearc4 and every control are uncorrelated with ability and ε:
     Cov(eduĉ, u) = γ·Cov(eduĉ, ability) + Cov(eduĉ, ε) = 0
⑤ Substitute back into ②:  plim β̂₂ₛₗₛ = β₁    ← the bias term is zeroed out by construction
```

Note this is not "assuming ability away" — ability is still in the data, still in ε. 2SLS merely cuts off the channel through which ability enters the regressor: decomposing educ into eduĉ (the part z explains) and the residual (the part z cannot explain), ability correlates only with the residual (all those extra years of school driven by ability are in the residual), while eduĉ correlates only with nearc4 and the exogenous controls.

**The cost of estimation**. 2SLS identifies the **Local Average Treatment Effect (LATE)**: valid only for "the subset of people whose educ changed because of z" (the compliers who studied more only because they lived nearby), not the population-average return to education; and the estimator's variance is larger than OLS's (it uses only part of educ's variation). **With a weak instrument the bias is worse** — 2SLS shifts toward OLS or even reverses. These "costs" are why the §4 audit trail keeps watch on the first-stage F, Anderson-Rubin robust inference, and overidentification tests.

> One-sentence version: **educ is entangled with the error term → use an exogenous variable z that affects only educ to rebuild a clean eduĉ → regress on eduĉ**. Three numbers on the table: the educ coefficient (LATE), the first-stage F (is the pipe thick?), and the gap to OLS (how big is the bias?).

### 3.2 Have the Agent Run 2SLS

Having looked at the data and understood the logic, return to the chat box (still entirely in natural language — which is precisely the point of the MCP path):

```text
The data has been checked. Now run 2SLS on the Card (1995) data:
regress lwage on educ, using nearc4 as the instrument for educ,
controlling for exper, expersq, black, south, smsa; report the first-stage F.
```

The agent will invoke `tools.statspai.ivreg` via Code Mode (the data is already cached on the server as a `data_id` handle; no need to resend).

### 3.3 Compare Against the Reference Answer (Actual Measured Values)

Output from a full end-to-end run (StatsPAI 1.48.0, 2026-12):

| Metric | Value |
|---|---|
| **educ coefficient** | **0.1323** |
| **SE** | **0.0492** |
| 95% CI | [0.0358, 0.228] |
| **First-stage F (nearc4)** | **16.72** |
| N | 3,010 |

---

## 4. Audit Trail: From "Numbers Came Out" to "Reviewer Posture"

Passing `as_handle=true` on the IV fit yields a `result_id` (e.g., `r_e3a9d537`); every subsequent audit tool hangs off it — **this is the core of StatsPAI's agent-native design: the result is not the endpoint; it is the starting point of a chained audit**.

### 4.1 Assumption Checks (Built into the Result)

The `assumptions` section of the IV result just produced already reports:

- `weak_instrument`: **passed** (F=16.72 > 10)
- `overid_test`: **not_applicable** (just-identified; overidentification test impossible — with a reason)
- `anderson_rubin_ci`: **not_run** (weak-instrument-robust inference not yet computed; `next_calls` gives the call arguments directly)

Note the self-awareness of its wording: "declared by the method; not established by this fit — a passed diagnostic is a failure to reject, not a proof." **A passing diagnostic ≠ the assumption holds**; this is methodological discourse, not a disclaimer.

### 4.2 Item-by-Item Audit

Have the agent continue by asking (conversation example):

```text
Run audit_result on that IV result from just now; list the checks the literature requires,
and tell me whatever is missing; then run the Anderson-Rubin weak-instrument-robust test.
```

The agent will call `tools.statspai.audit_result({result_id: "r_..."})`. The official description of this tool (verbatim from the StatsPAI tool catalog) states its function in one sentence:

> Reviewer-grade audit of a fitted result (result_id from an as_handle=true call): every robustness check the literature expects for the design, with status 'passed|failed|missing|not_applicable' and a suggest_function for each missing one. not_applicable checks (an overid test on a just-identified IV) carry a 'reason' and are left out of n_total.

Decoded sentence by sentence, four pieces of information:

1. **The input is the `result_id` cached at fit time** — i.e., the product of `as_handle=true`, that handle mentioned at the start of §4;
2. **The checklist is not improvised by the AI but is "all robustness checks the literature expects for this research design"** — its content is determined by the method family (IV / DID / RD...); an IV design returns the weak-instrument, overidentification, and robust-inference items;
3. **Each item is marked with one of four states**: `passed` / `failed` / `missing` / `not_applicable`; missing items carry a `suggest_function` that tells you directly what to call next;
4. **not_applicable items carry a reason and are excluded from the denominator (n_total)** — for instance, a just-identified IV cannot run an overidentification test (one instrument for one endogenous variable; no spare constraint to test), and this is not a deduction.

The `summary` returned by the run just now (`passed: 2, not_applicable: 1, n_total: 2`) demonstrates point ④: of the three checks, the not_applicable one did not enter the denominator.

**A close relative: `tools.statspai.audit`**. The tool catalog contains another entry with an almost identical description; its official text, verbatim:

> Reviewer-grade audit on a result. Returns the literature checklist (parallel-trends test, honest-DID, Bacon decomposition, placebo, balance, ...) with status per item and the concrete suggest_function to call to fill any missing high-importance check.

Measured (calling both with the same `result_id`): the outputs are perfectly isomorphic — same verdict, same check items, same summary. The only difference is in the signatures: `audit`'s `result_id` is optional (you can also pass the fit result directly via the `result` keyword, for programmatic invocation), while `audit_result`'s `result_id` is required. Treat them as **two entrances to the same audit engine**; this lab standardizes on `audit_result` — it is the one named in the StatsPAI official recommended workflow — and wherever you see `audit` elsewhere, treat it as equivalent.

---

## 5. Switch to Your Own Data (Entry Point to Personal Empirical Analysis)

Go by the method entries confirmed through audit in W5. Two typical entry points:

**① Start from the design (recommended)**:

```text
I have a dataset at <your file path>; the research design and variable roles are <treatment/outcome/panel structure>.
First use StatsPAI's detect_design and recommend to identify the design and recommend estimators,
explaining the applicability assumptions behind each recommendation; I will confirm before you run.
```

**② Migrate from Stata** (PhD-student-friendly path):

```text
Translate this Stata command into a StatsPAI call and execute it:
reghdfe lwage educ exper, absorb(id year) cluster(id)
```

The `from_stata` / `from_r` tools return the equivalent call arguments (Tier-1 commands already supported: regress / xtreg / reghdfe / ivreg2 / csdid / did_imputation / synth / rdrobust) — for commands that cannot be translated, they give an approximate suggestion rather than guessing, which is itself an engineering demonstration of "AI should confess when uncertain."

**Deliverable handoff**: export the finished estimate to Word/Excel/LaTeX with `sp.regtable()` (Step 6 of lab.md); together with the `validation_status` note, this is the empirical deliverable for Milestone 3.1.

**Do it once hands-on**: after running Card 1995 (§3) or your own data (this section), also run the export —

```text
Export the estimation result from just now into a publication-quality table with StatsPAI:
first show me a markdown preview; once I confirm it is correct, export one Word copy
(or the LaTeX/Excel I specify).
Note: in the current version, the MCP result_id cannot be passed directly to sp.regtable;
use the Python path (Path A): in the same script, export with sp.regtable(m, ...) right after fitting.
```

Note two things: what gets exported is the result of **that very estimation just run** (fit and export immediately in the same script; the numbers should match the §3.3 benchmark), not a refit on different data; archive the exported file together with the conversation record in the §6 deliverables checklist, and you have the empirical deliverable for Milestone 3.1.

---

## 6. Deliverables and Checklist

**Deliverables** (merged into the lab.md main deliverables):

- A screenshot/output of `opencode mcp list` showing successful registration
- The Card 1995 anchor-validation conversation record (including your verification actions against the benchmark values)
- The audit-trail conversation (audit)
- The detect/recommend or from_stata conversation on personal data

**Acceptance checkpoints**:

- [ ] I can explain the difference between Path A (agent writes code calling `sp.ivreg`) and Path B (MCP tool invocation), and the scenarios each suits
- [ ] I can explain why MCP registration should use the **absolute path** of the Python interpreter
- [ ] After the agent reports 0.1323, I can name two independent verification methods within 1 minute
- [ ] Before modeling I had the agent run `describe_data`, and I can name **at least one** finding in the data profile that will affect later modeling decisions (e.g., missingness, value ranges, dummy coding)
- [ ] I can state the definition of an "endogenous variable" (an explanatory variable correlated with the error term) and use the two questions "who chose x, and does the common factor also affect y" to identify endogeneity in my own research
- [ ] I can state the two passing conditions for IV validity (relevance, exclusion) and which one is testable and which can only be argued
- [ ] When looking for an instrument for my own research, I first go through the five selection criteria checklist of §3.1, and I understand the trade-off that "strong relevance and exclusion pull against each other"
- [ ] I have seen the `data_provenance` and `replay` fields in the result and know which "auditability" requirement each corresponds to
- [ ] I have actually exported a table once with `sp.regtable()` (Python path: fit and export in the same script), can describe the use cases of Word/Excel/LaTeX respectively, and know that the current version's MCP `result_id` cannot be chained directly into `sp.regtable`
- [ ] I know the difference between `not_applicable` and `not_run` in `assumptions.checks` (the former carries a reason and is excluded from the denominator; the latter means "should be run but has not been run yet")

**When you get stuck**:

- Connection problems → first check status with `/mcps`, then consult the troubleshooting checklist in §2.4 of this document → ask AI (attach the `opencode mcp list` output and the error message) → help from classmates → raise your hand for the instructor
- Can't find a suitable tool → have the agent search task keywords with `search_functions`, then inspect parameters with `describe_function`
- The credibility of the result is challenged → show the `validation_status` / evidence fields and the replay code; this is your evidence chain