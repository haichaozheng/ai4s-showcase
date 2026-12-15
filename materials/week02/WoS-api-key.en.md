# WoS-paper-search: A Simple Guide to Fetching References from Web of Science

> A standalone introductory tutorial that does not depend on any other lab in the project.
> Once you get it running, you will have English-language literature metadata in JSON format
> (title, authors, year, journal, DOI, citations...) that goes straight into Excel or pandas.

---

## 1. The Idea in One Sentence

Web of Science officially provides a **Starter API** (a REST interface):
send an HTTP GET request with Python's `requests` library, hand it your search string,
and it returns a chunk of JSON containing the matching literature records.

```
Your code ──GET request (search string + API Key)──→ WoS server
Your code ←──────JSON response (up to 50 records per page)──── WoS server
```

Free, no extra software to install — you only need a Key.

---

## 2. Setup (Do This Once)

### 1. Request a Free API Key

API landing page: <https://developer.clarivate.com/apis/wos-starter>
(This is the official page for the **Web of Science Starter API** — introduction, subscription,
and documentation are all here. The Clarivate platform hosts dozens of other APIs; for literature
search, Starter is the only one you need.)

1. Open <https://developer.clarivate.com> and register an account (your university email works);
2. After logging in: **Create App** → give it any name → subscribe to the **Starter** plan (free);
3. Copy the generated Key.

> Free quota: **1 request/second, 50 requests/day**. Each request returns at most 50 records —
> plenty for the course labs, so don't worry about hitting the limit.

> **Why Starter?** The Clarivate platform has several Web of Science–related APIs:
> - **Starter API** — the only free search interface available to individuals ✅
> - API Expanded — the most feature-complete but paid; requires an institutional purchase
> - API Lite — a legacy interface, superseded by Starter; do not subscribe
> - Journals / Researcher / SUSHI, etc. — journal metrics, author profiles, usage statistics;
>   none of them can search papers
>
> So for individual literature search, just subscribe to Starter; don't touch the others.

### 2. Keep Your Key Safe

Never put the Key in your code and never screenshot it into a group chat. The recommended
place is a `.env` file (already ignored by .gitignore):

```
WOS_API_KEY=the-Key-you-copied
```

Note: no spaces around the equals sign, and no quotes around the Key.

---

## 3. Writing the Search String (The Core of This Tutorial)

### 1. Assemble It from the Syntax

The search string used in this lab (it's this simple):

```python
QUERY = 'TS=("prediction market" OR "information market")'
```

When you have more concepts, join them with `AND`, for example:

```python
# QUERY = 'TS=("prediction market") AND TS=("blockchain") AND PY=2015-2026'
```

The syntax rules come down to five:

| Rule | Explanation |
|---|---|
| `TS=(...)` | Search in **title/abstract/author keywords** (the most commonly used field tag) |
| Use `OR` between synonyms | Broaden recall: `"prediction market" OR "information market"` |
| Use `AND` between concepts | Narrow the scope: both concepts must match, e.g. `TS=("prediction market") AND PY=2015-2026` |
| Wrap multi-word phrases in English double quotes | Without quotes, the words are split and AND-ed separately, and the hit rate collapses |
| `PY=2019-2026` | Limit the publication year; adjust as needed |

Other common field tags: `TI=` (title only), `AU=` (author), `SO=` (journal name),
`DO=` (DOI), `DT=` (document type).
> Note: the Starter API only supports a subset of field tags (see the README of the official
> client repository for the full list:
> <https://github.com/clarivate/wosstarter_python_client>).
> Searches using advanced fields such as funding or corresponding author are only supported
> by the paid API Expanded.

### 2. Self-Check for Two Common Mistakes

- Unbalanced parentheses, or Chinese-style quotes `“”` → the API rejects the request with 400;
- Phrases longer than 5 words → almost impossible to match contiguously; use shorter phrases.

---

## 4. Sending the Request: Reading `wos_get()` Line by Line

### 1. What It Is and Why It Exists

`wos_get()` is **a Python function we write ourselves** (the WoS team provides no Python library —
in any language you just send an HTTP request). It does exactly one thing:

> Pack "search string + page number + records per page" into an HTTP GET request to WoS,
> then hand the returned JSON back as a Python dictionary.

We write it as a function rather than a single line of code because this request **will fail** —
network hiccups, requests that are too fast, a mistyped Key... The failure-handling logic only
needs to be written once, and pagination calls it over and over.

### 2. First, See What One Request Looks Like

An API request has three parts, corresponding to the three blocks in the comments below:

```python
url = "https://api.clarivate.com/apis/wos-starter/v1/documents"
#      └────────── Fixed endpoint URL, never changes ──────────┘

params = {"q": QUERY, "db": "WOS", "limit": 25, "page": 1, "sortField": "RS+D"}
#         └─search string─┘  └─which db─┘  └─per page─┘  └─page no.─┘  └─sort order─┘

headers = {"X-ApiKey": "your-Key", "Accept": "application/json"}
#           └──credentials: prove you may call the API──┘  └─I want a JSON reply─┘
```

The meaning of each parameter in `params` (`requests` appends them to the URL automatically,
producing `...?q=...&db=WOS&limit=25&page=1` — no manual string building needed):

| Parameter | Required? | Meaning | Notes |
|---|---|---|---|
| `q` | Yes | The search string (the one written in Section 3) | Parentheses and quotes must be balanced, otherwise 400 |
| `db` | Yes | Which database to search; always write `WOS` | Starter only offers this one |
| `limit` | No | Records per page, **max 50** | Default 10; use 50 if you want speed |
| `page` | No | Page number, starting at 1 | Paging means changing this number |
| `sortField` | No | Sort order | `RS+D` = by relevance descending (default), `PY+D` = by year descending |
| `detail` | No | Level of detail returned | `full` (default) returns all fields; `short` returns a slimmed-down version |

In `headers`, `X-ApiKey` is the identity header mandated by WoS (note it is not the usual
`Authorization: Bearer ...` — every API has its own rules).

### 3. The Complete Code (Read It Through First)

The complete `wos_get()` is below, about 30 lines. Skim it as a whole first,
then read the line-by-line breakdown in 3.1. **You can copy and run this as-is**
(you need to define the two constants `API_KEY` and `WOS_BASE` first — see the full script
in Section 5):

```python
def wos_get(q: str, page: int = 1, limit: int = 25, timeout: int = 40) -> dict:
    """Send one WoS /documents search request with backoff retries; return the parsed dict.

    Parameters
    ----------
    q       : the search string (the one written in Section 3), required
    page    : page number, starting at 1, default 1
    limit   : records per page, max 50, default 25
    timeout : seconds to wait for a reply per attempt, default 40

    Returns
    -------
    On success, returns the response dict (use raw["metadata"]["total"] and raw["hits"]
    to get the data); on failure, raises RuntimeError with instructions on how to fix it.
    """
    # ① Assemble the request: URL + query parameters + identity header (see subsection 2 for the three blocks)
    url = f"{WOS_BASE}/documents"
    params = {"q": q, "db": "WOS", "limit": limit, "page": page,
              "sortField": "RS+D"}
    headers = {"X-ApiKey": API_KEY, "Accept": "application/json"}

    # ② Retry loop: at most 4 attempts
    last = ""
    for attempt in range(4):
        try:
            r = requests.get(url, params=params, headers=headers, timeout=timeout)
        except requests.RequestException as exc:
            # Network drops/timeouts raise exceptions, not error codes — you must catch them
            last = f"{exc.__class__.__name__}: {exc}"
            time.sleep(2 * (attempt + 1))       # backoff: wait 2, 4, 6, 8 seconds
            continue

        if r.status_code == 200:
            return r.json()                     # success: parse into a dict and return it

        if r.status_code == 401:                # identity problem; retrying won't help
            raise RuntimeError(
                "401: Key invalid or missing. Check WOS_API_KEY in .env, restart, and try again."
                f" Server message: {r.text[:200]}"
            )
        if r.status_code == 400:                # search-string syntax problem; retrying won't help either
            raise RuntimeError(
                f"400: Problem with the search string (common: unbalanced parentheses, "
                f"unquoted phrases, Chinese-style quotes): {r.text[:300]}"
            )
        if r.status_code in (429, 500, 502, 503, 504):
            # Requests too fast or server hiccups: back off and retry
            last = f"HTTP {r.status_code}"
            time.sleep(3 * (attempt + 1))
            continue

        raise RuntimeError(f"Unexpected response (HTTP {r.status_code}): {r.text[:300]}")

    # ③ All 4 attempts failed: better to raise an error than to silently return empty data
    raise RuntimeError(f"Still failing after 4 retries: {last}")
```

#### 3.1 Line-by-Line Breakdown

**Function signature**

```python
def wos_get(q: str, page: int = 1, limit: int = 25, timeout: int = 40) -> dict:
```
Four parameters: the search string is required; `page`/`limit` have defaults (page 1, 25 records
if omitted); `timeout=40` means give up on this attempt if no reply arrives within 40 seconds —
**a network request without a timeout can hang forever**, so always set one. `-> dict` is a type
annotation telling the reader that the function returns a dict on success.

**① Assembling the request**

```python
    url = f"{WOS_BASE}/documents"
    params = {"q": q, "db": "WOS", "limit": limit, "page": page,
              "sortField": "RS+D"}
    headers = {"X-ApiKey": API_KEY, "Accept": "application/json"}
```
These correspond to the three blocks from subsection 2: endpoint URL, query parameters, identity header.

**② The retry loop**

```python
    for attempt in range(4):
```
At most 4 attempts. Why? The server occasionally misbehaves (5xx), requests occasionally go too
fast (429) — none of these are your fault, and waiting a second or two usually fixes them. Note
that 401/400 are not retried — a wrong Key or a broken search string stays broken no matter how
many times you retry; a human has to fix it.

```python
        try:
            r = requests.get(url, params=params, headers=headers, timeout=timeout)
        except requests.RequestException as exc:
            last = f"{exc.__class__.__name__}: {exc}"
            time.sleep(2 * (attempt + 1))
            continue
```
`requests.get()` sends the request. **Wrapping it in try/except** is because network drops and
timeouts raise exceptions directly (rather than returning error codes) — without catching them
the program crashes. After catching, `sleep(2, 4, 6, 8 seconds)` — the wait **grows** with the
attempt number. This is called "exponential backoff"; it is polite behavior: the other side is
rejecting you, so don't poke it again immediately. `last` records the failure reason so that if
all 4 attempts fail, the reason is visible in the error message.

```python
        if r.status_code == 200:
            return r.json()
```
HTTP status code `200` = success. `r.json()` parses the JSON text into a Python dictionary —
this is the function's final output.

```python
        if r.status_code == 401:
            raise RuntimeError(...)
        if r.status_code == 400:
            raise RuntimeError(...)
```
Two classes of errors that **must not be retried** — raise an exception and let a human fix them:
- `401`: identity problem (wrong Key, missing Key, not subscribed to Starter);
- `400`: search-string syntax problem (unbalanced parentheses, Chinese-style quotes, misspelled field tag).

```python
        if r.status_code in (429, 500, 502, 503, 504):
            time.sleep(3 * (attempt + 1))
            continue
```
Two classes of errors **worth retrying**:
- `429`: you requested too fast or exceeded the daily quota — wait and try again;
- `5xx`: a problem on WoS's own servers — waiting may fix it.

**③ The fallback**

```python
    raise RuntimeError(f"Still failing after 4 retries: {last}")
```
If all 4 attempts fail, raise an exception and stop — **better to error out than to silently
return empty data**, otherwise the downstream code will treat "failed to fetch" as "there are
genuinely no results".

### 4. What's Inside the Returned JSON

A successful response is a dictionary; two top-level keys are the most useful:

```python
raw = wos_get(QUERY, page=1, limit=2)
raw["metadata"]["total"]   # total hits in the whole database (decides whether to page)
raw["hits"]                # the record list for this page; each element is one paper's dict
```

One record (one element of `hits`) looks like this (excerpt):

```json
{
  "uid": "WS:000123456700010",
  "title": "Social network-embedded prediction markets: The effects of...",
  "source":     {"publishYear": "2013", "sourceTitle": "Decision Support Systems"},
  "names":      {"authors": [{"displayName": "Qiu, L."}, ...]},
  "identifiers": {"doi": "10.1016/j.dss.2013.01.007"},
  "citations":  [{"db": "WOS", "count": 25}, {"db": "MEDLINE", "count": 8}],
  "keywords":   {"authorKeywords": ["prediction market", "forecasting"]},
  "links":      {"record": "https://www.webofscience.com/..."}
}
```

Three things to note:
- The field names are WoS's own scheme (`sourceTitle`, not `journal`), **nested several levels
  deep**, so you extract values with layered `.get()` calls;
- `citations` is an array; citation counts are **counted separately per database** — normally
  take the count from the WOS entry;
- `source.publishYear` is a **string** `"2024"` — remember to cast it to int before loading
  into a database.

### 5. Pagination: Just Increment page

```python
MAX_RECORDS = 25
all_hits, page = [], 1
while len(all_hits) < MAX_RECORDS:
    data = wos_get(QUERY, page=page, limit=min(50, MAX_RECORDS - len(all_hits)))
    hits = data.get("hits") or []
    if not hits:
        break                                   # nothing more
    all_hits.extend(hits)
    if len(all_hits) >= data["metadata"]["total"]:
        break                                   # fetched all hits in the database
    page += 1
    time.sleep(1.05)                            # respect the 1-request/second rate limit; do not delete
```

All three exit conditions are indispensable: enough records fetched (`MAX_RECORDS`), nothing
more in the database, and `hits` empty. Sleep `1.05` seconds between pages — just over the
other side's 1-request/second limit, to avoid 429.

---

## 5. Complete Runnable Code (Copy and Run)

```python
import json
import time
from pathlib import Path

import requests

API_KEY = "your-Key"          # recommended: read from .env instead
WOS_BASE = "https://api.clarivate.com/apis/wos-starter/v1"

QUERY = 'TS=("prediction market" OR "information market")'


def wos_get(q: str, page: int = 1, limit: int = 25, timeout: int = 40) -> dict:
    """Send one /documents request with backoff retries. See Section 4 for the line-by-line walkthrough."""
    url = f"{WOS_BASE}/documents"
    params = {"q": q, "db": "WOS", "limit": limit, "page": page,
              "sortField": "RS+D"}
    headers = {"X-ApiKey": API_KEY, "Accept": "application/json"}

    for attempt in range(4):
        try:
            r = requests.get(url, params=params, headers=headers, timeout=timeout)
        except requests.RequestException as exc:
            print(f"Network error, retrying: {exc.__class__.__name__}")
            time.sleep(2 * (attempt + 1))
            continue
        if r.status_code == 200:
            return r.json()
        if r.status_code == 401:
            raise RuntimeError("401: Key invalid or missing; check it and retry")
        if r.status_code == 400:
            raise RuntimeError(f"400: Problem with the search string: {r.text[:300]}")
        if r.status_code in (429, 500, 502, 503, 504):
            time.sleep(3 * (attempt + 1))
            continue
        raise RuntimeError(f"HTTP {r.status_code}: {r.text[:300]}")
    raise RuntimeError("Still failing after 4 retries")


# ---- Step 1: probe — fetch only 2 records ----
raw = wos_get(QUERY, page=1, limit=2)
print("Total hits in database: ", (raw.get("metadata") or {}).get("total"))
print("Records returned this time: ", len(raw.get("hits") or []))

# ---- Step 2: page through and fetch everything ----
MAX_RECORDS = 25          # change this to fetch more (25 records = 1 request, 50 records = 2)
all_hits, page = [], 1
while len(all_hits) < MAX_RECORDS:
    data = wos_get(QUERY, page=page, limit=min(50, MAX_RECORDS - len(all_hits)))
    hits = data.get("hits") or []
    if not hits:
        break
    all_hits.extend(hits)
    total = (data.get("metadata") or {}).get("total")
    print(f"Page {page}: +{len(hits)} records (total {len(all_hits)} so far, {total} in database)")
    if total is not None and len(all_hits) >= total:
        break
    page += 1
    time.sleep(1.05)

# ---- Step 3: extract the fields we care about and save as JSON ----
records = [
    {
        "title":  h.get("title"),
        "year":   int((h.get("source") or {}).get("publishYear") or 0) or None,
        "venue":  (h.get("source") or {}).get("sourceTitle"),
        "doi":    ((h.get("identifiers") or {}).get("doi") or "").lower(),
        "authors": [a.get("displayName") for a in (h.get("names") or {}).get("authors") or []],
        "cited_by": next((int(c.get("count", 0)) for c in h.get("citations") or []
                          if str(c.get("db", "")).upper() == "WOS"), 0),
        "url":    (h.get("links") or {}).get("record"),
        "ut":     h.get("uid"),
    }
    for h in all_hits
]
out = Path("wos_records.json")
out.write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"Saved {len(records)} records → {out.resolve()}")
```

When it finishes you get a `wos_records.json`, one dict per record —
or feed `pd.DataFrame(records)` straight into pandas.

> An alternative: Clarivate also publishes an off-the-shelf Python client
> (<https://github.com/clarivate/wosstarter_python_client>) that wraps the same requests —
> **this lab does not use it**; see the references if you're curious.

---

## 6. Three Real-World Pitfalls

1. **The Starter API does not return abstracts** — the records you get only contain fields
   like title and keywords. If you need abstracts, take the DOIs to an open repository
   (e.g., OpenAlex) and fetch them one by one, or download them manually.
2. **Citation counts are tracked per database** — in the response, `citations` is an array
   (one entry each for WOS/MEDLINE, etc.); the code above prefers the WOS figure.
3. **The quota is only 50 requests/day** — don't get greedy with pagination: 25 records =
   1 request, 50 records = 2 requests. If you exceed the quota, the script can't run until
   the next day.

---

## 7. FAQ

| Symptom | Cause | Fix |
|---|---|---|
| `401` | Wrong Key / not subscribed to Starter / stray spaces | Re-copy the Key; confirm the Starter plan subscription |
| `400` | Unbalanced parentheses, unquoted phrases, Chinese-style quotes | Check the search string character by character |
| `429` | Exceeded 1 request/second or 50 requests/day | The code already backs off and retries; if the quota is exhausted, run again tomorrow |
| Too few results | Search string too narrow | Remove one `AND` concept, or add synonyms for a concept |
| Too many irrelevant results | Search string too broad | Add one `AND` concept, or change `TS=` to `TI=` |
| All hits are old papers | Year not limited | Add `AND PY=start_year-end_year` |

> A tip for tuning search strings: try the same string first in WoS's **web version** advanced
> search — the web version shows the hit count and the first few titles, which is more intuitive
> than debugging via the API. Once it's tuned, copy the string into your code.

---

## 8. References

| Resource | Link | When to consult |
|---|---|---|
| Starter API official page (subscription, getting a Key) | <https://developer.clarivate.com/apis/wos-starter> | When requesting a Key |
| Official Python client (includes the full list of supported field tags) | <https://github.com/clarivate/wosstarter_python_client> | When you want a ready-made wrapper or need to look up field tags |
| API release notes (e.g., the `detail` parameter added from 2023-07-20) | <https://clarivate.com/academia-government/release-notes/wos-apis/release-notes-july-20-2023/> | When API behavior doesn't match the docs — check here first for updates |
| WoS advanced search syntax (web-version help) | <https://webofscience.help.clarivate.com/en-us/Content/advanced-search.html> | When you're stuck writing a search string |

> Note: the `detail` parameter was added in the July 2023 update — `detail=full` returns all
> fields, `detail=short` returns a slimmed-down version. Omitting it defaults to the full
> response, so this tutorial's code needs no changes.

---

## 9. Three Rules of Discipline

1. **Fetch metadata only** (title, authors, journal, year) — no full text, no paywall circumvention;
2. **Respect the rate limit**: 1 request/second is the rule they state explicitly — do not
   delete the `time.sleep(1.05)` in the code;
3. **Write raw responses to disk as-is**; do all cleaning on copies — this is the minimum
   requirement for "reproducibility".