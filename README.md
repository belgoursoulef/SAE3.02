# DocSearch — Multi-Format & Live Web Search Engine

**Author & Creator:** Belgour Aicha Soulef

## 1. Project Overview

**DocSearch** is a local client/server multi-format document and live web search engine built in Python 3 using Flask for SAE 3.02. It supports literal word queries and full Regular Expression (Regex) pattern matching across local documents and live web pages:

* **Text Files (`.txt`)**: Returns relative file path, exact line numbers, and HTML-safe highlighted surrounding context.
* **HTML Documents (`.html`)**: Parsed with `BeautifulSoup`. Supports arbitrary filenames including numeric filenames (e.g., `1024.html`), returning semantic block indices and visible text snippets without container duplication.
* **PDF Documents (`.pdf`)**: Parsed with `pypdf`. Extracts text page by page, returning exact page numbers in Arabic digits and contextual excerpts.
* **Excel Spreadsheets (`.xlsx`)**: Parsed with `openpyxl` in read-only mode. Inspects every worksheet, returning exact cell coordinates (e.g., `A1`, `B2`, `C14`) and full row context.
* **Live Web Search (`WEB`)**: Queries live web pages concurrently using `ddgs`, `ThreadPoolExecutor`, `requests`, and `BeautifulSoup`. Includes an automatic `FALLBACK_URLS` safety net in `config.py` so web search never crashes when offline or rate-limited.
* **Document Upload & Drag-and-Drop**: Allows adding `.txt`, `.html`, `.pdf`, and `.xlsx` files via the search bar upload button or full-window drag-and-drop. Files are sanitized and routed automatically to their relative directories, becoming immediately searchable.

Total search execution time is measured with `time.perf_counter()` and displayed on the results view (e.g., `About 14 results found in 0.012s`).

---

## 2. Client / Server Architecture & Clean Code Principles

```
[ Client Interface ] (Browser: Vanilla JS + Frosted Glass CSS + Three.js WebGL)
         │
         ├──► GET  /search?q=...&mode=...&case_sensitive=...&filter=...
         └──► POST /upload (multipart/form-data)
         ▼
[ Flask Server ] (app.py / server.py)
         │
         ▼
[ Core Search Engine ] (search_engine.py)
         │
         ├─► Reads all constants & relative paths from config.py
         ├─► Compiles pattern safely via build_pattern()
         ├─► Dispatches to single-responsibility parsers:
         │     ├── search_in_txt()
         │     ├── search_in_html()
         │     ├── search_in_pdf()
         │     ├── search_in_excel()
         │     └── search_web_pages()
         └─► Escapes HTML & wraps matches in <mark> via extract_context()
```

### Coding Standards
1. **Centralized Configuration (`config.py`)**: Every constant, relative directory path, limit, timeout, and status code is defined in `UPPERCASE_WITH_UNDERSCORES`. No magic numbers or hardcoded paths appear in logic modules.
2. **Strictly Relative File Paths**: All file operations use relative paths joined with `os.path.join`. Absolute paths are strictly prohibited.
3. **100% English Codebase**: All variable names, function names, comments, docstrings, and interface labels are written in clear English.
4. **100% Docstring Coverage**: Every function across every Python module documents its behavior, parameters, and return values.

---

## 3. Repository Structure

```
SAE3.02/
├── config.py                    # Centralized uppercase constants & relative paths
├── app.py                       # Primary Flask web server (/ , /search, /upload)
├── server.py                    # Secondary entry point for 'python server.py'
├── search_engine.py             # Modular single-responsibility search backend
├── setup_samples.py             # Automated sample generator (.txt, .html, .pdf, .xlsx)
├── requirements.txt             # Python package dependencies
├── README.md                    # Project documentation & submission checklist
├── LICENSE                      # MIT License
├── documents/
│   ├── txt/                     # Plain-text files (sample.txt, 42.txt)
│   ├── html/                    # HTML documents (sample.html, 1024.html)
│   ├── pdf/                     # Multi-page PDF files (sample.pdf, 1984.pdf)
│   └── excel/                   # Excel workbooks (sample.xlsx, 123.xlsx)
├── templates/
│   └── index.html               # Single-page web client template
└── static/
    ├── css/
    │   └── style.css            # Frosted glass UI & responsive SERP layout
    ├── images/
    │   └── architecture.jpg     # Architecture flow diagram shown in Help modal
    └── js/
        ├── main.js              # Search controller, SERP renderer & file upload
        └── shadergradient-bg.js # Hardware-accelerated oceanic WebGL backdrop
```

---

## 4. Installation & Setup

### Prerequisites
* Python 3.10 or newer
* `pip` package manager

### Steps

1. **Clone the repository**:
   ```bash
   git clone https://github.com/belgoursoulef/SAE3.02.git
   cd SAE3.02
   ```

2. **Create and activate a virtual environment** *(recommended)*:
   ```bash
   # Windows (PowerShell):
   python -m venv venv
   .\venv\Scripts\Activate.ps1

   # macOS / Linux:
   python3 -m venv venv
   source venv/bin/activate
   ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Generate sample documents**:
   ```bash
   python setup_samples.py
   ```

---

## 5. Running & Using the Application

Start the local Flask server:

```bash
python app.py
```
*(or `python server.py`)*

Open your browser at:
```
http://127.0.0.1:5000
```

### Interface Controls
* **Regex Toggle (`.*`)**: Switch between literal keyword matching and full Python regular expressions.
* **Case Sensitivity (`Aa`)**: Toggle exact uppercase/lowercase matching.
* **Upload (`Paperclip` / Drag & Drop)**: Drop `.txt`, `.html`, `.pdf`, or `.xlsx` files anywhere onto the page to add them to the local corpus immediately.
* **Format Filter Tabs**: Filter matches across `All`, `Text (.txt)`, `HTML`, `PDF`, `Excel (.xlsx)`, and `Live Web`.
* **Architecture & Help (`?`)**: Open the top-right help modal for an illustrated overview of the client/server pipeline and search options.

---

## 6. Author & License

Created by **Belgour Aicha Soulef**.

This project is licensed under the MIT License — see [LICENSE](LICENSE) for details.
