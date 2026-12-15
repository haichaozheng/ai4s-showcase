# Turning Retrieval Scripts into a Skill (In-Class Lab Guide)

> Companion lab guide for Section 3. Goal: upgrade the retrieval scripts you wrote in Section 2 into a
> **reusable skill** — learn "why a skill is needed, what a skill is made of, how to build one from scratch, and how to quality-check and improve it."
> For script development see `opencode-search-lab.md`; for the class outline see `lab.md`.

---

## 0. Why You Need a Skill: One-Off Script → Parameterized Script → Skill

| Form | After running | Next time you need it |
|---|---|---|
| One-off script | Sinks to the bottom of the directory and gets slowly forgotten | Ask the AI to rewrite one (re-explain the whole workflow) |
| Parameterized script | Reusable, but **only you** know how to use it | You still run it manually; switch computers or classmates and it breaks |
| **skill** | `SKILL.md` clearly states "when to use it, how to use it, what the conventions are" | Say "search the literature for me" to opencode — it **triggers automatically** and is reusable across projects |

The value of a skill is more than convenience: it turns the methodology you learned in Section 1 (how to design a search string, what an audit trail must contain,
where the boundaries lie) **into a fixed asset** — you, your classmates, and future AI sessions all work by the same conventions.

---

## 1. Dissecting a Skill (Live Example: the Course Skill)

Start with a real sample. In opencode, type:

```text
Read the SKILL.md under .opencode/skills/search-paper-ai4s-class/ and
explain its structure to me: ① what in the frontmatter is responsible for "making the AI remember when to use it";
② how the body defines the workflow and default commands; ③ where the boundaries (what it does / doesn't do) are written.
```

After reading it, you should be able to point out its three structural blocks (your own skill should have them too):

```
.opencode/skills/search-paper-ai4s-class/
├── SKILL.md     ← the only required file: frontmatter (metadata) + body (usage instructions)
└── scripts/     ← executable scripts (unified entry point search.py + three source clients)
```

- **The `description` in the frontmatter is the only trigger lever**: state the use case clearly
  ("multi-source retrieval, three-source comparison, raw literature library"), the trigger keywords ("search papers
  with arxiv/scholar/wos"), and what it explicitly does not do ("no CNKI, no Zotero import")
- **The body holds the conventions**: workflow (confirm search string → construct → run → compare),
  default commands, parameter table, how results are presented
- **Boundaries are written into the skill itself**: "humans set inclusion/exclusion criteria; this skill only retrieves and dedupes" —
  this is the methodology made concrete, not optional pleasantries

### Acceptance Checkpoints

- [ ] You can explain: why does `description` decide triggering, while the body does not?
- [ ] You can point to the sentence in the course skill that embodies "AI executes, humans set the standards."

---

## 2. Lab 1 · Build a Personal Retrieval Skill from Scratch with skill-creator

**Raw material**: the three scripts you wrote in Section 2 (`my_arxiv_search.py` / `my_scholar_search.py`
/ `my_wos_search.py`). If you didn't finish them, dissect and rebuild from the course skill as your case — don't force it.

Build in four steps: **① define boundaries → ② draft SKILL.md (humans edit the trigger words) → ③ absorb the scripts → ④ live test**.
Let skill-creator guide you (type into opencode, adapting it to your actual situation):

```text
Use skill-creator to help me turn my retrieval scripts into a skill. Requirements:

1. Raw material: my_arxiv_search.py / my_scholar_search.py /
   my_wos_search.py in the current directory (they call arXiv / Google Scholar / Web of Science
   respectively and output CSVs with query/source/retrieved_at audit-trail columns)
2. Skill name: my-paper-search, placed in .opencode/skills/my-paper-search/
3. Before doing anything, confirm the boundaries with me:
   Do — three-source retrieval, audit-trail CSV, multi-source coverage comparison
   Don't — CNKI, importing into Zotero, deciding inclusion/exclusion criteria for me (humans set the standards)
4. The description in SKILL.md must clearly state the use case and trigger keywords (e.g.
   "search literature, find papers, multi-source retrieval, my-paper-search");
   show me the draft first — I'll edit it before you continue
5. Absorb the three scripts into scripts/ and make a unified entry point search_all.py,
   selecting data sources with --sources arxiv,scholar,wos
```

**In this step the human is the lead**: the machine drafts, you check:

- The trigger words in the description — think about how you would actually phrase it ("help me search the literature,"
  "find papers on the topic of XX"); will that trigger it? Too narrow means missed triggers, too wide means false triggers — neither works
- The boundaries — do they match your research habits? Be explicit about how Chinese-language literature is handled
- Default parameters — `--limit`, year lower bound; write the defaults you use most often

### Acceptance Checkpoints

- [ ] `.opencode/skills/my-paper-search/` contains `SKILL.md` and `scripts/`
- [ ] The description contains at least 3 trigger words you would actually say out loud
- [ ] The unified entry point runs: `python .opencode/skills/my-paper-search/scripts/search_all.py --query "your-search-term" --sources arxiv`

---

## 3. Live Trigger Test + Multi-Source Hands-On

**Open a new opencode session** (important: an old session carries context, so the trigger can't be tested fairly), and type:

```text
Help me search the literature: use "keywords for your research topic" as the search string, query all three sources, 20 results per source
```

- [ ] opencode **automatically** used your `my-paper-search` (instead of writing a new script on the spot) — trigger successful
- [ ] Trigger failed? Edit the `description` (add scenario descriptions and keywords) and test again — the description is the
      only lever, which is exactly what the quality check in step 4 focuses on

After a successful trigger, do the **multi-source hands-on** and fill in the three-source comparison table (an advanced version of the Section 2 comparison table, with your own data):

| Comparison item | arXiv | Google Scholar | Web of Science |
|---|---|---|---|
| Hits (same search string) |  |  |  |
| Entries with citation counts |  |  |  |
| Entries with abstracts |  |  |  |
| Example of a source-unique paper (missing from the other sources) |  |  |  |

And mark the **dedup field priority**: DOI → arXiv ID → normalized title (why this order?
The same paper has different metadata completeness across the three sources — think about it).

---

## 4. Lab 2 · Quality Check and Improvement: "Peer Review" for an AI Product

Finishing a skill doesn't mean it's good — just like a paper goes out for review, give your skill a round of health checks:

```text
Use skill-quality-reviewer to run a quality check on .opencode/skills/my-paper-search,
and explain the report to me clearly: which items have problems, why they count as problems, and how to fix them.
```

After reading the report, land the improvements:

```text
Use skill-improver to improve .opencode/skills/my-paper-search according to the quality-check report above,
and after the changes, list which suggestion from the report each change corresponds to.
```

Then **swap seats with your neighbor** and test each other's skill trigger accuracy: each person prepares 3 phrasings
(1 standard phrasing, 2 colloquial variants, e.g. "help me find recent papers in the XX area"),
and tests them on the other person's machine in a new session — how many times did it trigger?

> 💡 The philosophy of this round is the same as publishing a paper: **write → submit for review → revise**.
> skill-quality-reviewer is the reviewer, skill-improver is the one executing the revision,
> and seat-swap testing is the pre-defense. Phrasings that fail to trigger and redundant explanations get cut in this round.

### Acceptance Checkpoints

- [ ] You have a quality-check report, and every improvement suggestion has a corresponding implementation (or a stated reason for not changing it)
- [ ] In the seat-swap test, at least 2 of the 3 phrasings triggered; for any scenario where triggering failed, you've gone back and revised the description

---

## 5. Working with Your Own Skill: AI-Assisted Initial Screening

The audit-trail CSV the skill produces is perfect for initial screening. **First humans set the criteria, then let the AI execute**:

```text
Read the CSV my my-paper-search produced (the raw version before merging the three sources, no dedup).
My inclusion/exclusion criteria:
- Include: 2020 or later; directly relevant to "your research topic"; peer-reviewed journals or
  well-known preprint servers
- Exclude: pure news/blogs; general AI reviews only tangentially related to this topic
Label each entry by the criteria: to include / to exclude / undecided, each with one sentence of reasoning.
Don't decide for me; I'll spot-check and finalize.
```

After the AI finishes labeling: **spot-check 10 entries** and record how many you disagree with and why — a high disagreement rate means
the criteria are vague; go back, make the criteria concrete, and have the AI re-label, rather than hand-editing the results.

- [ ] You spot-checked 10 entries and have a sense of the agreement rate
- [ ] You can answer: why must the criteria be set "in advance," not after seeing the results? (Echoes
      Levy & Ellis "Testing for applicability")

---

## 6. Lab Deliverables (Ties into the W2 Deliverables and Homework)

1. **Personal retrieval skill**: `.opencode/skills/my-paper-search/` (SKILL.md + scripts/, including one round of quality-check improvement records)
2. **Three-source comparison table** (live-test data from Section 3)
3. **Literature-library CSV annotated with to-include / to-exclude / undecided**; if it has fewer than 20 papers, after class use your own
   skill to iterate the search string and fill it out (this also verifies your skill is truly reusable)

> Most of the optional bonus homework items (skill building + quality-check improvement) are already done in class;
> after class, just complete the literature top-up and run one more round of the reviewer, and record it.