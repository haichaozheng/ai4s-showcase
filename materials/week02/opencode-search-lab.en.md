# Developing a Literature Retrieval Script with opencode (in-class lab guide)

> Companion document for the Section 2 lab. Goal: **learn to write a working retrieval script with "opencode + the official API docs"**,
> rather than memorizing code. The script is only a vehicle; the method transfers to any API.
> If your environment isn't set up yet, see `venv-setup.md` first; the class outline is in `lab.md`.

---

## 0. Why we learn this way: AI executes, humans set the standards

When writing a retrieval script, the division of labor is:

| Who | Does what |
|---|---|
| **You (the human)** | State requirements, find the docs, judge whether results are right, decide the search strings and screening criteria |
| **opencode (the AI)** | Reads the docs and writes code, explains errors, modifies scripts |

**The AI will not read the docs for you** — you have to feed it the key points, and only then can it write correct code.
So this lab drills the same loop over and over:

```
① Check the official docs (endpoint, parameters, authentication, rate limits)
② Write the requirements + doc key points as a prompt for opencode
③ Run the script; check whether the results match expectations
④ If wrong → paste the error back to opencode verbatim → fix → run again
```

> This loop is exactly how the course skill `search-paper-ai4s-class` was built —
> those scripts were written the same way. After finishing your own script, compare it with the reference implementation in `.opencode/skills/search-paper-ai4s-class/scripts/`.

> 💡 **Write the official docs directly into the prompt**: opencode can fetch web pages itself — give the official doc URL and point out the key sections in the prompt, and make it **read the docs before writing code**. Every prompt template in this lab does this. Build the habit: **whenever you call an API, feed the AI the official doc link (and excerpts of the key points) first**. Model memory may be outdated or wrong (misremembered parameter names, stale rate-limit rules); the official docs are the authoritative source — this is "humans provide reliable sources, AI executes" applied to coding.

---

## 1. Preparation (do this once)

1. Open a terminal in the project root and confirm Python is available: `py -3.13 --version` (see `venv-setup.md` for environment steps)
2. Run `opencode` in the project root to enter the chat interface
3. Credentials (not needed for Lab 1; see the "fallback" note in Section 4):

   Set `Serp_API_KEY` (Google Scholar) and `WOS_API_KEY` (Web of Science) in `.env` at the repository root; application links are in the Section 4 table

---

## 2. Three-source overview: get clear on the three APIs you'll work with

| | arXiv | Google Scholar (via SerpAPI) | Web of Science (Starter API) |
|---|---|---|---|
| Official docs | https://info.arxiv.org/help/api/user-manual.html | https://serpapi.com/google-scholar-api | https://developer.clarivate.com/apis/wos-starter |
| Authentication | None required | `api_key` parameter | `X-ApiKey` request header |
| Per-page limit | `max_results` recommended ≤100 | `num` ≤20 | `limit` ≤50 |
| Rate limit (free) | 1 request / 3 seconds | ~100 requests/month | 1/second, 50/day |
| Response format | Atom XML | JSON | JSON |
| Coverage profile | Preprints (CS/physics/quant) | Broadest overall; citation counts; gray literature included | SSCI/SCI journals; citation counts |
| Fields returned | Title/authors/abstract/DOI | Title/citations/publication info (**no abstract**) | Title/authors/year/journal/DOI/citations |

> Three APIs, three authentication schemes, two response formats — this is exactly the real world.
> **When reading docs, always look for four things first**: the endpoint URL, required parameters, authentication method, and rate-limit rules.

---

## 3. Micro-lab 1 · Minimal arXiv call (get one full loop working first)

**Task**: use opencode to write a minimal script that retrieves arXiv papers containing a keyword and prints the titles of the first 5 results.

### Step 1: Read the docs yourself first

Open https://info.arxiv.org/help/api/user-manual.html (the arXiv API User's Manual) and skim these key points (you don't need to understand everything):

- Endpoint: `http://export.arxiv.org/api/query`
- Core parameters: `search_query` (the search string), `start` (offset), `max_results` (number of results)
- Search-string syntax: field prefixes `ti:` (title), `au:` (author), `abs:` (abstract), `all:` (all fields),
  combinable with `AND` / `OR` / `ANDNOT`
- The response is **Atom XML**, with each paper inside an `<entry>` node

### Step 2: Give opencode the task

Type into the opencode chat box (copy verbatim; just swap the search terms):

```text
Write me a Python script my_arxiv_search.py with these requirements:

1. First read the official documentation https://info.arxiv.org/help/api/user-manual.html
   (focus on: the parameter table in Section 3.1 Query Interface, and the field
   prefixes and boolean operators in Appendix 5.1 Query Construction), and only
   write code after reading it
2. Call the arXiv API (http://export.arxiv.org/api/query) to retrieve papers.
   Key doc points: the search_query parameter is the search string (field prefixes
   ti:/au:/abs:/all:, combinable with AND/OR/ANDNOT), start is the offset,
   max_results is the number of results; the response is Atom XML with each paper
   in an <entry> node, namespace http://www.w3.org/2005/Atom
3. The search string is passed in via the command-line argument --query, using the all: field
4. Take only the first 5 results and print each one's title, year, and arXiv ID
5. Request timeout of 30 seconds; retry up to 3 times on network errors with backoff
6. Add English comments to every line of code, and explain the script's structure to me when done

When finished, run it for me: python my_arxiv_search.py --query "large language model"
```

> Note requirement 1 above: **the doc URL is written into the prompt**. This makes opencode fetch the official docs first and
> write code against the latest parameter table, instead of relying on training memory. If the fetch fails, copy the key points to it —
> but first ask "what rate-limit rules did you just read?" to verify it actually read them.

### Step 3: Acceptance checkpoints

- [ ] The script runs and prints 5 real paper titles (not fabricated ones)
- [ ] **You can answer**: what changes when you replace `all:` with `ti:` in `search_query`?
- [ ] Deliberately change `max_results` to 2 — the result becomes 2 items. The parameters are controlled by you, not by the AI

> ⚡ **Bonus (if you finish early; others catch up after class)**: one sentence to have opencode upgrade the script —
> "Upgrade my_arxiv_search.py: add `--max-results` (default 20; arXiv allows up to
> 100 per request, so one request is enough, no pagination needed) and write the
> results to `my_arxiv.csv` with query / source / retrieved_at audit-trail columns."
> This CSV is the raw material for the later multi-source comparison and skill building.

> 💡 If you get an error: **copy the full error verbatim to opencode**, plus one line: "here is the output, fix it for me".
> Don't paraphrase "I think it's something about X" — the AI diagnoses far more accurately from the original text than from a summary.

---

## 4. Micro-lab 2 · Switching sources: Google Scholar and Web of Science

**Task**: run the same search string against GS and WoS, write the results to CSVs with audit-trail columns, and compare coverage across the three sources.
The focus of this step is: **switch to a new API and your workflow stays the same — find the docs → find the four things → adapt the prompt**.

### Step 1: Read the two new docs and find the "four things" in each

Open the two official docs from the Section 2 overview table and spend 5 minutes on each filling in:

| To find | SerpAPI (Google Scholar) | WoS Starter |
|---|---|---|
| Endpoint | ? | ? |
| Required parameters | ? | ? |
| Where auth goes | ? | ? |
| Rate-limit rules | ? | ? |

> If you can't fill it in, ask opencode: "Summarize the endpoint URL, required parameters, authentication method, and rate-limit rules
> from this doc into a table" — but **read it yourself first before asking**; that's the point of the exercise.

### Step 2: The prompt for opencode

```text
Write two more scripts. The search terms are passed in via --query again, and both
write results to CSVs with query/source/retrieved_at audit-trail columns. Before
touching each script, first read the official documentation (URL given in each
item) and code against the docs, not from memory:

Script A: my_scholar_search.py
- First read the official documentation https://serpapi.com/google-scholar-api
  (focus on: the parameter table for engine=google_scholar, and the structure of
  the organic_results response fields)
- Call SerpAPI (https://serpapi.com/search.json, engine=google_scholar);
  read the API key from the environment variable Serp_API_KEY
- Parameters: q=search terms, num=20, start for pagination; results are in
  organic_results — extract title and publication_info.summary (parse the year
  from it with a regex), and record citations when cited_by.pid has a value
- When no key is configured, print a friendly notice and exit normally (do not
  raise a stack trace)

Script B: my_wos_search.py
- First read the official documentation https://developer.clarivate.com/apis/wos-starter
  (focus on: the request parameters of the /documents endpoint and the hits
  response structure; that page requires login — if you can't read it, just use
  the field descriptions I give below)
- Call the Web of Science Starter API
  (https://api.clarivate.com/apis/wos-starter/v1/documents — note it's apis,
  not api)
- Read the X-ApiKey request header from the environment variable WOS_API_KEY
- Parameters: q=search string, db=WOS, limit=25, page for pagination, sortField=RS+D
- Search-string format: bare words become TS=("word") joined with AND, e.g.
  large language model should generate
  TS=("large") AND TS=("language") AND TS=("model");
  support a --from-year argument that generates a year filter of the form PY=2023-2026
- Results are in the hits array — extract title, source.publishYear,
  source.sourceTitle, identifiers.doi (lowercased), and use the count from the
  citations entry with db=WOS as the citation count
- Free tier is 1 request/second; sleep 1.1 seconds between pages

Run them separately, using the same search terms I used on arXiv, and save the
CSVs as my_scholar.csv / my_wos.csv respectively
```

### Step 3: Acceptance checkpoints

- [ ] All three result sets use the same search string — open them and compare: which covers the most? which has citation counts? which gives no abstract?
  ```
  (the arXiv set comes from the bonus CSV in Micro-lab 1, or run the course skill
  `search-paper-ai4s-class` with `--sources arxiv` to produce it)
  ```
- [ ] For those without a configured key: scripts A/B **exit normally** after printing a notice, rather than crashing —
  ```
  this is called a **fallback**: in class we only run arXiv; apply for keys after
  class and fill in the rest (application links: SerpAPI
  https://serpapi.com/manage-api-key, free ~100 requests/month;
  WoS https://developer.clarivate.com — register with your school email →
  Create App → subscribe to the Starter plan, free 1 request/second, 50/day)
  ```
- [ ] **You can answer**: what do `TS=` and `PY=` restrict in a WoS search string?
  ```
  Why does Google Scholar have no official API, and why do we go through SerpAPI
  instead of scraping it ourselves?
  ```

> 💡 When WoS returns 401/400, compare: 401 = invalid or missing key; 400 = search-string syntax error
> (common: missing AND between TS clauses, unbalanced parentheses, Chinese quotation marks). Paste the
> server's JSON error response verbatim to opencode and it will point out what's wrong with the search string.

---

## 5. Common-error quick reference (check yourself first, then ask the AI)

| Symptom | Usually caused by | One-liner for opencode |
|---|---|---|
| arXiv returns 0 results with no error | Search string lacks field prefixes, or quotes are unbalanced | "Check my search-string syntax" |
| CSV shows garbled characters | Encoding | "Switch to utf-8-sig" |
| Request hangs for a long time | No timeout set | "Add timeout 30 to all requests" |
| SerpAPI 401 | Key not read | "Print whether the environment variable was read" |
| WoS 400 | Search-string syntax | Paste the returned JSON verbatim to it |
| WoS 429 | Over 1 request/second | "Increase the pagination interval to 1.1 seconds" |
| Garbled Chinese in the terminal (Windows) | Console GBK | Write results to a .md file and open it there |

**Three essentials when pasting an error**: the full original error text + the complete command you just ran + one line saying "fix it for me".

---

## 6. Lab deliverables (feeds into the W2 deliverable)

By the end of this lab you should have:

1. **Three working scripts** (`my_arxiv_search.py` / `my_scholar_search.py` / `my_wos_search.py`)
2. **Three CSVs with audit-trail columns** (query / source / retrieved_at, ≥20 unique papers in total)
3. **One three-source comparison table** (coverage, fields, rate-limit differences — used directly in the Section 3 multi-source exercise)