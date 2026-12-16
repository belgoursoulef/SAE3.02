"""
setup_samples.py
----------------
Generates the sample documents (TXT, HTML, PDF, Excel) used to try the search.
Digit-only filenames (42.txt, 1024.html, 1984.pdf, 123.xlsx) are included on
purpose to check that numeric names are handled correctly.
"""

import os

import openpyxl
from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

import config

PDF_STREAM_ENCODING = "latin-1"
PDF_PAGE_WIDTH = 612
PDF_PAGE_HEIGHT = 792
PDF_FONT_SIZE = 12
PDF_MARGIN_X = 50
PDF_START_Y = 720
PDF_LINE_LEADING = 16

TXT_SAMPLES = {
    "sample.txt": [
        "Welcome to DocSearch, an academic multi-format document search engine.",
        "This application parses TXT, HTML, PDF, and Excel files locally.",
        "You can test full regex searches as well as case-sensitive matching.",
        "Python 3 with Flask provides a fast local client-server setup.",
        "Universite d'Artois computer science project submission.",
    ],
    "42.txt": [
        "File 42: The answer to the ultimate question of life and computing.",
        "Testing numeric file names in the document search pipeline.",
        "Regex example: [0-9]{2} accurately matches double-digit file numbers.",
        "Search engines must handle arbitrary file naming conventions gracefully.",
    ],
}

HTML_TEMPLATE = (
    '<!DOCTYPE html>\n<html lang="en">\n<head>\n  <meta charset="UTF-8" />\n'
    "  <title>{title}</title>\n</head>\n<body>\n{body}\n</body>\n</html>\n"
)

HTML_SAMPLES = {
    "sample.html": (
        "DocSearch Overview",
        "  <h1>DocSearch Architecture Overview</h1>\n"
        "  <p>The system connects a web client with a Flask Python backend.</p>\n"
        "  <p>BeautifulSoup parses visible text from web and HTML files.</p>\n"
        "  <ul>\n"
        "    <li>Full regex pattern scanning</li>\n"
        "    <li>Cross-platform relative path support</li>\n"
        "    <li>Clean code architecture</li>\n"
        "  </ul>",
    ),
    "1024.html": (
        "Page 1024 Benchmark",
        "  <h1>Page 1024 — Numeric HTML Benchmark</h1>\n"
        "  <p>This page tests digit filenames like 1024.html.</p>\n"
        "  <p>Binary memory units: 1024 bytes equal one kibibyte.</p>\n"
        "  <div><p>Search engines index numeric identifiers accurately.</p></div>",
    ),
}

PDF_SAMPLES = {
    "sample.pdf": [
        [
            "DocSearch Document - Page 1",
            "This multi-page PDF file validates pypdf text extraction.",
            "Flask and Python power the local search server.",
            "End of Page 1.",
        ],
        [
            "DocSearch Document - Page 2",
            "Second page of the sample document.",
            "The search engine pinpoints the exact page number in digits.",
            "Regular expressions can match patterns across pages.",
        ],
    ],
    "1984.pdf": [
        [
            "George Orwell 1984 Reference Document - Page 1",
            "Testing numeric named PDF files in the indexing engine.",
            "Search for 1984 to confirm accurate numeric pattern matches.",
        ],
        [
            "George Orwell 1984 Reference Document - Page 2",
            "Second page content with additional text for testing.",
            "All pages are extracted with page indices in Arabic numerals.",
        ],
    ],
}

XLSX_SAMPLES = {
    "sample.xlsx": {
        "Technologies": [
            ["Library", "Category", "Language", "Version"],
            ["Flask", "Web Server", "Python", "3.0.3"],
            ["BeautifulSoup", "HTML Parser", "Python", "4.12.0"],
            ["pypdf", "PDF Parser", "Python", "4.0.0"],
            ["openpyxl", "Excel Engine", "Python", "3.1.5"],
            ["ddgs", "Web Search", "Python", "9.16.1"],
        ],
        "Specifications": [
            ["Requirement", "Target", "Status"],
            ["Relative Paths", "Mandatory", "Implemented"],
            ["Cell Coordinates", "Exact e.g. B2", "Implemented"],
            ["Live Web Search", "ddgs + requests", "Implemented"],
        ],
    },
    "123.xlsx": {
        "Scores": [
            ["Student ID", "Subject", "Score", "Evaluation"],
            [101, "Algorithms", 18.5, "Excellent work"],
            [102, "Web Development", 19.0, "Outstanding"],
            [103, "Python Architecture", 20.0, "Perfect score"],
        ],
    },
}


def create_text_file(file_path, content):
    """Write text content to a UTF-8 file and report it; return None."""
    with open(file_path, "w", encoding=config.DEFAULT_ENCODING) as handle:
        handle.write(content)
    print(f"  [Created] {file_path}")


def add_pdf_page(pdf_writer, lines_of_text):
    """Append a page holding the given text lines to a PdfWriter; return None."""
    commands = [
        "BT",
        f"/F1 {PDF_FONT_SIZE} Tf",
        f"{PDF_MARGIN_X} {PDF_START_Y} Td",
        f"{PDF_LINE_LEADING} TL",
    ]
    for line in lines_of_text:
        escaped = line.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
        commands.append(f"({escaped}) Tj T*")
    commands.append("ET")

    stream = DecodedStreamObject()
    stream.set_data(
        "\n".join(commands).encode(PDF_STREAM_ENCODING, errors="replace")
    )
    font = DictionaryObject({
        NameObject("/Type"): NameObject("/Font"),
        NameObject("/Subtype"): NameObject("/Type1"),
        NameObject("/BaseFont"): NameObject("/Helvetica"),
    })

    page = pdf_writer.add_blank_page(
        width=PDF_PAGE_WIDTH, height=PDF_PAGE_HEIGHT
    )
    page[NameObject("/Contents")] = pdf_writer._add_object(stream)
    page[NameObject("/Resources")] = DictionaryObject({
        NameObject("/Font"): DictionaryObject({
            NameObject("/F1"): pdf_writer._add_object(font)
        })
    })


def create_pdf_file(file_path, pages):
    """Write a multi-page PDF (one list of text lines per page); return None."""
    writer = PdfWriter()
    for lines in pages:
        add_pdf_page(writer, lines)
    with open(file_path, "wb") as handle:
        writer.write(handle)
    print(f"  [Created] {file_path}")


def create_excel_file(file_path, sheets):
    """Write a workbook from a {sheet_title: rows} mapping; return None."""
    workbook = openpyxl.Workbook()
    workbook.remove(workbook.active)
    for title, rows in sheets.items():
        sheet = workbook.create_sheet(title)
        for row in rows:
            sheet.append(row)
    workbook.save(file_path)
    print(f"  [Created] {file_path}")


def main():
    """Create every document folder and sample file; return None."""
    print("\n=== Populating Sample Document Repositories ===")
    for folder in config.UPLOAD_FOLDER_MAP.values():
        os.makedirs(folder, exist_ok=True)

    for name, lines in TXT_SAMPLES.items():
        create_text_file(os.path.join(config.PATH_TXT, name), "\n".join(lines) + "\n")
    for name, (title, body) in HTML_SAMPLES.items():
        create_text_file(
            os.path.join(config.PATH_HTML, name),
            HTML_TEMPLATE.format(title=title, body=body),
        )
    for name, pages in PDF_SAMPLES.items():
        create_pdf_file(os.path.join(config.PATH_PDF, name), pages)
    for name, sheets in XLSX_SAMPLES.items():
        create_excel_file(os.path.join(config.PATH_XLS, name), sheets)
    print("=== Sample Documents Successfully Generated ===\n")


if __name__ == "__main__":
    main()
