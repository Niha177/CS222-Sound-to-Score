"""Routes that only exist to support the React frontend.

Kept apart from app.py so the transcription backend can change independently.
"""
import os

from flask import Blueprint, jsonify, request, send_from_directory

frontend_routes = Blueprint("frontend_routes", __name__)

SHEET_MUSIC_DIRECTORY = "./Sheet Music"  # must match app.py


@frontend_routes.route("/api/hello", methods=["GET", "POST"])
def hello():
    """Simple connection check: echoes back whatever JSON the frontend sends."""
    if request.method == "POST":
        data = request.get_json(silent=True) or {}
        return jsonify({
            "message": "Hello from Flask!",
            "received": data,
        })

    return jsonify({"message": "Hello from Flask!"})


@frontend_routes.route("/api/sheet-music/<filename>")
def download_sheet_music(filename):
    """Send a finished MusicXML file to the browser as a download."""
    # absolute path: Flask resolves relative ones against app.py's folder, not
    # the folder the server was started from. send_from_directory also blocks "../".
    return send_from_directory(
        os.path.abspath(SHEET_MUSIC_DIRECTORY),
        filename,
        as_attachment=True,
        mimetype="application/vnd.recordare.musicxml+xml",
        max_age=0,  # re-converting the same filename must not serve a cached copy
    )
