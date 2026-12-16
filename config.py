"""
config.py
---------
Centralized configuration constants for the DocSearch application.
All constants follow UPPERCASE_WITH_UNDERSCORES naming and use relative paths.
"""

import os

# ---------------------------------------------------------------------------
# Server Configuration (Local Defaults + Render Cloud Compatibility)
# ---------------------------------------------------------------------------
DEFAULT_HOST = "127.0.0.1"
RENDER_HOST = "0.0.0.0"
DEFAULT_PORT = "5000"

IS_RENDER = os.environ.get("RENDER", "").lower() == "true"
HOST = RENDER_HOST if IS_RENDER else DEFAULT_HOST
PORT = int(os.environ.get("PORT", DEFAULT_PORT))
DEBUG = not IS_RENDER
HTTP_BAD_REQUEST = 400

# ---------------------------------------------------------------------------
# Relative Directory Paths (Absolute paths are strictly forbidden)
# ---------------------------------------------------------------------------
PATH_TXT = "documents/txt"
PATH_HTML = "documents/html"
PATH_PDF = "documents/pdf"
PATH_XLS = "documents/excel"

# ---------------------------------------------------------------------------
# Encoding & Search Parameters
# ---------------------------------------------------------------------------
DEFAULT_ENCODING = "utf-8"
PDF_STREAM_ENCODING = "latin-1"
CONTEXT_CHARS = 80
MAX_RESULTS = 100
TIME_DECIMAL_PLACES = 3

# ---------------------------------------------------------------------------
# HTML & Web Search Settings
# ---------------------------------------------------------------------------
HTML_PARSER = "html.parser"
HTML_IGNORED_TAGS = ("script", "style", "noscript")
HTML_BLOCK_TAGS = (
    "p", "h1", "h2", "h3", "h4", "h5", "h6",
    "li", "td", "th", "blockquote", "pre",
)

MAX_WEB_RESULTS = 4
MAX_WEB_WORKERS = 4
MAX_SNIPPETS_PER_PAGE = 6
REQUEST_TIMEOUT = 5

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

# ---------------------------------------------------------------------------
# Supported File Extensions, Result Types & Upload Routing
# ---------------------------------------------------------------------------
EXT_TXT = ".txt"
EXT_HTML = ".html"
EXT_PDF = ".pdf"
EXT_XLS = ".xlsx"

TYPE_TXT = "TXT"
TYPE_HTML = "HTML"
TYPE_PDF = "PDF"
TYPE_XLS = "XLSX"
TYPE_WEB = "WEB"

ALLOWED_EXTENSIONS = frozenset({EXT_TXT, EXT_HTML, EXT_PDF, EXT_XLS})

MAX_UPLOAD_MB = 16
BYTES_PER_KB = 1024
MAX_CONTENT_LENGTH = MAX_UPLOAD_MB * BYTES_PER_KB * BYTES_PER_KB

UPLOAD_FOLDER_MAP = {
    EXT_TXT: PATH_TXT,
    EXT_HTML: PATH_HTML,
    EXT_PDF: PATH_PDF,
    EXT_XLS: PATH_XLS,
}

# ---------------------------------------------------------------------------
# Filter Identifiers & Search Modes
# ---------------------------------------------------------------------------
FILTER_ALL = "all"
FILTER_TXT = "txt"
FILTER_HTML = "html"
FILTER_PDF = "pdf"
FILTER_XLS = "excel"
FILTER_WEB = "web"

MODE_WORD = "word"
MODE_REGEX = "regex"

# ---------------------------------------------------------------------------
# API Response JSON Keys
# ---------------------------------------------------------------------------
FIELD_QUERY = "query"
FIELD_RESULTS = "results"
FIELD_COUNT = "count"
FIELD_ERROR = "error"
FIELD_EXECUTION_TIME = "execution_time"

# ---------------------------------------------------------------------------
# Sample PDF Layout Constants
# ---------------------------------------------------------------------------
PDF_PAGE_WIDTH = 612
PDF_PAGE_HEIGHT = 792
PDF_FONT_SIZE = 12
PDF_MARGIN_X = 50
PDF_START_Y = 720
PDF_LINE_LEADING = 16
