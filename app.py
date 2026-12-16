"""
app.py
------
Flask application entry point for the DocSearch engine.
Serves the web interface and exposes the JSON /search and /upload endpoints.
"""

import os

from flask import Flask, jsonify, render_template, request
from werkzeug.utils import secure_filename

import config
import search_engine

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = config.MAX_CONTENT_LENGTH


# ---------------------------------------------------------------------------
# Request Parsing Helpers
# ---------------------------------------------------------------------------

def extract_uploaded_files(incoming_request):
    """
    Extract uploaded FileStorage objects from a Flask request.

    Parameters
    ----------
    incoming_request : flask.Request
        The incoming HTTP multipart request.

    Returns
    -------
    list[werkzeug.datastructures.FileStorage]
        Non-empty list of uploaded file objects, or empty list if missing.
    """
    files = incoming_request.files.getlist("files")
    if not files and "file" in incoming_request.files:
        files = [incoming_request.files["file"]]
    return [f for f in files if f and f.filename]


# ---------------------------------------------------------------------------
# Route Handlers
# ---------------------------------------------------------------------------

@app.route("/")
def index():
    """
    Render and serve the single-page front-end interface.

    Returns
    -------
    str
        Rendered HTML page from templates/index.html.
    """
    return render_template("index.html")


@app.route("/search", methods=["GET"])
def search():
    """
    Handle search requests from the client and return JSON formatted matches.

    Returns
    -------
    flask.Response
        JSON response with query, count, results, error, and execution_time.
    """
    query = request.args.get("q", "").strip()
    mode = request.args.get("mode", config.MODE_WORD)
    case_sensitive = request.args.get("case_sensitive", "false").lower() == "true"
    file_filter = request.args.get("filter", config.FILTER_ALL)
    topic_keyword = request.args.get("topic", "").strip()

    results, error_message, execution_time = search_engine.run_search(
        query=query,
        mode=mode,
        case_sensitive=case_sensitive,
        file_filter=file_filter,
        topic_keyword=topic_keyword,
    )

    return jsonify({
        config.FIELD_QUERY: query,
        config.FIELD_RESULTS: results,
        config.FIELD_COUNT: len(results),
        config.FIELD_ERROR: error_message,
        config.FIELD_EXECUTION_TIME: execution_time,
    })


@app.route("/upload", methods=["POST"])
def upload():
    """
    Validate uploaded documents and route them to their relative directories.

    Returns
    -------
    tuple[flask.Response, int] | flask.Response
        JSON response reporting saved files or validation errors.
    """
    uploaded_files = extract_uploaded_files(request)
    if not uploaded_files:
        return (
            jsonify({"success": False, "error": "No valid files were provided."}),
            config.HTTP_BAD_REQUEST,
        )

    saved_records = []
    allowed_list = ", ".join(sorted(config.ALLOWED_EXTENSIONS))

    for file_obj in uploaded_files:
        safe_name = secure_filename(file_obj.filename)
        if not safe_name:
            continue

        file_ext = os.path.splitext(safe_name)[1].lower()
        target_dir = config.UPLOAD_FOLDER_MAP.get(file_ext)
        if file_ext not in config.ALLOWED_EXTENSIONS or not target_dir:
            error_msg = (
                f"Unsupported file type '{file_ext}'. Allowed: {allowed_list}"
            )
            return (
                jsonify({"success": False, "error": error_msg}),
                config.HTTP_BAD_REQUEST,
            )

        os.makedirs(target_dir, exist_ok=True)
        dest_path = os.path.join(target_dir, safe_name)
        file_obj.save(dest_path)

        saved_records.append({
            "filename": safe_name,
            "folder": target_dir.replace("\\", "/"),
            "path": dest_path.replace("\\", "/"),
        })

    if not saved_records:
        return (
            jsonify({"success": False, "error": "Invalid file name provided."}),
            config.HTTP_BAD_REQUEST,
        )

    return jsonify({
        "success": True,
        "count": len(saved_records),
        "files": saved_records,
        "message": f"Successfully uploaded {len(saved_records)} document(s).",
    })


# ---------------------------------------------------------------------------
# Application Entry Point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    app.run(host=config.HOST, port=config.PORT, debug=config.DEBUG)
