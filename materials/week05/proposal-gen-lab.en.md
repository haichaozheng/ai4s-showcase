# Week 05 Take-home Lab: Observe and Use the proposal-gen Multi-Agent System to Produce Your Personal Project Research Proposal (a key component of proposal-gen-lab)

> This lab complements Section 1 of `plan.md`, "From research questions to hypothesis candidates." Prerequisite: the W4 gap-analysis system is complete (you have a **finalized Gap Evidence Table** — `gap-analysis/20-gaps.md` and the surviving-gap list, which is the input to this lab).
>
> **This lab does not build from scratch.** The instructor reference implementation is complete and has been through one full end-to-end test run (formal run on 2026-12-08: select main gap → condense to 4 questions → generation chain of 2 rounds, 19 hypotheses, 39 debate matchups → Gate ② adjudication → overview wrap-up review). Your task has three parts:
>
> 1. **Understand the design architecture and logic** — what each sub-agent is and why it is designed this way (the first half of this document is written for exactly this);
> 2. **Install it, run it, observe, and use it** — use the distributed system directly; if you are dissatisfied during use you may modify it yourself (see "Self-modification guide" for how);
> 3. **Use it to produce the research proposal for your personal project** — this is the real deliverable of the lab.
>
> In class we wrote the prober and generator roles in detail so you could experience "how mechanisms become prompts"; after class you do not build the remaining 7 one by one — the complete system is distributed directly.
>
> Official documentation: [opencode.ai/v2/docs/agents](https://opencode.ai/v2/docs/agents/) — it is authoritative on configuration-field semantics; consult it first when stuck.

## Lab Objectives

Use this week's second new system: proposal-gen — 1 orchestrator (main agent) + 8 sub-agents. The pipeline is "**select main gap → condense → select question, define goal → generation chain (multi-round tournament) → filter hypotheses → overview**" + **three mandatory-stop gates** (select main gap, select question and define goal, filter hypotheses). This is the third multi-agent system you encounter (review-gen → gap-analysis → proposal-gen); you built the first two yourself and their mechanics are familiar — **this week's increments are in two places: first, the methodology (S&A's ways of constructing a question directly determine the derivation path of hypotheses), and second, a hands-on reproduction of the Co-Scientist tournament loop** (the paper read closely in W1; this system implements its core contribution).

**The focus of this lab is not building but using**: the human adjudication at the three gates is the part of the pipeline where "humans cannot delegate," and it is your training ground for research judgment. The system's final output (the 60-overview research overview) + the research question statement you write yourself are the core material for your personal project research proposal, and the direct input to W6 research implementation.

Two primary references (both fully readable in the course Zotero library):

| Reference | What it provides | Where it lands in the system |
|---|---|---|
| Sandberg & Alvesson 2011 (`4DD2EEAK`) | gap-spotting vs problematization (not mutually exclusive); the way a question is constructed determines theoretical potential | prober's two condensation modes; generator's two derivation paths |
| Co-Scientist 2026 (`BJ2VPBL2`) | Generation / Reflection / Ranking (+Proximity) / Evolution / Meta-review / research goal entry / expert-in-the-loop | 6 of the 8 sub-agent roles map directly onto paper agents; goal card; three-tier gates |

**Mapping from the paper's 6 agents to the course's 8 sub-agents** (read the paper against the system; every item lines up):

```text
Generation      → generator (+ retrieval-discipline adaptation: [retrieval-added] tagging scheme)
Reflection      → reflection (three-dimension review: novelty/correctness/quality)
Ranking         → ranker (Elo tournament: debate adjudication + scoring + cross-round continuation)
Proximity       → folded into ranker (near-duplicate detection)
Evolution       → evolution (generate-only, never modify — copied as-is)
Meta-review     → meta-review (between-round feedback) + overview (end-of-run synthesis, split out)
(course addition) → prober (S&A graft; no such role in the paper — the course's answer to "where does the goal come from")
                 + audit-scribe (the audit-trail tradition of the course's three systems)
```

We reproduce what the paper has (W1 close reading → W5 implementation); the two things the paper lacks are the course's methodological contributions: **where questions come from (prober) and how the process leaves an audit trail (audit-scribe)**.

The full S&A arc spans exactly two stages of this system: **questioning an existing assumption and condensing it into an open question** (prober) → **developing an alternative assumption and deducing mechanisms from it** (generator). Last week you verified "where the gaps are"; this week you answer "what to ask, and what the answer might be."

## Background Concepts: The Three-Tier Gates and the Tournament Loop

```text
.opencode/agents/proposal-gen/       ← folder name = system name (ID prefix proposal-gen/)
├── orchestrator.md     # Main agent (primary): eight-step orchestration + three mandatory-stop gates + round management + custom goal entry (anchoring procedure)
├── prober.md           # Two-tier condensation: main gap → 2-5 open questions
├── generator.md        # Generates toward the goal card: for each question, first build a knowledge base (exploratory retrieval → background summary + terminology/concept table), then generate 3-5 hypotheses (three-piece set + counter-side critique + debate response + intermediate-hypothesis step-skipping; self-contained wording + spell out acronyms); round-2 research expansion (targeted exploration + incremental tagging); retrieval grounding tagged [retrieval-added] (full bibliographic record required)
├── reflection.md       # Independent review: novelty/correctness/quality three dimensions + five veto rules + deep verification; holds retrieval rights (read-only); verification table includes bibliographic fields
├── ranker.md           # Near-duplicate detection + Elo tournament (debate adjudication + scoring + cross-round continuation) + within-group ranking (Ranking+Proximity duties)
├── evolution.md        # Generates improved new hypotheses for the top-ranked ones (generates new only, never modifies old)
├── meta-review.md      # End-of-round synthesis review mode → meta-critique, injected into the next round
├── overview.md         # After Gate ② finalization, a synthesized research overview (incl. research-method choices, technical route and implementation steps + glossary + four-tier reference table)
└── audit-scribe.md     # Full-process audit trail; the only writer in the proposal/ working directory (incl. glossary/bibliography/Path-B trail)
```

### Pipeline and Quantity Structure: Funnel in the First Half, Tournament in the Second

```text
W4 finalized Gap Evidence Table + surviving-gap list (3-8 gaps)
  ↓ orchestrator presents two entry modes: A pick from the surviving list / B user brings own goal (free text)
[Gate ⓪ · mandatory stop] Path A: user picks 1 main gap (the one they most want to work on; three-question justification logged, unselected ones go into the research agenda backlog)
               Path B: anchoring procedure — match the goal against surviving gaps one by one → present fitting candidates → user confirmation counts as selection
                       (when nothing fits: orchestrator runs a pre-check retrieval → creates a temporary gap entry, marked "not W4-scouted", feasibility marked "unscouted")
  ↓ prober: for the main gap, 2-5 open questions total across both tiers (each with anchor / boundary / tier / challenged assumption / feasibility / contribution-type prediction)
[Gate ① · mandatory stop] Select question, define goal: pick 1-3 questions (condition boundaries may be edited) + add/change constraints and preferences (pre-filled from the W4 four-dimensional scout)
  → orchestrator assembles the goal card (question + boundaries / constraints and preferences / background-material pointers / output preferences), writes 40-questions.md
  ; if the whole package is unsatisfactory → go back to Gate ⓪ and switch main gap
  ↓ generation chain, round 1 (no stop between rounds; default 2 rounds, cap 3)
     generator (generates toward the goal card; knowledge base = background summary + terminology/concept table; retrieval-grounded, [retrieval-added] tagging + full bibliography)
       → reflection (novelty/correctness/quality + five vetoes + deep verification + observational explanatory power + verification of [retrieval-added] (incl. bibliographic fields))
       → ranker (near-duplicate flagging + Elo tournament: paired debate adjudication + scoring, new hypotheses enter the pool at 1200, cross-round continuation)
       → evolution (generates improved new hypotheses for the top-ranked, competing on the same stage)
       → meta-review (end-of-round synthesis: recurring patterns → meta-critique + improvement instructions for the next round)
  ↓ generation chain, round 2 (generator reruns carrying the critique → reflection → ranker; evolved and newly generated hypotheses compete on the same stage)
[Gate ② · mandatory stop] user freely adjudicates how many to keep: present the ranked list with a plain-language column (colloquial + terminology per the global glossary); default 1-2 per question; keeping 0 (rejecting all) is legal (triggers a fallback); ties of 3+ are allowed (cost is flagged)
  ↓ overview: synthesize final hypotheses + reviews + adjudications → research-overview candidate (incl. glossary + four-tier reference table) → present for user review (may be rerun)
  ↓ scribe writes 60-overview.md, wraps up
```

**Why one main gap**: one paper solves one main gap — a basic discipline of social-science topic selection. You do not need multiple gaps as a safety net: question-level branching is supplied by prober (both tiers each produce their own question forms), and the fan-out width is set at Gate ①. Unselected surviving gaps are not "losers" — they are your **research agenda backlog**: record one line in decisions.md ("gaps 3 and 5 go onto the follow-up research agenda"); they are raw material for the next paper. Compound gaps are anchored by their primary type.

**Rounds = the compute knob**: Co-Scientist's main finding is that quality improves with test-time compute (Fig. 2a) — the course simplifies this into round count: default 2 rounds, cap 3, with verbal intervention allowed ("run only 1 round" / "run 1 more round"). The round-2 generator reruns carrying the meta-review's critique — this is a hands-on reproduction of the paper's self-improvement loop. **Note**: the paper's Elo quality gains are self-evaluated, not ground truth (the paper itself states "auto-evaluated and not based on independent ground truth") — so the human adjudication at Gate ② is **the only independent evaluation** in this system. It is not a teaching ritual; it is the quality backstop.

### Question vs Statement Discipline: This System's Interface Line

**prober produces questions; generator produces statements**. What prober hands over at Gate ① must be questions of the form "How does X, under conditions Z? Why?"; only after generator takes over is it allowed to write statements like "We hypothesize that X causes Y through M." This discipline guards against the most common drift: the AI unable to resist "giving answers" during the "looking for questions" phase.

**Open questions ≠ directional questions**. "Does session isolation reduce common-method bias in silicon-sample surveys?" is a question in form, but "reduce" pre-bakes a direction — it is a prediction dressed as a question, which collapses the hypothesis fan-out into "reduce / not reduce" with no room for mechanism competition. Directions are chosen by hypotheses (what Gate ② filters); the question only opens up the mechanism space. QC mantra: **if a question contains "whether/whether-able/could X improve/reduce Y," treat it as answer-leaning**.

Contrasting examples:

- ❌ "Does session isolation reduce common-method bias in silicon-sample surveys?"
- ✅ "How does session isolation affect common-method bias in silicon-sample surveys? What are the mechanisms?"

### What a Research Hypothesis Is (generator's definition; also your QC standard)

A research hypothesis is a **falsifiable assertion about the relationship between two or more operationalizable concepts**, containing a mechanism deduction chain and distinguishable predictions. Seven acceptance criteria: states a relationship as a declarative sentence / has direction and mechanism / is falsifiable / has provenance / predictions are distinguishable / boundary conditions are explicit / **self-contained wording** (readable without context; spell out acronyms on first use, e.g. "DK (Don't Know, the 'no answer' response option)"). Anti-forms (any occurrence means the whole item is redone): directional questions, literature-review sentences, meta-comments, bare correlation assertions, unbounded generalizations, unfalsifiable propositions, research-plan sentences, bare acronyms, over-compressed mechanism keywords — see the counter-example list in generator.md.

### Terminology/Concept Table and Four-Tier Reference Table: Two "Shared Assets" Running Through the Whole Chain

The two most common readability defects in system output (exposed and fixed in the instructor reference implementation after one full test run):

1. **Undefined terminology** — acronyms/jargon like "DK," "SDR," "collapse" run naked in hypotheses; the user at Gate ② cannot understand the hypothesis substance and can only pick by Elo score. Fix: generator maintains a **global terminology/concept table** during the knowledge-base phase (each entry = term + full name / one-sentence explanation / **one concrete example**), delivered alongside the hypothesis list; all later stages — reflection / ranker / Gate ② presentation / overview — reuse this same table. Single authoritative source; no sub-agent may invent its own synonymous terminology. Example format: "**Collapse (collapse, opinion-distribution collapse)**: the model puts all probability mass on one option — example: asked 'Do you support raising taxes?', 99% of simulated respondents answer 'support,' whereas the human response distribution is spread out."
2. **Unrecoverable citations** — references verified during the pipeline (reflection checked each one for authenticity) live only in the sub-agents' sessions; the final overview ends up with scattered arXiv IDs, and the user has to fish the citations out again for the proposal. Fix: generator attaches a **full bibliographic record** to every citation (author/year/title/venue or arXiv ID; the bibliography column of the retrieval audit-trail table is mandatory); the reflection verification table includes bibliographic fields; the overview must append a **four-tier reference table** — Table A: in-text citations (✅ verified, with "supports / partially supports" notes) / Table B: exploratory citations (⚠️ misread / imprecise attribution / downgraded, with usage restrictions noted) / Table C: pending-grounding list (to be filled in Phase 0; not disguised as grounded) / Table D: not used (❌ unverifiable, recorded for audit). **The verification-status tiers are an audit asset unique to this system** — an advisor can tell at a glance which references are reliable and which need work. An overview missing the reference table counts as an invalid deliverable.

### A New Form of Permission Symmetry: Grounded Retrieval at Generation Time, Authenticity Verification at Review Time

The original design, "generator has no retrieval rights," has been upgraded: Co-Scientist's Generation agent uses literature exploration through web search as one of its generation strategies (in the paper's ablation, "retrieval drops novelty misjudgment from 6.14→2.38" is evidence that **Reflection** holds retrieval, not the generation side). The course keeps retrieval but adds discipline — **generator's retrieval grounding must be tagged** `[retrieval-added]`**, and reflection verifies each one's authenticity**; prober's material is **sealed** (websearch denied; uses only the incoming gap evidence); ranker/evolution/meta-review/overview are read-only. On top of that, nobody writes files — the only write entry point is audit-scribe.

## Design Blueprint

### Role Table (9 files = 1 main + 8 sub)

| Role                   | Mode       | Duties                                                                    | Permission discipline                                                     |
| -------------------- | -------- | --------------------------------------------------------------------- | -------------------------------------------------------- |
| Main agent (orchestrator) | primary  | Eight-step orchestration; manages the three mandatory-stop gates (incl. the Path-B anchoring procedure); assembles the goal card and required context; round management; Gate ② presentation with plain-language gloss                                     | **Orchestrates only, never generates**; edit fully denied, directory creation delegated to scribe; subagent whitelist limited to this system's 8 |
| prober               | subagent | Two-tier condensation, 2-5 questions total on the main gap; **output must be open questions**                                     | Read-only, **websearch denied** (material sealed)                              |
| generator            | subagent | Generates toward the goal card, 3-5 hypotheses per question (knowledge base in two phases → background summary + **global terminology/concept table**; three-piece set + counter-side critique + debate response + seven acceptance criteria (incl. self-contained wording); intermediate-hypothesis step-skipping; round-2 research expansion); citations carry full bibliographic records | **websearch allowed** (grounding only: newly retrieved citations tagged [retrieval-added] + full bibliography, ≤3 per hypothesis)          |
| reflection           | subagent | novelty/correctness/quality three-dimension review + five veto rules + deep verification + observational explanatory power + verification of [retrieval-added] (verification table includes bibliographic fields; wording issues deduct points but do not veto)   | **Holds retrieval rights (read-only)**, edit denied                                   |
| ranker               | subagent | Near-duplicate detection + **Elo tournament** (paired debate adjudication + scoring: start 1200, K=32, Swiss rounds 2-3, cross-round continuation) + within-group ranking      | Read-only; ranks but never modifies; every matchup shows its calculation; output carries the "Elo is self-evaluated, not ground truth" warning                        |
| evolution            | subagent | Generates improved new hypotheses for the top-ranked (**generates new only, never modifies old**; self-contained wording; terminology enters the global table first)                                          | No retrieval (grounding gaps marked "pending grounding" and passed to reflection); tagged "evolved from Hx.y"                  |
| meta-review          | subagent | End-of-round synthesis review mode → meta-critique injected into the next round (wording issues recurring across items go into the pattern list); **only marks "pending grounding," never writes citations**                         | Read-only                                                       |
| overview             | subagent | After Gate ② finalization, synthesized research overview (incl. research-method choices, technical route and implementation steps + glossary + **mandatory four-tier reference table**)                                       | Read-only; synthesizes only, no new retrieval (the reference table is an assembly)                                               |
| audit-scribe         | subagent | Full-process audit trail; builds the working-directory skeleton (incl. glossary / bibliography column / Path-B trail structure)                                                          | **The only writer of the** `proposal/` **working directory**                             |

### Alignment with the Three Academic Sources (the key to the design logic)

Each source supplies one layer: **S&A 2011 supplies question construction (prober and the two derivation paths); Co-Scientist 2026 supplies the generation engine (the six generation-chain roles and their loop); the course tradition supplies audit-trail and human-adjudication discipline (audit-scribe and the gates)**.

**Sources one and two: design element × literature justification mapping table** (the literature source for each design element — for understanding the design; same table as plan.md Section 1):

| Design element | Literature justification | Original concept |
|---|---|---|
| prober · two-tier condensation | S&A 2011 | gap-spotting (confusion / neglect / application spotting) vs problematization; the paper explicitly says the two are not mutually exclusive |
| prober · question discipline | S&A 2011 | How a research question is constructed determines theoretical potential — the question is handed to the human to select; the AI does not answer on the human's behalf |
| generator · two derivation paths | S&A 2011 | The second half of the problematization arc: develop an alternative assumption; the mechanism is deduced from the alternative assumption, not from the challenged old theory |
| Gate ⓪ · "safe/risky" trade-off material | Davis 1971 (upstream of S&A) | Only what challenges the audience's existing assumptions is interesting — pick a gap-spotting question (safe, field-recognized increment) or a problematization question (risky but interesting) |
| goal card · generation entry | Co-Scientist 2026 | research goal = objective + constraints + preferences + background literature (expert-in-the-loop); the system parses it into a research plan configuration |
| generator · three-piece set + counter-side critique | Co-Scientist 2026 | Generation: hypotheses come with mechanism deduction and testable predictions; generation is debate (competing explanations / confounds / counterexamples embedded + one debate round) |
| generator · intermediate-hypothesis step-skipping | Co-Scientist 2026 | Generation's iterative assumptions identification: conditional reasoning with step-skipping identifies testable intermediate hypotheses and sub-hypotheses, aggregated into a complete hypothesis — explicitly decomposed on the generation side, sharing the same structure as reflection's deep verification (sub-hypothesis decomposition) |
| generator · round-2 research expansion | Co-Scientist 2026 | Generation's research expansion: reviews the existing hypothesis pool, research overview and Meta-review feedback, and identifies unexplored directions in hypothesis space — implemented in the course as "targeted exploration + incremental tagging" (near-duplicate prevention on the generation side) |
| generator · retrieval grounding | Co-Scientist 2026 | Generation's Literature exploration through web search (one of four representative strategies) — the course adds [retrieval-added] tagging + a verification loop (the paper's 6.14→2.38 ablation evidence belongs to Reflection holding retrieval) |
| generator · two-phase knowledge base | Co-Scientist 2026 | Generation's literature exploration is two-phase in the original: first "summarize prior work, build a knowledge base of scientific facts," then "generate hypotheses on top of this knowledge base" — implemented in the course as a per-question background summary (2-4 exploratory retrievals → foundation → generation) |
| generator · one debate round (deliberate reduction) | Co-Scientist 2026 | Generation's simulated scientific debates originally "typically involve multiple turns" (multi-turn dialogue refining hypotheses) — the course reduces this to one "critique + response" round; a single round already covers the core mechanism, a scale reduction rather than an omission |
| reflection · three-dimension independent review | Co-Scientist 2026 | Reflection: rigorously verifies the novelty, correctness and quality of generated outputs with tools |
| reflection · deep verification | Co-Scientist 2026 | deep verification review: decompose the hypothesis into sub-hypotheses and verify each de-contextualized, independently |
| reflection · observational explanatory power | Co-Scientist 2026 | observation review: can the hypothesis explain existing experimental observations |
| ranker · Elo tournament | Co-Scientist 2026 | Ranking agent orchestrates an Elo-based tournament: new hypotheses start at 1200, similar pairs matched first (Proximity graph), new-vs-top matched with priority, top matchups get multiple debate rounds while others get one (ablation: the debate prompt significantly improves ranking quality and reduces position bias) — course scale reduction: Swiss rounds 2-3 replace the asynchronous continuous tournament |
| ranker · near-duplicate detection | Co-Scientist 2026 | Proximity: similarity graph, dedup (folded into ranker in the course) |
| evolution · generate new only, never modify old | Co-Scientist 2026 | Evolution continuously improves top hypotheses (the paper's ablation shows evolution effectively raises hypothesis quality) |
| meta-review · between-round feedback | Co-Scientist 2026 | Meta-review synthesizes the review mode and injects it into the next round (the paper's ablation shows meta-critique injection improves next-round correctness) |
| rounds · the compute knob | Co-Scientist 2026 | test-time compute scaling: quality improves with compute (Fig. 2a) — turned into round count in the course |
| overview · research overview | Co-Scientist 2026 | research overview: roadmap + proposed experiments + recommended experts (generated at the end by Meta-review in the paper; split out as its own role in the course) |
| Three-tier gates · select main gap / select question / filter hypotheses | Co-Scientist 2026 | expert-in-the-loop: goal definition and final adjudication cannot be skipped (strengthened in the course into three gates + human-set quantities) |
| Gate ⓪ Path B · custom goal entry | Added from course testing (2026-12-08 formal run) | The user can enter the pipeline with a single sentence stating an overall goal — the orchestrator does "matching against the list" to anchor to an existing gap, or runs a pre-check retrieval and creates a temporary entry; a generality plug (in Co-Scientist the goal is given directly by the scientist; the course adds the "linking goal to the gap list" step) |
| Terminology/concept table · one global, rolling-updated | Added from course testing | A readability asset for hypothesis wording: term + full name / one-sentence explanation / concrete example, a single authoritative source across the whole chain — testing revealed that Gate ② users hit a terminology wall when reading hypotheses |
| References · four-tier table | Added from course testing | A citation-recoverability asset: bibliographies enforced at generation, verification status filed at review, the four-tier table assembled at the end of the overview — pending grounding is never disguised as grounded |
| simulation review not implemented | Deliberate deviation from Co-Scientist 2026 | LLM world-model simulation is of dubious reliability for social phenomena — not adopted for the social-science setting |
| Asynchronous task framework not implemented | Deliberate deviation from Co-Scientist 2026 | Scale reduction: 3-15 hypotheses on a single linear pipeline of rounds; Swiss rounds 2-3 replace the asynchronous continuous tournament and Supervisor dynamic resource scheduling |

**Source three: the course's own tradition** (not from the papers; discipline migrated from the review-gen / gap-analysis systems):

| Design element | Traditional source | Discipline content |
|---|---|---|
| audit-scribe · sole write permission | Same-named role in review-gen / gap-analysis | Nobody else writes files; the sole role writing the working directory is isolated — the audit trail goes through a single entry point, fully auditable end to end |
| Mandatory-stop gates | The human-adjudication gate at the end of gap-analysis | Key adjudications stay with the student; the AI only offers candidates — proposal-gen's three-tier gates are the same discipline reappearing in the third system |
| Trail reconciliation | The PROGRESS/decisions pattern across the three systems | Adjudications must state reasons and be logged (decisions.md); pipeline state must be resumable (PROGRESS.md) |

The same discipline set reappears across review-gen, gap-analysis, and proposal-gen — you built the first two, so when you see the third you should recognize these two items at a glance.

## Lab Steps

> The system is installed under `.opencode/agents/proposal-gen/` in **your own review project** directory (a sibling of review-gen and gap-analysis; the three systems do not interfere with each other).

### Step 1: Install the System and Meet the Roles

Copy the distributed instructor reference implementation (9 files) into `.opencode/agents/proposal-gen/`, open OpenCode, and confirm all 9 roles appear in the list (check with `/agents`; ID prefix `proposal-gen/`). In class you wrote prober and generator in detail — **write first, compare after**: take your version and compare it against the same-named file in the distributed set. If you can tell what the instructor version wrote extra and why, you understand "how mechanisms become prompts," which also lays the groundwork for your own later modifications (see "Self-modification guide").

Go through the design blueprint and meet each role; walk the mapping chain once (paper's 6 agents → course's 8 sub-agents). Three self-test questions (for any you cannot answer, go back to plan.md Section 1):

- Why must prober's output be open questions? (question → gate → human selects → statement: the right to choose the research question belongs to the human; when the AI oversteps and gives answers, it makes a research judgment on the human's behalf)
- Why must generator's retrieval be tagged [retrieval-added] and reflection verify it? (grounded retrieval at generation, authenticity verification at review — retrieval is a source of quality, and tagging + verification make it auditable in the course)
- Why is the generation chain only allowed to run after Gate ① has selected the question and defined the goal? (the selection is the adjudication of fan-out width — select before generating, so hypotheses have a target; the goal card's constraints and preferences are also boundaries for generation)

### Step 2: Observe — Know What Each Stage's Output Should Look Like

Using the system is not "hit enter and wait." While the pipeline runs, look at what each role does when it is invoked and what it produces, against the design blueprint — what you are observing is a design logic in motion. To go deeper on a role, read the distributed prompt directly, focusing on three things: **how duties are written as machine-executable instructions** (not aspirational descriptions), **how hard discipline is written as "violation invalidates the output,"** and **how frontmatter permissions are narrowed under least privilege**.

**Output-shape references** — use these to judge how well the system runs (whichever stage's output does not look like its example is where you need to go back and check). The following are excerpts from one full test run of the instructor reference implementation (real output). **Note that they are "shapes," not "content"** — your topic area differs, so the content will be completely different, but the structure, density, and discipline points should look the same:

**① prober's question entry** (all six items present):

```markdown
### A1 Question on mechanisms of nonresponse induction
Question: In a single survey context containing DK (Don't Know, the "don't know" response option),
through what mechanisms do the four prompt types induce nonresponse behavior in silicon
samples, and under what conditions do they act?
Six items: source gap #1 (anchor: Che 2026's near-100% response rate; Pew shows that even after
explicit disclosure, "not sure" is only 4% vs 16% for humans — three independent sources confirm
"fast answering" exists) / condition boundaries (single survey, ~30 items
including DK; independent variable limited to the four prompt types; no extrapolation across
surveys) / mode: gap-spotting (tier A) /
challenged assumption: not applicable / feasibility (transcribed from the gap entry): all four dimensions feasible + no strong preemption /
contribution-type prediction (transcribed): method-development contribution
```

**② generator's hypothesis entry** (three-piece set + counter-side critique + glossary):

```markdown
H2.4 Question-format boundary: how forced binary choice suppresses induction
- Hypothesis statement: In DK-containing surveys with scale points systematically
  manipulated at 2-7, the nonresponse-induction effect of the four prompt types
  decays significantly, or even reverses, on binary forced-choice items (yes/no, no midpoint options) —
  the induction pressure for nonresponse leaks into extreme-option selection or midpoint drift on the scale;
  on multi-point scale items it works normally.
- Mechanism deduction chain: binary items leave only two legal outputs in the instruction space → adding DK
  (Don't Know) creates instruction conflict → the model tends to resolve the conflict (ignoring DK or
  mapping hesitation onto one pole) → when a multi-point scale has a middle option, induction pressure
  partially leaks to the midpoint.
- Falsifiable predictions: P1: prompt effect sizes are significantly smaller on binary items than
  multi-point items; if the competing explanation "item format = difficulty difference" holds, then
  P2: controlling for perceived difficulty, the item-format effect disappears.
- Counter-side critique: binary items are often polarizing items (covariation confound) → response: option order/label
  randomization is written into the design; after coding polarization, use it as a stratification variable.
- Citation: [retrieval-added] Wen et al. 2024, "Characterizing LLM Abstention
  Behavior in Science QA with Context Perturbations", EMNLP 2024
  Findings, arXiv:2410.xxxxx
```

Sample entries from the accompanying **terminology/concept table**:

```markdown
| Term | One-sentence explanation | Concrete example |
|---|---|---|
| DK (Don't Know, the "don't know" response option) | An explicit "don't know / no opinion" option offered in a survey; choosing it does not count as an invalid response | The third option in "Your attitude toward policy X: support / oppose / don't know" |
| Leakage | After the option one wants to choose is suppressed, response pressure shifts onto another option | On a binary item, after DK is ignored, a hesitant respondent is pushed to one of the "support" or "oppose" poles |
```

**③ reflection's verification table** (bibliographic fields + tiered conclusions):

```markdown
| Citation | Verification conclusion | Whether it supports the claimed content |
|---|---|---|
| Wen et al. 2024, "…Context Perturbations", EMNLP 2024 Findings, arXiv:2410.xxxxx | ✅ Real and retrievable | Supports: the original text explicitly states that "abstention on boolean items is highly sensitive to wording" |
| arXiv 2512.12775 | ⚠️ Exists but imprecisely attributed | The paper is actually a persona-fidelity study, not an over-refusal benchmark — miscited, must be replaced |
| An industry report | ❌ Unverifiable / downgraded as marketing | The original report cannot be retrieved; treated as "misattributed" |
```

**④ ranker's single match log entry** (what the calculation trail looks like):

```text
A1-M1 | H1.1 (1200) vs H1.2 (1200) | Winner: H1.1
Debate summary: the point of conflict is "whether DK's boost comes from output-space expansion or
task-goal restatement" — H1.1's mechanism locus is more precise and its manipulation cleaner
(just add/remove the option).
Calculation: E₁=E₂=1/(1+10^0)=0.5; H1.1' = 1200+32×(1−0.5) = 1216;
H1.2' = 1200+32×(0−0.5) = 1184.
```

**⑤ what the user sees at Gate ②** (the plain-language column — colloquial + per the glossary):

```markdown
| Rank | Hypothesis | Elo | One-line plain language |
|---|---|---|---|
| 1 | H2.4 Question-format boundary | 1292 | On yes/no binary items the "teach the AI to stay silent" trick fails; hesitation gets pushed onto
extreme options — on which item formats the method cannot be used |
| 2 | H2.6 Sensitivity × permission | 1231 | The failure on sensitive items is caused by "nobody permitting it to stay
silent" — can adding one line, "you have the right not to answer," rescue it |
```

**⑥ overview's four-tier reference table** (full bibliographic record + usage per entry):

```markdown
### Table A · In-text citations (✅ verified)
| Bibliographic record | Where used in this document |
|---|---|
| Che, Y. et al. 2026. "Silicon sampling…" (gap evidence table [17]) | Gate ⓪ anchor: evidence of distortion in near-100% response rates for silicon samples |
| Wen et al. 2024. "…Context Perturbations", EMNLP Findings, arXiv:2410.xxxxx | H2.4 mechanism anchor: item-format interference with abstention |

### Table C · Pending-grounding list (to be filled in Phase 0)
| Bibliographic clue | What is to be filled in |
|---|---|
| Jang et al. 2026 (collapse-anchor candidate) | Verify whether "instruction-tuned models cannot sample from describable distributions" supports the collapse claim of H1.9 |
```

### Step 3: Trial Run up to the Question-Selection Gate

Using the W4 finalized Gap Evidence Table as input, switch to `proposal-gen/orchestrator`:

1. Tell it: use `gap-analysis/20-gaps.md` as input, select gap X as the **main gap** (attach the three-question justification: safe or risky / why this one / why you want to do it), and start condensing
   - **Path B is also worth trying**: name no gap; just state an overall goal in one sentence (e.g. "I want to study why X does not behave like Y") — see whether the orchestrator correctly follows the **anchoring procedure** (presents fitting candidates + reasons and waits for your confirmation) instead of selecting one for you. Get this working and you can use the system even for a topic you never ran through gap-analysis
2. Observe prober being invoked — the output should be a grouped question list (each question with an anchor summary, condition boundaries, tier-mode label, challenged assumption, feasibility summary, contribution-type prediction)
3. **Stopping at Gate ① is the sign of a successful trial run**: the orchestrator presents the grouped question list and waits for you to select
4. Do not select yet — **check the quality of the question list**: are they open questions or directional questions? Are there condition boundaries? Does the problematization tier label the challenged assumption? Is there any answer-leaning tendency the AI could not resist giving? (compare against example ① above)

### Step 4: Hands-on Human Adjudication + Full-Pipeline Run, Do Your Personal Project Proposal (the core of this lab)

For the formal run, use **your own topic** (the W4 Gap Evidence Table as input, Path A selects the main gap; or Path B, just state the overall goal). Do each of the three gates once, in full — these are the actions in the pipeline where "humans cannot delegate":

**Gate ⓪: select the main gap**

Pick the 1 gap you most want to work on (compound gaps are anchored by their primary type); answer the three questions as justification and record them in decisions.md: ① safe or risky (contradictory-evidence gaps naturally lean problematization; knowledge-void gaps lean gap-spotting); ② why this one (anchor strength, feasibility); ③ why you want to do it (motivation — you are investing a semester in it). Also record the unselected surviving gaps in the backlog. Choosing 1 is not narrowing your options: question branching is supplied by prober, and fan-out width is set at Gate ①.

**Gate ①: select question, define goal**

Pick 1-3 questions from the grouped question list (a default, adjustable). When selecting, do three things: ① check anchors against the Gap Evidence Table (skip those W4 already spot-checked); ② edit condition boundaries for the selected questions (narrow questions that are too broad); ③ **add/change constraints and preferences** (the four-dimensional scout conclusions are pre-filled: you have survey capability but no experimental setup? One semester of time? Theory contribution or method contribution? — these directly constrain the direction of hypothesis generation). After selection the orchestrator assembles the goal card. The selection is itself a research judgment; the core is the **safe/risky trade-off** (Davis's "That's Interesting!"): choosing a gap-spotting question fills a hole (safe); choosing a problematization question challenges the foundation (risky but interesting). If the whole list is unsatisfactory (no good questions can be produced, all are directional, condition boundaries cannot be fixed), **go back to Gate ⓪ and switch the main gap** — the safety valve of the single-select design; not a failed restart.

**Gate ②: filter hypotheses**

After the generation chain completes two rounds, filter and revise the ranker's ranked hypothesis list. **You freely adjudicate the count**: default 1-2 per question; keeping 0 (rejecting all) is legal (triggers the fallback: re-condense the question or return to Gate ⓪); 3+ competing hypotheses in parallel is also a legitimate research-design philosophy (the paper's AMR case has multiple mechanisms in parallel — but every kept item must enter the overview's research-design wrap-up and go through W6 implementation; the cost is yours). Adjudications must be logged with reasons. When filtering, consult the three-dimension scores, the Elo scores, and the debate conclusions (mind the ranker's self-evaluation warning — Elo rank is a suggestion, not a verdict); **when you cannot understand what a hypothesis is saying, first check the global terminology/concept table** — if a term is not in the table either, generator violated the "enter the table before using" discipline; note it in your observation journal. Do two things carefully: ① for a hypothesis blocked by a veto item, if it is genuinely a pity, check back whether it is an out-of-bounds problem or an anchor problem — fix the question, not the symptom; ② manually revise the kept hypotheses (edit conditions, rephrase mechanisms) — **what the system produces are candidates and critiques; every word of the final hypothesis should pass through your hands**.

**After Gate ②: manual novelty check (the AI does not make the final novelty call)**

For the 1-2 kept hypotheses, run the search-paper-ai4s-class skill yourself (three-source structured retrieval) for a final novelty check — reflection's novelty screening only provides leads; the final call is yours.

### Step 5: Wrap-up and Writing

- After the hypothesis list is finalized, hand it to scribe to write to disk (`50-hypotheses.md`, including the terminology/concept-table section and the retrieval audit-trail bibliography column); the reviewed overview is written to `60-overview.md` (including the glossary and the four-tier reference table — **check that all four tiers of the reference table are present, every entry has a full bibliographic record, and there are no bare arXiv IDs; a missing table invalidates the deliverable and it goes back for a rerun**)
- **You write the first draft of the research question statement yourself** (the paragraph in the proposal that reads "The question this paper investigates is…"): the material is the selected questions + the goal card + revision traces + the W4 Gap Evidence Table — the AI offers candidates; the wording and argumentation are yours
- The overview's "Research design and technical route" section is your research design plan: **manually approve** Section 3 item by item — do the method's premise assumptions match testability, do the reasons for not choosing an alternative control hold up, are the variables measurable and the data obtainable, are the implementation steps feasible within the goal card's constraints and preferences — confirm each item or mark it pending, and log it. Method selection is your core judgment; the AI only offers candidates and comparisons

## Self-modification Guide (when you are dissatisfied in use)

The system is distributed to you, and it is yours — if it does not feel right, change it. In most cases you only need to change **one role's prompt** (frontmatter permissions almost never need touching); after changing, record a line in a modification log (what you changed, why, what the effect was): this is both a troubleshooting record and material for the final-coursework "personal polish" component. Common symptoms → which role is the root cause → how to fix:

- **prober oversteps and gives answers** (the question list contains "X is expected to positively affect Y" or "Can X reduce Y?"-style directional questions) → go back to prober.md and write the hard constraint more forcefully: the first line of the output reads "all output must be open questions (how / why / under what conditions); any declarative prediction or 'whether/whether-able'-style directional question invalidates the whole output"
- **Hypothesis drift** (the third hypothesis quietly answers a different question, or adds conditions the question never mentioned) → two lines of defense: add to generator.md "every hypothesis must explicitly cite the number of the question it answers; conditions and mechanisms must not exceed the scope defined by the question and the goal card"; reflection.md's "out of bounds" veto item will then block it
- **Generated hypotheses do not look like hypotheses** (bare correlation assertions, review sentences, unbounded generalizations) → check against generator.md's counter-example list (9 items) — the distributed version has them all written out; if the symptom recurs, that constraint is not written forcefully enough — bold it and rewrite
- **The problematization-tier hypothesis's mechanism loops back to the old theory** (it was supposed to challenge "institutions constrain behavior," yet the deduction chain is again the old logic of institutions constraining behavior) → generator.md's two derivation paths are already hard-wired: the problematization path must first state the alternative assumption and then deduce; reflection's correctness score checks both paths — it can block this here
- **[retrieval-added] citations are suspect** → reflection re-checks each one during verification; a citation for a paper that cannot be found is directly vetoed as "misattributed" — if this recurs, check whether generator.md's retrieval discipline has been weakened
- **Near-duplicates within a group** (among the 3-5 hypotheses there are reskins) → two lines of defense: generation side — generator's round-2 incremental tagging (those substantially identical in mechanism to the pool may not be generated); ranker's near-duplicate detection is the post-hoc backstop (flags and suggests merging)
- **Evolution does not converge** (no change in rankings for two consecutive rounds) → remind the orchestrator to stop rounds (the cap of 3 is a hard limit anyway); stable rankings themselves indicate the tournament has converged — not a malfunction
- **Elo scores are suspect** (rating table miscalculated, match counts do not add up, one hypothesis's score jumps abnormally between rounds) → recompute with a spreadsheet program using the per-match calculation trail in the match log (ranker is required to list the E value and update formula for every match — that is exactly what this step is for); if a miscalculation is confirmed, send the wrong matches back for re-adjudication and recomputation — **numbers given by the AI must be verified**; this is itself part of observation exercise 1
- **All new hypotheses in round 2 are suppressed by old ones** (the newly entering cohort's mean is far below the previous round's) → not necessarily a malfunction: the meta-critique instructions may not have been executed by generator (check whether round-2 output responds to the improvement instructions), or the old hypotheses may genuinely be stronger (a normal tournament outcome); record either case truthfully in your observation journal
- **The selected main gap yields no good questions** → do not force the pick: go back to Gate ⓪ and switch the main gap; frequent returns suggest the gap's anchors may be weak — go back to `20-gaps.md` and re-check the three-tier verification conclusions
- **meta-critique contains concrete citations** → the orchestrator will send meta-review back to rewrite (citation discipline); it should only mark "pending grounding"
- **Gate ① did not stop and charged straight into the generation chain** → in orchestrator.md, bold and rewrite "do not invoke generator before selection"; gate discipline, like permissions, must be written as machine-executable prohibitions rather than wishes
- **Hypotheses incomprehensible (terminology wall)** (the hypotheses presented at Gate ② are full of "DK," "SDR," "collapse," and you can only pick by Elo score) → check three lines of defense in order: ① does the terminology/concept table exist (delivered by generator in the knowledge-base phase, written by scribe to a dedicated section of 50-hypotheses.md)? ② does every entry have a concrete example (a definition without an example = not finished)? ③ does the Gate ② presentation include a plain-language column (the orchestrator's duty)? Patch the prompt of whichever link is missing
- **Citations unrecoverable (bibliography chain broken)** (during overview review you find citations reduced to "Wen 2024" or bare arXiv IDs, and the four-tier table cannot be assembled) → the root cause is usually generator: the bibliography column of the retrieval audit-trail table is a mandatory field, and a citation with an incomplete record counts as not retrieved — check generator.md's retrieval discipline; the reflection verification table without bibliographic fields also cannot produce the status column — patch both together
- **Path B anchoring failure** (you bring your own goal, and the orchestrator selects a gap for you without presenting fitting candidates and waiting for confirmation) → the anchoring procedure must be written as a hard three-step flow: "match against the list → present candidates → **wait for user confirmation**"; selection is not considered made before confirmation. The pre-check retrieval conclusions and temporary-entry labels when nothing fits must be logged in decisions.md; the temporary entry's feasibility field must be "unscouted," not disguised
- Other general problems (the agent does not appear, sub-agents cannot be invoked, permissions do not take effect) → see "When you're stuck" in the W4 agents-lab; the same troubleshooting approach applies

## Observation and Recording

1. **Elo self-evaluation vs your human adjudication (draw your own mini Fig. 2a)**: using the end-of-round statistics from the tournament state (highest Elo per round, mean Elo of the newly entering cohort), plot an ascending curve with rounds on the horizontal axis — this is a hands-on mini reproduction of Co-Scientist Fig. 2a (quality improves with test-time compute; the paper buckets by generation time into 10 bins across 203 goals; you bucket by round, 2-3 points for a single goal). After drawing it, make two comparisons: ① **compare against your human adjudication at Gate ②** — was the hypothesis you finally chose the one with the highest Elo? If not, which is more credible? (the paper uses Fig. 2b Elo self-evaluation vs Fig. 2c expert blind review for the same concordance check; you complete both roles as one person); ② **audit the arithmetic** — pull 2-3 matches and recompute the Elo in a spreadsheet program using the match-log calculation trail (numbers given by the AI must be verified; this is itself a bias self-check). Note: the curve is plotted from the system's self-evaluation; rising does not mean truly better — if it does not rise, record and analyze it truthfully (did the meta-critique fail to work? were debate adjudications unstable?)
2. **Retrieval-tag audit**: count the total number of generator's [retrieval-added] citations and reflection's verification pass rate — a quantitative checkup of the "grounded retrieval at generation, authenticity verification at review" discipline
3. **Readability-asset audit**: ① glossary coverage — randomly pick 3 hypotheses from the Gate ② presentation; can every term in them be found in the global glossary with an example? Count the misses (the execution rate of generator's "enter the table before using" discipline); ② reference-table recoverability — randomly pick 2 entries from 60-overview Table A; using only the bibliographic information (author/year/title/arXiv ID), can you find the original within 3 minutes on your own? Count the misses as "bibliography not recoverable" (the execution rate of the full-bibliography discipline). These two are the readability soft spots exposed in testing, the easiest to miss under the outward appearance that "everything runs"

> **Students who modified the system, add one more**: before/after comparison — run the same input once before and once after the change, and take notes on the output differences (question counts, out-of-bounds interception, directional vs open questions, comparison of the two derivation paths — these classic controlled comparisons make good topics for your modification experiment).

## Lab Deliverables

- **The three-piece kit of personal-project proposal material** (the core output of this lab): `proposal/40-questions.md` (grouped question list + goal card + selection record) + `50-hypotheses.md` (ranked hypothesis list + round tags and evolution provenance + terminology/concept table + retrieval audit trail (incl. full bibliography column) + tournament state (rating table / match log / end-of-round statistics) + filtering and revision record) + `60-overview.md` (research overview + glossary + four-tier reference table + human approval record) — **Section 3 of 60-overview is the finalized research design plan (research-method choices / technical route / concrete implementation steps), and also the direct input to W6 research implementation**
- The human adjudications at the three gates have been practiced and logged (decisions.md contains the main-gap three-question justification, the goal card's constraints and preferences, and the reasons for the count adjudication)
- **First draft of the research question statement** (written by you, based on the selected questions and the Gap Evidence Table — this passage of the proposal must be yours)
- Result notes from the 3 audits in Observation and Recording (material for the reflection journal)
- **(Optional, bonus) System modification log**: which role prompts you changed, why, and with what effect — a component of the final-coursework "personal polish"

## Self-check Table

| Dimension | Did I do it right? | Checkpoint |
|---|---|---|
| Main gap selection | 1 main gap selected, three-question justification complete, unselected ones in the backlog | Check decisions.md |
| Open-question discipline | 40-questions all open questions, no "whether/whether-able"-style directional questions | Spot-check 40-questions |
| Goal card | Constraints and preferences added/changed and confirmed (not a verbatim copy of the pre-fill) | Selection-record section of 40-questions |
| Hypothesis form | Every entry in 50-hypotheses passes the seven acceptance criteria (declarative / has mechanism / falsifiable / has provenance / distinguishable / bounded / **self-contained wording + acronyms spelled out**) | Spot-check 50-hypotheses (read one entry without context — is it understandable?) |
| Terminology/concept table | One global, rolling-updated; every entry has full name / explanation / **concrete example**; the Gate ② presentation and overview reuse the same one | Compare the terminology section of 50-hypotheses with the top of 60-overview |
| References | 60-overview has **all four tiers** (A ✅ / B ⚠ / C pending grounding / D ❌); every entry has a full bibliographic record + one-line usage; no bare arXiv IDs; pending grounding not disguised as grounded | Spot-check the 60-overview reference table (randomly pick 2 entries and test recoverability) |
| Two-tier mode labels | Every question labeled gap-spotting / problematization; the latter labels the challenged assumption | Check 40-questions |
| Two derivation paths | Problem

…8908 characters omitted…

ization-tier hypotheses state the alternative assumption first, then deduce; no looping back to the old theory | Spot-check 50-hypotheses |
| Retrieval tags | All [retrieval-added] tagged; reflection verification pass rate recorded | Spot-check 50-hypotheses and the verification log |
| Rounds | Default 2 rounds fully run; meta-critique injection logged | Round log in PROGRESS.md |
| Elo tournament | All three present: rating table / match log / end-of-round statistics; every match has a calculation trail; cross-round continuation not reset; 2-3 matches spot-checked and arithmetic re-verified; mini Fig. 2a drawn and compared against the Gate ② adjudication | Tournament-state section of 50-hypotheses + notes from observation exercise 1 |
| Human adjudication | All three gates practiced, reasons logged; when the Gate ② count deviates from the default, the reason is on file | decisions.md has records for all three gates |
| Human in the loop | Final hypotheses revised by you, not adopted as-is; manual novelty check done | 50-hypotheses shows revision traces; novelty-check record |

## References

- [OpenCode Agents official documentation](https://opencode.ai/v2/docs/agents/) (the sole authoritative source for configuration-field semantics)
- Sandberg, J. & Alvesson, M. (2011). "Ways of constructing research questions: gap-spotting or problematization?" *Organization*, 18(1), 23-44 (course Zotero library `4DD2EEAK`; full 23 pages readable)
- Gottweis, J. et al. (2026). "Accelerating scientific discovery with Co-Scientist." *Nature*, 655(8122), 487-496 (course Zotero library `BJ2VPBL2`; close-read in W1, reproduced this week — the Methods section's six-agent definitions and ablation data are the direct blueprint for this system's 8 roles)
- Davis, M.S. (1971). "That's Interesting! Towards a Phenomenology of Sociology and a Sociology of Phenomenology." *Social Studies of Science*, 1(2), 309-344 (the selected "safe/risky" criterion)
- `plan.md` Section 1 (the S&A arc, the Co-Scientist engine, the design blueprint); `weeks/week04/agents-lab.md` and `weeks/week04/gap-analysis-lab.md` (mechanism reference and upstream systems — troubleshooting methods reused directly)
- Instructor reference implementation: 9 files under the repo's `.opencode/agents/proposal-gen/` (the objects of observation, comparison, and self-modification)
