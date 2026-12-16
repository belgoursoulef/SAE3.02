"""
app.py
------
Flask entry point of the DocSearch engine.
Serves the web interface and exposes the JSON /search, /documents and /upload
endpoints. Run it with `python app.py` (locally) or gunicorn (Render).
"""

from pathlib import Path

from flask import Flask, jsonify, render_template, request
from werkzeug.utils import secure_filename

import config
import search_engine

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = config.MAX_CONTENT_LENGTH


def json_error(message):
    """Return a JSON error response carrying the HTTP 400 status."""
    return jsonify({"success": False, "error": message}), config.HTTP_BAD_REQUEST


def is_true(parameter_name):
    """Return True when the query parameter is the text 'true' (any case)."""
    return request.args.get(parameter_name, "").lower() == "true"


@app.route("/")
def index():
    """Serve the single-page web interface."""
    return render_template("index.html")


@app.route("/documents")
def documents():
    """Return every stored document as JSON (name, type, relative path)."""
    doc_list = search_engine.list_all_documents()
    return jsonify({"documents": doc_list, "count": len(doc_list)})


@app.route("/search")
def search():
    """Run a search from the query parameters and return the matches as JSON."""
    query = request.args.get("q", "").strip()
    selected_paths = (
        set(request.args.getlist("selected")) if is_true("use_selection") else None
    )
    results, error, execution_time = search_engine.run_search(
        query=query,
        mode=request.args.get("mode", config.MODE_WORD),
        case_sensitive=is_true("case_sensitive"),
        file_filter=request.args.get("filter", config.FILTER_ALL),
        topic_keyword=request.args.get("topic", ""),
        selected_paths=selected_paths,
    )
    return jsonify({
        "query": query,
        "results": results,
        "count": len(results),
        "error": error,
        "execution_time": execution_time,
    })


@app.route("/upload", methods=["POST"])
def upload():
    """Save uploaded documents into their format folder and report them as JSON."""
    files = [item for item in request.files.getlist("files") if item.filename]
    if not files:
        return json_error("No valid files were provided.")

    uploads = []
    for item in files:
        name = secure_filename(item.filename)
        extension = Path(name).suffix.lower()
        folder = config.UPLOAD_FOLDER_MAP.get(extension)
        if folder is None:
            allowed = ", ".join(sorted(config.ALLOWED_EXTENSIONS))
            return json_error(
                f"Unsupported file type '{extension}'. Allowed: {allowed}"
            )
        uploads.append((item, folder, name))

    for folder in {folder for _, folder, _ in uploads}:
        Path(folder).mkdir(parents=True, exist_ok=True)

    saved = []
    for item, folder, name in uploads:
        destination = Path(folder, name)
        item.save(destination)
        saved.append({"filename": name, "path": destination.as_posix()})

    return jsonify({"success": True, "files": saved})


if __name__ == "__main__":
    app.run(host=config.HOST, port=config.PORT, debug=config.DEBUG)
