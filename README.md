# DocSearch Multi-Format & Live Web Search Engine

[![Architecture diagram](https://gitdiagram.com/diagram-badge.svg)](https://gitdiagram.com/belgoursoulef/sae3.02?utm_source=readme&utm_medium=badge)
![Python](https://img.shields.io/badge/Python-3776AB?style=flat&logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-000000?style=flat&logo=flask&logoColor=white)

**Author & Creator:** Belgour Aicha Soulef

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/belgoursoulef/SAE3.02)

## 1. Project Overview

**DocSearch** is a local client/server multi-format document and live web search engine built in Python 3 using Flask for SAE 3.02. It supports literal word queries and full Regular Expression (Regex) pattern matching across local documents and live web pages:

* **Text Files (`.txt`)**: Returns relative file path, exact line numbers, and HTML-safe highlighted surrounding context.
* **HTML Documents (`.html`)**: Parsed with `BeautifulSoup`. Supports arbitrary filenames including numeric filenames (e.g., `1024.html`), returning semantic block indices and visible text snippets without container duplication.
* **PDF Documents (`.pdf`)**: Parsed with `pypdf`. Extracts text page by page, returning exact page numbers in Arabic digits and contextual excerpts.
* **Excel Spreadsheets (`.xlsx`)**: Parsed with `openpyxl` in read-only mode. Inspects every worksheet, returning exact cell coordinates (e.g., `A1`, `B2`, `C14`) and full row context.
* **Live Web Search (`WEB`)**: Queries live web pages concurrently using `ddgs`, `ThreadPoolExecutor`, `requests`, and `BeautifulSoup`. Includes an automatic `FALLBACK_URLS` safety net in `config.py` so web search never crashes when offline or rate-limited.
* **Document Upload & Drag-and-Drop**: Allows adding `.txt`, `.html`, `.pdf`, and `.xlsx` files via the search bar upload button or full-window drag-and-drop. Files are sanitized and routed automatically to their relative directories, becoming immediately searchable.

Total search execution time is measured with `time.perf_counter()` and displayed on the results view .

---

## 2. Architecture 

<img width="6148" height="5408" alt="belgoursoulef-sae3 02-diagram" src="https://github.com/user-attachments/assets/9c9410c0-e6d8-4b71-bb32-3f92c4ff3004" />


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
├── render.yaml                  # Render 1-click cloud deployment blueprint
├── README.md                    # Project documentation & deployment guide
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

## 6. Cloud Deployment (Render)

This repository includes a [render.yaml](render.yaml) Blueprint and `gunicorn` production WSGI configuration to run directly on **Render**:

* **Option A — 1-Click Blueprint Deploy**: Click the **Deploy to Render** button at the top of this README (or open `https://render.com/deploy?repo=https://github.com/belgoursoulef/SAE3.02`), sign in with GitHub, and click **Apply**.
* **Option B — Manual Web Service on Render**:
  * **Repository**: `https://github.com/belgoursoulef/SAE3.02`
  * **Runtime**: `Python 3`
  * **Build Command**: `pip install -r requirements.txt && python setup_samples.py`
  * **Start Command**: `gunicorn app:app --bind 0.0.0.0:$PORT --workers 2 --threads 4 --timeout 60`

---

## 7. Author & License

Created by **Belgour Aicha Soulef**.

This project is licensed under the MIT License — see [LICENSE](LICENSE) for details.
