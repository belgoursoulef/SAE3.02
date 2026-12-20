# DocSearch — Improvement Log

A record of the changes made to take the project from a working prototype to
a faster, simpler and tested search engine.

---

## 1. Live web search returns pages, not word matches

**Before:** the web tab fetched each DuckDuckGo result page and regex-matched
the query *inside* the page text, returning snippets like "Snippet 4". Pages
that were relevant but didn't contain the literal words never appeared.

**After:** `search_web_pages()` returns one result card per page — title,
domain, URL and the engine's own snippet with query words highlighted.

Steps taken:

1. `fetch_web_results()` calls `ddgs.text()` and keeps the full result items
   (`title`, `href`, `body`) instead of only URLs.
2. `resolve_result_url()` converts DuckDuckGo `/go/v1/...` redirect paths into
   final URLs; resolution runs concurrently in a `ThreadPoolExecutor`.
3. `highlight_snippet()` escapes the snippet and wraps query-word occurrences
   in `<mark>` tags, reusing the same visual language as local results.
4. `fetch_page()` was reduced to a title/snippet fallback for `FALLBACK_URLS`
   when DuckDuckGo is unreachable.

## 2. Removed the regex mode

Regex added a second matching engine, a `mode` request parameter, a UI toggle,
a "Web Topic" field, and a whole class of failures (invalid patterns,
catastrophic backtracking on large PDFs).

Removed end-to-end:

* `regex-btn` and `topic-container` from `index.html`, plus help-modal text
* `isRegexMode`, `updateTopicVisibility()` and the `mode`/`topic` params in
  `main.js`; `.topic-*` rules in `style.css`
* `mode` and `topic_keyword` parameters through `app.py` → `run_search()`
* `MODE_WORD` / `MODE_REGEX` constants from `config.py`
* `build_pattern()` now always escapes the query — matching is literal-only

## 3. In-memory search index

**Before:** every search re-read and re-parsed every document. A single large
PDF (`mml-book.pdf`) made a full-corpus search take ~73 s — on every query.

**After:** `get_segments()` extracts each document's `(location, text,
builder)` segments once and caches them in `_INDEX`, keyed by
`(path, file_type)` with the file's `st_mtime` as a validity stamp.

* Repeat searches reuse cached segments: measured **0.03 s** vs 73 s.
* Re-uploads or edits are picked up automatically because the mtime changes.
* `search_local()` passes the *remaining* result budget to `find_matches()`
  instead of always scanning for `MAX_RESULTS` per file.

## 4. Code simplification

* `search_engine.py` rewritten tighter (~350 → ~340 lines with more features):
  `search_file()` inlined into `search_local()`, `fetch_page()` returns only
  what the fallback needs, `url_host()` lost a dead try/except.
* `setup_samples.py` deleted — sample documents already exist in
  `documents/`; `render.yaml` build command and `README.md` updated.

## 5. Hardening & tests

* **Index bounds:** `_INDEX` evicts the oldest entry past
  `MAX_INDEX_ENTRIES` (200) and drops cache entries for files that fail
  `stat()` (deleted/corrupt), so the cache can't grow unboundedly.
* **Web fallback:** `fetch_web_results()` retries with the `bing` backend when
  the default DuckDuckGo backend fails or returns nothing.
* **Dev server:** `app.run(..., threaded=True)` so local requests don't
  serialize.
* **Tests:** `tests/test_search_engine.py` — 13 pytest cases covering pattern
  escaping, case sensitivity, context extraction/escaping/truncation,
  snippet highlighting, URL host parsing, cache invalidation by mtime,
  local search, path selection, empty-query errors and the web entry point.
  `pytest>=8.0.0` added to `requirements.txt`.

## Results

| Metric | Before | After |
|---|---|---|
| Repeat local search | ~73 s | ~0.03 s |
| Web results | in-page word snippets | real pages (title + URL + snippet) |
| Search modes | word + regex | word only |
| Test coverage | none | 13 tests |
| Dead code | `setup_samples.py`, regex plumbing | removed |

## Known limitations (future work)

* The index is per-process: each gunicorn worker builds its own copy, and
  there is no persistence between restarts.
* Web search still depends on `ddgs`; sustained rate-limiting degrades to
  `FALLBACK_URLS`.
* `main.js` remains a single-file UI controller (search + animations +
  uploads); splitting it is cosmetic and was left as-is.
