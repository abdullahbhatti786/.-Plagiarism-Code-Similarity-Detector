"""Unit tests for engine.file_loader."""

import io
import zipfile
import pytest

import config
from engine.file_loader import (
    FileLoadError,
    decode_bytes,
    is_ignored_path,
    is_safe_zip_member,
    load_from_folder,
    load_from_zip_bytes,
    load_uploaded_items,
)


def _make_zip_bytes(entries: dict[str, bytes]) -> bytes:
    """Create an in-memory ZIP archive from a filename->bytes mapping."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for name, data in entries.items():
            zf.writestr(name, data)
    return buf.getvalue()


def test_decode_utf8_and_latin1_fallback():
    assert decode_bytes("x = 1 # café".encode("utf-8")) == "x = 1 # café"
    assert decode_bytes(b"x = '\xe9'") == "x = 'é'"


def test_ignored_paths_and_extensions():
    assert is_ignored_path("__MACOSX/foo.py")
    assert is_ignored_path("sub/__pycache__/bar.py")
    assert is_ignored_path(".hidden.py")
    assert is_ignored_path("notes.pdf")
    assert not is_ignored_path("notes.txt")
    assert not is_ignored_path("folder/s01_ali.py")


def test_zip_slip_blocked():
    assert not is_safe_zip_member("../evil.py")
    assert not is_safe_zip_member("a/../../evil.py")
    assert not is_safe_zip_member("/etc/passwd.py")
    assert not is_safe_zip_member("C:\\evil.py")
    assert is_safe_zip_member("submissions/s01_ali.py")


def test_load_zip_ignores_macosx_and_blocks_traversal():
    zbytes = _make_zip_bytes(
        {
            "__MACOSX/._s01.py": b"junk",
            "sub/__pycache__/s01.cpython-313.pyc": b"junk",
            "../escape.py": b"print(1)",
            "ok/s01_ali.py": b"print('hi')\n",
            "ok/notes.md": b"# ignored",
        }
    )
    subs, warnings = load_from_zip_bytes(zbytes)
    assert len(subs) == 1
    assert subs[0].id == "s01_ali"
    assert any("Blocked unsafe ZIP path" in w for w in warnings)


def test_duplicate_filenames_get_numeric_suffix():
    subs, _, _ = load_uploaded_items(
        file_items=[
            ("folderA/solution.py", b"a = 1"),
            ("folderB/solution.py", b"b = 2"),
            ("folderC/solution.py", b"c = 3"),
        ]
    )
    ids = sorted(s.id for s in subs)
    assert ids == ["solution", "solution_2", "solution_3"]


def test_file_size_limit_enforced():
    too_big = b"x" * (config.MAX_FILE_SIZE_BYTES + 1)
    with pytest.raises(FileLoadError):
        load_uploaded_items(file_items=[("big.py", too_big)])


def test_file_count_limit_enforced():
    many = [(f"s{i:03d}.py", b"x = 1") for i in range(config.MAX_UPLOAD_FILES + 1)]
    with pytest.raises(FileLoadError):
        load_uploaded_items(file_items=many)


def test_load_from_folder_excludes_template(tmp_path):
    (tmp_path / "template.py").write_text("def starter():\n    pass\n", encoding="utf-8")
    (tmp_path / "s01.py").write_text("x = 1\n", encoding="utf-8")
    subs, template_sub, _ = load_from_folder(
        str(tmp_path), template_path=str(tmp_path / "template.py")
    )
    assert [s.id for s in subs] == ["s01"]
    assert template_sub is not None
    assert template_sub.id == "template"


def test_auto_detects_template_or_starter_in_folder_and_zip(tmp_path):
    (tmp_path / "Starter.py").write_text("def init():\n    pass\n", encoding="utf-8")
    (tmp_path / "s01.py").write_text("x = 1\n", encoding="utf-8")
    (tmp_path / "s02.py").write_text("y = 2\n", encoding="utf-8")

    subs, tpl, warnings = load_from_folder(str(tmp_path))
    assert [s.id for s in subs] == ["s01", "s02"]
    assert tpl is not None
    assert tpl.filename == "Starter.py"
    assert any("Auto-detected" in w and "Starter.py" in w for w in warnings)

    zbytes = _make_zip_bytes(
        {
            "assignment/TEMPLATE.PY": b"def base():\n    pass\n",
            "assignment/a.py": b"x = 1\n",
            "assignment/b.py": b"y = 2\n",
        }
    )
    subs2, tpl2, warnings2 = load_uploaded_items(file_items=[], zip_items=[("sub.zip", zbytes)])
    assert sorted(s.id for s in subs2) == ["a", "b"]
    assert tpl2 is not None
    assert tpl2.filename == "TEMPLATE.PY"
    assert any("Auto-detected" in w for w in warnings2)
