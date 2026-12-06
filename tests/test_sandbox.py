import pytest

from reorg.sandbox import add_file, create, write_manifest


def test_create_makes_empty_in_out(tmp_path):
    sb = create(tmp_path, "design")
    assert sb == tmp_path / "sandboxes" / "design"
    assert list((sb / "in").iterdir()) == []
    assert list((sb / "out").iterdir()) == []


def test_create_duplicate_raises(tmp_path):
    create(tmp_path, "design")
    with pytest.raises(FileExistsError):
        create(tmp_path, "design")


def test_create_replace_gives_empty_sandbox(tmp_path):
    sb = create(tmp_path, "design")
    (sb / "in" / "x").write_text("x")
    sb = create(tmp_path, "design", replace=True)
    assert list((sb / "in").iterdir()) == []


def test_add_file_copies_content(tmp_path):
    sb = create(tmp_path, "design")
    src = tmp_path / "a.txt"
    src.write_text("hello")
    dest = add_file(sb, src, "sub/a.txt")
    assert dest == sb / "in" / "sub" / "a.txt"
    assert dest.read_text() == "hello"


@pytest.mark.parametrize("bad", ["../out/x", "/etc/x"])
def test_add_file_outside_in_raises(tmp_path, bad):
    sb = create(tmp_path, "design")
    src = tmp_path / "a.txt"
    src.write_text("hello")
    with pytest.raises(ValueError):
        add_file(sb, src, bad)


def test_write_manifest_lists_files_and_extra(tmp_path):
    sb = create(tmp_path, "design")
    src = tmp_path / "a.txt"
    src.write_text("hello")
    add_file(sb, src, "z.txt")
    add_file(sb, src, "ctx/a.txt")
    lines = write_manifest(sb, extra=["/r"])
    assert lines == ["ctx/a.txt", "z.txt", "add-dir: /r"]
    assert (sb / "MANIFEST.txt").read_text() == "ctx/a.txt\nz.txt\nadd-dir: /r\n"
