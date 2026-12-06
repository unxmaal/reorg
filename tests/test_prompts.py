import pytest

from reorg.prompts import render


def test_render_substitutes():
    assert render("_test", who="x").strip() == "Hello x"


def test_missing_var_raises():
    with pytest.raises(KeyError):
        render("_test")


def test_unknown_name_raises():
    with pytest.raises(FileNotFoundError):
        render("nope", who="x")
