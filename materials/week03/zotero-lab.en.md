# Week 03 In-Class Lab: Zotero MCP

> **Class progress**: W3 Session 1 already covered the core of this lab — **Step 6** (AI duplicate check + batch tagging, Session 1 step 1), **Steps 4–5** (verify the connection and the find→read→annotate pipeline, Session 1 step 3), and a first taste of semantic search in Step 8 (a 2-minute teaser at the end of Session 1, revisited when RAG principles are covered in Session 2). Installation/config (Steps 1–3) and write authorization (Section 6.1) should be completed before class. This document is for after-class deepening: continue from **Step 5** (deep-reading techniques for literature search and reading), the complete organization workflow in Step 6, and the semantic-search configuration and build in Step 8 (the index was already built before Sessions 2 and 3).

## Lab Objectives

Connect your Zotero literature library to OpenCode so the AI can directly search, read, and annotate your literature, and see how MCP turns a local tool into the AI's "hands and eyes".

> **Course convention: all commands run inside OpenCode** — tell the AI "run XXX" and the AI executes it via the shell. The benefit: environment variables are injected uniformly by `opencode.jsonc`, so there is no "the terminal can't read the config" divergence (see the environment-isolation note in 8.3).

## Background Concepts

- **MCP (Model Context Protocol)**: the standard protocol through which AI assistants communicate with external tools. The AI invokes tools (search, read, write) through MCP; no manual copy-pasting by you.
- **Zotero MCP** ([github.com/54yyyu/zotero-mcp](https://github.com/54yyyu/zotero-mcp)): exposes your Zotero literature library as MCP tools, so the AI can search items, read full-text PDFs, extract annotations, and add items by DOI.
- **Local mode** (`ZOTERO_LOCAL=true`): reads the local `zotero.sqlite` directly — offline, fast, no API key needed.

## Lab Steps

### Step 1: Prepare Zotero

1. Make sure Zotero is installed and running (installed in W1)
2. Open **Settings → Advanced** and check *Allow other applications on this computer to communicate with Zotero*
3. Confirm the W2 items are imported (≥20); in the W3 class you will de-duplicate and tag them

### Step 2: Install zotero-mcp

Activate `.venv` in the project root (see `weeks/week02/venv-setup.md`), then install:

```bash
.\.venv\Scripts\activate
python -m pip install zotero-mcp-server
```

Acceptance check:

```bash
zotero-mcp version
```

It should print `Zotero MCP v0.13.x` or higher.

### Step 3: Configure the OpenCode Connection

Add the zotero MCP server to `opencode.jsonc` in the project root:

```jsonc
{
  "$schema": "https://opencode.ai/config.json",
  "mcp": {
    "servers": {
      "zotero": {
        "type": "local",
        "command": ["zotero-mcp"],
        "environment": {
          "ZOTERO_LOCAL": "true",
          "PYTHONUTF8": "1"
        }
      }
    }
  }
}
```

> **On Windows, `PYTHONUTF8: "1"` is mandatory**. Windows' default stdout encoding is GBK; when zotero-mcp transmits literature data containing Chinese/emoji over stdout it crashes with a `UnicodeEncodeError`. Setting `PYTHONUTF8=1` forces Python to use UTF-8.

Field reference (see the [OpenCode MCP docs](https://opencode.ai/v2/docs/mcp-servers/)):

| Field | Purpose |
|---|---|
| `type: "local"` | Local stdio process; OpenCode starts and stops it automatically |
| `command` | Executable + arguments |
| `environment` | Environment variables injected into the subprocess, overriding inherited values |

### Step 4: Verify the Connection

1. Restart OpenCode (rerun the `opencode` command, or `/mcps` in the TUI)
2. Type `/mcps` in OpenCode; `zotero` should show status connected
3. Try a simple instruction:

```text
List all the collections in my Zotero library
```

The AI should call `zotero_list_libraries` or `zotero_get_collections` and return your list of collections. If you get an error, see "Stuck?" at the end.

### Step 5: Literature Search and Reading

Drive the AI to search and read literature with natural language, and experience "search-then-read instantly". A complete in-class operation has four actions: **find → read metadata → read full text → read annotations**; do them one by one in the order 5.1–5.4.

#### 5.1 Find: keyword search

```text
Search my Zotero library for the keyword "silicon samples" and list the titles and authors of the relevant items
```

The AI calls `zotero_search_items`. Every result carries an **Item Key** (8 characters, e.g. `5RXFETC2`) — all subsequent read operations locate items by this key, so note the keys down first.

**Acceptance check**: every item in the list has a title, authors, year, and Item Key.

Three search rules (stated in the tool description; easy pitfalls in class):

1. **Substring matching, not semantic matching**. `silicon samples` looks for a literal contiguous match in title/author/year; every additional word only **narrows** the results (AND semantics), never broadens them. Finding literature by "conceptual similarity" is what Step 8's semantic search is for.
2. **By default only metadata is searched** (title/author/year). To search the abstracts too, say "**search including abstracts**" — the AI will switch to `qmode: everything`.
3. **When a query misses, the tool self-rescues**: it automatically degrades to a simplified query, then to semantic search. So "no results" may mean it still missed after degrading — try shorter terms (keep a single content word) and retry.

#### 5.2 Read: metadata and abstract first, then full text

Metadata + abstract are cheap (a few hundred tokens); confirm first that this is the paper you want:

```text
Read the metadata and abstract of "Using large language models to generate silicon samples..."
```

The AI calls `zotero_get_item_metadata`.

Only go to full text once you confirm you want a close read — **a single call returns 10K+ tokens**:

```text
Read the full text of "Using large language models to generate silicon samples..."
```

The AI calls `zotero_get_item_fulltext`.

⚠️ **By default the full text returns only the first 10 pages**. A 17-page paper gets cut off mid-way; the output ends with `TRUNCATED`, `pages 1-10 of 17`, and a prompt to continue reading — this is not a failure, it is a token-explosion safeguard. Just say:

```text
7 pages are left; continue reading to the end
```

The AI calls `zotero_read_pdf_pages(start_page=11, end_page=17)` to finish (page numbers are physical PDF pages, 1-based).

**Two token-saving habits**:

- If you only want a specific passage from the full text → don't read the whole thing; say "find the paragraphs about XX in [paper]" and let the AI locate them with semantic search (pairs with Step 8)
- If you want to see the structure before deciding what to read → say "list the table of contents of this PDF"; the AI calls `zotero_get_pdf_outline` (a few hundred tokens, two orders of magnitude cheaper than full text)

#### 5.3 Read: extract highlight annotations

Keep asking on the paper you just read (the AI reuses the Item Key from the conversation):

```text
What highlights did I make in this paper?
```

The AI calls `zotero_get_annotations`, returning for each highlight its **page number, color, highlighted text**, plus any comments attached to the annotation.

**In-class verification (feel the immediacy of the direct connection to the live library)**:

1. Ask the first time and note the result (say, 1 highlight)
2. Go to the Zotero reader and highlight another sentence in this PDF
3. Return to OpenCode and ask the exact same question again → the new highlight should appear (say, now 2)

Ask the same question again after a while and the result may differ — **this is exactly the difference between MCP's direct connection to the live library and RAG's pre-built snapshot**; it feeds reflection question 2 in Step 7.

Summarize annotations across multiple papers in one go:

```text
Summarize all my highlights and notes in [some collection] into a digest
```

The AI calls `zotero_synthesize_annotations` — it only collects and groups material by paper, and **does not call an LLM**; the review-style synthesis is done by the AI itself once it has the material.

#### 5.4 Full pipeline (follow along in class)

```text
1. Search my Zotero library for the keyword "silicon samples" and list the titles and authors of the relevant items
2. Read the abstract and full text of [some paper], and summarize its core argument (if the full text is truncated, continue reading to the end)
3. Extract the highlights of this paper and, together with the annotations, explain what I care most about in it
```

**Acceptance check**: the three rounds trigger, in order, `zotero_search_items` → `zotero_get_item_metadata` / `zotero_get_item_fulltext` (+ `zotero_read_pdf_pages` to continue) → `zotero_get_annotations`. At least 3 interaction screenshots count toward the lab deliverable.

#### 5.5 Tool quick reference

| What you say | Tool the AI calls |
|---|---|
| "Search XXX" | `zotero_search_items` |
| "Search XXX including abstracts" | `zotero_search_items` (qmode=everything) |
| "Find papers by author XXX / from year YYYY" | `zotero_search_items`, `zotero_advanced_search` |
| "Read the abstract of this paper" | `zotero_get_item_metadata` |
| "Read the full text of this paper" | `zotero_get_item_fulltext` (first 10 pages only) |
| "Continue reading / read pages 3-5" | `zotero_read_pdf_pages` |
| "List the TOC of this PDF" | `zotero_get_pdf_outline` |
| "Extract the highlight annotations" | `zotero_get_annotations` |
| "Summarize the annotations" | `zotero_synthesize_annotations` |

### Step 6: AI-Assisted Library Organization

This is the AI-enhanced version of W3 plan.md Section 1, "Library organization and de-duplication":

```text
1. Check whether my Zotero library contains duplicate items and list the suspected duplicates
2. Classify the items tagged "todo" by methodology type and output a table
3. Tag all the W2-imported items that have no tags with "unsorted"
```

Corresponding tools (verified against the 41 tools of v0.13 — **there is no `zotero_find_duplicates`, and no tool that merges duplicates**; item 1 must be achieved by the AI combining tools):

| What you say | Tool the AI calls | Notes |
|---|---|---|
| "Check for duplicates" | `zotero_advanced_search` (or `zotero_export_bibliography` to export BibTeX) + AI script to compare | No dedicated duplicate-check tool; the AI pulls metadata for the whole library, groups by **normalized title / DOI**, and outputs suspected duplicate groups |
| "Items tagged XXX" | `zotero_search_by_tag` | The tag must already exist in the library, otherwise it returns `No items found` |
| "Tag a batch of items" | `zotero_batch_update` (`add_tags`) | One call tags a whole batch — far faster than calling `zotero_update_item` item by item |
| "Tag this one item" | `zotero_update_item` (`add_tags`) | Single-item modification. ⚠️ the `tags` parameter is a **full replacement**; use `add_tags` to append |
| "Merge the duplicates" | No MCP tool → do it in the Zotero UI | **Duplicate Items** view in the left sidebar; select and merge with one click |

**Instructor's test record (2026-11-24)**, for calibrating your expected results:

- **Item 1, duplicate check**: a sweep of 500+ items in the full library found **29 suspected duplicate groups** (e.g. 4 copies of *Mathematical discoveries from program search with large language models*, 4 copies of *NBER working paper series*, 3 copies of *A Turing test of whether AI chatbots are behaviorally similar to humans*). Most were duplicate imports from W2. **After detection, merge in the Zotero UI — don't let the AI delete directly**: delete/merge is destructive, so check manually first which copy carries the PDF and annotations.
- **Item 2, classification**: if you didn't create a "todo" tag in W2, this returns `No items found`. Either tag things in Zotero first and then run it, or let the AI demo with a tag that already exists in the library.
- **Item 3, tagging**: in the W2 window (11/17–11/23), 58 new items were added, of which **45 had no tags**. The right approach is to **pilot on 1 item first** (`zotero_update_item` + `add_tags`), confirm in Zotero that the tag appears, and only then let the AI use `zotero_batch_update` to tag the rest.

> **How do you locate "the items imported in W2"?** Zotero doesn't record "which week it was imported", but items have a `dateAdded` field. Just tell the AI the concrete dates, e.g. "W2 = items imported between 2026-11-17 and 2026-11-23", and the AI will use `dateAdded isAfter / isBefore` in `zotero_advanced_search` to select that batch of items.

#### 6.1 Write Authorization (must be done once before any write operation)

Item 3 above (batch tagging) is a **write operation** — it modifies your Zotero library. Zotero's local API is read-only by default; writing requires a separate one-time authorization. (Item 1, the duplicate check, is read-only; item 2 is read-only unless you let the AI create tags for you; merging duplicates is done in the Zotero UI, not via MCP.)

Before starting, you can have the AI report the permission status once:

```text
Does my Zotero have write permission?
```

The AI calls `zotero_write_capabilities`; normally you should see `Mode: local` and `Running Zotero supports local writes: yes`.

**Why is authorization needed?** Zotero's local API is read-only by design, to prevent malicious programs from messing up your library. Zotero 10+ added local write endpoints, but the user must **explicitly authorize** an app before it can write — just like a mobile app requesting permissions: it can act only after you tap "Allow".

**Prerequisite**: Zotero 10 or newer. In Zotero click **Help → About Zotero** and confirm the version is ≥ 10. Older versions have no local write endpoint and can only use the Web API (which needs a cloud API key; not covered in this lab).

**Procedure**:

1. Make sure Zotero is running
2. Run in the terminal (with `.venv` activated):

```bash
zotero-mcp authorize-local
```

3. Zotero pops up a dialog with three buttons:

| Button | Meaning | Recommendation |
|---|---|---|
| **Always Allow** | Authorize once, valid forever; the key is stored in `~/.config/zotero-mcp/config.json` | ✅ **Pick this one** |
| **Allow** | Authorizes only this one time; expires when closed, not persisted | Not recommended — you'd have to click it every time |
| **Deny** | Denies authorization | — |

4. Click **Always Allow**
5. Verify the authorization succeeded:

```bash
zotero-mcp authorize-local --status
```

It should print something like `write path: local` or `can write: true`.

**Where is the authorization stored?** The key lives in a local file:

```
C:\Users\<username>\.config\zotero-mcp\config.json
```

Only you can read this file (owner-only permissions); it is not uploaded to the cloud and is unrelated to the API key for the Zotero website.

**If the authorization lapses** (you switched Zotero databases, reinstalled Zotero, etc.), just run `zotero-mcp authorize-local` again. To revoke the stored key completely:

```bash
zotero-mcp authorize-local --revoke
```

Or in Zotero: **Settings → Advanced → Clear Write Authorizations**.

**You can still use it without authorizing**: item 1 (find duplicates) and item 2 (search by tag) are read-only operations and need no authorization. Only **writes via MCP**, such as tagging or adding items, require it; merging duplicates is done in the Zotero UI and is unrelated to authorization. If you only do search and reading, skip this section.

> You can also have the AI call the `zotero_authorize_local_writes` tool directly in the conversation to trigger the same dialog — same effect as the command line. See the [configuration docs](https://github.com/54yyyu/zotero-mcp/blob/main/docs/configuration.md#local-write-support).

### Step 7: Comparison and Reflection

After completing the operations above, answer the following questions (write them in your lab record):

1. **MCP vs manual**: compared with "manually export PDFs → upload them to an online AI Q&A tool", which steps does letting the AI read Zotero directly save? In which scenarios is manual actually better?
2. **MCP vs RAG** (compare with `RAG-lab.md`): MCP direct connection is real-time retrieval from the live library; RAG pre-embeds and then does semantic search. What are the respective strengths and weaknesses of the two for "finding a paper I know exists" versus "finding papers conceptually similar but unknown to me"?
3. **Which route for writing a review**: in your research area, which route suits literature review writing better? Why?

### Step 8: Vector Search (Semantic Search)

**First, understand: what is vectorization (embedding)?** You feed a piece of text to an **embedding model**, and it outputs a fixed-length list of floats (a vector) — think of it as the text's "coordinates" in a high-dimensional semantic space. Texts with similar meanings have nearby coordinates; unrelated ones are far apart: "digital divide" and "digital inequality" differ in wording, yet their vector distance is small. "Finding related literature" then becomes a geometry problem: vectorize your question too, and just find the **nearest neighbors** in the vector store — no literal keyword matching required.

The keyword search in Step 5 is "literal matching" — rephrase it and it finds nothing. zotero-mcp also supports **semantic search**: vectorize the full text of your literature into a vector store and rank by conceptual similarity, so it can find papers "worded differently but conceptually close".

#### 8.1 Install the Semantic Search Components

The base `zotero-mcp-server` package does not include the semantic-search dependencies; you need the extra `[semantic]` extras:

```bash
.\.venv\Scripts\activate
python -m pip install "zotero-mcp-server[semantic]"
```

> `[semantic]` is pip's **extras syntax**: `pyproject.toml` declares this group of optional dependencies — including `chromadb` (the vector database), `sentence-transformers` (the local embedding model), and more — and pip installs them all into `.venv`.

#### 8.2 Choose an Embedding Model

Configured via the environment variable `ZOTERO_EMBEDDING_MODEL`; five embedding sources are supported:

| Value | Model | What you need | Best for |
|---|---|---|---|
| `default` (unset) | ChromaDB's built-in ONNX `all-MiniLM-L6-v2` | No API key; auto-downloaded on first run (~80MB, Chroma CDN — can be extremely slow in China in our tests) | Fallback: zero-config route when the network is good |
| `openai` | `text-embedding-3-small` | `OPENAI_API_KEY` | Good quality, costs money, needs internet |
| `gemini` | `gemini-embedding-001` | `GEMINI_API_KEY` | Good quality, free tier from Google |
| `ollama` | `qwen3-embedding`, etc. | Run a local Ollama service | Fully offline, needs a GPU |
| Any HF model name (e.g. `sentence-transformers/all-MiniLM-L6-v2`) | Run locally by `sentence-transformers` | No API key; downloaded from HF Hub on first run (can go through a mirror) | **Recommended for this course**: Chinese-optimized options available, reuses the cache already downloaded in RAG-lab.md, and supports model-swap comparison experiments |

> **This course standardizes on the HF route** (last row of the table) — it shares the same model cache as RAG-lab.md, and on Chinese networks it can go through the hf-mirror mirror (Chroma's S3 in `default` measured at only a dozen kB/s in China). See 8.4 for a configuration example.

Add one line to the zotero environment variables in `opencode.jsonc`:

```jsonc
"environment": {
  "ZOTERO_LOCAL": "true",
  "PYTHONUTF8": "1",
  "ZOTERO_EMBEDDING_MODEL": "sentence-transformers/all-MiniLM-L6-v2"
}
```

> **What does the `environment` field mean?** It holds the environment variables OpenCode injects when it starts the zotero-mcp subprocess — equivalent to typing `set ZOTERO_EMBEDDING_MODEL=...` in the terminal before launching, except OpenCode does it automatically. The three variables:
>
> | Variable | Purpose |
> |---|---|
> | `ZOTERO_LOCAL=true` | Use local mode: read the local `zotero.sqlite` and Zotero's local API; no cloud connection |
> | `PYTHONUTF8=1` | Force Python to use UTF-8 encoding (Windows' default GBK crashes; see Step 3) |
> | `ZOTERO_EMBEDDING_MODEL=...` | Which embedding model semantic search uses: an HF model name goes through sentence-transformers; if unset it falls back to Chroma's built-in ONNX model |

#### 8.3 Who Downloads the Model Weights, and Where Are They Stored?

First distinguish two levels:

- **Python packages** (the `chromadb`, `sentence-transformers` code) → installed by **pip** from PyPI, i.e. the `[semantic]` command above
- **Model weights** (the neural-network parameters, tens to hundreds of MB) → **downloaded automatically by the library on first run**, not installed by pip

Where the weights come from and where they land **depends on the embedding source you pick — the two paths are completely different**:

| Embedding source | Who downloads | Download source | Cache location | Weight file name |
|---|---|---|---|---|
| `default` | ChromaDB | Chroma's S3 CDN | `C:\Users\<username>\.cache\chroma\onnx_models\all-MiniLM-L6-v2\` | `model.onnx` (~80MB) |
| HF model name | `sentence-transformers` | Hugging Face Hub | `C:\Users\<username>\.cache\huggingface\hub\models--<org>--<name>\snapshots\<hash>\` | `model.safetensors` |

The flow is always: you run `zotero-mcp update-db` → the library finds no local weights → downloads automatically → caches to the location in the table → never downloads again afterwards.

> The two cache directories are independent and **the files are not interchangeable**: `default`'s ONNX weights and HF's safetensors are two different files, and switching embedding sources triggers a re-download. `SentenceTransformer("all-MiniLM-L6-v2")` in RAG-lab.md takes the HF path; although zotero-mcp's `default` ONNX path is the same model by name, the format and storage location differ.

> **Two practical points for the HF path**:
>
> 1. **How to write the model name**: just write the repo ID (`sentence-transformers/all-MiniLM-L6-v2`), not an absolute path. `sentence-transformers` first checks the local cache under this name (`models--sentence-transformers--all-MiniLM-L6-v2`; the `/` in the repo ID is automatically converted to `--`) — on a hit it loads with zero download; only on a miss does it download from HF Hub.
> 2. **Once the cache is in place, add `"HF_HUB_OFFLINE": "1"`**: skip online version checks and use the cache directly, saving the ~100-second huggingface.co timeout-and-retry at every startup (mandatory when direct access from China fails). Note: **do not set it before the first download** — it turns "cache miss → go download" into an immediate error. Correct order: configure `HF_ENDPOINT` and download once via the mirror → then add `HF_HUB_OFFLINE`.
>
> ⚠️ **CLI vs OpenCode environment isolation**: the `environment` in `opencode.jsonc` only applies to the MCP servers launched by OpenCode; when you run `update-db` manually in a terminal, it **is not visible**. **This course standardizes on having the AI run commands inside OpenCode** (see 8.5), which sidesteps the issue entirely; if you really want to open a terminal yourself, pick either fix:
>
> - Set a user-level environment variable (recommended; both the CLI and OpenCode see it): `[Environment]::SetEnvironmentVariable("ZOTERO_EMBEDDING_MODEL","sentence-transformers/all-MiniLM-L6-v2","User")` — **reopen the terminal** afterwards for it to take effect
> - Or set it manually before running the CLI: `$env:ZOTERO_EMBEDDING_MODEL="sentence-transformers/all-MiniLM-L6-v2"`

#### 8.4 Chinese Networks: Mirrors and Slow-Download Workarounds

**`HF_ENDPOINT` only helps the HF path** — it is an environment variable officially supported by Hugging Face, pointing at the Chinese mirror `hf-mirror.com`. `default` goes through Chroma's S3 CDN and **gets no speedup from it**.

| Your embedding source | What to do when downloads are slow / blocked |
|---|---|
| `default` (Chroma S3) | Retry; or switch to an HF model name + mirror (below) |
| HF model name / RAG-lab.md | Add `"HF_ENDPOINT": "https://hf-mirror.com"` to `opencode.jsonc` (for the first download) |

To take the HF path (this course's mainline), set `ZOTERO_EMBEDDING_MODEL` to a concrete model name. For the **first download**, use the mirror configuration:

```jsonc
"environment": {
  "ZOTERO_LOCAL": "true",
  "PYTHONUTF8": "1",
  "ZOTERO_EMBEDDING_MODEL": "sentence-transformers/all-MiniLM-L6-v2",
  "HF_ENDPOINT": "https://hf-mirror.com"
}
```

> **After the first download completes**, replace `HF_ENDPOINT` with `HF_HUB_OFFLINE` (the model is already cached; no online verification needed, and startup is much faster):

```jsonc
"environment": {
  "ZOTERO_LOCAL": "true",
  "PYTHONUTF8": "1",
  "ZOTERO_EMBEDDING_MODEL": "sentence-transformers/all-MiniLM-L6-v2",
  "HF_HUB_OFFLINE": "1"
}
```

> If you have no network concerns, or want a Chinese-optimized model, just change the model name to `BAAI/bge-small-zh-v1.5` (it needs downloading on first run).

> ⚠️ Switching embedding model = switching vector space; an index already built cannot be reused. zotero-mcp detects the model change and automatically resets the collection, requiring a rebuild (`update-db --force-rebuild`). **Pick the model from the start** — don't switch after building the index.

#### 8.5 Build the Vector Index

> **This course standardizes on running commands inside OpenCode**: just tell the AI "run `zotero-mcp update-db --fulltext` to build the semantic index", and the AI executes it via the shell. Environment variables are injected from `opencode.jsonc` and are inherently consistent, so there is no CLI-vs-OpenCode environment divergence (see the isolation note in 8.3 — that only affects the scenario where you open a terminal and run it manually).

Once installed, build the index once (chunk the full texts, embed, store in ChromaDB):

```text
Run zotero-mcp update-db --fulltext to build the semantic index
```

| Flag | Purpose |
|---|---|
| `--fulltext` | Extract full-text PDFs for embedding (without it, only metadata is indexed and semantic search performs poorly) |
| `--force-rebuild` | Force a full rebuild (when the index is broken) |

> ⚠️ **Before running, have the AI execute `zotero-mcp db-status` and confirm `Embedding model` matches what you configured in `opencode.jsonc`** — with a mismatched model it will silently build the index with the wrong model; later, a query detects the model change and the index is automatically reset, wasting the embeddings of hundreds of papers. If it shows `Embedding model: default` but you configured an HF model name → the command ran in a terminal that can't read the config; go back to OpenCode and have the AI run it.

- Instructor's test (2026-11-24): 690 candidates, 687 items to index after de-duplication; the first build took roughly a few to a dozen-plus minutes (model already cached, local CPU embedding); 19 attachments yielded no extractable text + 49 attachments had no text, counted as metadata-only — all normal
- Afterwards, whenever Zotero gains new items, just run `zotero-mcp update-db` again for an incremental update
- Check the index status: have the AI run `zotero-mcp db-status`; when done, `Document count` should be close to your library size

#### 8.5.1 Where Does the Index Live? (Three Storage Locations, Each With a Job)

After update-db runs, there are actually **three** things working together on your machine, with different locations and roles:

| Thing | Location | Role | Size in the instructor's library |
|---|---|---|---|
| Original literature library | `C:\Users\<username>\Zotero\` (zotero.sqlite + storage) | Zotero's own data; MCP reads it via direct connection | — |
| Model weights | `C:\Users\<username>\.cache\huggingface\hub\` (see the 8.3 table) | The "formula" used to compute vectors | 86.7 MB |
| **Vector index** | `C:\Users\<username>\.config\zotero-mcp\chroma_db\` | **The computed results** (vectors + indexed text/metadata) | **11.4 MB** |

The index directory looks like this (this is what `Database path` in the `db-status` output refers to):

```
C:\Users\<username>\.config\zotero-mcp\chroma_db\
├── chroma.sqlite3                       11.25 MB  Main store: vectors + metadata + document text for 687 entries
└── 184a5ba4-...\                        HNSW vector index structure (the data structure used for approximate nearest-neighbor retrieval)
    ├── data_level0.bin
    ├── header.bin
    ├── length.bin
    └── link_lists.bin
```

Three takeaways:

1. **Why is it so small**: 687 papers × 384 dimensions × 4 bytes (float32) ≈ 1 MB of raw vectors; the rest is the indexed text and metadata. **The model (86.7MB) is not in the index** — it is the "formula"; the index is the "computed answer", and the two are stored separately (see the 8.3 table).
2. **Not in the project, not in `.venv`**: the index lives in the zotero-mcp config directory under your user profile — when you switch computers or reinstall the OS, the index doesn't travel with the project; you need to rerun `update-db` to rebuild (luckily it takes minutes, and the vectors are derived from the literature library, so rebuilding loses nothing).
3. **Delete it to reset**: to rebuild the index from scratch, delete the entire `chroma_db\` folder and run `update-db --fulltext` — no risk whatsoever.

#### 8.6 Semantic Search in Natural Language

Once the index is built, just ask in natural language:

```text
Which papers in my library discuss "information aggregation in collective decision-making"?
```

The AI will call the `zotero_semantic_search` tool and return items ranked by semantic similarity — no exact title or keyword match needed; conceptual proximity is enough.

#### 8.7 Keyword Search vs Semantic Search

| | Keyword search (`zotero_search_items`) | Semantic search (`zotero_semantic_search`) |
|---|---|---|
| Principle | Literal matches in title/tags/full text | Full texts embedded as vectors, ranked by semantic similarity |
| Strengths | Precise; fastest when you know the keywords | Finds papers "conceptually close but worded differently" |
| Weaknesses | Rephrase it and it finds nothing | Depends on embedding-model quality; requires an index first |
| Typical scenario | "Find the paper Attention Is All You Need" | "Find literature at the intersection of deliberative democracy and digital media" |

#### 8.8 Relationship to the Local RAG in RAG-lab.md

This is essentially the **automated version** of the RAG route in `RAG-lab.md` — zotero-mcp packages the whole "chunk → embed → store in vector DB → retrieve" pipeline, so you don't have to write the embedding + storage code yourself:

| | RAG-lab.md (hand-written RAG) | zotero-mcp semantic search |
|---|---|---|
| Embedding | Local `sentence-transformers` (HF path, same model) | Local `sentence-transformers` (HF path) |
| Vector DB | ChromaDB | ChromaDB |
| Source of literature | Built-in sample texts in the script | Direct connection to the Zotero library |
| Maintenance | Write your own code | One command: `zotero-mcp update-db` |
| Controllability | High (model, chunking strategy adjustable) | Low (packaged) |

## Lab Deliverables

- The `opencode.jsonc` configuration (including the zotero MCP section)
- Screenshots of 3+ natural-language → AI-calls-zotero-tool interactions
- Step 7 reflection record (2–3 sentences per question, 3 questions)
- **Optional (Step 8)**: screenshot of the semantic-search index build + screenshot of one semantic-search interaction

> **Next step**: use this MCP pipeline to generate a review — see `review-gen-lab.md` (design your own human-in-the-loop review-gen skill: search → screen → extract → organize → generate → review; you design the gates and make the adjudications).

## Stuck?

- **`/mcps` shows zotero not connected / fail**
  - Confirm Zotero is running: look for the `zotero.exe` process in Task Manager
  - Confirm the local API is on: visit `http://localhost:23119/api/users/0/items?limit=1` in a browser; it should return JSON
  - Confirm `zotero-mcp` is installed in `.venv`: `zotero-mcp version` runs
  - **Windows crash / no output**: check that `opencode.jsonc` has `"PYTHONUTF8": "1"` (without it, it always crashes)
- **Connects but tool calls error out**
  - Look for `UnicodeEncodeError` in the error → confirm the `PYTHONUTF8` environment variable
  - Write rejected (`write capabilities: none`) → run `zotero-mcp authorize-local` to authorize, and pick **Always Allow** in the dialog (details in Section 6.1)
  - Authorized but writes still fail → confirm Zotero version ≥ 10 (older versions don't support local writes); or rerun `zotero-mcp authorize-local --revoke` and re-authorize
  - Can't find items → confirm the items really are in Zotero, and the library isn't empty
  - AI says "there is no `zotero_find_duplicates` tool" → normal; v0.13 doesn't have it; have it use `zotero_advanced_search` to pull the whole library and then compare titles/DOIs (see the Step 6 tool table)
- **Can't install zotero-mcp-server**
  - Confirm `.venv` is activated: the terminal prefix shows `(.venv)`
  - Network problems: switch to a hotspot; if pip is too slow add `-i https://pypi.tuna.tsinghua.edu.cn/simple`
- **Semantic search unavailable / `Semantic search is not available`**
  - The `[semantic]` components aren't installed: `python -m pip install "zotero-mcp-server[semantic]"`
  - `update-db` hangs or times out: `default` goes through Chroma's S3 CDN (measured extremely slow in China) → switch to an HF model name + `"HF_ENDPOINT": "https://hf-mirror.com"` (see 8.4); only the HF path benefits from the mirror
  - Not enough disk space: model ~90MB + index (~2MB per hundred papers, see 8.5.1) — the space requirement is far smaller than you'd think; just confirm there's enough
  - First run being slow is normal: it downloads the model + runs full-text embedding; later incremental updates are fast
- **db-status / update-db stuck on `Could not reach the Hub` / `Retrying`**
  - It's checking model versions online; direct access to huggingface.co times out in China → once the cache is in place add `"HF_HUB_OFFLINE": "1"` (see 8.3)
  - You see `offline mode is enabled` → **not an error**; it's the sign that offline mode loaded successfully from the cache
  - First download fails with an offline error → remove `HF_HUB_OFFLINE` first, configure `"HF_ENDPOINT": "https://hf-mirror.com"` and download once (see 8.4)
  - `db-status` shows `Embedding model: default` but you configured an HF model name → the command ran in a terminal that can't read the `opencode.jsonc` environment variables; have the AI run it inside OpenCode (the course-standard way), or set a user-level environment variable per 8.3
- Still stuck → ask the AI (attach the error) → ask a classmate for help → raise your hand for the instructor

## References

- Zotero MCP project: [github.com/54yyyu/zotero-mcp](https://github.com/54yyyu/zotero-mcp)
- Zotero MCP tool list: [docs/tools.md](https://github.com/54yyyu/zotero-mcp/blob/main/docs/tools.md)
- Zotero MCP configuration: [docs/configuration.md](https://github.com/54yyyu/zotero-mcp/blob/main/docs/configuration.md)
- OpenCode MCP configuration: [opencode.ai/v2/docs/mcp-servers](https://opencode.ai/v2/docs/mcp-servers/)
- This project's `opencode.jsonc`: repository root
- Python environment convention: `AGENTS.md` → "Local Python environment" section