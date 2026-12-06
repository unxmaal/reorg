import pytest

from reorg.sandbox import create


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
