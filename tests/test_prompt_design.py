import pytest

from reorg.prompts import render

HEADINGS = [
    "## Overview",
    "## Core concepts",
    "## Components and responsibilities",
    "## Data model",
    "## Key flows",
    "## Decisions",
    "## Deliberately left out",
]


def test_design_prompt_structure():
    text = render("design")
    for h in HEADINGS:
        assert h in text
    assert "in/essence.md" in text
    assert "out/design.md" in text


def test_design_prompt_has_no_variables():
    with pytest.raises(FileNotFoundError):
        render("nope")
    assert render("design") == render("design")


def test_demands_two_shapes():
    text = render("design")
    assert "at least two fundamentally different overall shapes" in text
