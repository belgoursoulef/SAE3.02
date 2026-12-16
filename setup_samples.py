"""
setup_samples.py
----------------
Generates sample documents in TXT, HTML, PDF, and Excel formats.
Includes filenames composed of digits (e.g., '1024.html', '42.txt', '1984.pdf',
'123.xlsx') to verify numeric filename and identifier handling.
"""

import os

import openpyxl
from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

import config


# ---------------------------------------------------------------------------
# Directory Management
# ---------------------------------------------------------------------------

def ensure_document_directories():
    """
    Create relative directories for each document format if missing.

    Returns
    -------
    None
    """
    for folder in config.UPLOAD_FOLDER_MAP.values():
        os.makedirs(folder, exist_ok=True)
        print(f"  [Folder Ready] {folder}")


# ---------------------------------------------------------------------------
# Plain Text File Creation
# ---------------------------------------------------------------------------

def create_text_document(file_path, lines):
    """
    Write a list of lines to a plain text file.

    Parameters
    ----------
    file_path : str
        Relative file path.
    lines : list[str]
        Content lines to write.

    Returns
    -------
    None
    """
    with open(file_path, "w", encoding=config.DEFAULT_ENCODING) as file_handle:
        file_handle.write("\n".join(lines) + "\n")
    print(f"  [Created TXT] {file_path}")


def populate_txt_samples():
    """
    Generate standard and digit-named sample text files.

    Returns
    -------
    None
    """
    create_text_document(
        os.path.join(config.PATH_TXT, "sample.txt"),
        [
            "Welcome to DocSearch, an academic multi-format document search engine.",
            "This application parses TXT, HTML, PDF, and Excel files locally.",
            "You can test full regex searches as well as case-sensitive matching.",
            "Python 3 with Flask provides a fast local client-server setup.",
            "Universite d'Artois computer science project submission.",
        ],
    )

    create_text_document(
        os.path.join(config.PATH_TXT, "42.txt"),
        [
            "File 42: The answer to the ultimate question of life and computing.",
            "Testing numeric file names in the document search pipeline.",
            "Regex example: [0-9]{2} accurately matches double-digit file numbers.",
            "Search engines must handle arbitrary file naming conventions gracefully.",
        ],
    )


# ---------------------------------------------------------------------------
# HTML File Creation
# ---------------------------------------------------------------------------

def create_html_document(file_path, title, body_content):
    """
    Generate an HTML5 document file with standard structural elements.

    Parameters
    ----------
    file_path : str
        Relative file path.
    title : str
        Document title tag value.
    body_content : str
        HTML body content elements.

    Returns
    -------
    None
    """
    html_markup = (
        "<!DOCTYPE html>\n"
        "<html lang=\"en\">\n"
        "<head>\n"
        "  <meta charset=\"UTF-8\" />\n"
        f"  <title>{title}</title>\n"
        "</head>\n"
        "<body>\n"
        f"{body_content}\n"
        "</body>\n"
        "</html>\n"
    )
    with open(file_path, "w", encoding=config.DEFAULT_ENCODING) as file_handle:
        file_handle.write(html_markup)
    print(f"  [Created HTML] {file_path}")


def populate_html_samples():
    """
    Generate standard and numeric HTML files (including '1024.html').

    Returns
    -------
    None
    """
    create_html_document(
        os.path.join(config.PATH_HTML, "sample.html"),
        "DocSearch Overview",
        (
            "  <h1>DocSearch Architecture Overview</h1>\n"
            "  <p>The system connects a web client with a Flask Python backend.</p>\n"
            "  <p>BeautifulSoup parses visible text from web and HTML files.</p>\n"
            "  <ul>\n"
            "    <li>Full regex pattern scanning</li>\n"
            "    <li>Cross-platform relative path support</li>\n"
            "    <li>Clean code architecture</li>\n"
            "  </ul>"
        ),
    )

    create_html_document(
        os.path.join(config.PATH_HTML, "1024.html"),
        "Page 1024 Benchmark",
        (
            "  <h1>Page 1024 — Numeric HTML Benchmark</h1>\n"
            "  <p>This page tests digit filenames like 1024.html.</p>\n"
            "  <p>Binary memory units: 1024 bytes equal one kibibyte.</p>\n"
            "  <div><p>Search engines index numeric identifiers accurately.</p></div>"
        ),
    )


# ---------------------------------------------------------------------------
# PDF Document Creation
# ---------------------------------------------------------------------------

def embed_pdf_text_page(pdf_writer, lines_of_text):
    """
    Append a new page containing searchable text to a PdfWriter instance.

    Parameters
    ----------
    pdf_writer : pypdf.PdfWriter
        Target PDF writer instance.
    lines_of_text : list[str]
        Lines of text to embed into the page.

    Returns
    -------
    None
    """
    stream_commands = [
        "BT",
        f"/F1 {config.PDF_FONT_SIZE} Tf",
        f"{config.PDF_MARGIN_X} {config.PDF_START_Y} Td",
        f"{config.PDF_LINE_LEADING} TL",
    ]
    for line in lines_of_text:
        escaped = line.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
        stream_commands.append(f"({escaped}) Tj T*")
    stream_commands.append("ET")
    encoded_stream = "\n".join(stream_commands).encode(
        config.PDF_STREAM_ENCODING, errors="replace"
    )

    new_page = pdf_writer.add_blank_page(
        width=config.PDF_PAGE_WIDTH, height=config.PDF_PAGE_HEIGHT
    )

    content_stream = DecodedStreamObject()
    content_stream.set_data(encoded_stream)

    font_metadata = DictionaryObject({
        NameObject("/Type"): NameObject("/Font"),
        NameObject("/Subtype"): NameObject("/Type1"),
        NameObject("/BaseFont"): NameObject("/Helvetica"),
    })

    resource_map = DictionaryObject({
        NameObject("/Font"): DictionaryObject({
            NameObject("/F1"): pdf_writer._add_object(font_metadata)
        })
    })

    new_page[NameObject("/Contents")] = pdf_writer._add_object(content_stream)
    new_page[NameObject("/Resources")] = resource_map


def create_pdf_document(file_path, pages_lines):
    """
    Write a multi-page PDF document from a list of page text line arrays.

    Parameters
    ----------
    file_path : str
        Relative target file path.
    pages_lines : list[list[str]]
        Text lines grouped by page.

    Returns
    -------
    None
    """
    writer = PdfWriter()
    for page_lines in pages_lines:
        embed_pdf_text_page(writer, page_lines)
    with open(file_path, "wb") as output_file:
        writer.write(output_file)
    print(f"  [Created PDF] {file_path}")


def populate_pdf_samples():
    """
    Generate multi-page PDF documents for search verification.

    Returns
    -------
    None
    """
    create_pdf_document(
        os.path.join(config.PATH_PDF, "sample.pdf"),
        [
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
    )

    create_pdf_document(
        os.path.join(config.PATH_PDF, "1984.pdf"),
        [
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
    )


# ---------------------------------------------------------------------------
# Excel Workbook Creation
# ---------------------------------------------------------------------------

def populate_excel_samples():
    """
    Create sample Excel workbooks with structured rows and cell coordinates.

    Returns
    -------
    None
    """
    sample_path = os.path.join(config.PATH_XLS, "sample.xlsx")
    workbook_one = openpyxl.Workbook()

    sheet_technologies = workbook_one.active
    sheet_technologies.title = "Technologies"
    for row in [
        ["Library", "Category", "Language", "Version"],
        ["Flask", "Web Server", "Python", "3.0.3"],
        ["BeautifulSoup", "HTML Parser", "Python", "4.12.0"],
        ["pypdf", "PDF Parser", "Python", "4.0.0"],
        ["openpyxl", "Excel Engine", "Python", "3.1.5"],
        ["ddgs", "Web Search", "Python", "9.16.1"],
    ]:
        sheet_technologies.append(row)

    sheet_specs = workbook_one.create_sheet(title="Specifications")
    for row in [
        ["Requirement", "Target", "Status"],
        ["Relative Paths", "Mandatory", "Implemented"],
        ["Cell Coordinates", "Exact e.g. B2", "Implemented"],
        ["Live Web Search", "ddgs + requests", "Implemented"],
    ]:
        sheet_specs.append(row)

    workbook_one.save(sample_path)
    print(f"  [Created XLSX] {sample_path}")

    numeric_path = os.path.join(config.PATH_XLS, "123.xlsx")
    workbook_two = openpyxl.Workbook()
    sheet_data = workbook_two.active
    sheet_data.title = "Scores"
    for row in [
        ["Student ID", "Subject", "Score", "Evaluation"],
        [101, "Algorithms", 18.5, "Excellent work"],
        [102, "Web Development", 19.0, "Outstanding"],
        [103, "Python Architecture", 20.0, "Perfect score"],
    ]:
        sheet_data.append(row)

    workbook_two.save(numeric_path)
    print(f"  [Created XLSX] {numeric_path}")


# ---------------------------------------------------------------------------
# Main Execution Entry Point
# ---------------------------------------------------------------------------

def main():
    """
    Execute all sample generation routines to populate document folders.

    Returns
    -------
    None
    """
    print("\n=== Populating Sample Document Repositories ===")
    ensure_document_directories()
    populate_txt_samples()
    populate_html_samples()
    populate_pdf_samples()
    populate_excel_samples()
    print("=== Sample Documents Successfully Generated ===\n")


if __name__ == "__main__":
    main()
