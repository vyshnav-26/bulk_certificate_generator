"""
app.py
------
Flask application for Bulk Certificate Generator.
Accepts a CSV or XLSX upload and returns a ZIP of individual PDF certificates.
"""

import csv
import io
import logging
import os
import re
import tempfile
import traceback
import zipfile

from flask import (Flask, flash, redirect, render_template,
                   request, send_file, url_for)

from certificate import make_certificate
from spreadsheet import (EmptySpreadsheetError, MissingColumnsError,
                         SpreadsheetError, TooManyRowsError, parse_spreadsheet)

# ---------------------------------------------------------------------------
# App setup
# ---------------------------------------------------------------------------
app = Flask(__name__)
app.secret_key = "bulk-cert-gen-secret-2026"          # required for flash()
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024    # 5 MB upload limit

# ---------------------------------------------------------------------------
# Configuration constants
# ---------------------------------------------------------------------------
MAX_ROWS   = 500
ALLOWED    = {"csv", "xlsx"}
ID_PREFIX  = "CERT-2026-"
DEFAULT_ISSUER = "Department of AI & Data Science"
ZIP_SPOOL_BYTES = 10 * 1024 * 1024                    # keep <= 10 MB ZIPs in RAM

MANIFEST_FIELDS = ("cert_id", "name", "course", "date", "filename")

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Helpers & business logic
# ---------------------------------------------------------------------------

def _allowed(filename: str) -> bool:
    """Return True if the file extension is in ALLOWED."""
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED


def _sanitize_filename(text: str) -> str:
    """
    Keep only letters, digits, spaces, hyphens, underscores.
    Then replace spaces with underscores.
    """
    safe = re.sub(r"[^\w\s\-]", "", text, flags=re.UNICODE)
    safe = re.sub(r"\s+", "_", safe.strip())
    return safe or "unknown"


def build_manifest_csv(manifest_rows: list[dict[str, str]]) -> str:
    """Serialise manifest entries into a CSV string for ``index.csv``."""
    csv_buf = io.StringIO(newline="")
    writer = csv.DictWriter(
        csv_buf, fieldnames=MANIFEST_FIELDS, lineterminator="\n"
    )
    writer.writeheader()
    writer.writerows(manifest_rows)
    return csv_buf.getvalue()


def build_certificates_zip(
    rows: list[dict[str, str]],
) -> tempfile.SpooledTemporaryFile:
    """
    Render one PDF per row and bundle them with ``index.csv`` into a ZIP.

    PDFs are rendered into per-row ``io.BytesIO`` buffers and streamed directly
    into a ``SpooledTemporaryFile`` ZIP archive (RAM up to ``ZIP_SPOOL_BYTES``,
    spilling to disk only for larger batches).
    """
    zip_buf = tempfile.SpooledTemporaryFile(max_size=ZIP_SPOOL_BYTES)
    manifest_rows: list[dict[str, str]] = []

    try:
        with zipfile.ZipFile(zip_buf, "w", zipfile.ZIP_DEFLATED) as zf:
            for idx, row in enumerate(rows, start=1):
                cert_id   = f"{ID_PREFIX}{idx:04d}"
                name      = row["name"]
                course    = row["course"]
                date      = row["date"]
                issuer    = row.get("issuer", "").strip() or DEFAULT_ISSUER

                safe_name = _sanitize_filename(name)
                pdf_name  = f"{safe_name}_{cert_id}.pdf"

                pdf_buf = io.BytesIO()
                make_certificate(
                    path=pdf_buf,
                    name=name,
                    course=course,
                    date=date,
                    issuer=issuer,
                    cert_id=cert_id,
                )
                zf.writestr(pdf_name, pdf_buf.getvalue())

                manifest_rows.append(
                    {
                        "cert_id":  cert_id,
                        "name":     name,
                        "course":   course,
                        "date":     date,
                        "filename": pdf_name,
                    }
                )

            zf.writestr("index.csv", build_manifest_csv(manifest_rows))

        zip_buf.seek(0)
    except Exception:
        zip_buf.close()
        raise
    logger.info("Generated %d certificate(s) successfully.", len(manifest_rows))
    return zip_buf


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.route("/", methods=["GET"])
def index():
    """Render the upload form."""
    return render_template("index.html")


@app.route("/sample", methods=["GET"])
def sample():
    """Serve the sample CSV file for download."""
    sample_path = os.path.join(app.root_path, "sample_data.csv")
    return send_file(
        sample_path,
        mimetype="text/csv",
        as_attachment=True,
        download_name="sample_data.csv",
    )


@app.route("/generate", methods=["POST"])
def generate():
    """Handle CSV/XLSX upload, generate one PDF per row, and return a ZIP."""
    if "file" not in request.files:
        flash("No file part in the request.", "danger")
        return redirect(url_for("index"))

    file = request.files["file"]

    if not file.filename:
        flash("No file selected. Please choose a CSV or XLSX file.", "danger")
        return redirect(url_for("index"))

    if not _allowed(file.filename):
        flash(
            f"Unsupported file type '{file.filename}'. "
            "Please upload a .csv or .xlsx file.",
            "danger",
        )
        return redirect(url_for("index"))

    ext = file.filename.rsplit(".", 1)[1].lower()
    try:
        rows = parse_spreadsheet(file.stream, ext=ext, max_rows=MAX_ROWS)
    except (MissingColumnsError, EmptySpreadsheetError, TooManyRowsError) as exc:
        flash(str(exc), "danger")
        return redirect(url_for("index"))
    except SpreadsheetError:
        flash(
            "Could not read the file. Make sure it is a valid CSV or XLSX.",
            "danger",
        )
        logger.error(traceback.format_exc())
        return redirect(url_for("index"))

    try:
        zip_buf = build_certificates_zip(rows)
        return send_file(
            zip_buf,
            mimetype="application/zip",
            as_attachment=True,
            download_name="certificates.zip",
        )
    except Exception:
        logger.error("Certificate generation failed:\n%s", traceback.format_exc())
        flash(
            "An unexpected error occurred while generating certificates. "
            "Please check your file and try again.",
            "danger",
        )
        return redirect(url_for("index"))


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    app.run(debug=True)
