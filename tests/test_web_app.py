"""Flask web application route and security tests."""

import io
import os
import zipfile

import config
from app import app


SAMPLE_DIR = os.path.join(config.BASE_DIR, "sample_data")


def _sample_file_uploads():
    uploads = []
    for fname in sorted(os.listdir(SAMPLE_DIR)):
        if fname.startswith("s") and fname.endswith(".py"):
            with open(os.path.join(SAMPLE_DIR, fname), "rb") as f:
                uploads.append((io.BytesIO(f.read()), fname))
    return uploads


def test_home_page_loads_offline_without_cdn():
    client = app.test_client()
    resp = client.get("/")
    assert resp.status_code == 200
    html = resp.get_data(as_text=True)
    assert "CodeSleuth" in html
    assert "Similarity is evidence, not proof" in html
    # Ensure no external CDN links exist
    assert "cdn.tailwindcss.com" not in html
    assert "fonts.googleapis.com" not in html
    assert "unpkg.com" not in html


def test_analyze_validation_rejects_missing_or_single_file():
    client = app.test_client()
    resp = client.post("/analyze", data={}, content_type="multipart/form-data")
    assert resp.status_code == 400
    assert "at least two" in resp.get_data(as_text=True).lower()

    resp2 = client.post(
        "/analyze",
        data={"files": (io.BytesIO(b"x = 1\n"), "only_one.py")},
        content_type="multipart/form-data",
    )
    assert resp2.status_code == 400
    assert "at least 2" in resp2.get_data(as_text=True).lower()


def test_full_web_workflow_on_sample_data_and_all_routes():
    client = app.test_client()
    with open(os.path.join(SAMPLE_DIR, "template.py"), "rb") as tf:
        tpl_bytes = tf.read()

    resp = client.post(
        "/analyze",
        data={
            "files": _sample_file_uploads(),
            "template": (io.BytesIO(tpl_bytes), "template.py"),
            "threshold": "55",
            "k": "7",
        },
        content_type="multipart/form-data",
        follow_redirects=False,
    )
    assert resp.status_code == 302
    location = resp.headers["Location"]
    assert "/results/" in location
    run_id = location.rstrip("/").split("/")[-1]

    # Results page
    res_page = client.get(f"/results/{run_id}")
    assert res_page.status_code == 200
    res_html = res_page.get_data(as_text=True)
    assert "Scan results" in res_html
    assert "s01_ali" in res_html

    # Pair detail page (normal and reversed order)
    pair_page = client.get(f"/pair/{run_id}/s01_ali/s02_sara")
    assert pair_page.status_code == 200
    pair_html = pair_page.get_data(as_text=True)
    assert "This score is an indicator. Please review the code before deciding." in pair_html
    assert "find_max" in pair_html

    pair_rev = client.get(f"/pair/{run_id}/s02_sara/s01_ali")
    assert pair_rev.status_code == 200

    # JSON API
    api_resp = client.get(f"/api/run/{run_id}")
    assert api_resp.status_code == 200
    api_json = api_resp.get_json()
    assert api_json["summary"]["files_scanned"] == 12
    assert api_json["summary"]["groups_count"] == 2

    # Live threshold slider API
    grp_low = client.get(f"/api/run/{run_id}/groups?threshold=40")
    assert grp_low.status_code == 200
    assert grp_low.get_json()["groups_count"] >= 2

    grp_high = client.get(f"/api/run/{run_id}/groups?threshold=95")
    assert grp_high.status_code == 200
    assert grp_high.get_json()["pairs_flagged"] == 4

    # CSV export
    csv_resp = client.get(f"/export/{run_id}.csv")
    assert csv_resp.status_code == 200
    assert "text/csv" in csv_resp.content_type
    csv_text = csv_resp.get_data(as_text=True)
    assert "Student A,Student B,Final Similarity" in csv_text
    assert "s01_ali,s02_sara" in csv_text


def test_html_injection_escaped_in_pair_view():
    client = app.test_client()
    xss_code = 'x = "<script>alert(1)</script>"\n' + ("y = x + 1\n" * 20)
    zbuf = io.BytesIO()
    with zipfile.ZipFile(zbuf, "w") as zf:
        zf.writestr("evil_a.py", xss_code.encode("utf-8"))
        zf.writestr("evil_b.py", xss_code.encode("utf-8"))
    zbuf.seek(0)

    resp = client.post(
        "/analyze",
        data={"files": (zbuf, "bundle.zip"), "threshold": "55", "k": "7"},
        content_type="multipart/form-data",
        follow_redirects=False,
    )
    assert resp.status_code == 302
    run_id = resp.headers["Location"].rstrip("/").split("/")[-1]

    pair_resp = client.get(f"/pair/{run_id}/evil_a/evil_b")
    assert pair_resp.status_code == 200
    body = pair_resp.get_data(as_text=True)
    assert "<script>alert(1)</script>" not in body
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in body


def test_input_validation_rejects_out_of_range_threshold_and_k():
    client = app.test_client()
    sample_uploads = _sample_file_uploads()[:2]

    for bad_t in ("-5", "105", "nan"):
        resp = client.post(
            "/analyze",
            data={"files": [(io.BytesIO(b"x = 1\n"), "a.py"), (io.BytesIO(b"y = 2\n"), "b.py")], "threshold": bad_t, "k": "7"},
            content_type="multipart/form-data",
        )
        assert resp.status_code == 400
        assert "between 0 and 100" in resp.get_data(as_text=True)

    for bad_k in ("2", "16"):
        resp = client.post(
            "/analyze",
            data={"files": [(io.BytesIO(b"x = 1\n"), "a.py"), (io.BytesIO(b"y = 2\n"), "b.py")], "threshold": "55", "k": bad_k},
            content_type="multipart/form-data",
        )
        assert resp.status_code == 400
        assert "between 3 and 15" in resp.get_data(as_text=True)

    # Valid run to test /api/run/<id>/groups validation
    ok_resp = client.post(
        "/analyze",
        data={"files": sample_uploads, "threshold": "55", "k": "7"},
        content_type="multipart/form-data",
        follow_redirects=False,
    )
    assert ok_resp.status_code == 302
    run_id = ok_resp.headers["Location"].rstrip("/").split("/")[-1]

    for bad_t in ("-1", "101", "abc"):
        g_resp = client.get(f"/api/run/{run_id}/groups?threshold={bad_t}")
        assert g_resp.status_code == 400
        assert "error" in g_resp.get_json()


def test_web_results_shows_mass_similarity_alert_banner():
    from sample_data.generate_samples import MASS_COPY_FILES

    client = app.test_client()
    uploads = [(io.BytesIO(code.encode("utf-8")), fname) for fname, code in sorted(MASS_COPY_FILES.items())]
    resp = client.post(
        "/analyze",
        data={"files": uploads, "threshold": "55", "k": "7"},
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert resp.status_code == 200
    html = resp.get_data(as_text=True)
    assert "Mass similarity alert:" in html
    assert "6 files are nearly identical" in html
    assert "m01_copy1" in html


def _make_docx_bytes(paragraphs: list[str], raw_xml_override: str | None = None) -> bytes:
    body = "".join(f"<w:p><w:r><w:t>{p}</w:t></w:r></w:p>" for p in paragraphs)
    doc_xml = raw_xml_override or (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        f"<w:body>{body}</w:body></w:document>"
    )
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(
            "[Content_Types].xml",
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="xml" ContentType="application/xml"/></Types>',
        )
        zf.writestr("word/document.xml", doc_xml.encode("utf-8"))
    return buf.getvalue()


def test_html_in_txt_and_docx_is_escaped_on_all_pages():
    client = app.test_client()
    xss_txt = (
        "Data structures help software engineers organize memory cleanly.<script>alert('xss1')</script>\n"
        + ("Algorithms analyze worst case bounds accurately across large datasets. " * 8)
    )
    # Escape XML entities inside the docx XML text node so XML parses, producing literal <script> in extracted text
    xss_xml_escaped = (
        "Data structures help software engineers organize memory cleanly.&lt;script&gt;alert('xss2')&lt;/script&gt; "
        + ("Algorithms analyze worst case bounds accurately across large datasets. " * 8)
    )
    docx_bytes = _make_docx_bytes([xss_xml_escaped])

    resp = client.post(
        "/analyze",
        data={
            "files": [
                (io.BytesIO(xss_txt.encode("utf-8")), "essay_a.txt"),
                (io.BytesIO(docx_bytes), "essay_b.docx"),
            ],
            "threshold": "55",
            "k_code": "7",
            "k_text": "5",
        },
        content_type="multipart/form-data",
        follow_redirects=False,
    )
    assert resp.status_code == 302
    run_id = resp.headers["Location"].rstrip("/").split("/")[-1]

    res_html = client.get(f"/results/{run_id}").get_data(as_text=True)
    assert "<script>alert(" not in res_html

    pair_html = client.get(f"/pair/{run_id}/essay_a/essay_b").get_data(as_text=True)
    assert "<script>alert('xss1')</script>" not in pair_html
    assert "<script>alert('xss2')</script>" not in pair_html
    assert "&lt;script&gt;" in pair_html
    assert "sentences" in pair_html


def test_unsupported_pdf_and_corrupt_docx_skipped_without_failing_scan():
    client = app.test_client()
    cpp_code = (
        "#include <iostream>\nusing namespace std;\n"
        "int solve(int n) {\n  int total = 0;\n  for (int i = 0; i < n; i++) total += i * i;\n"
        "  return total;\n}\n"
    )
    corrupt_docx = b"PK\x03\x04not_a_real_zip_structure"
    fake_docx = b"This is just plain text renamed to docx"
    doctype_docx = _make_docx_bytes(
        [],
        raw_xml_override='<?xml version="1.0"?><!DOCTYPE foo [<!ENTITY a "x">]><w:document/>',
    )
    # Zip bomb simulation: huge uncompressed XML (12 MB) compressed tiny via DEFLATED
    bomb_buf = io.BytesIO()
    with zipfile.ZipFile(bomb_buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("word/document.xml", b"A" * (11 * 1024 * 1024))
    bomb_docx = bomb_buf.getvalue()

    resp = client.post(
        "/analyze",
        data={
            "files": [
                (io.BytesIO(cpp_code.encode("utf-8")), "s1.cpp"),
                (io.BytesIO(cpp_code.encode("utf-8")), "s2.cpp"),
                (io.BytesIO(b"%PDF-1.4 fake"), "lecture.pdf"),
                (io.BytesIO(corrupt_docx), "corrupt.docx"),
                (io.BytesIO(fake_docx), "fake.docx"),
                (io.BytesIO(doctype_docx), "xmlbomb.docx"),
                (io.BytesIO(bomb_docx), "zipbomb.docx"),
            ],
            "threshold": "55",
        },
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert resp.status_code == 200
    html = resp.get_data(as_text=True)
    assert "PDF is not supported yet" in html
    assert "corrupt.docx" in html
    assert "fake.docx" in html
    assert "xmlbomb.docx" in html
    assert "zipbomb.docx" in html
    assert "s1" in html and "s2" in html


def test_mixed_language_upload_isolation_and_k_text_validation():
    client = app.test_client()

    # k_text out-of-range must return 400
    for bad_kt in ("2", "13", "xyz"):
        bad_resp = client.post(
            "/analyze",
            data={
                "files": [
                    (io.BytesIO(b"x = 1\n"), "a.py"),
                    (io.BytesIO(b"y = 2\n"), "b.py"),
                ],
                "threshold": "55",
                "k_text": bad_kt,
            },
            content_type="multipart/form-data",
        )
        assert bad_resp.status_code == 400

    # Mixed .py + .cpp identical algorithm must stay isolated across languages
    py_src = "def total(n):\n    s = 0\n    for i in range(n):\n        s += i * 2\n    return s\n" * 3
    cpp_src = "int total(int n) {\n    int s = 0;\n    for (int i = 0; i < n; i++) s += i * 2;\n    return s;\n}\n" * 3

    resp = client.post(
        "/analyze",
        data={
            "files": [
                (io.BytesIO(py_src.encode("utf-8")), "p1.py"),
                (io.BytesIO(py_src.encode("utf-8")), "p2.py"),
                (io.BytesIO(cpp_src.encode("utf-8")), "c1.cpp"),
                (io.BytesIO(cpp_src.encode("utf-8")), "c2.cpp"),
            ],
            "threshold": "55",
            "k_code": "7",
            "k_text": "5",
        },
        content_type="multipart/form-data",
        follow_redirects=False,
    )
    assert resp.status_code == 302
    run_id = resp.headers["Location"].rstrip("/").split("/")[-1]

    res_html = client.get(f"/results/{run_id}").get_data(as_text=True)
    assert "Language group:" in res_html

    api_json = client.get(f"/api/run/{run_id}").get_json()
    assert len(api_json["pairs"]) == 2
    assert {p["language"] for p in api_json["pairs"]} == {"python", "cpp"}

    grp_cpp = client.get(f"/api/run/{run_id}/groups?threshold=55&language=cpp")
    assert grp_cpp.status_code == 200
    assert grp_cpp.get_json()["groups_count"] == 1
    assert grp_cpp.get_json()["groups"][0]["language"] == "cpp"
