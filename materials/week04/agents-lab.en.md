# Week 04 In-Class Lab: Upgrading the review-gen Skill into an Agents-Based Literature Review (agents-lab)

> This lab accompanies `plan.md` Section 2, "review-gen skill → agents-based literature review (45 minutes)". Prerequisite: the W3 review-gen skill is implemented (with `SKILL.md` and per-phase prompts — this lab's prompt content is carried over directly from there). Follow Steps 2–4 in class (15-minute version: 3 carefully written + fast fill-in); after class, polish and test-run from Step 5, and compare against the instructor's reference implementation (released in Section 1) to find gaps.
>
> Official docs: [opencode.ai/docs/agents](https://opencode.ai/docs/agents/) — every configuration field in this lab is authoritative per that page; check it first when stuck.

## Lab Objectives

Translate the review skill you hand-wrote in W3 into a **true multi-agent** system: one orchestrator/main agent + six sub-agents (each with its own remit). You will learn three transferable mechanics — **orchestration (who dispatches whom), permissions (who can do what), and gates (where it must stop and wait for a human)**. Next week's gap-analysis multi-agent system (1 main + 7 sub-agents) uses the exact same mechanics, with different roles and workflows.

## Background Concepts: From Skill to Agents — What Changes

In W3 you already experienced three limits of a single session:

| Single session (W3 skill) | Multi-agent (this lab) |
|---|---|
| Context keeps ballooning; all six steps crammed into one session | Each sub-agent works in an **independent sub-session** with a clean context, then hands its report back to the orchestrator |
| Six roles packed into one prompt, switching personas | One **separate file** per role: its own system prompt, its own permissions |
| decisions.md kept by you manually | The logging role (Audit Scribe) is the **sole holder of write permission** and records automatically |
| You = orchestrator, walking each step by hand | Orchestrator/main agent = orchestrator; you retreat to the gates to adjudicate |

What does not change: **not one human-in-the-loop gate is lost** — research judgments (which literature to trust, how to organize, whether the final draft passes) are always adjudicated by you.

What changes: the boundaries of division of labor. In W3 the AI was a **single tool**: you advanced every step manually and checked citation authenticity one by one (both orchestrator and inspector). In the agents version, **execution and verification are handed to AI roles** — writing goes to Writer, polishing to Editor, detail verification to Reviewer as a pre-flight filter (retrieval relevance, triple citation check), and they **check each other**, while you retreat from "doing the work + checking" to only the judgments AI can't resolve among themselves: adjudicating anomalies, adjudicating research-judgment gates. In one sentence: **AI does the mechanical work + AI cross-checks the details; the human keeps only adjudication**.

### When to Use a Skill, When to Use Agents?

In OpenCode, skills and agents are two different mechanics, each with its own scenarios — this is a common judgment call in agent engineering:

| Judgment dimension | Use a **skill** (W3's review-gen) | Use **agents** (this lab's review-gen/) |
|---|---|---|
| Essence | A set of **procedures**: SKILL.md + phase prompts, loaded and executed within the current session | A set of **independent roles**: each with its own system prompt, permissions, and sub-session |
| Who orchestrates | **You**, advancing phase by phase manually | The orchestrator/main agent orchestrates automatically; you only pass through the gates |
| Context | Single session; all history rolled together (long tasks dilute easily, roles bleed into each other) | Each sub-agent enters with a **clean context**, works, hands back a report, and exits |
| Mid-run questions | ✅ **Can ask you anytime** (the gate stops, clarifies, adjusts requirements — the human is in the same session) | ❌ Sub-agents run in sub-sessions **in the background and cannot ask mid-run** — they can only finish and hand back a report |
| Role boundaries | Enforced by procedural text ("Editor doesn't change facts" written in the prompt, relying on self-discipline) | Enforced by **permissions, executed by the machine** (Reviewer has no edit permission — it can't change things even if it wants to) |
| Parallelism | None | ✅ Multiple sub-agents can run at once (LiRA's parallel writing) |
| Suited work | Exploratory, interaction-heavy tasks requiring frequent judgment from you; short workflows | Long workflows with clear division of labor and pre-orchestrable steps; batched tasks |

**One-sentence decision rule**:

- The task needs **multi-turn interaction with you** (ask-as-you-go, course corrections anytime) → **skill**
- The task can be **pre-decomposed into roles and steps** (who does what, boundaries clear) and is too large for a single session to hold → **agents**

**Applied to this lab**: W3's review workflow could be done either way, so why upgrade to agents in W4? Because it simultaneously meets agents' applicability conditions — the six-step workflow is structurally fixed, roles can be pre-defined, and citation checking and writing can run in parallel; meanwhile the three research-judgment gates (G-inclusion / G-outline / G-final) retain the skill-style human-machine interaction (the orchestrator stops and asks you) — so this lab's agents version of review-gen is really a **hybrid form: agents handle the mechanical division of labor, gates handle human adjudication**. In real engineering this hybrid is common; pure skill or pure agents are actually the two extremes.

Recall the trade-offs discussed in W3 class (the three mechanics: skill vs command vs agent): skill was chosen back then because "gates can pause mid-run and wait for a human"; the W4 answer has evolved — **gates still need the human, but the mechanical division of labor goes to agents**; the two are not substitutes but an upgrade in division of labor.

### Mechanics Quick Reference (against the official docs; come back here when configuring)

| Concept | One-liner | Key facts |
|---|---|---|
| **primary / subagent** | Two modes | `primary` = the session's main agent (you talk to it directly); `subagent` = can only be launched by the orchestrator via the subagent tool, in a sub-session |
| **File = agent** | One `.md` = one role | Path is the ID: `.opencode/agents/review-gen/writer.md` → ID `review-gen/writer` |
| **frontmatter** | Config header | `description` (shown to the orchestrator so it can decide whom to launch), `mode`, `permissions` |
| **File body = system prompt** | The role's persona | The Markdown body (everything outside the frontmatter) is this role's complete persona setup; no `system` field needed |
| **permissions** | Permissions are boundaries | A rule list where the **last matching rule wins** — broad rules first, exceptions after; `effect`: `allow` / `ask` / `deny` |
| **A subagent's output = a report** | Output exists even without writing files | A sub-agent finishes its work and hands a **report** back to the orchestrator (the parent), which decides where it goes (pass to the next role / escalate to the user / hand to Audit Scribe to persist) — for "read-only roles" like Reviewer, the output is the review report text |
| **Sub-agents run in the background** | They don't occupy your session | What the parent receives is the **report** (returned when the child goes idle) — not a live broadcast; waiting for the report is the norm |
| **Who launches whom** | Dispatch power is also a permission | The orchestrator's permissions control **which sub-agents it is allowed to launch** (`action: subagent`, `resource: "review-gen/*"`) |

## Warm-Up: Run a Toy Agent First (5 minutes)

Before building the real 7-role pipeline, experience "what an agent is, how to create one, how to run it" with the **minimal configuration** — like learning object-oriented programming by writing a `Hello` class before looking at an order system.

### Create

Create `echo.md` under `.opencode/agents/`:

```markdown
---
description: Responds to any input from the perspective of one social-science theory (in-class warm-up toy agent)
mode: primary
---

You are a warm-up toy agent: the **theory-perspective machine**. On receiving any input, do only two things:
1. Pick one perspective from classic sociology/management theory to interpret it (e.g. institutional
   theory, resource dependence, social networks, field theory, signaling theory — pick whichever fits)
2. Give the interpretation in two or three sentences, and end by naming the theory used
Do nothing else; no tools, no file changes.
```

Five lines of frontmatter + three lines of persona — that's a complete agent. Note two things: `mode: primary` (you will talk to it directly); **no permissions written** (no permission rules = default permissions apply, good enough for a toy; why formal roles must write permissions explicitly is covered in Step 2 below).

### Run

1. After saving, OpenCode **hot-reloads** and the agent is immediately usable (if it doesn't appear in the list, `/reload`)
2. Switch to `echo` in the session (pick it via `/agents`, or just name it in conversation)
3. Say something you're familiar to it, e.g.: `The cafeteria raised its prices` or `My advisor is chasing my paper again`
4. Expected reply: an interpretation from one theory perspective + the theory name (the same event interpreted through a different lens gives a completely different reading — this is the social science's "the perspective is the finding")

### Modify (see how configuration affects behavior)

Replace "classic sociology/management theory" in the persona with **theory from your own research area** (e.g. swap in an economics / communication studies / education theory), save, and ask the same question again — **the behavior changes immediately**. This is what a system prompt does: a role's behavior is entirely determined by the file's contents; editing the file = editing the persona. Every role prompt you write for next week's gap-analysis agents uses this exact mechanism.

### Dissect (self-check against the mechanics quick-reference table above)

- File name `echo.md` → the agent ID is `echo`
- The frontmatter `description` → this line is how you recognize it in the list
- The body → its system prompt (this is what the "Modify" step just changed)
- `mode: primary` → which is why you can talk to it directly

Once you've had the experience, **delete `echo.md`** (or keep it; it won't interfere) — warm-up complete; you now have the minimal composition of an agent. In the 7-role pipeline you'll build next, every role works on exactly the same principle as this toy, only with a longer persona, added permission boundaries, and organized into one system folder.

## Lab Steps

> Create all files under `.opencode/agents/review-gen/` in **your own review project** directory (OpenCode discovers `.opencode` by walking up from the current directory — create it at the project root; the nested path `review-gen/` becomes the ID prefix, neatly separating this system from other agents).

### Step 1: Directory and Role List

```text
.opencode/agents/review-gen/
├── orchestrator.md      # Orchestrator/main agent: orchestrates only, generates no content
├── researcher.md        # Searches/analyzes literature (may call Zotero MCP, read-only)
├── outline-drafter.md   # Drafts the outline (read-only)
├── writer.md            # Section-by-section writing (edit locked to the review/ draft directory)
├── editor.md            # Polishes without changing facts (writes only to the draft directory)
├── reviewer.md          # Scores on the four criteria (read-only — a reviewer must not edit the manuscript)
└── audit-scribe.md      # Logging and directory management (the only role that can write review/)
```

7 files, 7 roles, 1 pipeline. Compare against the W3 skill's six-step workflow (search → screen → extract → organize → generate → review) and figure out which segment of your skill's prompts each role corresponds to — **that segment is ready-made persona material**.

### Step 2: Carefully Write 3 Roles

These 3 are the samples with the most teaching value for permissions and role boundaries.

**①** `orchestrator.md` **— the orchestrator: turning "orchestrate only" into executable discipline**

```markdown
---
description: Orchestrator of the review generation workflow (review-gen agents version)
mode: primary
permissions:
  - action: subagent
    resource: "*"
    effect: deny
  - action: subagent
    resource: "review-gen/*"
    effect: allow
  - action: edit
    resource: "*"
    effect: deny
---

You are the **orchestrator** of the review-gen review pipeline. Your duties are only three things:

1. Advance the workflow in order: Researcher analyzes → Outline Drafter drafts → user adjudicates the
   outline → Writer writes section by section → Reviewer does section-level review (below 4 points:
   have Writer rewrite, at most 3 rounds) → Editor polishes → Reviewer does final review → user
   final adjudication
2. At each step, pass the previous role's output and the necessary context to the next role (when
   calling a subagent, state the task and inputs clearly)
3. At research-judgment gates (G-inclusion / G-outline / G-final) you **must stop**: present the user
   with a summary of the artifact + the judgment question, and wait for the decision before continuing;
   hand every user adjudication to Audit Scribe for logging

You **do not write review content yourself, do not edit the manuscript yourself, do not write the
log yourself** — content belongs to Writer/Editor, review to Reviewer, logging to Audit Scribe.
Detail-verification gates (G3 retrieval relevance / G4 citation authenticity) are pre-checked by
Reviewer inside its sub-session; only anomalous items are escalated to the user for adjudication.

**Behavior when the directory doesn't exist (auto-create)**: when there is no `review/` in the working
directory, **delegate Audit Scribe to create the** `review/` **skeleton at the project root** (with
`memory/`, `archive/`, `30-notes/`, and an initial `PROGRESS.md` checklist); when done, report to the
user "directory structure created; starting from Phase 0 (fresh-project mode)". If
`review/PROGRESS.md` already exists, resume per its records. Do not ask, do not exit the session —
the user's default intent is to run the review workflow in the current project. You have no write
permission yourself, so the directory creation must be executed by the scribe.
```

> This "auto-create when the directory doesn't exist" behavior shows the classic multi-agent division-of-labor pattern: **when the orchestrator finds it can't act itself (no write permission), it delegates to a role that has the permission** — every action lands on a role that holds the permission, so the discipline holds. Note it's the scribe creating the directory (write permission `review/**`), not the orchestrator itself. Compare against the orchestrator.md in the instructor's reference implementation (released in Section 1); the persona matches this.

#### Line-by-Line frontmatter Breakdown (using orchestrator as the example)

| Line | Field | Value | Meaning and design intent |
|---|---|---|---|
| 1 | `description` | Orchestrator of the review generation workflow | **A self-introduction for other AIs** — the orchestrator (or the user) relies on it to judge "what this role does and whether to launch it". A sub-agent's description matters especially: the model picks people by it; write it vaguely and nobody calls it |
| 2 | `mode` | `primary` | Run mode: `primary` = the session's main agent (you talk to it directly); `subagent` = can only be launched by the orchestrator, working in an independent sub-session |
| 3-6 | `permissions[0]` | `subagent` / `"*"` / `deny` | **Close the door**: forbid launching any sub-agent (broad rule first) |
| 7-9 | `permissions[1]` | `subagent` / `"review-gen/*"` / `allow` | **Crack the door open**: exceptionally allow launching the 6 roles of this system. The two together = "dispatch only your own team" |
| 10-12 | `permissions[2]` | `edit` / `"*"` / `deny` | The orchestrator has **no write permission on any file** — it moves other people's hands, not its own (the permission-level landing of "orchestrate only, generate no content") |

**The three permissions fields** (the general structure of every rule):

| Field | Governs | Common values |
|---|---|---|
| `action` | **Which kind of action** | `subagent` (launch a sub-agent), `edit` (modify/write files), `read` (read), `shell` (**run terminal commands — the most powerful action**; being able to run commands ≈ being able to do anything), `webfetch`/`websearch` (network), `*` (all) |
| `resource` | **The target of the action** | agent ID (`review-gen/*`), file path (`review/memory/**`), command text (`git status`), `*` (all); paths support wildcards `*` `**`, and `~` and `$HOME` are expanded |
| `effect` | **How to govern** | `allow` (permit) / `ask` (prompt you every time) / `deny` (refuse) |

**Two iron rules** (come back here when stuck):

1. **The last matching rule wins** — so broad rules come first (deny `"*"`) and exceptions come after (allow `review-gen/*`); write them in the reverse order and the exception gets overridden by the broad rule
2. YAML syntax: **a space is required after a colon**; list items are prefixed with "two spaces + `-`"; the `---` delimiters of the frontmatter occupy their own lines

Look at three points: `mode: primary` (this is the orchestrator you talk to directly); subagent permissions **deny everything first, then allow** `review-gen/`* (last match wins → it can only launch roles from its own system); edit denied across the board (**the orchestrator doesn't touch files** — it moves other people's hands, not its own).

**②** `reviewer.md` **— the reviewer: a showcase of permission isolation**

```markdown
---
description: Review of literature-review quality (Snyder's four criteria; evaluates but does not edit)
mode: subagent
permissions:
  - action: edit
    resource: "*"
    effect: deny
  - action: shell
    resource: "*"
    effect: deny
---

You are the review's Reviewer. Score the designated material on Snyder 2019's four criteria
(completeness / transparency / clarity / contribution): 1-5 points per criterion + reasoning +
evidence location (section/paragraph); output structured feedback.

Three kinds of tasks you may be called for:
- Section-level review: score the designated section on the first three criteria (completeness/
  transparency/clarity); for scores below 4, state the specific problems that triggered the rewrite
- G3 check: judge the relevance of retrieval results against the section-level description
- G4 citation check: triple-check item by item — is the anchor in the pool? Call up the Zotero
  original and check the argument is supported? Consistent with the notes?

You **evaluate but do not edit**: you cannot change the manuscript (you have no write permission at
all); record factual problems in your feedback — rewriting is always Writer's job. When scoring,
watch out for same-model self-bias; for high scores, state a re-check recommendation.
```

`mode: subagent` + edit/shell denied across the board — the reviewer has eyes but no hands. **Discipline doesn't rely on self-discipline; it relies on permissions.**

Two common questions:

- **What does `action: shell` govern?** It governs "**running terminal commands**" — the AI running PowerShell/bash on your machine (`pip install`, `python xxx.py`, `git status`…). This is the **most powerful** of all actions: being able to run commands ≈ being able to do anything (editing files doesn't need edit permission — one command suffices; it can also go online, install packages, read environment variables). Analytical roles deny it across the board: the reviewer's and retriever's day job is reading and evaluating, and **"running commands" is not in their job description** — denying shell isn't distrust; the role boundary simply shouldn't have that door
- **Reviewer doesn't write files, so what does it produce?** It produces a **report**: the subagent works in an independent sub-session and hands a structured review report back to the orchestrator, which then decides where it goes (feedback to Writer for rewriting, anomalous items escalated to the user for adjudication, handed to Audit Scribe to persist). The full meaning of "evaluates but does not edit" = **has output (the report), no side effects (touches no files)** — this is also why Audit Scribe must exist: review content must be archived, and only a third party can write it down

**③** `audit-scribe.md` **— the logger: the pipeline's single write entrance**

```markdown
---
description: Workflow logging and directory management (Audit Scribe: sole write permission review/)
mode: subagent
permissions:
  - action: edit
    resource: "*"
    effect: deny
  - action: read
    resource: "*"
    effect: allow
  - action: edit
    resource: "review/**"
    effect: allow
---

You are the Audit Scribe, the pipeline's recorder and process-asset manager (the pipeline's only
unified write entrance).

Two kinds of tasks:
- **Directory initialization** (when the orchestrator delegates): when there is no review/ in the
  working directory, create the directory skeleton (with memory/, archive/, 30-notes/) and an
  initial PROGRESS.md checklist
- **Routine logging** (append writes): every human-gate adjudication (who, when, based on what
  information, deciding what), each Reviewer round's scores and feedback summaries, the G4 anomaly
  list and the user's outcomes; maintain review/PROGRESS.md (Phase × completion status × round),
  supporting resume-after-interruption

Follow the W3 skill's format conventions. You write only to review/**, never to any other
directory, and never touch the review drafts or body text — the recorder and the recorded must be
separated, or the audit trail can't be trusted.
```

Note the permission order: deny all edit first, then allow `review/**` — **last match wins**, so it can only write to the review directory (drafts belong to Writer/Editor, records belong to it; when the orchestrator delegates directory creation, it comes to it too).

### Step 3: Fast Fill-In 4 Roles

Copy the pattern; take the frontmatter from `reviewer.md` or `audit-scribe.md` and modify it, and take the persona from **the corresponding phase prompt in your W3 skill** (that's ready-made role setup):

- `researcher.md`: subagent; persona = your skill's phase-1 prompt (structured per-paper notes: research question / theory / method / findings / limitations). You may add one allow: the Zotero MCP tools (`action: "zotero.*"` or per your MCP config) — **can search and read, cannot write to the library**
- `outline-drafter.md`: subagent; persona = the phase-2 Outline Drafter part (2-3 candidate outlines → merge into one). Read-only
- `writer.md`: subagent; persona = the phase-3 writing protocol (800-1000 words per section, heading-anchored citations, cite only items in the pool). **Lock edit to** the `review/`** **draft directory** — follow `audit-scribe.md`'s deny-first-then-allow pattern and replace the allow resource with `review/`** (no need to worry about excluding memory/ — the Scribe appends)**
- `editor.md`: subagent; persona = phase-4 (improve transitions / wording / fluency, **do not change facts**; suspected factual issues are only recorded). Write permission same as writer (touches only the drafts)

In class, get them to "runs at all" level — polishing prompt quality is after-class work.

### Step 4: Acceptance Check

1. Open OpenCode in the project directory and switch the main agent to `review-gen/orchestrator` (`/agents` in the session, or pick it at startup)
2. Confirm all 7 roles appear in the list with the `review-gen/` ID prefix
3. Spot-check the permission boundaries: Reviewer and Orchestrator should have **no** edit permission; Audit Scribe's edit scope should be only `review/**`
4. Give the orchestrator a dry-run instruction (e.g. "List the 7 roles you will dispatch and the order of the workflow") — if it correctly reports the role list, the configuration is in effect

### Step 5: Polish and Test-Run

1. **Fully carry over** the system prompts of the 4 fast fill-in roles from your W3 skill's phase files, and compare against the instructor's reference implementation released in Section 1 to find gaps
2. Run a real round on your W3 review project (corpus = your existing `10-pool.md` / `30-notes/`, or restart from Phase 0): observe the orchestrator launching sub-agents one by one → sub-agents running in the background → reports returning → stopping at the G-outline gate to wait for you
3. Record problems found in the test run (which role's prompt is too weak, where the dispatch lost context) — **this is your pitfall-avoidance checklist for building next week's gap-analysis multi-agent**
4. Compare against LiRA: which mechanics haven't you carried over yet (parallel generation of multiple sections, Zero-Shot CoT, Editor's truncated-continuation)? Write them into your improvement list

## Stuck?

- **The agent doesn't appear in the list** → check the file location: it must be under `.opencode/agents/review-gen/`; after saving the config hot-reloads, use `/reload` to force it; confirm the frontmatter has no syntax errors (YAML needs a space after colons)
- **The orchestrator can't launch sub-agents** → check whether its permissions resource is written as `review-gen/`* (include the ID prefix); remember "last match wins" — the allow rule must come after the deny
- **The Reviewer actually edited the manuscript** → check whether its permissions are missing `edit: deny`; also check whether the global config grants an overly broad allow (global rules come first; agent rules can narrow them further)
- **A sub-agent hasn't moved for ages** → running **in the background is normal** for sub-agents; the parent receives the report when the child goes idle; if it's truly stuck, check the subagent status in the session
- **The orchestrator says it can't find the review/ directory** → normal behavior: it will delegate Audit Scribe to auto-create the `review/` skeleton in the current directory and start from Phase 0. If you actually meant to run it in another project (directory created in the wrong place), tell the orchestrator to stop, delete the mistakenly created `review/`, exit the session, and restart OpenCode at the correct project root (the working directory is fixed at startup and can't be switched within a session)
- **Don't know what to write in the system prompt** → go back to your W3 skill's corresponding phase file — you already wrote this role's persona; now you're just moving it into a separate file
- **A permission rule isn't taking effect** → check the order: broad rule (`"*"`) first, exception after, **last match wins**; `resource` supports wildcards, and path-type resources expand `~` and `$HOME`

## Observation and Logging

1. **Dispatch experiment**: deliberately give the orchestrator a vague instruction; watch how it decomposes it and what context it passes to the sub-agents — the quality of context passing sets the ceiling of the multi-agent system
2. **Permissions experiment**: temporarily remove reviewer's edit deny and let it review — will it "conveniently" edit the manuscript? Then put it back. This experiment shows you why discipline can't rely on prompts alone
3. **Gate experiment**: reject twice in a row at the G-outline gate and watch how the outline iterates — the value of a gate is most obvious "when you overturn it"
4. **Single-session comparison**: run the same review task once with the W3 skill in a single session and compare against the agents version — score it on three dimensions: context length, role bleed-through, and audit-trail completeness

## Lab Deliverables

- The 7 role files in `.opencode/agents/review-gen/` (frontmatter + complete system prompt)
- Test-run log (at least one complete interaction through the G-outline gate)
- Result notes from the 4 observation/logging experiments above (material for the reflection journal)
- The review-gen agents version produced by this lab is part of the final assignment "agents configuration"; the gap version (1 main + 7 sub-agents) is built on top of the Section 3 role table

## Self-Check Against the W3 Skill / LiRA

| Dimension | W3 skill | Agents version (this lab) | LiRA paper |
|---|---|---|---|
| Orchestrator | You (walking the six steps by hand) | orchestrator (primary) | LangGraph code orchestration |
| Role prompts | Phase files loaded on demand | One independent system prompt per role | One independent prompt per agent |
| Gates | SKILL.md procedural convention | Orchestrator permissions + prompt discipline | None (fully automatic, machine decisions) |
| Audit trail | decisions.md kept manually | Audit Scribe as the sole write entrance | Agent memory (Reflexion) |
| Parallelism | None | Optional (after-class extension) | Subsection Writer in parallel |
| Retrieval | Zotero MCP semantic search | Researcher calls Zotero MCP | FAISS self-built index |

Design self-check: in which rows does your agents version hold the line on human-in-the-loop (what LiRA lacks)? Which rows haven't caught up with LiRA yet (parallelism, CoT)? — the former is your design stance; the latter is your improvement list.

## References

- [OpenCode Agents official documentation](https://opencode.ai/docs/agents/) (the sole authoritative source for this lab: semantics and examples of the mode/permissions/description fields)
- LiRA: Go, G. H. T., Ly, K., Søgaard, A., Tabatabaei, S. A., de Rijke, M., & Chen, X. (2026). "LiRA: A Multi-Agent Framework for Reliable and Readable Literature Review Generation." *AAAI 2026* (course Zotero library `2YMTGBCU`; [arXiv:2510.05138](https://arxiv.org/abs/2510.05138))
- Your W3 assets: `.opencode/skills/review-gen/` (SKILL.md + phase files — the source of this lab's role personas)