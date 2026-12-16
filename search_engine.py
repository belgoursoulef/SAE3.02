"""
search_engine.py
----------------
Modular search engine backend for the DocSearch application.
Provides single-responsibility functions to parse and search across plain text,
HTML, PDF, Excel spreadsheets, and live web pages.
"""

from concurrent.futures import ThreadPoolExecutor
import html
import os
import re
import time

from bs4 import BeautifulSoup
from ddgs import DDGS
import openpyxl
import pypdf
import requests

import config

HTML_LEAF_SEARCH_TAGS = config.HTML_BLOCK_TAGS + ("div",)


# ---------------------------------------------------------------------------
# Pattern, Timing & Context Helpers
# ---------------------------------------------------------------------------

def format_elapsed(start_time):
    """
    Format elapsed execution duration in seconds since start_time.

    Parameters
    ----------
    start_time : float
         starting timestamp from time.perf_counter().

    Returns
    -------
    str
        Formatted duration string (e.g., '0.012s').
    """
    elapsed = time.perf_counter() - start_time
    return f"{elapsed:.{config.TIME_DECIMAL_PLACES}f}s"


def build_pattern(query, mode, case_sensitive):
    """
    Compile a regular expression pattern object based on user options.

    Parameters
    ----------
    query : str
        The query string or regex pattern to search for.
    mode : str
        Search mode: config.MODE_WORD for literal match or config.MODE_REGEX.
    case_sensitive : bool
        True if the search should respect letter case, False otherwise.

    Returns
    -------
    re.Pattern
        The compiled regular expression pattern.
    """
    flags = 0 if case_sensitive else re.IGNORECASE
    pattern_text = query if mode == config.MODE_REGEX else re.escape(query)
    return re.compile(pattern_text, flags)


def extract_context(text, match):
    """
    Extract an HTML-escaped snippet around a match wrapped in <mark> tags.

    Parameters
    ----------
    text : str
        The complete text string where the match occurred.
    match : re.Match
        The regex Match object pinpointing start and end character offsets.

    Returns
    -------
    str
        Safe HTML snippet with the matched text wrapped in <mark> tags.
    """
    start_pos = max(0, match.start() - config.CONTEXT_CHARS)
    end_pos = min(len(text), match.end() + config.CONTEXT_CHARS)
    snippet = text[start_pos:end_pos]

    local_start = match.start() - start_pos
    local_end = match.end() - start_pos

    prefix = html.escape(snippet[:local_start])
    matched_text = html.escape(snippet[local_start:local_end])
    suffix = html.escape(snippet[local_end:])

    return f"{prefix}<mark>{matched_text}</mark>{suffix}".strip()


def build_excel_row_context(row_values, matched_col_index, match):
    """
    Build contextual row preview highlighting the matched cell among neighbors.

    Parameters
    ----------
    row_values : list[str]
        String representations of all cells in the current row.
    matched_col_index : int
        Zero-based column index of the cell containing the match.
    match : re.Match
        The regex Match object within the target cell string.

    Returns
    -------
    str
        Safe HTML row snippet showing surrounding cell values and highlight.
    """
    segments = []
    for col_index, value in enumerate(row_values):
        if not value:
            continue
        if col_index == matched_col_index:
            segments.append(extract_context(value, match))
        else:
            segments.append(html.escape(value[:config.CONTEXT_CHARS]))
    return " · ".join(segments)


def extract_html_blocks(soup):
    """
    Extract non-overlapping visible text blocks from a parsed HTML tree.

    Removes non-visible script/style nodes and skips wrapper containers that
    hold nested block elements to prevent duplicate match reporting.

    Parameters
    ----------
    soup : bs4.BeautifulSoup
        Parsed HTML document tree.

    Returns
    -------
    list[tuple[str, str]]
        Pairs of (tag_name, cleaned_text) for each leaf block element.
    """
    for ignored in soup.find_all(config.HTML_IGNORED_TAGS):
        ignored.decompose()

    blocks = []
    for element in soup.find_all(HTML_LEAF_SEARCH_TAGS):
        if element.find(HTML_LEAF_SEARCH_TAGS):
            continue
        text_content = element.get_text(separator=" ", strip=True)
        if text_content:
            blocks.append((element.name, text_content))
    return blocks


def make_result(file_name, file_type, location, context, relative_path="", url=None):
    """
    Construct a standardized dictionary representation of a single search match.

    Parameters
    ----------
    file_name : str
        Name of the document or title of the web page.
    file_type : str
        Format identifier ('TXT', 'HTML', 'PDF', 'XLSX', or 'WEB').
    location : str
        Exact location identifier (e.g., 'Line 14', 'Cell B2', 'Page 1').
    context : str
        Snippet containing the highlighted text.
    relative_path : str, optional
        Relative file path from the repository root, by default "".
    url : str or None, optional
        Target live URL if result originates from the web, by default None.

    Returns
    -------
    dict
        Structured result entry ready for JSON serialization.
    """
    return {
        "file_name": file_name,
        "file_type": file_type,
        "location": location,
        "context": context,
        "relative_path": relative_path.replace("\\", "/"),
        "url": url,
    }


# ---------------------------------------------------------------------------
# Format-Specific Search Functions
# ---------------------------------------------------------------------------

def search_in_txt(file_path, pattern):
    """
    Search for a compiled pattern in a plain text file line by line.

    Parameters
    ----------
    file_path : str
        Relative path to the text file.
    pattern : re.Pattern
        The compiled regular expression to match.

    Returns
    -------
    list[dict]
        List of matching result records.
    """
    results = []
    file_name = os.path.basename(file_path)

    try:
        with open(
            file_path, "r", encoding=config.DEFAULT_ENCODING, errors="replace"
        ) as text_file:
            for line_number, line_content in enumerate(text_file, start=1):
                for match in pattern.finditer(line_content):
                    results.append(
                        make_result(
                            file_name=file_name,
                            file_type=config.TYPE_TXT,
                            location=f"Line {line_number}",
                            context=extract_context(line_content, match),
                            relative_path=file_path,
                        )
                    )
                    if len(results) >= config.MAX_RESULTS:
                        return results
    except OSError:
        pass

    return results


def search_in_html(file_path, pattern):
    """
    Parse an HTML document with BeautifulSoup and search visible text blocks.

    Parameters
    ----------
    file_path : str
        Relative path to the HTML document.
    pattern : re.Pattern
        The compiled regular expression to match.

    Returns
    -------
    list[dict]
        List of matching result records.
    """
    results = []
    file_name = os.path.basename(file_path)

    try:
        with open(
            file_path, "r", encoding=config.DEFAULT_ENCODING, errors="replace"
        ) as html_file:
            soup = BeautifulSoup(html_file, config.HTML_PARSER)

        for block_index, (tag_name, text_content) in enumerate(
            extract_html_blocks(soup), start=1
        ):
            for match in pattern.finditer(text_content):
                results.append(
                    make_result(
                        file_name=file_name,
                        file_type=config.TYPE_HTML,
                        location=f"Block {block_index} <{tag_name}>",
                        context=extract_context(text_content, match),
                        relative_path=file_path,
                    )
                )
                if len(results) >= config.MAX_RESULTS:
                    return results
    except OSError:
        pass

    return results


def search_in_pdf(file_path, pattern):
    """
    Extract and search page text from a PDF document using pypdf.

    Parameters
    ----------
    file_path : str
        Relative path to the PDF file.
    pattern : re.Pattern
        The compiled regular expression to match.

    Returns
    -------
    list[dict]
        List of matching result records.
    """
    results = []
    file_name = os.path.basename(file_path)

    try:
        with open(file_path, "rb") as pdf_file:
            reader = pypdf.PdfReader(pdf_file)
            for page_number, page in enumerate(reader.pages, start=1):
                page_text = page.extract_text() or ""
                for match in pattern.finditer(page_text):
                    results.append(
                        make_result(
                            file_name=file_name,
                            file_type=config.TYPE_PDF,
                            location=f"Page {page_number}",
                            context=extract_context(page_text, match),
                            relative_path=file_path,
                        )
                    )
                    if len(results) >= config.MAX_RESULTS:
                        return results
    except (OSError, pypdf.errors.PdfReadError):
        pass

    return results


def search_in_excel(file_path, pattern):
    """
    Inspect every sheet and cell in an Excel workbook using openpyxl.

    Parameters
    ----------
    file_path : str
        Relative path to the Excel file (.xlsx).
    pattern : re.Pattern
        The compiled regular expression to match.

    Returns
    -------
    list[dict]
        List of matching result records with exact cell coordinates and row context.
    """
    results = []
    file_name = os.path.basename(file_path)
    workbook = None

    try:
        workbook = openpyxl.load_workbook(file_path, read_only=True, data_only=True)
        for sheet_name in workbook.sheetnames:
            worksheet = workbook[sheet_name]
            for row in worksheet.iter_rows():
                row_values = [
                    str(cell.value).strip() if cell.value is not None else ""
                    for cell in row
                ]
                for col_index, (cell, cell_value) in enumerate(zip(row, row_values)):
                    if not cell_value:
                        continue
                    for match in pattern.finditer(cell_value):
                        cell_loc = f"Sheet '{sheet_name}' · Cell {cell.coordinate}"
                        results.append(
                            make_result(
                                file_name=file_name,
                                file_type=config.TYPE_XLS,
                                location=cell_loc,
                                context=build_excel_row_context(
                                    row_values, col_index, match
                                ),
                                relative_path=file_path,
                            )
                        )
                        if len(results) >= config.MAX_RESULTS:
                            return results
    except OSError:
        pass
    except Exception:
        pass
    finally:
        if workbook is not None:
            workbook.close()

    return results


# ---------------------------------------------------------------------------
# Live Web Search Functions
# ---------------------------------------------------------------------------

def fetch_urls_from_ddgs(search_query):
    """
    Query DuckDuckGo for top web results, returning fallback URLs on error.

    Parameters
    ----------
    search_query : str
        Text query sent to the DuckDuckGo search backend.

    Returns
    -------
    list[str]
        List of destination URLs to download and inspect.
    """
    try:
        with DDGS() as ddgs:
            search_items = list(
                ddgs.text(search_query, max_results=config.MAX_WEB_RESULTS)
            )
        found_urls = [item["href"] for item in search_items if "href" in item]
        if found_urls:
            return found_urls
    except Exception:
        pass

    return list(config.FALLBACK_URLS)


def fetch_page_text_and_title(url):
    """
    Download a live web page and parse its visible text blocks and title.

    Parameters
    ----------
    url : str
        The web page URL to download.

    Returns
    -------
    tuple[str, str, list[str]]
        Tuple of (url, page_title, visible_text_blocks).
    """
    headers = {"User-Agent": config.USER_AGENT}
    try:
        response = requests.get(url, headers=headers, timeout=config.REQUEST_TIMEOUT)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, config.HTML_PARSER)
        page_title = (
            soup.title.get_text(strip=True)
            if soup.title and soup.title.string
            else url
        )
        text_blocks = [text for _, text in extract_html_blocks(soup)]
        return url, page_title, text_blocks
    except requests.RequestException:
        return url, url, []
    except Exception:
        return url, url, []


def search_web_pages(pattern, search_query):
    """
    Execute concurrent live web search across top results for the pattern.

    Parameters
    ----------
    pattern : re.Pattern
        The compiled regular expression to match inside each webpage.
    search_query : str
        Keywords provided to find relevant webpages.

    Returns
    -------
    list[dict]
        List of matching result records from live web pages.
    """
    target_urls = fetch_urls_from_ddgs(search_query)
    results = []

    worker_count = min(config.MAX_WEB_WORKERS, max(1, len(target_urls)))
    with ThreadPoolExecutor(max_workers=worker_count) as executor:
        fetched_pages = list(executor.map(fetch_page_text_and_title, target_urls))

    for url, page_title, text_blocks in fetched_pages:
        page_match_count = 0
        for block_index, text_block in enumerate(text_blocks, start=1):
            for match in pattern.finditer(text_block):
                results.append(
                    make_result(
                        file_name=page_title,
                        file_type=config.TYPE_WEB,
                        location=f"Snippet {block_index}",
                        context=extract_context(text_block, match),
                        relative_path=url,
                        url=url,
                    )
                )
                page_match_count += 1
                if len(results) >= config.MAX_RESULTS:
                    return results
                if page_match_count >= config.MAX_SNIPPETS_PER_PAGE:
                    break
            if page_match_count >= config.MAX_SNIPPETS_PER_PAGE:
                break

    return results


# ---------------------------------------------------------------------------
# Directory Traversal & Orchestration
# ---------------------------------------------------------------------------

def collect_files(directory_path, extension):
    """
    Retrieve a sorted list of relative file paths matching an extension.

    Parameters
    ----------
    directory_path : str
        Directory to scan relative to repository root.
    extension : str
        File extension filter (e.g., '.txt', '.pdf').

    Returns
    -------
    list[str]
        Sorted list of relative file paths.
    """
    if not os.path.isdir(directory_path):
        return []
    return sorted(
        os.path.join(directory_path, file_name)
        for file_name in os.listdir(directory_path)
        if file_name.lower().endswith(extension)
    )


def run_search(query, mode, case_sensitive, file_filter, topic_keyword=""):
    """
    Coordinate and execute search across local documents and live web pages.

    Parameters
    ----------
    query : str
        The search string or regex expression.
    mode : str
        'word' for literal string matching or 'regex' for regex patterns.
    case_sensitive : bool
        Whether comparison distinguishes uppercase and lowercase characters.
    file_filter : str
        Filter selection ('all', 'txt', 'html', 'pdf', 'excel', 'web').
    topic_keyword : str, optional
        Optional search topic for live web retrieval, by default "".

    Returns
    -------
    tuple[list[dict], str | None, str]
        A 3-tuple containing:
        - List of result dictionaries
        - Error message string if any, or None
        - Measured search execution time formatted as a string (e.g., '0.024s')
    """
    start_time = time.perf_counter()

    if not query or not query.strip():
        return [], "Search query must not be empty.", format_elapsed(start_time)

    try:
        pattern = build_pattern(query, mode, case_sensitive)
    except re.error as regex_error:
        return (
            [],
            f"Invalid regex pattern: {regex_error}",
            format_elapsed(start_time),
        )

    if file_filter == config.FILTER_WEB:
        effective_topic = topic_keyword.strip() or query
        web_results = search_web_pages(pattern, effective_topic)
        return web_results, None, format_elapsed(start_time)

    format_targets = {
        config.FILTER_TXT: (config.PATH_TXT, config.EXT_TXT, search_in_txt),
        config.FILTER_HTML: (config.PATH_HTML, config.EXT_HTML, search_in_html),
        config.FILTER_PDF: (config.PATH_PDF, config.EXT_PDF, search_in_pdf),
        config.FILTER_XLS: (config.PATH_XLS, config.EXT_XLS, search_in_excel),
    }

    if file_filter == config.FILTER_ALL:
        targets = list(format_targets.values())
    elif file_filter in format_targets:
        targets = [format_targets[file_filter]]
    else:
        targets = []

    all_results = []
    for directory, extension, search_function in targets:
        for file_path in collect_files(directory, extension):
            all_results.extend(search_function(file_path, pattern))
            if len(all_results) >= config.MAX_RESULTS:
                return (
                    all_results[:config.MAX_RESULTS],
                    None,
                    format_elapsed(start_time),
                )

    return all_results, None, format_elapsed(start_time)
