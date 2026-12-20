"""
search_engine.py
----------------
Search backend of the DocSearch application.

Local formats (TXT, HTML, PDF, Excel) each have one reader that yields text
segments; a single matcher turns those segments into results. Live web
search instead returns the matching pages themselves.
"""

from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from functools import partial
from itertools import islice
from pathlib import Path
from urllib.parse import urlparse
import html
import re
import time

from bs4 import BeautifulSoup
from ddgs import DDGS
import openpyxl
import pypdf
import requests

import config

# In-memory index: (path, file_type) -> (mtime, [(location, text, builder), ...])
_INDEX = {}


# ---------------------------------------------------------------------------
# Pattern, context and result helpers
# ---------------------------------------------------------------------------

def format_elapsed(start_time):
    """Return the seconds elapsed since start_time as text such as '0.012s'."""
    return f"{time.perf_counter() - start_time:.{config.TIME_DECIMAL_PLACES}f}s"


def build_pattern(query, case_sensitive):
    """Return the compiled regex matching the query literally."""
    flags = 0 if case_sensitive else re.IGNORECASE
    return re.compile(re.escape(query), flags)


def extract_context(text, match):
    """Return the HTML-escaped text around a match with the match in <mark>."""
    start = max(0, match.start() - config.CONTEXT_CHARS)
    end = min(len(text), match.end() + config.CONTEXT_CHARS)
    return (f"{html.escape(text[start:match.start()])}<mark>"
            f"{html.escape(match.group())}</mark>"
            f"{html.escape(text[match.end():end])}").strip()


def build_excel_row_context(row_values, matched_column, match):
    """Return the whole spreadsheet row as HTML with the matched cell marked."""
    cells = [
        extract_context(value, match) if column == matched_column
        else html.escape(value[:config.CONTEXT_CHARS])
        for column, value in enumerate(row_values) if value
    ]
    return " · ".join(cells)


def make_result(file_name, file_type, location, context, path, url=None):
    """Return one search match as a JSON-serializable dictionary."""
    return {
        "file_name": file_name,
        "file_type": file_type,
        "location": location,
        "context": context,
        "relative_path": path,
        "url": url,
    }


def find_matches(segments, pattern, limit):
    """
    Return up to `limit` (location, context) pairs for a segment stream.

    Each segment is (location, text, context_builder); a None builder means
    the default extract_context is used.
    """
    matches = (
        (location, (builder or partial(extract_context, text))(match))
        for location, text, builder in segments
        for match in pattern.finditer(text)
    )
    return list(islice(matches, limit))


# ---------------------------------------------------------------------------
# Local document readers (each yields (location, text, context_builder))
# ---------------------------------------------------------------------------

def extract_html_blocks(soup):
    """Return (tag, text) for every visible leaf block of a parsed HTML page."""
    for hidden in soup.find_all(config.HTML_IGNORED_TAGS):
        hidden.decompose()
    blocks = []
    for element in soup.find_all(config.HTML_BLOCK_TAGS):
        if element.find(config.HTML_BLOCK_TAGS):
            continue  # a wrapper: its children are reported instead
        text = element.get_text(separator=" ", strip=True)
        if text:
            blocks.append((element.name, text))
    return blocks


def read_txt(file_path):
    """Yield one segment per line of a plain text file."""
    with open(file_path, encoding=config.DEFAULT_ENCODING, errors="replace") as handle:
        for number, line in enumerate(handle, start=1):
            yield f"Line {number}", line, None


def read_html(file_path):
    """Yield one segment per visible text block of an HTML file."""
    with open(file_path, encoding=config.DEFAULT_ENCODING, errors="replace") as handle:
        soup = BeautifulSoup(handle, config.HTML_PARSER)
    for number, (tag, text) in enumerate(extract_html_blocks(soup), start=1):
        yield f"Block {number} <{tag}>", text, None


def read_pdf(file_path):
    """Yield one segment per page of a PDF file."""
    with open(file_path, "rb") as handle:
        for number, page in enumerate(pypdf.PdfReader(handle).pages, start=1):
            yield f"Page {number}", page.extract_text() or "", None


def read_excel(file_path):
    """Yield one segment per non-empty cell of an Excel workbook."""
    workbook = openpyxl.load_workbook(file_path, read_only=True, data_only=True)
    try:
        for sheet in workbook.worksheets:
            for row in sheet.iter_rows():
                values = [
                    "" if cell.value is None else str(cell.value).strip()
                    for cell in row
                ]
                for column, (cell, value) in enumerate(zip(row, values)):
                    if value:
                        yield (f"Sheet '{sheet.title}' · Cell {cell.coordinate}",
                               value,
                               partial(build_excel_row_context, values, column))
    finally:
        workbook.close()


READERS = {
    config.TYPE_TXT: read_txt,
    config.TYPE_HTML: read_html,
    config.TYPE_PDF: read_pdf,
    config.TYPE_XLS: read_excel,
}


# ---------------------------------------------------------------------------
# Local document discovery and search
# ---------------------------------------------------------------------------

def iter_documents(file_filter=config.FILTER_ALL):
    """Yield (relative_path, file_type) for each stored document of a filter."""
    for name, (directory, extension, file_type) in config.FORMATS.items():
        if file_filter not in (config.FILTER_ALL, name):
            continue
        folder = Path(directory)
        if folder.is_dir():
            for path in sorted(folder.iterdir()):
                if path.is_file() and path.suffix.lower() == extension:
                    yield path.as_posix(), file_type


def list_all_documents():
    """Return name, type and relative path of every stored document."""
    return [
        {"file_name": Path(path).name, "file_type": file_type,
         "relative_path": path}
        for path, file_type in iter_documents()
    ]


def get_segments(path, file_type):
    """
    Return the (location, text, builder) segments of a document.

    Segments are extracted once and cached in memory; the cache entry is
    refreshed when the file's modification time changes (e.g. re-upload).
    """
    try:
        stamp = Path(path).stat().st_mtime
    except OSError:
        _INDEX.pop((path, file_type), None)  # drop stale entry for deleted files
        return []
    key = (path, file_type)
    cached = _INDEX.get(key)
    if cached and cached[0] == stamp:
        return cached[1]
    try:
        with closing(READERS[file_type](path)) as segments:
            data = list(segments)
    except Exception:  # unreadable or corrupt file
        _INDEX.pop(key, None)
        return []
    if len(_INDEX) >= config.MAX_INDEX_ENTRIES:  # evict oldest entry
        _INDEX.pop(next(iter(_INDEX)), None)
    _INDEX[key] = (stamp, data)
    return data


def search_local(pattern, file_filter, selected_paths):
    """Return matches across stored documents, limited to selected_paths if set."""
    results = []
    for path, file_type in iter_documents(file_filter):
        if selected_paths is not None and path not in selected_paths:
            continue
        remaining = config.MAX_RESULTS - len(results)
        matches = find_matches(get_segments(path, file_type),
                               pattern, remaining)
        name = Path(path).name
        results.extend(
            make_result(name, file_type, loc, ctx, path) for loc, ctx in matches
        )
        if len(results) >= config.MAX_RESULTS:
            break
    return results[:config.MAX_RESULTS]


# ---------------------------------------------------------------------------
# Live web search
# ---------------------------------------------------------------------------

def fetch_web_results(search_query):
    """
    Return DuckDuckGo result items ({title, href, body}), or [] on failure.

    Tries the default backend first, then Bing as a fallback when the
    primary engine is unreachable or rate-limited.
    """
    for backend in (None, "bing"):
        try:
            with DDGS() as ddgs:
                kwargs = {"max_results": config.MAX_WEB_RESULTS}
                if backend:
                    kwargs["backend"] = backend
                items = list(ddgs.text(search_query, **kwargs))
            if items:
                return items
        except Exception:  # offline, rate-limited or library error
            continue
    return []


def resolve_result_url(href):
    """Return the final URL for a result href, resolving DDG /go/ redirects."""
    href = (href or "").strip()
    if href.startswith("http"):
        return href
    if not href.startswith("/"):
        return ""
    try:
        response = requests.get(
            "https://duckduckgo.com" + href,
            headers={"User-Agent": config.USER_AGENT},
            timeout=config.REQUEST_TIMEOUT,
            allow_redirects=False,
        )
        location = response.headers.get("location", "")
        return location if location.startswith("http") else ""
    except Exception:
        return ""


def fetch_page(url):
    """Return (url, title, first text block) for a web page; fallbacks on error."""
    try:
        response = requests.get(
            url,
            headers={"User-Agent": config.USER_AGENT},
            timeout=config.REQUEST_TIMEOUT,
        )
        response.raise_for_status()
        soup = BeautifulSoup(
            response.content.decode("utf-8", errors="replace"), config.HTML_PARSER
        )
        title = soup.title.get_text(strip=True) if soup.title else ""
        blocks = [text for _, text in extract_html_blocks(soup)]
        return url, title or url, blocks[0] if blocks else ""
    except Exception:  # unreachable or malformed page
        return url, url, ""


def url_host(url):
    """Return the hostname of a URL without a leading 'www.'."""
    host = urlparse(url).netloc
    return host[4:] if host.startswith("www.") else host


def highlight_snippet(snippet, query):
    """Return an HTML snippet with occurrences of the query's words in <mark>."""
    text = " ".join(snippet.split())
    words = re.findall(r"[A-Za-z0-9']{3,}", query)
    if not text or not words:
        return html.escape(text).strip()
    pattern = re.compile("|".join(re.escape(word) for word in words), re.IGNORECASE)
    out, pos, marks = [], 0, 0
    for match in pattern.finditer(text):
        if marks >= 4:
            break
        out += [html.escape(text[pos:match.start()]), "<mark>",
                html.escape(match.group()), "</mark>"]
        pos, marks = match.end(), marks + 1
    out.append(html.escape(text[pos:]))
    return "".join(out).strip()


def search_web_pages(search_query):
    """Return one result per web page matching the search query."""
    items = fetch_web_results(search_query)
    with ThreadPoolExecutor(max_workers=config.MAX_WEB_WORKERS) as pool:
        urls = list(pool.map(lambda item: resolve_result_url(item.get("href")), items))

    results, seen = [], set()
    for item, url in zip(items, urls):
        if not url or url in seen:
            continue
        seen.add(url)
        results.append(make_result(
            (item.get("title") or "").strip() or url, config.TYPE_WEB,
            url_host(url),
            highlight_snippet(item.get("body") or "", search_query), url, url))

    if not results:  # DDGS unavailable: fall back to well-known pages
        with ThreadPoolExecutor(max_workers=config.MAX_WEB_WORKERS) as pool:
            pages = list(pool.map(fetch_page, config.FALLBACK_URLS))
        results = [
            make_result(title, config.TYPE_WEB, url_host(url),
                        html.escape(snippet[:2 * config.CONTEXT_CHARS]).strip(),
                        url, url)
            for url, title, snippet in pages
        ]
    return results[:config.MAX_RESULTS]


# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------

def run_search(query, case_sensitive, file_filter, selected_paths=None):
    """
    Run a search and return (results, error_message, execution_time).

    `selected_paths` optionally restricts local documents to those paths.
    """
    start_time = time.perf_counter()
    results, error = [], None

    if not (query or "").strip():
        error = "Search query must not be empty."
    elif file_filter == config.FILTER_WEB:
        results = search_web_pages(query)
    else:
        pattern = build_pattern(query, case_sensitive)
        results = search_local(pattern, file_filter, selected_paths)

    return results, error, format_elapsed(start_time)
