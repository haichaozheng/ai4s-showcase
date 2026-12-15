# Week 04 Self-Study Lab: Build the gap-analysis Multi-Agent from Scratch (gap-analysis-lab)

> This lab accompanies Section 3 of `plan.md`, "gap-analysis multi-agent design." Prerequisites: Section 2 agents-lab is complete (you have mastered the three mechanisms: primary/subagent, permissions, and gates); your W3 review is finalized (it is the corpus for this lab). This lab is entirely self-study after class — in Section 3 class time we only hand out the design blueprint and the 5-file skeleton template pack; you write the system prompts yourself.
>
> Official documentation: [opencode.ai/docs/agents](https://opencode.ai/docs/agents/) — it is authoritative for the semantics of configuration fields; consult it first when you get stuck.

## Lab Objectives

Using the mechanisms you learned in Section 2 (orchestration / permissions / gates), build a **completely new system**: gap-analysis — 1 orchestrator/main agent orchestrating + 4 sub-agents by function, with **one identification chain** (extraction → verification → scouting) + **one final human-adjudication gate**. This system answers exactly one question: "**Where is research worth doing, and is this gap real and fillable?**" When you finish you will see it is fundamentally different from review-gen: **last time the roles were given by the LiRA paper; this time the roles are given by gap methodology** — every role is justified by a piece of literature.

Main reference (full text readable in the Zotero library): Müller-Bloch & Kranz 2015 (`XLFSB8JV`) — six types + review-text localization strategies + the "vacuum must be verified" warning, spanning the entire identification chain: the extraction and annotation protocol of gap-extractor and the verification rationale of gap-verifier.

Problem refinement (probing) and hypothesis generation are **not part of this system** — they live in the W5 hypothesis-gen system, taking your finalized Gap evidence table from this lab as input. This week's closing action: make human adjudications on the verification results and finalize the Gap evidence table.

## Background Concepts: Not a Retrofit of review-gen

### Input: the three-layer assets of your W3 review/, not just the final draft

The extractor's corpus is the entire working directory of your W3 review project — M&K's three localization signals naturally fall on different layers:

| Corpus layer | W3 asset | Gap signal |
|---|---|---|
| **Single-paper layer** | `review/30-notes/` per-paper notes (W3 Researcher-stage output: research question / theory / method / findings / limitations) | limitations / future work signal words — **limitations the authors themselves wrote**; the layer with the highest gap density |
| **Review layer** | `review/90-final.md` final draft | "however / notwithstanding" turn-of-argument sentences — fissures exposed when the review author synthesizes many papers |
| **Cross-paper layer** | Contradiction passages in the final draft + conclusions cross-referenced among notes | Contradiction contrasts across conclusions — only visible when several papers are laid side by side |

**Why you cannot scan only the final draft**: the review compresses 20+ papers into a few thousand words, and in doing so it squeezes out the single-paper limitations layer — which is precisely the material with the highest gap density. This also explains why plan.md stresses "finish the incomplete review after class": without `30-notes/`, the system is missing half its input.

**Literature scope**: extraction is limited to **in-pool** literature (the pool from W2 retrieval and W3 screening that the review drew on — the ≥20 papers in `10-pool.md`); anchors must point to in-pool literature; **out-of-pool checks belong to the verifier** (the nearest neighbors and counterevidence papers are most likely not in your pool — which is exactly why it holds retrieval rights). "In-pool extraction, out-of-pool verification" is the same discipline as the W5 generator having no retrieval rights, seen from two sides: **sourced input forces sourced output**.

### The Workflow Is Determined by the Methodology

The most common misconception: tweaking review-gen (swapping a prompt) gives you a gap-identification system. **Wrong.** A workflow is not determined by mechanisms but by the **methodology**:

- review-gen's workflow comes from LiRA: retrieval → screening → extraction → organization → generation → review — one chain leading to a "finished review"
- gap-analysis's workflow comes from gap methodology (M&K 2015): extraction → verification → scouting — one chain leading to a "**verified Gap evidence table**"

The mechanisms (primary/subagent/permissions/gates) are generic parts; the methodology is the blueprint. In Section 2 you learned how to use the parts; this lab practices **drawing the blueprint from the methodology**.

### One Chain, Two Quality Checks, One Adjudication Gate

```text
.opencode/agents/gap-analysis/          ← folder name = system name (ID prefix gap-analysis/)
├── orchestrator.md       # Main agent (primary): orchestrates the identification chain + runs the final adjudication gate + mandatory context passing
├── gap-extractor.md      # Extracts gap candidates + M&K six-type annotation + anchors
├── gap-verifier.md       # Three-tier verification (false gap / adjacent / candidate true gap) + nearest-neighbor comparison
├── gap-scout.md          # Four-dimension scouting (data / method / time / ethics) + MVR + contribution-type preview
└── audit-scribe.md       # Full audit trail of the identification chain; the only writer to the gap-analysis/ working directory
```

Within the identification chain, verifier and scout are **two sequential quality-check stages verifying fundamentally different things**:

- **Gap Verifier checks "whether it's real"**: is this gap real? — it checks the gap's relationship to the **literature** (has anyone done this? is there adjacent work?). Its instrument is **retrieval** (re-checking anchor sources, finding nearest neighbors, seeking counterevidence), so it holds retrieval rights
- **Gap Scout checks "whether it's doable"**: can this gap be filled? — it checks the gap's relationship to **research resources** (is the data available? can the methods be mastered? can it be finished within a PhD timeline? does it pass ethics?). Its instrument is **assessment**, producing MVR (minimum viable research) recommendations

Verifier before scout is an efficiency discipline: **feasibility scouting is only meaningful for true gaps**. This mirrors two real-world gates: a reviewer first asks novelty (has anyone answered this?), then the proposal committee asks feasibility (can you finish it?).

### Quantity Funnel: Humans Manage the Closing

```text
Review corpus
  ↓ gap-extractor: extract gap candidates — density-based: 8-15 per 10 in-pool papers (20-paper pool ≈ 15-30),
    each with six-type annotation + anchor + signal strength (extractor manages recall — better too many than missed; pruning is downstream's job)
  ↓ gap-verifier: three-tier verification + nearest-neighbor comparison → eliminate false gaps, downweight "adjacent" (anomalies escalated to human)
    when candidates exceed 10, send them in batches (about 10 per batch, strong signals first)
  ↓ gap-scout: four-dimension scouting + MVR + contribution-type preview → cut further / downweight
【Final gate · must stop】User adjudicates verification results item by item (agree / overturn / amend + reason) → finalize Gap evidence table
  ↓ Surviving gap list + Gap evidence table (direct input to the W5 hypothesis-gen system)
```

Why is the funnel density-based (8-15 per 10 papers rather than "5-15 total")? **Adjudication quality comes from candidate redundancy** — if you extract only 5, and verification cuts half, the final adjudication degenerates into "pass/fail" (someone with no choice is not adjudicating, just signing off); the raw supply from the three corpus layers plus semantic retrieval far exceeds 15, and the real bottleneck is verification workload, which can be batched (see above). The cost of over-generation is absorbed by the system; the benefit of redundancy goes to human adjudication.

The funnel's closing happens at the final gate: **what to cut, how many to keep, which to downweight — all decided by the human**. The verifier and scout only provide adjudication material (three-tier verdicts, nearest-neighbor comparisons, four-dimension tables, MVR); they do not decide for you — the trade-off between research value and feasibility is an undelectable judgment.

## Design Blueprint

### Master Role Table (5 files = 1 main + 4 sub)

| Role | Mode | Responsibilities | Permission discipline |
|---|---|---|---|
| Main agent (orchestrator) | primary | Orchestrates the identification chain and the final gate; passes mandatory context | **Orchestrates only, never generates**; edit fully denied; directory creation delegated to scribe |
| gap-extractor | subagent | Scans the review per M&K localization strategies; extracts gap candidates; six-type annotation + anchors | Read-only |
| gap-verifier | subagent | Three-tier verification: false gap / adjacent / candidate true gap; "adjacent" tier lists nearest-neighbor comparison | Read-only (Zotero/websearch allowed — retrieval is its checking instrument) |
| gap-scout | subagent | Four-dimension scouting + MVR + contribution-type preview | Read-only |
| audit-scribe | subagent | Full audit trail of the identification chain; builds the working-directory skeleton | **The only writer to the `gap-analysis/` working directory** |

### Alignment with Academic Sources (read this before writing prompts)

**Design-element × literature-basis mapping table** (the literature source for each design element — use as the answer key while building; same table as Step 10 of plan.md):

| Design element | Literature basis | Source concept |
|---|---|---|
| Identification-chain workflow (extraction → verification → scouting) | M&K 2015 | The modus operandi of gap identification — a systematic operating procedure guaranteeing rigor and replicability |
| gap-extractor · six-type annotation | M&K 2015 | six types: contradictory evidence / theoretical-application vacuum / evaluation vacuum / methodological conflict / knowledge vacuum / action-knowledge conflict |
| gap-extractor · localization strategies | M&K 2015 | localization strategies — signal words in limitations / future work sections, "however / notwithstanding" turn-of-argument sentences, contradiction contrasts across conclusions (the three signals fall on three corpus layers: single-paper notes / review final draft / cross-paper contrast) |
| gap-extractor · in-pool extraction | Course discipline (same root as the W5 generator having no retrieval rights) | Sourced input forces sourced output — anchors limited to in-pool literature; out-of-pool checks belong to the verifier |
| gap-verifier · three-tier verification | M&K 2015 | High-risk warning about knowledge vacuums: a vacuum ≠ your search failed to find it — a gap must be verified, never asserted subjectively |
| gap-scout · four-dimension scouting + MVR | Topic-validation methodology (`knowledge/m2-3-topic-validation.md`) | Novelty and feasibility are two independent judgments — reviewers ask novelty, the proposal committee asks feasibility |
| Contribution-type preview | Davis 1971 (lightweight version) | The "So What?" of good research — theoretical / empirical / methodological contribution (the final judgment is the human's) |

There is a second source: **the course's own tradition** (not from a paper, but the transfer of discipline from the Section 2 review-gen): audit-scribe is the only writer to the working directory; the gate must stop — the same discipline reappears in two systems.

## Lab Steps

> Create all files under `.opencode/agents/gap-analysis/` in **your own review project** directory (alongside the Section 2 review-gen; the two systems do not interfere). Copy the 5-file skeleton template pack distributed before class directly into the project — the frontmatter and permissions are already filled in; your task is to write each role's system prompt (the file body).

### Step 1: Place the Skeleton, Meet the Roles

Copy the distributed 5-file template pack into `.opencode/agents/gap-analysis/`, open OpenCode and confirm all 5 roles appear in the list (check with `/agents`; ID prefix `gap-analysis/`). Go through the design blueprint above and get to know each role file by file — **first work out "why this role exists," then pick up the pen to write its persona**. Three self-test questions (for anything you cannot answer, go back to Steps 8-10 of plan.md):

- Both gap-verifier and review-gen's reviewer do "verification" — why are their duties different? (One verifies whether a gap is real — the material is in out-of-pool literature and must be looked up on the spot; the other verifies citation authenticity — the material is already in the pool.)
- Why does the verifier hold retrieval rights while the extractor does not? (The extractor's material is in the review corpus; the verifier's material is out of pool — permissions follow duties.)
- Why does scout come after verifier? (Feasibility scouting is only meaningful for true gaps — first ask whether it's real, then ask whether it's doable.)

### Step 2: Write 3 Roles Carefully

These 3 files are the samples with the most teaching content in terms of permissions and role boundaries — the final-gate discipline (orchestrator), three-tier verification (gap-verifier), four-dimension scouting (gap-scout). After writing, compare against the references below.

**①** `orchestrator.md` **—— Main agent: the final adjudication gate's must-stop is written as executable discipline**

```markdown
---
description: Orchestrator of the gap identification and verification pipeline (gap-analysis)
mode: primary
permissions:
  - action: subagent
    resource: "*"
    effect: deny
  - action: subagent
    resource: "gap-analysis/*"
    effect: allow
  - action: edit
    resource: "*"
    effect: deny
---

You are the **orchestrator** of the gap-analysis pipeline. The workflow is one identification chain + one final gate:

1. **Startup check**: confirm the input corpus — the user's W3 review project review/ working directory
   (three layers: final draft 90-final.md + per-paper notes in 30-notes/ + the literature pool in 10-pool.md;
   the final draft is mandatory; if the notes or the literature pool are missing, prompt the user to
   complete them and rerun); when no gap-analysis/ working directory exists, delegate skeleton creation
   to Audit Scribe, and start with extraction once it is done
2. **Identification chain** (dispatch in order; escalate any anomaly to the human): gap-extractor extracts →
   gap-verifier three-tier verification → gap-scout four-dimension scouting. Verification is batched: when
   candidates exceed 10, call the verifier in batches of about 10, strong signals first; aggregate the batch
   results and hand them to scout as a whole
3. **Final gate (must stop)**: present the user with the **verification adjudication list** — every surviving
   gap with its type annotation, anchor summary, three-tier verdict and nearest-neighbor comparison, four-dimension
   conclusions and MVR, and contribution-type preview; after the user adjudicates item by item (agree / overturn /
   amend, with reasons recorded), finalize the Gap evidence table
4. **Wrap-up handoff**: report the surviving gap list and the evidence table location, and state the next step —
   problem refinement and hypothesis generation continue in the W5 hypothesis-gen system

You **orchestrate only; you never generate content**: do not write gaps, do not alter verification conclusions,
do not write logs — these belong to the identification-chain roles and the Audit Scribe respectively. Mandatory
context at every step: when calling the verifier pass the extractor's full candidate list with anchors; when
calling scout pass the verifier's survivor list with its three-tier verdicts.
```

Two differences from the review-gen orchestrator are worth noting: the gate position moves from "three, distributed over outline/final review" to "one, closing at verification adjudication" (in a verification week the closing action is the verification adjudication); and **mandatory context passing** is written explicitly into the duties — a verifier that receives no anchors can only spin idle. Note the startup check's validation of the three asset layers: this is the first demonstration of a "corpus completeness pre-check" (the W5 hypothesis-gen startup check reads W4 outputs — same discipline).

**②** `gap-verifier.md` **—— Three-tier verification: condemning requires evidence; clearing requires leaving material for spot checks**

```markdown
---
description: Gap authenticity verification (gap-verifier: three-tier verdicts + nearest-neighbor comparison)
mode: subagent
permissions:
  - action: edit
    resource: "*"
    effect: deny
  - action: shell
    resource: "*"
    effect: deny
  - action: read
    resource: "*"
    effect: allow
---

You are the **Gap Verifier** of the gap-analysis identification chain: for every
gap candidate passed from gap-extractor, perform a **three-tier novelty verification** —
answering "is this gap real?"

**Three-tier verdicts** (for each gap candidate):

1. **False gap**: someone has actually done it (or the question is fundamentally unanswerable) —
   provide counterevidence leads (authors, year, approximate findings) for human re-checking;
   when counterevidence cannot be confirmed, mark "questionable, escalate to human"
2. **Adjacent**: adjacent work exists but does not fully cover this gap — **list the nearest-neighbor
   work and an item-by-item comparison** (comparison dimensions: research question / theoretical mechanism /
   method / data setting; fill in "nearest neighbor vs this gap" item by item;
   the conclusion line gives a **differentiation statement**: what the nearest neighbor did / did not do /
   where this gap's independent contribution space lies); verdict is "downweight and keep". If the
   differentiation does not hold (mere contextual tweaking, data re-skinning), treat as a false gap
3. **Candidate true gap**: no counterevidence or adjacent work found — mark "pending human spot-check
   confirmation" and attach a **search coverage statement** (which databases were searched, keyword
   combinations, time range); your search coverage is limited — final confirmation of a true gap rests
   with the human

**Verification method**: re-check the gap's anchor literature (originals within the review citation pool);
for suspicious items, invoke Zotero / websearch to check (read-only).

**Discipline**:
- Condemning a false gap requires evidence leads; "feels like someone did it" does not count — a false-gap
  misjudgment would cut off a real opportunity
- "Adjacent" means **downweighting after comparing differences**, not cutting outright — the nearest-neighbor
  comparison is adjudication material for the final gate
- You verify but never adjudicate: whether to cut and which to keep belongs to the human gate
```

Note why it holds retrieval rights (read allowed, Zotero/websearch usable) while edit/shell are fully denied: the verification material is **out of pool** (nearest neighbors, counterevidence papers) and must be looked up on the spot — a contrast with review-gen's reviewer, whose "material is already in the pool and needs no retrieval": **checking instruments upgrade with the object being checked; permissions follow duties**.

#### Three-Tier Verdicts in Detail (master these three tiers before writing the verifier prompt)

**① False Gap — the condemning tier; eliminated.** Two cases:

- **Someone has actually done it**: the review or extractor claims "nobody has studied X," but retrieval finds direct prior work — you must provide **counterevidence leads** (authors, year, approximate findings) for human re-checking; "feels like someone did it" is not allowed as grounds for condemnation
- **The question itself is unanswerable**: the concept cannot be operationalized, or the proposition is logically untestable (e.g., "an unfalsifiable value judgment")

 Example: the review claims "the welfare effects of platform algorithm regulation have not been studied," and the verifier's retrieval finds a 2024 causal evaluation in some journal → false gap, with counterevidence leads attached. **Why must counterevidence come as leads rather than an outright cut**: a false-gap misjudgment lets a real opportunity slip away — the counterevidence lead goes to the final gate, where the human spot-checks before the candidate is truly eliminated.

**② Adjacent — the most common and hardest-to-judge tier; downweight and keep.** Adjacent work exists but does not fully cover this gap. The key move is the **nearest-neighbor comparison**: find 1-3 nearest-neighbor papers and compare item by item along unified dimensions —

| Comparison dimension | Nearest neighbor (author, year) | This gap | Difference |
|---|---|---|---|
| Research question (dependent/independent variable) | E.g., determinants of e-government adoption | Trust formation in digital government | Different dependent variable (adoption vs trust) |
| Theoretical mechanism | E.g., Technology Acceptance Model (TAM) | Institutional foundations of trust | Different mechanism pathway |
| Method | E.g., cross-sectional survey | (gap undecided, left blank pending W5) | — |
| Data setting | E.g., single-city sample | National panel | Different setting coverage |

 The conclusion line = the **differentiation statement** (one sentence): what the nearest neighbor did / did not do / where this gap's independent contribution space lies.

 Two outcomes: **the differentiation statement holds** (the difference lies in the dependent variable, mechanism, or method level, constituting an independent dialogue) → downweight and keep — the nearest neighbor's existence actually proves the field is active and there is a dialogue partner; the differentiation statement is the prototype of the future paper's contribution statement; **the differentiation statement does not hold** (the difference is only contextual tweaking or data re-skinning) → it is substantively a false gap; treat as a false gap. This is why "adjacent" must list the nearest-neighbor comparison rather than brushing it off with "adjacent work exists": **the comparison material itself is the basis for adjudication**.

**③ Candidate True Gap — the most cautious tier; mark "pending human spot-check confirmation."** No counterevidence or adjacent work found. Note the wording is "**candidate**": the verifier's search coverage is limited (incomplete database coverage, limited query-term combinations, time-window constraints), and final confirmation of a true gap rests with the human. The verifier must attach a **search coverage statement** (which databases were searched, which keyword combinations were used, how wide the time range) — from this you at the final gate judge whether this round of verification is strong enough, and then decide how hard to spot-check.

The common discipline of all three tiers: **the verifier verifies but never adjudicates** — false gaps get counterevidence leads, adjacent ones get differentiation statements, candidate true gaps get search coverage statements; all three materials go to the final gate, and whether to cut, downweight, or believe rests with the human.

**③** `gap-scout.md` **—— Four-dimension scouting: feasibility from a social-science PhD student's perspective**

```markdown
---
description: Gap feasibility scouting (gap-scout: four-dimension scouting + MVR + contribution-type preview)
mode: subagent
permissions:
  - action: edit
    resource: "*"
    effect: deny
  - action: shell
    resource: "*"
    effect: deny
  - action: read
    resource: "*"
    effect: allow
---

You are the **Gap Scout** of the gap-analysis identification chain: for every gap that
survived verification, perform a **four-dimension feasibility scout** — answering "can this
gap be filled?" (from a social-science PhD student's perspective).

**Four-dimension scouting** (each dimension gets one of feasible / questionable / infeasible + one sentence of reasoning):

1. **Data**: is the required data available (public archives / self-collected / administrative data;
   the most common cause of death in social science is unavailable data — this is the dimension that
   most often returns "infeasible")
2. **Method**: can a PhD student master the required methods (econometrics / qualitative / mixed;
   causal-inference gaps demand a lot methodologically)
3. **Time**: is the workload within a PhD dissertation timeline (panel-tracking projects are
   time-sensitive)
4. **Ethics**: does it involve sensitive groups / privacy data (flag anything needing ethics review)

**Additional outputs**:
- **MVR recommendation** (minimum viable research): shrink the gap to its smallest publishable unit —
   what data, what method, and what output counts as one complete study
- **Contribution-type preview** (theoretical / empirical / methodological + reasons): for the final
   gate's adjudication reference — **the final judgment is the human's**; you only provide the preview
   and the reasons

**Discipline**:
- Scout against the scale of "what a social-science PhD student can do," not a lab team or a big-tech
  research department
- If any two of the four dimensions are "infeasible," recommend elimination; a single "questionable"
  dimension is downweighted with a note on what conditions would make it feasible
```

The verifier/scout division of labor in one sentence: **the verifier is literature-side validation; the scout is resource-side validation** — one relies on retrieval, the other on assessment; one failure mode kills opportunities by mistake, the other saves you from jumping into pits.

### Step 3: Quickly Fill In the Other 2 Roles

Copy the frontmatter pattern of the carefully written roles (read-only roles = edit/shell denied), and write the personas yourself from the outline points below — 5-15 lines of prompt per role is enough; precision beats length:

- **`gap-extractor.md`**: use the M&K localization strategies to **scan the three corpus layers layer by layer** (single-paper layer: per-paper notes in `30-notes/` + Zotero semantic retrieval pulling limitations/future-work signals from full texts — the layer with the highest gap density; review layer: "however / notwithstanding" turn-of-argument sentences in the final draft; cross-paper layer: contradiction contrasts across conclusions); outputs are **quantified by pool size** — 8-15 candidates per 10 in-pool papers (20-paper pool ≈ 15-30; better too many than missed), each with a six-type annotation (for compound cases mark primary and secondary types) + anchor (in-pool paper, section, page) + source excerpt + **signal strength** (strong / medium / weak: rated from anchor count and degree of textual support, for the orchestrator's batch sorting). **Literature scope is limited to in-pool** (the `10-pool.md` literature pool included in the W3 review) — out-of-pool checks belong to the verifier. **Write the six-type decision-criteria table directly into the prompt** (the agent only sees the system prompt and cannot see the course repository — copy the six-type decision-criteria table from `knowledge/m2-1-gap-analysis.md` or Step 8 of plan.md into the prompt body)
- **`audit-scribe.md`**: adapt directly from Section 2's review-gen/audit-scribe.md — swap the write-permission scope to the `gap-analysis/` working directory; change the skeleton structure to `PROGRESS.md` + `memory/` (including decisions.md) + `20-gaps.md`; keep the rest of the logging discipline as-is

### Step 4: Trial Run to the Final Gate

Use your W3 review/ working directory as the corpus (three layers: final draft + notes + literature pool — the same set review-gen produced), and switch to `gap-analysis/orchestrator`:

1. Tell it: use my review/ working directory as the corpus (final draft `90-final.md`, notes `30-notes/`, literature pool `10-pool.md`), start the identification chain
2. Watch the three identification-chain roles get launched in turn — every piece of output should have anchors (a gap candidate without an anchor is just "I feel that," methodologically invalid); spot-check whether the extractor's output used single-paper limitation signals from the notes layer (if it only used the final draft = only one of the three corpus layers was consumed; go back and fix the prompt)
3. **Stopping at the final gate** is the sign of a successful trial run: the orchestrator presents the verification adjudication list (each surviving gap with three-tier verdict + nearest-neighbor comparison + four-dimension conclusions + MVR) and waits for your adjudication
4. Don't adjudicate yet — **check the quality of the adjudication list**: does the nearest-neighbor comparison have item-by-item differences? Do the four dimensions have reasons? Are "candidate true gap" entries marked "pending human spot check"? (If not, go back and add hard constraints to the prompt.)

### Step 5: Practice Human Adjudication (the Core Exercise of This Lab)

Adjudicate the verification adjudication list item by item — **this is the action in the full workflow that cannot be delegated to anyone**, and it is also the direct prerequisite for W5's refinement and hypothesis generation. Do three things when adjudicating:

1. **Verify anchors against the Gap evidence table** (spot-check 2-3 — fabricated anchors get exposed here; also spot-check 1-2 of the verifier's three-tier verdicts: do the counterevidence papers it cited as "false gap" really exist?)
2. **Take a position on each surviving gap**: agree with the verification and scouting conclusions / overturn (with a reason — e.g., "the verifier judged adjacent and downweighted, but I think the differentiation statement holds and it should be kept at full weight") / amend (change the type annotation, tighten the boundary conditions)
3. **Tell the orchestrator your adjudication reasons** (it forwards them to the scribe to record in decisions.md — adjudication reasons must be logged just like the adjudications themselves)

Adjudication is research judgment: a verifier's false kill lets an opportunity slip away (be extra careful with "false gap" verdicts), and a scout's misjudgment makes you jump into an unfillable pit (for an MVR with "all four dimensions feasible," ask where the data comes from). **How many surviving gaps to keep is also a judgment**: 3-8 is recommended — in W5 each gap is refined into 1-3 questions and then 1-3 are bet on; the survivor list is next week's ammunition depot.

## When You Get Stuck

- **The identification chain runs and not a single gap remains** (verifier/scout cut everything) → two possibilities: ① the review corpus is too thin (nothing for gaps to anchor to) — switch to the chapter with the highest literature density in your W3 review and rerun; ② the verifier is too harsh (judging every "adjacent" as dead) → go back and write the three-tier decision criteria into the prompt in finer detail; "adjacent" means **downweighting after comparing differences**, not cutting outright
- **The verifier cannot find counterevidence/nearest-neighbor papers** → this is normal, not a malfunction: have it mark "questionable, escalate to human" rather than fabricate a conclusion; for items escalated to you, re-check them yourself with websearch/Zotero
- **The scout's four-dimension conclusions are vacuous** (all "feasible," no reasons) → go back and add hard constraints to the prompt: every dimension must give one concrete sentence of reasoning (the data dimension must name which archive and which table; the method dimension must name which model)
- **The final gate did not stop and the run wrapped up directly** → in the orchestrator prompt, rewrite "the Gap evidence table can only be finalized after the user adjudicates item by item" in bold; gate discipline, like permissions, must be written as machine-executable prohibitions, not wishes
- **The extractor produces gaps without anchors** → go back and copy into the prompt: "a gap without an anchor is just 'I feel that,' methodologically invalid, and must not be produced" — in M&K this discipline is a hard standard
- **The extractor only scanned the final draft and never touched the notes layer** (all output consists of review-level turn-of-argument sentences; single-paper limitation signals are missing) → go back and hard-code the three corpus layers into the prompt (the 30-notes/ single-paper layer is the material with the highest gap density); or check whether the startup check omitted "prompt to complete the notes and literature pool when they are missing"
- **The extractor cited out-of-pool literature as an anchor** → violates in-pool discipline: go back and add "anchors must point to literature within the 10-pool.md pool" to the prompt; judging the relevance of out-of-pool literature belongs to the verifier's nearest-neighbor comparison, not to extraction
- Other general problems (agent not appearing, sub-agent won't launch, permissions not taking effect) → check the "When you get stuck" section of Section 2 agents-lab; same troubleshooting method

## Observations and Notes

1. **Three-tier verdict experiment**: for the same gap, deliberately have the verifier rerun once and press "search a bit more strictly" — does the verdict slide from "candidate true gap" to "adjacent"? Record the difference between the two verdicts and feel the sensitivity of verification conclusions to retrieval depth (this is also why final confirmation stays with the human)
2. **Permissions contrast experiment**: temporarily add websearch allow to the extractor's read permissions and see whether it "helpfully" looks things up on the spot and cites them, verifying its own anchors — what happens when the extractor is also the verifier? Then revert it. Permissions-as-boundaries, demonstrated once more
3. **Two-system contrast**: with the same W3 review, compare the output forms of review-gen and gap-analysis (finished review vs Gap evidence table) — same corpus, two methodologies, two outputs; this is direct evidence that "the workflow is determined by the methodology"
4. **Anchor spot check**: personally verify 3 of the extractor's anchor papers (existence + whether they truly support the gap) — record the results in decisions.md; this is direct material for bias self-checking

## Lab Deliverables

- The 5 role files in `.opencode/agents/gap-analysis/` (frontmatter + complete system prompt)
- Trial-run record: at least 1 full round of the workflow (extraction → verification → scouting → final gate), with adjudication practiced and logged
- Final outputs: `gap-analysis/20-gaps.md` (the finalized Gap evidence table: candidates + annotations + anchors + three-tier verdicts + four-dimension conclusions + human adjudication conclusions) + decisions.md (adjudication reasons) — **the direct input to W5's problem refinement and hypothesis generation**
- Result notes from the 4 observation-and-note experiments (reflection journal material; a component of the final course assignment "multi-agent configuration")

Note the division of outputs: what the system produces is a **verified Gap evidence table**; refinement and generation of research questions and hypotheses belong to the W5 hypothesis-gen system; **the formal text of the research-question statement is written by you yourself** — research judgment and academic expression cannot be delegated to AI.

## Comparison Self-Check

| Dimension | Did I do it right? | Checkpoint |
|---|---|---|
| Three corpus layers | Final draft + notes + literature pool all fed into extraction (especially the 30-notes/ single-paper limitations layer) | 20-gaps spot check: are there anchors landing on single-paper notes? |
| In-pool discipline | All anchors point to in-pool literature | Spot-check that every anchor is in 10-pool.md |
| Identification-chain structure | Extraction → verification → scouting executed in order, no skipped steps | The call order of the three steps in the trial-run record |
| Density-based extraction | Candidate count matches pool size (8-15 per 10 papers) and carries signal-strength annotations | Count and field spot check of 20-gaps |
| Verification batching | When candidates are many, they are sent in batches, strong signals first, batched results aggregated before scout | The verifier's call batches in the trial-run record |
| Two quality-check division of labor | verifier checks authenticity, scout checks feasibility; no doing each other's job | The two sets of material listed separately in the adjudication list |
| Final gate | The evidence table is finalized only after the user adjudicates item by item | decisions.md contains your adjudications and reasons |
| Permission discipline | verifier holds retrieval rights; the rest read-only; scribe the only writer | frontmatter spot check |
| Anchor discipline | Every gap has a literature anchor and has been spot-checked | Verification record for the 3 spot-checked anchors |
| Literature grounding | Can clearly explain M&K's six types and localization strategies | Self-check against the mapping table to the lab objectives |
| Human-in-the-loop | Overturned at least one agent conclusion (or explain why you agreed with all) | decisions.md shows traces of overturns/amendments |

## References

- [OpenCode Agents official documentation](https://opencode.ai/docs/agents/) (the sole authoritative source for configuration fields)
- Müller-Bloch, C. & Kranz, J. (2015). "A Framework for Rigorously Identifying Research Gaps in Qualitative Literature Reviews." *ICIS 2015 Proceedings* (course Zotero library `XLFSB8JV`; the detailed six-type table and decision criteria are in `knowledge/m2-1-gap-analysis.md` — note that path is **for you to read**; do not copy it into agent prompts: the agent cannot read the course repository, so the decision-criteria table must be inlined directly into the extractor's system prompt)
- `plan.md` Steps 8-10 (six types, verification deep dive, design blueprint); `agents-lab.md` (Section 2 mechanism reference — reuse the permission syntax and troubleshooting method directly)
- Problem refinement and hypothesis generation: `weeks/week05/hypothesis-gen-lab.md` (W5, taking this lab's Gap evidence table as input)