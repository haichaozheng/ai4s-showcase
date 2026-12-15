# Week 03 In-Class Lab: Hand-Build a Minimal RAG

> This lab goes with Section 2 of `plan.md`, "Review writing conventions and minimal RAG
> hands-on". `zotero-lab.md` takes the MCP direct-connection route (AI searches Zotero for
> you); this lab takes the **hand-built RAG** route — you build chunking → embedding → storage
> → retrieval once yourself, to understand every step of RAG. **In W3 Section 2 class, everyone
> follows Steps 3–5 to get `rag_demo.py` running** (Steps 1–2 were completed before class:
> dependencies installed, scripts created, model folder distributed — zero downloads in class);
> for a comparison of the two routes see Section 8.8 of `zotero-lab.md`. After class, continue
> from Step 6 (observation notes) and the "Advanced" section.

## Lab Objectives

Build a working **interactive** semantic search demo in a few dozen lines of code — once it
runs, you can type questions and search continuously (press Enter for the default question,
press Enter again to exit), and understand how the "retrieval" part of RAG works.

## Background Concepts

RAG = Retrieval-Augmented Generation, three steps:

```
Your question → [Retrieval] find relevant passages in the literature library → [Augmentation] stuff the passages into the prompt → [Generation] the LLM answers based on the passages
```

This lab covers only the **retrieval** step (chunking → embedding → storage → retrieval); the
generation part is left to the LLM. Because retrieval is the core bottleneck of RAG — if
retrieval finds nothing, no matter how strong the LLM is, it cannot fabricate a reliable answer.

## About Sharing sentence-transformers Models

> **Can sentence-transformers models downloaded by different applications be shared?** Yes.
> Every program using `sentence-transformers` or `transformers` shares the same cache
> directory:
>
> ```
> C:\Users\<username>\.cache\huggingface\hub\
> ```
>
> This lab's script reuses it directly — zero extra downloads. The reverse also holds — if you
> ran this lab first and downloaded the model, zotero-mcp can use it too. The first download
> is slow; after that every application is fast.

The minimal usage of a model is three lines — load the model + encode a sentence:

```python
from sentence_transformers import SentenceTransformer

# On first run, the library automatically downloads the model from Hugging Face and caches it locally
model = SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2')

# After that you can use the model directly
vectors = model.encode("This is a test sentence")
```

The first run downloads the model from Hugging Face and caches it; afterwards every program
(including Step 3 of this lab and zotero-mcp semantic search) reads from the same cache — zero
extra downloads. The short name `"all-MiniLM-L6-v2"` used in this lab's script and the full
name `"sentence-transformers/all-MiniLM-L6-v2"` here point to the same model and the same
cache.

> **Pre-class distribution (teacher publishes the model files)**: the teacher will send everyone
> the entire `models--sentence-transformers--all-MiniLM-L6-v2` folder (as an archive).
> **Extract it into the cache directory above**, noting two points:
>
> 1. The path must be exact: `C:\Users\<your-username>\.cache\huggingface\hub\models--sentence-transformers--all-MiniLM-L6-v2\`
>    (if `.cache\huggingface\hub` does not exist, create the levels manually)
> 2. Keep the folder name **exactly as-is — do not rename it** — programs look up the cache by
>    "org name/model name" (`sentence-transformers/all-MiniLM-L6-v2`), with `/` automatically
>    converted to `--`; if the name doesn't match, the cache won't be found
>
> Once it's in place, this lab and Step 8 of `zotero-lab.md` run with **zero downloads throughout**.
> How to verify: run Step 3 of this lab — if `Loading weights` completes in under a second with
> no download progress bar at all, the cache is being hit.

## Lab Steps

> All commands below are run in the `ai4s/weeks/week03/` directory (`cd ai4s\weeks\week03`
> first, then activate `.venv`). `rag_demo.py`, `./rag_chroma_db/`, and `rag-app/` are all
> created in this directory.

### Step 1: Install Dependencies

Activate `.venv` in the project root:

```bash
.\.venv\Scripts\activate
python -m pip install chromadb sentence-transformers
```

Just these two packages. `chromadb` is the vector database; `sentence-transformers` is the
embedding model library. No LangChain, no FAISS, no API Key needed.

> If you already installed `zotero-mcp-server[semantic]` (see Step 8 of `zotero-lab.md`), these
> two packages are already included — no need to install them again.

### Step 2: Prepare Sample Text

No real PDFs needed — first get the workflow running with a few sample passages. Create
`rag_demo.py`:

```python
# rag_demo.py — minimal RAG retrieval demo (interactive)

import sys

# Windows terminals default to GBK; force UTF-8 output so non-ASCII text renders correctly
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

documents = [
    {
        "text": "Bourdieu divides cultural capital into three forms: embodied cultural capital (e.g., upbringing, taste), objectified cultural capital (e.g., artworks, books), and institutionalized cultural capital (e.g., academic credentials). Cultural capital is transmitted through family education and is a key mechanism of class reproduction.",
        "metadata": {"author": "Bourdieu", "title": "Cultural Capital and Social Reproduction", "year": "1986"},
    },
    {
        "text": "The digital divide refers not only to gaps in access, but even more to differences in usage skills, information literacy, and content creation ability. Older adults, low-income groups, and rural residents lag significantly behind in digital skills, which intensifies existing social inequality.",
        "metadata": {"author": "van Dijk", "title": "The Deep Structure of the Digital Divide", "year": "2020"},
    },
    {
        "text": "Social capital theory holds that resources embedded in a person's social network can be converted into economic returns and career opportunities. Weak ties (acquaintances) provide non-redundant information better than strong ties (close friends), and are therefore more valuable in job hunting.",
        "metadata": {"author": "Granovetter", "title": "The Strength of Weak Ties", "year": "1973"},
    },
    {
        "text": "The platform economy redefines labor relations through algorithmic management. Although food delivery riders are nominally independent contractors, platforms exercise finer-grained control than traditional employers through dispatch algorithms, rating systems, and time monitoring.",
        "metadata": {"author": "Chen Long", "title": "Algorithmic Control and Labor Alienation", "year": "2023"},
    },
    {
        "text": "Digital literacy has become a new form of cultural capital. The ability to master digital tools not only affects employment prospects but also shapes individuals' capacity for expression and participation in the public sphere, forming new social distinctions.",
        "metadata": {"author": "Ignatow", "title": "Cultural Capital in the Digital Age", "year": "2017"},
    },
]
```

These are 5 abstract-style excerpts from social science literature, covering themes such as
cultural capital, the digital divide, social capital, and the platform economy.

### Step 3: Embed and Store in ChromaDB

Next, add this to `rag_demo.py` (note: this piece, along with Steps 4 and 5, will eventually
be wrapped inside the `main()` function — first understand the logic; the "Complete Code"
section at the end shows the overall structure):

```python
import chromadb
from sentence_transformers import SentenceTransformer

def build_collection(client, embedder):
    """Embed the 5 documents and store them in the vector database"""
    print("Embedding and storing documents...")
    collection = client.get_or_create_collection(name="literature")
    for i, doc in enumerate(documents):
        collection.add(
            ids=[f"doc_{i}"],
            documents=[doc["text"]],
            metadatas=[doc["metadata"]],
            embeddings=[embedder.encode(doc["text"]).tolist()],
        )
    print(f"Stored {collection.count()} documents in ChromaDB")
    return collection
```

The main flow: load the model → connect to the database → **build the collection only if it is
empty; if it already exists, ask whether to rebuild**:

```python
def main():
    import chromadb
    from sentence_transformers import SentenceTransformer

    # 1. Load the embedding model (auto-downloaded on first run, ~90MB, cached in ~/.cache/huggingface/)
    print("Loading embedding model...")
    embedder = SentenceTransformer("all-MiniLM-L6-v2")

    # 2. Connect to ChromaDB (local file storage, in the ./rag_chroma_db/ directory)
    client = chromadb.PersistentClient(path="./rag_chroma_db")
    collection = client.get_or_create_collection(name="literature")

    # 3. Build the collection: write only if empty; if it exists, ask the user whether to rebuild
    if collection.count() == 0:
        collection = build_collection(client, embedder)
    else:
        ans = input(f"Vector database already exists ({collection.count()} documents). Press Enter to search directly, or type r to delete and rebuild: ").strip().lower()
        if ans == "r":
            client.delete_collection("literature")
            collection = build_collection(client, embedder)
```

Run it:

```powershell
python rag_demo.py
```

The first run downloads the `all-MiniLM-L6-v2` model (~90MB); afterwards it reads from the
cache. You should see `Stored 5 documents in ChromaDB`.

> For students who placed the teacher-distributed model folder as described in "Pre-class
> distribution", **no download progress bar will appear** here, and `Loading weights` completes
> in under a second — that's the cache being hit.

> **Recommended: set offline mode before running** (when the model is already cached): execute
> once before launching
>
> ```powershell
> $env:HF_HUB_OFFLINE = "1"
> ```
>
> Without it, program startup first contacts huggingface.co to verify the model version online —
> on networks where that is unreachable you wait about 10 seconds for a timeout (output
> `[WinError 10060]`/`Could not reach the Hub`) before falling back to the local cache.
> **This message is harmless** (the model is using the cache; it is not an error), but setting
> offline mode skips the wait entirely. Note: it only applies to the current terminal window —
> a new window needs it set again; and once set, the **first download** is also blocked — if
> you have two machines / a new environment that needs to download the model, don't set it yet.

**What just happened?**

```
Document text ──embedder.encode()──→ 384-dim vector ──collection.add()──→ ChromaDB (local disk)
```

ChromaDB stores the vectors, the original text, and the metadata together in the
`./rag_chroma_db/` directory; they survive restarts. So the second run **does not need to
re-embed** — when the database already exists, just press Enter as prompted to search directly;
the script also won't report `already exists` again (it writes only when the database is empty).

### Step 4: Interactive Semantic Search

Next, add the retrieval code — the core is a **question loop**: first Enter = default question,
subsequent Enters = exit:

```python
    # 4. Interactive retrieval: you can ask multiple questions in a row
    print("\nType a natural-language question for semantic search. First Enter = default question, later Enters = exit.")
    first = True
    while True:
        hint = "Enter = default question" if first else "Enter = exit"
        query = input(f"Search query ({hint}): ").strip()
        if not query:
            if first:
                query = "What kinds of inequality do digital technologies intensify?"
            else:
                break
        first = False

        # Embed the question into a vector too, and compute similarity against the document vectors
        query_embedding = embedder.encode(query).tolist()
        results = collection.query(
            query_embeddings=[query_embedding],
            n_results=3,  # return the 3 most similar passages
        )

        print("\nSearch results (sorted by similarity):")
        for i, (doc, meta, dist) in enumerate(zip(
            results["documents"][0],
            results["metadatas"][0],
            results["distances"][0],
        )):
            print(f"\n[{i+1}] Similarity distance: {dist:.4f}")
            print(f"    Source: {meta['author']} ({meta['year']}), \"{meta['title']}\"")
            print(f"    Content: {doc[:80]}...")
```

Run it and press Enter first to use the default question. You should see van Dijk's "digital
divide" and Ignatow's "cultural capital in the digital age" near the top — **even though your
question contains no words like "divide" or "literacy"**: the model understands that "digital
technologies intensifying inequality" is semantically close to "the digital divide" and "digital
literacy".

Then **type another question** (e.g., "Are acquaintances more useful than close friends when
job hunting?") and watch how the results change — no script restart, no database rebuild. That
is the "build once, query repeatedly" usage of a vector database.

This is the core difference between semantic search and keyword search.

### Step 5: Compare Against Keyword Search

Finally, **inside the loop, after printing the semantic search results**, add a literal-containment
comparison (indentation aligned with Step 4, still inside the `while` loop).

> ⚠️ **Do not just write `query_texts=["cultural capital"]`** — when no embeddings are passed,
> ChromaDB calls its **built-in default embedding function** (ONNX MiniLM), which on first run
> downloads an ~80MB model from Chroma S3; on many networks outside the US that runs at only a
> dozen kB/s and will very likely stall into a timeout. Moreover, that model is **not the same
> file** as the sentence-transformers model used in this lab (see the comparison table below).
> The correct approach: embed the query term yourself, and do literal matching with a
> `where_document` filter:

```python
        # 5. Literal containment search (where_document $contains), compared side by side with semantic search
        literal_results = collection.query(
            query_embeddings=[query_embedding],
            where_document={"$contains": query},
            n_results=3,
        )
        n_literal = len(literal_results["documents"][0])
        print(f"\n--- Literal containment comparison ---")
        print(f"Literal containment results for '{query}' ({n_literal} hits):")
        for doc, meta in zip(literal_results["documents"][0], literal_results["metadatas"][0]):
            print(f"  - {meta['author']} ({meta['year']}): {doc[:60]}...")
        if n_literal == 0:
            print("  (none — a full-sentence question will never appear verbatim in the text; yet semantic search still finds it by conceptual proximity: that is the core difference between the two)")
        print()
```

Inside the loop, **type the short phrase "cultural capital"** (just those words, then Enter) and
compare the two columns of results:

- **Semantic search** for "cultural capital": Bourdieu (distance 0.43, the phrase appears
  verbatim in the text) ranks first, but **conceptually related records — such as Ignatow's
  "digital literacy" — are also pulled in**: conceptual proximity counts as a hit
- **Literal containment** for "cultural capital": returns only the documents whose text actually
  contains the phrase — Bourdieu and Ignatow

Same vectors, two ways of asking — the difference between the two result sets is precisely the
core difference between semantic search and keyword search: semantic search finds literature
that is "conceptually close but worded differently", while literal matching fails the moment you
phrase it differently. When you type a full-sentence question, literal containment will almost
certainly return 0 hits (nobody writes your question verbatim into a paper), while semantic
search keeps working — the comparison itself is the answer.

> **Why is ChromaDB's default embedding function a different model?** When `query_texts` is used
> without `query_embeddings`, ChromaDB uses its own built-in ONNX version of all-MiniLM-L6-v2
> (downloaded from Chroma S3, stored in `~\.cache\chroma\onnx_models\`); this lab passes
> `embeddings=` explicitly, so the whole time it uses the sentence-transformers version (HF
> cache, `model.safetensors`). **Same model name, two files, two cache directories, not
> interchangeable** — this is exactly why you must always know "who is doing the embedding, and
> with what" (Section 8.3 of zotero-lab.md has the same comparison table).

> **Mojibake in `input()` (Windows)**: if non-ASCII input shows as question marks
> in VS Code / PowerShell (or you want to prevent mojibake entirely), add one line at the top of
> the file (next to `sys.stdout.reconfigure`): `sys.stdin.reconfigure(encoding="utf-8")`; if it
> is still garbled, run `chcp 65001` first, then run the script.

### Step 6: Observation and Notes

After running the demo, answer the following questions (write them in your lab notes):

1. **Semantic search vs keyword search**: explain in your own words why the question "what kinds
   of inequality do digital technologies intensify" lets semantic search find the "digital
   divide" literature, while literal matching cannot?
2. **What is a vector**: `embedder.encode("a piece of text")` returns a list of 384 floating-point
   numbers. What do you think these 384 numbers represent?
3. **Switching models**: replace `all-MiniLM-L6-v2` with `BAAI/bge-small-zh-v1.5` (a model
   optimized for Chinese). Do the search results change? Why? (Hint: MiniLM is a multilingual
   general-purpose model, while bge-small-zh specializes in Chinese; remember to type `r` at
   startup to delete and rebuild the database — the two sets of vectors are not interchangeable)

## Complete Code

Stitching the fragments above together gives the complete `rag_demo.py` (the structure of
functions + interactive loop; the code from Steps 3–5 all sits inside `main()`, aligned by
indentation). You can also have OpenCode generate it for you:

```text
Write a rag_demo.py in the current directory: a minimal RAG retrieval demo using chromadb and sentence-transformers.
Requirements:
1. Include 5 built-in social science abstract passages (with author/title/year metadata)
2. Embed with all-MiniLM-L6-v2 and store in a local ChromaDB (PersistentClient, path ./rag_chroma_db)
3. Interactive retrieval: after running, use input() to ask the user for a question (first Enter = default question,
   later Enters = exit, so multiple questions can be asked in a row) → embed → query the vector database →
   return the top 3 results (with similarity distances)
4. For each question, add a literal containment comparison: embed the query term yourself with embedder.encode
   and pass it as query_embeddings; do literal matching with a where_document={"$contains": query_term} filter.
   Do not use query_texts without query_embeddings — that triggers a ChromaDB download of its built-in
   ONNX model (extremely slow from Chroma S3 outside the US), and it is not the same file as this lab's
   sentence-transformers model
5. Do not rebuild the database if it already exists (only add when empty), and offer an option to type r
   to delete and rebuild
6. Must run in a Windows terminal: python rag_demo.py (use sys.stdout.reconfigure(encoding="utf-8") on stdout
   to prevent GBK mojibake)
```

## Lab Deliverables

- `rag_demo.py` (code + screenshot of it running)
- The `./rag_chroma_db/` directory (the vector database, generated locally)
- Step 6 observation notes (2–3 sentences per question, 3 questions)
- For students who did the advanced rag-app: a screenshot of `rag-app/` running (including at
  least one passage you copied into the library yourself + search results for it)

## When You're Stuck

- **Model download slow / timeout**
  - huggingface.co unreachable on your network → set the environment variable:
    `set HF_ENDPOINT=https://hf-mirror.com` then run again
  - Or add it in the code: `export HF_ENDPOINT="https://hf-mirror.com"` (Linux/Mac)
  - Already have the teacher-distributed model folder → place it in the right location per
    "Pre-class distribution" above (the folder name must not be changed); running afterwards
    means zero downloads
  - Seeing `Could not reach the Hub / Using cached commit hash` / `[WinError 10060]` → the model
    is using the cache; only the online verification timed out (you wait ~10 seconds before
    falling back — it is not an error); to skip the wait, run `$env:HF_HUB_OFFLINE = "1"` in
    the terminal before running (PowerShell; explained in Step 3; a new window needs it set again)
- **Stuck downloading `onnx.tar.gz` (~80MB, speed of only a dozen kB/s)**
  - You used `query_texts` without `query_embeddings`, triggering the download of ChromaDB's
    built-in ONNX model (extremely slow from Chroma S3 outside the US) → press Ctrl+C to stop,
    and switch to the Step 5 approach: `embedder.encode()` yourself and pass `query_embeddings`
- `chromadb` **fails to install**
  - Confirm `.venv` is activated
  - For network problems, add a mirror: `pip install chromadb -i https://pypi.tuna.tsinghua.edu.cn/simple`
- `SentenceTransformer` **raises** `OSError: Model not found`
  - The first download needs network access; confirm you can reach huggingface.co or have set a mirror
  - The teacher-distributed folder is in the wrong location or was renamed → check the path
    against "Pre-class distribution"
- **Repeated runs report `doc_0 already exists`**
  - A problem with the old version of the script; the current version writes only when the
    database is empty, so it won't happen again. If your script still reports this error →
    delete `./rag_chroma_db/` and rerun, or replace `collection.add` with `collection.upsert`
- **Search results look wrong / all distances are large**
  - Check whether `embedder.encode()` uses the same model for both the query and the documents
  - `all-MiniLM-L6-v2` has mediocre Chinese support — try `BAAI/bge-small-zh-v1.5` instead
    (note: after switching models you must delete `./rag_chroma_db/` and rebuild — type `r` at
    startup; the two sets of vectors are not interchangeable)
- `streamlit` **won't start / reports `streamlit: command not found`**
  - Confirm `.venv` is activated and you are in the `rag-app/` directory; or use
    `python -m streamlit run app.py`
- Still stuck → ask the AI (attach the error) → help each other in class → raise your hand for the teacher

## Advanced (Optional)

Once the demo runs, you can extend it toward the real thing:

0. **Upgrade to a Streamlit app (recommended to do this first)**: the `rag-app/` folder already
   contains `app.py` — it turns the RAG demo into a web-based "search test bench" that keeps
   ingesting text you copy in, embeds it, and lets you run search tests at any time (with literal
   containment comparison and library content management). See "rag-app: Streamlit search test
   bench" below for how to start it.
1. **Switch to real literature**: use PyMuPDF to extract text from PDFs exported from Zotero and
   replace the sample text
2. **Add chunking**: a paper is too long — use `RecursiveCharacterTextSplitter`, or split by
   paragraph yourself, before embedding
3. **Connect LLM generation**: concatenate the retrieved passages into the prompt and call an LLM
   API to generate an answer — that completes the "G" part of RAG
4. **Compare with zotero-mcp semantic search**: import the same 5 passages into Zotero, search
   with `zotero_semantic_search`, and compare the results

For the full advanced route see `knowledge/m1-5-rag.md` (complete LangChain + Chroma pipeline).

## rag-app: Streamlit Search Test Bench

Once the command-line demo runs, `rag-app/` wraps the same logic (same model, same "embed
yourself + `query_embeddings`" approach) into a web app:

```powershell
cd ai4s\weeks\week03\rag-app   # enter the rag-app directory (app.py is here)
$env:HF_HUB_OFFLINE = "1"      # skip the startup online check when the model is cached (same as Step 3)
streamlit run app.py           # must be run inside the rag-app directory, otherwise app.py won't be found
```

The browser opens automatically (default `http://localhost:8501`). The interface has three tabs:

| Tab | What it does |
|---|---|
| **📝 Add Text** | Paste any text (optionally with author/title/year) → click "Embed & Ingest". Copy from paper abstracts, notes, web pages — anything. **This is the "keep ingesting text copied by the user and embedding it" part** |
| **🔍 Search Test** | Type a natural-language question → semantic search top-k (adjustable with a slider), with a literal containment comparison toggle |
| **📚 Library Contents** | View all documents in the library; delete them one by one |

The sidebar has: library status (document count), **one-click import of the sample text** (the
same 5 passages as `rag_demo.py`), and **clear the vector database**.

A few points to grasp:

- **The vector database lives in `rag-app/chroma_db/`** (app.py locates it with
  `Path(__file__).parent`; it is a separate, independent database from `rag_demo.py`'s
  `./rag_chroma_db/` — the two do not affect each other)
- The only added dependency is `streamlit` (already installed in `.venv`); `@st.cache_resource`
  makes the model and the database load only once, so repeated interactions on the page don't
  re-initialize them
- An experiment to try: paste 3–5 passages from **your own research area** into the library,
  then ask questions phrased completely differently — feel how retrieval quality depends on the
  relationship between "ingestion granularity" and "way of asking"

## References

- ChromaDB documentation: [trychroma.com](https://www.trychroma.com/)
- sentence-transformers documentation: [sbert.net](https://www.sbert.net/)
- Hugging Face mirror: [hf-mirror.com](https://hf-mirror.com/)
- RAG principles in detail: `knowledge/m1-5-rag.md`
- MCP direct-connection route: `weeks/week03/zotero-lab.md`
- Python environment conventions: `AGENTS.md` → the "Local Python environment" section