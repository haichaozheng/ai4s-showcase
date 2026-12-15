# Week 03 In-Class Lab: Design a Human-in-the-Loop Review Generation Skill (review-gen-lab)

> This lab guide goes with Section 3 of `plan.md`. Prerequisite: Steps 1–4 of `zotero-lab.md`
> completed (Zotero MCP connected to your library) — this lab only reads the Zotero library;
> it never writes to it.

## Lab Objectives

Based on the LiRA (AAAI 2026) reference architecture, **design your own** review generation
skill: not a replica of LiRA's fully automatic pipeline, but a design that hands key
stage-level decisions back to the user — **AI does the mechanical work; you make the judgments
at the gates**. In-class output: a design + a skill skeleton. Complete the full implementation
as self-study and use it to generate a first draft of a literature review on your own topic.

You play the **designer and arbiter**; the AI plays the Researcher / Outline Drafter /
Subsection Writer / Editor / Reviewer roles according to the protocol you design.

## Background Concepts

- **A literature review is a structured synthesis**: organized by theme rather than listing
  papers one by one (echoing the Webster & Watson concept-centric matrix in Section 2)
- **The LiRA reference architecture**: Researcher analyzes the literature → Outline Drafter
  drafts the outline → Subsection Writer writes section by section (retrieving per section,
  ≤25% of the literature pool) → Editor polishes (without changing facts) → Reviewer audits
  against four criteria (max 3 rounds); citations use full titles as "semantic anchors" and
  convert to numbers in the final draft; LangGraph orchestrates everything automatically
- **The core deviation of the class version**: in LiRA, judgments such as the Reviewer loop and
  outline finalization are made automatically by the machine; your skill must **take those
  adjudication powers back** — set human gates at key stages where the AI must stop and wait
  for your decision. Fully automatic vs human-in-the-loop is not a right/wrong question but a
  trade-off: full automation is efficient but its judgments are unaccountable; human-in-the-loop
  is slower but every step is auditable
- **Retrieval foundation**: the Zotero MCP retrieval tools — keyword search + vector semantic
  search (`[semantic]`; the index was built before class with `update-db --fulltext`). When
  designing, state explicitly which retrieval each stage uses and what it retrieves
  (literature pool construction vs per-section retrieval)

## Design Tasks

Decompose the review writing workflow into six subtasks: **retrieval → screening → extraction →
organization → generation → review**. Your design must answer four questions:

1. **Who does each subtask**: mark each as "AI can automate / must be adjudicated by a human".
   Criterion: mechanical transformation (formatting, polishing, template-based extraction) can
   be automated; anything involving research judgment (which literature to trust, by what logic
   to organize, whether a citation holds up, whether the final draft passes) must be done by a
   human
2. **Where to place the gates**: at least 3 (compare with LiRA and think about which judgments
   it automated that should have been human):
   - **G-Inclusion**: review of the literature pool list — which papers are off-topic? Which
     topic branches are missing? (This is the continuation of the Section 1 "inclusion/exclusion
     criteria" into the generation workflow: Zotero governs "what to trust", the AI pipeline
     governs "how to write")
   - **G-Outline**: adjudicate the candidate outline — are the clusters right? Should sections
     be merged/split? Usually the heaviest gate
   - **G-Final review**: adjudicate after the Reviewer scores — accept this round or run
     another?
   - Recommended addition: **G-Citation** (after writing a section, spot-check 3 citations to
     verify the claimed points are actually supported by those papers — an anti-hallucination
     training point)
3. **How to keep an audit trail**: record every gate decision in `review/memory/decisions.md`
   (or your designed equivalent) — this is ready-made material for the reflection journal and
   the landing point of "auditability"
4. **How to organize output files**: recommended — a `review/` directory with stage-by-stage
   outputs (literature pool / extraction notes / outline / per-section drafts / polished draft /
   final draft + `PROGRESS.md` to support resuming)

### Skill Engineering Points

- Put the skill in your own project's `.opencode/skills/<your-skill-name>/`, containing
  `SKILL.md` (trigger conditions + full-workflow protocol) and `references/` with
  stage-by-stage prompt templates — for structure, see the [OpenCode Skills documentation](https://opencode.ai/docs/skills/)
- **Why a skill rather than a command (prompt template) or an agent (session persona /
  background subagent)**: a skill can carry references/ supporting files, load its protocol
  within the current session, and pause mid-run at gates to wait for a human; a subagent runs
  in the background and cannot ask questions mid-run. Weighing the trade-offs among the three
  mechanisms is a common judgment call in agent engineering
- Write the gate behavior explicitly into the protocol: at a gate it must stop, what information
  to present to the user, what decision to wait for, and where to record the decision

## Lab Steps (45 minutes; in class we only do design + skeleton)

### Step 1 · Workflow Design (10 minutes, corresponds to plan Step 9)

First decompose on your own: how do you split the review writing workflow into subtasks? What
are the inputs and outputs of each step? Mark each subtask "AI can automate / must be
adjudicated by a human". Then compare your decomposition against LiRA's four agents — which
judgments did it automate? Why do you (not) take them back?

### Step 2 · Hands-On Personal Literature Smart Search (15 minutes, corresponds to plan Step 10)

Run retrieval on your own literature library — try keyword search and semantic search once each,
and feel the difference between the two (exact matching vs finding by meaning); extract the key
information a review needs (research question | theoretical framework | method | core findings |
limitations). This step also validates the retrieval foundation for your skill: which search
terms work, and how good is the semantic search quality. 💡 Class interaction: pick 2–3 students
to screen-share their smart search process; the whole class discusses search strategies and
results (3–4 minutes)

### Step 3 · Building the Skill Skeleton and a Dry-Run Exercise (15 minutes, corresponds to plan Step 11)

Turn the Step 1 design into a skeleton under `.opencode/skills/`: `SKILL.md` (spelling out the
workflow, gates, audit trail, and output files) + `references/` with empty skeletons or key
points for each stage's prompts. **Complete the full implementation as self-study.**

In class, do one single-section dry run: without going through the skill, use a single prompt to
walk through "semantic search → extraction → write one section" — this live test is the prototype
of your Subsection Writer prompt; validate that it works before writing it into the skill.
💡 Class interaction: pick 2–3 students to screen-share their gate design — where the gates are
and why

### Step 4 · Wrap-Up (5 minutes, corresponds to plan Step 12)

Review the design points; clarify the self-study tasks: implement the skill → run the full
workflow to generate a first-draft review → you may be picked to share in the W4 class. The
teacher's reference implementation will be released after the W4 student sharing — having your
own design first, then comparing the gap, produces far better learning outcomes than seeing the
answer first

### Self-Study · Implementation, Generation, and Iteration

1. Complete the skill: write the prompts validated in class into `references/`, and hard-code
   the gate behavior in `SKILL.md`
2. Run the full workflow and produce a first-draft review (`review/` directory + final draft +
   `decisions.md`)
3. Iterate from the second round onward: peer review / supervisor feedback / your own re-reading
   → tell OpenCode "revise the review: <feedback>" — how your skill responds to revision requests
   (re-enter from the Reviewer re-evaluation? only revise the relevant sections?) is also one of
   the design decisions; keep an audit trail. Real submissions are exactly multi-round
   review→revise loops
4. Peer review: swap final drafts in pairs and score each other using Snyder's (2019) four
   criteria (completeness / transparency / clarity / contribution; see the Reviewer design in
   the LiRA paper) + one concrete improvement suggestion — whether to build the rubric into
   your skill is likewise a design decision

## Comparison Table with LiRA (for Self-Check)

| LiRA mechanism | What you can compare in your design | Teaching point |
|---|---|---|
| Document retriever (RQ4 real-world scenario) | Zotero MCP semantic search | Paper's own scenario → personal literature library |
| Per-section FAISS retrieval (≤25% of pool) | One Zotero semantic search per section | Different index engine, mechanism preserved |
| Researcher analyzes the literature | Extraction notes stage | Consistent |
| Outline Drafter candidate → merge | Outline stage + G-Outline gate | **LiRA finalizes automatically → you adjudicate** |
| Reviewer four criteria ≤3 rounds | Review stage + G-Final-review gate | **LiRA loops automatically → you adjudicate** |
| Citation Behavior title anchors → numbers | Generation + post-processing | Consistent; paired with G-Citation spot checks |
| Editor does not change facts | Polishing stage | Consistent |
| Agent memory (Reflexion) | `review/memory/` files | Form substitution |
| LangGraph automatic orchestration | Student = orchestrator, skill = orchestration discipline | **The orchestrator becomes the student — that is exactly the teaching point** |

Design self-check: on which lines does your skill deviate from LiRA? Is each deviation a feature
(human-in-the-loop) or a flaw (cutting corners in the implementation)?

## When You're Stuck

- Semantic search reports not available → you didn't install `[semantic]` before class; fall
  back to keyword search, install it after class and run `update-db`
- Don't know how to set gates → go back to the criterion: mechanical transformation can be
  automated, research judgment must be done by a human; at least three gates (G-Inclusion /
  G-Outline / G-Final review)
- The AI cited a paper outside the list → write explicitly in the protocol "use only papers from
  the literature pool and extraction notes", and run G-Citation spot checks
- Reading too many full texts at once slows things down → abstracts first, full texts only for
  the core 3–4 papers — the felt experience that "retrieval is the core bottleneck"
- The review reads like a paper-by-paper list → go back to the G-Outline gate and check whether
  it is organized by theme
- The skill is written but doesn't trigger → check whether the `SKILL.md` description clearly
  describes the usage scenario; you can also invoke it explicitly with `@<skill-name>`

## Lab Deliverables

- Your own designed review-gen skill (`.opencode/skills/` directory: SKILL.md + references/,
  **part of the final course assignment**)
- The `review/` directory (final-draft review + `PROGRESS.md` + `memory/decisions.md` gate
  decision records)
- Stage reflection journal: the gate judgments in `decisions.md` are ready-made material —
  develop it around "human judgment points in the AI-assisted review workflow" and "gate design
  trade-offs (degree of deviation from LiRA)"
- For the consolidated submission requirements, see the Lab Deliverables section of `lab.md`
  and the deliverables in `plan.md`

## References

- LiRA: Go, G. H. T., Ly, K., Søgaard, A., & Tabatabaei, S. A. (2026). "LiRA: A Multi-Agent Framework for Reliable and Readable Literature Review Generation." *AAAI 2026* (course Zotero library; [arXiv:2510.05138](https://arxiv.org/abs/2510.05138); code [github.com/lira-workflow/auto-review-writing](https://www.github.com/lira-workflow/auto-review-writing))
- PaperQA: Lála, J. et al. (2023). "PaperQA: Retrieval-Augmented Generative Agent for Scientific Research." [arXiv:2312.07559](https://arxiv.org/abs/2312.07559) (contrast: Q&A-style retrieval augmentation vs whole-review workflow)
- Snyder, F. (2019). Literature Review as a Research Methodology. Source of the four criteria (see the Reviewer design in the LiRA paper)
- [OpenCode Skills documentation](https://opencode.ai/docs/skills/) (SKILL.md structure and references/ usage)
- `knowledge/m1-7-ai-literature-review.md` (LiRA case study), `knowledge/m1-8-review-writing.md` (review writing conventions)