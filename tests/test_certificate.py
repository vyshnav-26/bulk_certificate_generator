import io

from reportlab.pdfbase.pdfmetrics import stringWidth

from certificate import _auto_shrink, make_certificate


def test_make_certificate_writes_pdf_to_str_path(tmp_path):
    out_file = tmp_path / "cert_str.pdf"
    make_certificate(
        path=str(out_file),
        name="Jane Doe",
        course="Machine Learning Fundamentals",
        date="15-06-2026",
        issuer="Department of AI & Data Science",
        cert_id="CERT-2026-0001",
    )

    data = out_file.read_bytes()
    assert data.startswith(b"%PDF-")
    assert len(data) > 500


def test_make_certificate_writes_pdf_to_pathlike(tmp_path):
    out_file = tmp_path / "cert_path.pdf"
    make_certificate(
        path=out_file,
        name="Rahul Sharma",
        course="Deep Learning",
        date="22-07-2026",
        issuer="School of Computing",
        cert_id="CERT-2026-0002",
    )

    data = out_file.read_bytes()
    assert data.startswith(b"%PDF-")


def test_make_certificate_writes_pdf_to_bytesio():
    buf = io.BytesIO()
    make_certificate(
        path=buf,
        name="Priya Nair",
        course="Python Programming",
        date="10-09-2026",
        issuer="Department of AI & Data Science",
        cert_id="CERT-2026-0003",
    )

    data = buf.getvalue()
    assert data.startswith(b"%PDF-")
    assert len(data) > 500


def test_auto_shrink_short_string_keeps_start_size():
    size = _auto_shrink("Jane Doe", "Times-Bold", start_size=40, max_width=600)
    assert size == 40


def test_auto_shrink_boundary_width():
    text = "Alexandrina Konstantinopoulos"
    exact_width = stringWidth(text, "Times-Bold", 30)

    assert _auto_shrink(text, "Times-Bold", start_size=30, max_width=exact_width) == 30
    assert (
        _auto_shrink(text, "Times-Bold", start_size=30, max_width=exact_width - 1)
        < 30
    )


def test_auto_shrink_very_long_string_clamps_to_min_size():
    long_text = "A" * 200
    size = _auto_shrink(
        long_text, "Times-Bold", start_size=40, max_width=100, min_size=18
    )
    assert size == 18
