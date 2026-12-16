"""
search_engine.py
----------------
Search backend of the DocSearch application.

Every local format (TXT, HTML, PDF, Excel) has one small reader that yields
text segments; a single generic matcher turns those segments into results.
Live web pages reuse the same matcher.
"""

from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from functools import partial
from itertools import islice
from pathlib import Path
import html
import re
import time

from bs4 import BeautifulSoup
from ddgs import DDGS
import openpyxl
import pypdf
import requests

import config


# ---------------------------------------------------------------------------
# Pattern, context and result helpers
# ---------------------------------------------------------------------------

def format_elapsed(start_time):
    """Return the seconds elapsed since start_time as text such as '0.012s'."""
    return f"{time.perf_counter() - start_time:.{config.TIME_DECIMAL_PLACES}f}s"


def build_pattern(query, mode, case_sensitive):
    """Return the compiled regex for the query (escaped unless regex mode)."""
    flags = 0 if case_sensitive else re.IGNORECASE
    text = query if mode == config.MODE_REGEX else re.escape(query)
    return re.compile(text, flags)


def extract_context(text, match):
    """Return the HTML-escaped text around a match with the match in <mark>."""
    start = max(0, match.start() - config.CONTEXT_CHARS)
    end = min(len(text), match.end() + config.CONTEXT_CHARS)
    before = html.escape(text[start:match.start()])
    found = html.escape(match.group())
    after = html.escape(text[match.end():end])
    return f"{before}<mark>{found}</mark>{after}".strip()


def build_excel_row_context(row_values, matched_column, match):
    """Return the whole spreadsheet row as HTML with the matched cell marked."""
    cells = [
        extract_context(value, match)
        if column == matched_column
        else html.escape(value[:config.CONTEXT_CHARS])
        for column, value in enumerate(row_values)
        if value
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
    with open(
        file_path, "r", encoding=config.DEFAULT_ENCODING, errors="replace"
    ) as handle:
        for number, line in enumerate(handle, start=1):
            yield f"Line {number}", line, None


def read_html(file_path):
    """Yield one segment per visible text block of an HTML file."""
    with open(
        file_path, "r", encoding=config.DEFAULT_ENCODING, errors="replace"
    ) as handle:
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
                        location = f"Sheet '{sheet.title}' · Cell {cell.coordinate}"
                        yield (
                            location,
                            value,
                            partial(build_excel_row_context, values, column),
                        )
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
        {"file_name": Path(path).name, "file_type": file_type, "relative_path": path}
        for path, file_type in iter_documents()
    ]


def search_file(path, file_type, pattern):
    """Return the result records for pattern matches inside one document."""
    try:
        with closing(READERS[file_type](path)) as segments:
            matches = find_matches(segments, pattern, config.MAX_RESULTS)
    except Exception:  # one unreadable or corrupt file must not stop the search
        return []
    name = Path(path).name
    return [make_result(name, file_type, loc, ctx, path) for loc, ctx in matches]


def search_local(pattern, file_filter, selected_paths):
    """Return matches across stored documents, limited to selected_paths if set."""
    results = []
    for path, file_type in iter_documents(file_filter):
        if selected_paths is not None and path not in selected_paths:
            continue
        results.extend(search_file(path, file_type, pattern))
        if len(results) >= config.MAX_RESULTS:
            break
    return results[:config.MAX_RESULTS]


# ---------------------------------------------------------------------------
# Live web search
# ---------------------------------------------------------------------------

def fetch_urls_from_ddgs(search_query):
    """Return the top DuckDuckGo result URLs, or FALLBACK_URLS on any failure."""
    try:
        with DDGS() as ddgs:
            items = ddgs.text(search_query, max_results=config.MAX_WEB_RESULTS)
            urls = [item["href"] for item in items if "href" in item]
        if urls:
            return urls
    except Exception:  # offline, rate-limited or library error
        pass
    return list(config.FALLBACK_URLS)


def fetch_page(url):
    """Return (url, title, text_blocks) for a web page; empty blocks on failure."""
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
        return url, title or url, [text for _, text in extract_html_blocks(soup)]
    except Exception:  # unreachable or malformed page
        return url, url, []


def search_web_pages(pattern, search_query):
    """Return matches found in the top live web pages for the search query."""
    urls = fetch_urls_from_ddgs(search_query)
    with ThreadPoolExecutor(max_workers=config.MAX_WEB_WORKERS) as pool:
        pages = list(pool.map(fetch_page, urls))

    results = []
    for url, title, blocks in pages:
        segments = (
            (f"Snippet {number}", block, None)
            for number, block in enumerate(blocks, start=1)
        )
        for location, context in find_matches(
            segments, pattern, config.MAX_SNIPPETS_PER_PAGE
        ):
            results.append(
                make_result(title, config.TYPE_WEB, location, context, url, url)
            )
    return results[:config.MAX_RESULTS]


# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------

def run_search(
    query, mode, case_sensitive, file_filter, topic_keyword="", selected_paths=None
):
    """
    Run a search and return (results, error_message, execution_time).

    `selected_paths` optionally restricts local documents to those paths;
    `topic_keyword` optionally overrides the query sent to the web engine.
    """
    start_time = time.perf_counter()
    results, error = [], None

    if not (query or "").strip():
        error = "Search query must not be empty."
    else:
        try:
            pattern = build_pattern(query, mode, case_sensitive)
        except re.error as regex_error:
            error = f"Invalid regex pattern: {regex_error}"
        else:
            if file_filter == config.FILTER_WEB:
                topic = (topic_keyword or "").strip() or query
                results = search_web_pages(pattern, topic)
            else:
                results = search_local(pattern, file_filter, selected_paths)

    return results, error, format_elapsed(start_time)
