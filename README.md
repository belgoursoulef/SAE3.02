<img width="4608" height="9080" alt="belgoursoulef-sae3 02-diagram" src="https://github.com/user-attachments/assets/4701d17f-bb2a-4167-a9fa-75270bf9dea4" />
# DocSearch Multi-Format & Live Web Search Engine

[![Architecture diagram](https://gitdiagram.com/diagram-badge.svg)](https://gitdiagram.com/belgoursoulef/sae3.02?utm_source=readme&utm_medium=badge)
[![Deployed on Render](https://img.shields.io/badge/Deployed%20on-Render-46E3B7?style=flat&logo=render&logoColor=white)](https://docsearch-sae302.onrender.com/)
![Python](https://img.shields.io/badge/Python-3776AB?style=flat&logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-000000?style=flat&logo=flask&logoColor=white)

**Author & Creator:** Belgour Aicha Soulef

## 1. Project Overview

**DocSearch** is a local client/server multi-format document and live web search engine built in Python 3 using Flask for SAE 3.02. It supports case-sensitive or case-insensitive keyword matching across local documents and live web pages:

* **Text Files (`.txt`)**: Returns relative file path, exact line numbers, and HTML-safe highlighted surrounding context.
* **HTML Documents (`.html`)**: Parsed with `BeautifulSoup`. Supports arbitrary filenames including numeric filenames (e.g., `1024.html`), returning semantic block indices and visible text snippets without container duplication.
* **PDF Documents (`.pdf`)**: Parsed with `pypdf`. Extracts text page by page, returning exact page numbers in Arabic digits and contextual excerpts.
* **Excel Spreadsheets (`.xlsx`)**: Parsed with `openpyxl` in read-only mode. Inspects every worksheet, returning exact cell coordinates (e.g., `A1`, `B2`, `C14`) and full row context.
* **Live Web Search (`WEB`)**: Returns real search-engine results — one card per page with title, domain, and highlighted snippet — powered by `ddgs` (DuckDuckGo). Redirect links are resolved concurrently with `ThreadPoolExecutor`, and a `FALLBACK_URLS` safety net in `config.py` keeps web search working when offline or rate-limited.
* **In-Memory Index**: Extracted document segments are cached by path and file modification time, so repeat searches skip re-parsing entirely (first search builds the index, later ones are near-instant).
* **Document Upload & Drag-and-Drop**: Allows adding `.txt`, `.html`, `.pdf`, and `.xlsx` files via the search bar upload button or full-window drag-and-drop. Files are sanitized and routed automatically to their relative directories, becoming immediately searchable.

Total search execution time is measured with `time.perf_counter()` and displayed on the results view.

---

## 2. Architecture 

<img width="4608" height="9080" alt="belgoursoulef-sae3 02-diagram" src="https://github.com/user-attachments/assets/1e0c59ab-5652-4c48-813e-dee6d6130909" />


---

## 3. Repository Structure

```
SAE3.02/
├── config.py                    # Centralized uppercase constants & relative paths
├── app.py                       # Flask web server (/ , /documents, /search, /upload)
├── search_engine.py             # Modular single-responsibility search backend
├── requirements.txt             # Python package dependencies
├── render.yaml                  # Render 1-click cloud deployment blueprint
├── README.md                    # Project documentation & deployment guide
├── LICENSE                      # MIT License
├── documents/
│   ├── txt/                     # Plain-text files (sample.txt, 42.txt)
│   ├── html/                    # HTML documents (sample.html, 1024.html)
│   ├── pdf/                     # Multi-page PDF files (sample.pdf, 1984.pdf)
│   └── excel/                   # Excel workbooks (sample.xlsx, 123.xlsx)
├── tests/
│   └── test_search_engine.py    # pytest suite for the search backend
├── templates/
│   └── index.html               # Single-page web client template
└── static/
    ├── css/
    │   └── style.css            # Frosted glass UI & responsive SERP layout
    ├── images/
    │   ├── architecture.jpg     # Architecture flow diagram shown in Help modal
    │   ├── athena_statue.png    # Athena emblem on the home screen
    │   └── school_of_athens.jpg # Renaissance backdrop for the home screen
    └── js/
        └── main.js              # Search controller, SERP renderer & file upload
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

The `documents/` folder already contains sample files; you can also add your
own via the upload button or drag-and-drop in the app.

4. **Run the tests** *(optional)*:
   ```bash
   python -m pytest tests/ -q
   ```

---

## 5. Running & Using the Application
Directly via https://docsearch-sae302.onrender.com/ 
Or
Start the local Flask server:

```bash
python app.py
```

Open your browser at:
```
http://127.0.0.1:5000
```

### Interface Controls
* **Case Sensitivity (`Aa`)**: Toggle exact uppercase/lowercase matching.
* **Upload (`Paperclip` / Drag & Drop)**: Drop `.txt`, `.html`, `.pdf`, or `.xlsx` files anywhere onto the page to add them to the local corpus immediately.
* **Format Filter Tabs**: Filter matches across `All`, `Text (.txt)`, `HTML`, `PDF`, `Excel (.xlsx)`, and `Live Web`.
* **Architecture & Help (`?`)**: Open the top-right help modal for an illustrated overview of the client/server pipeline and search options.

---

## 6. Author & License

Created by **Belgour Aicha Soulef**.

This project is licensed under the MIT License — see [LICENSE](LICENSE) for details.
