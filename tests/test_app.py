import csv
import io
import zipfile
from pathlib import Path

import openpyxl
import pytest

from app import MAX_ROWS, _sanitize_filename, app, build_certificates_zip
from spreadsheet import parse_spreadsheet

ROOT_DIR = Path(__file__).resolve().parent.parent


@pytest.fixture()
def client():
    app.config["TESTING"] = True
    with app.test_client() as test_client:
        yield test_client


def _make_xlsx_bytes(rows: list[list[object]]) -> bytes:
    wb = openpyxl.Workbook()
    ws = wb.active
    for row in rows:
        ws.append(row)
    buf = io.BytesIO()
    wb.save(buf)
    wb.close()
    return buf.getvalue()


def test_index_returns_upload_form(client):
    resp = client.get("/")
    assert resp.status_code == 200
    html = resp.get_data(as_text=True)
    assert "Bulk Certificate Generator" in html
    assert 'action="/generate"' in html


def test_sample_returns_sample_csv(client):
    resp = client.get("/sample")
    assert resp.status_code == 200
    assert "text/csv" in resp.content_type
    assert "sample_data.csv" in resp.headers.get("Content-Disposition", "")
    expected = (ROOT_DIR / "sample_data.csv").read_bytes()
    assert resp.data == expected


def test_generate_with_sample_csv(client):
    sample_bytes = (ROOT_DIR / "sample_data.csv").read_bytes()
    resp = client.post(
        "/generate",
        data={"file": (io.BytesIO(sample_bytes), "sample_data.csv")},
        content_type="multipart/form-data",
    )

    assert resp.status_code == 200
    assert resp.mimetype == "application/zip"

    with zipfile.ZipFile(io.BytesIO(resp.data)) as zf:
        names = set(zf.namelist())
        assert "index.csv" in names
        pdf_names = [n for n in names if n.endswith(".pdf")]
        assert len(pdf_names) == 5

        for pdf_name in pdf_names:
            assert zf.read(pdf_name).startswith(b"%PDF-")

        manifest = list(
            csv.DictReader(io.StringIO(zf.read("index.csv").decode("utf-8")))
        )
        assert len(manifest) == 5
        assert manifest[0]["cert_id"] == "CERT-2026-0001"
        assert manifest[0]["name"] == "Jane Doe"
        assert manifest[0]["filename"] in names


def test_generate_with_xlsx(client):
    xlsx_bytes = _make_xlsx_bytes(
        [
            [" Name ", "COURSE", "Date", "Issuer"],
            ["  Alice Smith  ", "AI Ethics", "2026-08-01", None],
            ["   ", "Ignored Course", "2026-08-02", "Org"],
            ["Bob Lee", "Data Engineering", "2026-08-03", "School of Tech"],
        ]
    )

    resp = client.post(
        "/generate",
        data={"file": (io.BytesIO(xlsx_bytes), "recipients.xlsx")},
        content_type="multipart/form-data",
    )

    assert resp.status_code == 200
    assert resp.mimetype == "application/zip"

    with zipfile.ZipFile(io.BytesIO(resp.data)) as zf:
        manifest = list(
            csv.DictReader(io.StringIO(zf.read("index.csv").decode("utf-8")))
        )
        assert [r["name"] for r in manifest] == ["Alice Smith", "Bob Lee"]
        assert [r["cert_id"] for r in manifest] == [
            "CERT-2026-0001",
            "CERT-2026-0002",
        ]
        for row in manifest:
            assert zf.read(row["filename"]).startswith(b"%PDF-")


def test_generate_missing_file_part(client):
    resp = client.post("/generate", data={}, follow_redirects=True)
    assert resp.status_code == 200
    assert "No file part in the request." in resp.get_data(as_text=True)


def test_generate_empty_filename(client):
    resp = client.post(
        "/generate",
        data={"file": (io.BytesIO(b""), "")},
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert "No file selected." in resp.get_data(as_text=True)


def test_generate_unsupported_extension(client):
    resp = client.post(
        "/generate",
        data={"file": (io.BytesIO(b"hello"), "notes.txt")},
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert "Unsupported file type" in resp.get_data(as_text=True)


@pytest.mark.parametrize(
    "payload",
    [
        b"name,course,date\n\x00bad",
        b"name,course,date\n\x81\x8d\x8f,ML,2026-06-01",
    ],
)
def test_generate_malformed_csv(client, payload):
    resp = client.post(
        "/generate",
        data={"file": (io.BytesIO(payload), "bad.csv")},
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert "Could not read the file." in resp.get_data(as_text=True)


def test_generate_malformed_xlsx(client):
    resp = client.post(
        "/generate",
        data={"file": (io.BytesIO(b"not-a-valid-xlsx-zip"), "bad.xlsx")},
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert "Could not read the file." in resp.get_data(as_text=True)


def test_generate_missing_required_columns(client):
    csv_bytes = b"name,course\nJane Doe,ML\n"
    resp = client.post(
        "/generate",
        data={"file": (io.BytesIO(csv_bytes), "missing_date.csv")},
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert "Missing columns: date" in resp.get_data(as_text=True)


def test_generate_all_blank_names(client):
    csv_bytes = b"name,course,date\n   ,ML,2026-06-01\n,DL,2026-06-02\n"
    resp = client.post(
        "/generate",
        data={"file": (io.BytesIO(csv_bytes), "blank_names.csv")},
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert "No valid rows found" in resp.get_data(as_text=True)


def test_generate_exceeds_max_rows(client):
    lines = ["name,course,date"] + [
        f"Student {i},Course,2026-06-01" for i in range(MAX_ROWS + 1)
    ]
    csv_bytes = "\n".join(lines).encode("utf-8")
    resp = client.post(
        "/generate",
        data={"file": (io.BytesIO(csv_bytes), "too_many.csv")},
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert f"exceeds the limit of {MAX_ROWS}" in resp.get_data(as_text=True)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("Dr. Jane O'Connor!", "Dr_Jane_OConnor"),
        ("  Alice   Bob  ", "Alice_Bob"),
        ("Jean-Luc_Picard", "Jean-Luc_Picard"),
        ("***!!!", "unknown"),
        ("   ", "unknown"),
    ],
)
def test_sanitize_filename_edge_cases(raw, expected):
    assert _sanitize_filename(raw) == expected


def test_parse_spreadsheet_cp1252_fallback():
    # 0x92 is right single quotation mark in cp1252, invalid in UTF-8
    raw = b"name,course,date\nJane O\x92Connor,Python,2026-06-01\n"
    rows = parse_spreadsheet(io.BytesIO(raw), ext="csv")
    assert rows == [
        {"name": "Jane O\u2019Connor", "course": "Python", "date": "2026-06-01"}
    ]


def test_build_certificates_zip_direct():
    rows = [
        {"name": "Jane Doe", "course": "ML", "date": "2026-06-01"},
    ]
    with build_certificates_zip(rows) as zip_buf:
        with zipfile.ZipFile(zip_buf) as zf:
            assert set(zf.namelist()) == {
                "Jane_Doe_CERT-2026-0001.pdf",
                "index.csv",
            }
