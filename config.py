"""
config.py
---------
Centralized configuration constants for the DocSearch application.
All constants follow UPPERCASE_WITH_UNDERSCORES naming and use relative paths.
"""

import os

# ---------------------------------------------------------------------------
# Server (local defaults, overridden automatically when running on Render)
# ---------------------------------------------------------------------------
IS_RENDER = os.environ.get("RENDER", "").lower() == "true"
HOST = "0.0.0.0" if IS_RENDER else "127.0.0.1"
PORT = int(os.environ.get("PORT", 5000))
DEBUG = not IS_RENDER
HTTP_BAD_REQUEST = 400

MAX_UPLOAD_MB = 16
MAX_CONTENT_LENGTH = MAX_UPLOAD_MB * 1024 * 1024

# ---------------------------------------------------------------------------
# Relative directory paths (absolute paths are strictly forbidden)
# ---------------------------------------------------------------------------
PATH_TXT = "documents/txt"
PATH_HTML = "documents/html"
PATH_PDF = "documents/pdf"
PATH_XLS = "documents/excel"

# ---------------------------------------------------------------------------
# Search filters, modes and supported document formats
# ---------------------------------------------------------------------------
FILTER_ALL = "all"
FILTER_TXT = "txt"
FILTER_HTML = "html"
FILTER_PDF = "pdf"
FILTER_XLS = "excel"
FILTER_WEB = "web"

MODE_WORD = "word"
MODE_REGEX = "regex"

EXT_TXT = ".txt"
EXT_HTML = ".html"
EXT_PDF = ".pdf"
EXT_XLS = ".xlsx"

TYPE_TXT = "TXT"
TYPE_HTML = "HTML"
TYPE_PDF = "PDF"
TYPE_XLS = "XLSX"
TYPE_WEB = "WEB"

# filter name -> (relative directory, file extension, result type label)
FORMATS = {
    FILTER_TXT: (PATH_TXT, EXT_TXT, TYPE_TXT),
    FILTER_HTML: (PATH_HTML, EXT_HTML, TYPE_HTML),
    FILTER_PDF: (PATH_PDF, EXT_PDF, TYPE_PDF),
    FILTER_XLS: (PATH_XLS, EXT_XLS, TYPE_XLS),
}

# file extension -> destination directory used by the upload route
UPLOAD_FOLDER_MAP = {ext: path for path, ext, _ in FORMATS.values()}
ALLOWED_EXTENSIONS = frozenset(UPLOAD_FOLDER_MAP)

# ---------------------------------------------------------------------------
# Search parameters
# ---------------------------------------------------------------------------
DEFAULT_ENCODING = "utf-8"
CONTEXT_CHARS = 80
MAX_RESULTS = 100
TIME_DECIMAL_PLACES = 3

# ---------------------------------------------------------------------------
# HTML parsing and live web search
# ---------------------------------------------------------------------------
HTML_PARSER = "html.parser"
HTML_IGNORED_TAGS = ("script", "style", "noscript")
HTML_BLOCK_TAGS = (
    "p", "h1", "h2", "h3", "h4", "h5", "h6",
    "li", "td", "th", "blockquote", "pre", "div",
)

MAX_WEB_RESULTS = 8
MAX_WEB_WORKERS = 8
MAX_SNIPPETS_PER_PAGE = 6
REQUEST_TIMEOUT = 3

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/124.0.0.0 Safari/537.36"
)

FALLBACK_URLS = (
    "https://www.python.org",
    "https://developer.mozilla.org/en-US/docs/Web/JavaScript/Guide/Regular_expressions",
    "https://flask.palletsprojects.com",
    "https://en.wikipedia.org/wiki/Python_(programming_language)",
)
