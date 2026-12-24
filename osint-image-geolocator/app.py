"""
app.py - web interface for the OSINT Image Forensics & Geolocation Tool.

Run:  python app.py      (Windows)   |   python3 app.py   (Linux)
Then open http://127.0.0.1:5000 (it opens automatically).
"""
import threading
import webbrowser
from pathlib import Path

from flask import Flask, render_template, request

from analyzer import (
    REVERSE_SEARCH_LINKS,
    SUPPORTED_EXTENSIONS,
    add_addresses,
    analyze_image,
)

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 200 * 1024 * 1024  # 200 MB per request

HOST, PORT = "127.0.0.1", 5000


@app.get("/")
def index():
    return render_template(
        "index.html",
        extensions=", ".join(sorted(e.lstrip(".") for e in SUPPORTED_EXTENSIONS)),
        error=request.args.get("error"),
    )


@app.post("/analyze")
def analyze():
    files = [f for f in request.files.getlist("images") if f.filename]
    if not files:
        return render_template(
            "index.html",
            extensions=", ".join(sorted(e.lstrip(".") for e in SUPPORTED_EXTENSIONS)),
            error="Choose at least one image first.",
        ), 400

    results, skipped = [], []
    for upload in files:
        name = Path(upload.filename).name
        if Path(name).suffix.lower() not in SUPPORTED_EXTENSIONS:
            skipped.append(name)
            continue
        results.append(analyze_image(upload.read(), name))

    if request.form.get("lookup_address"):
        add_addresses(results)

    return render_template(
        "report.html",
        results=results,
        skipped=skipped,
        links=REVERSE_SEARCH_LINKS,
        located=sum(1 for r in results if r.get("gps")),
    )


def _open_browser():
    webbrowser.open(f"http://{HOST}:{PORT}")


if __name__ == "__main__":
    threading.Timer(1.0, _open_browser).start()
    app.run(host=HOST, port=PORT, debug=False)
