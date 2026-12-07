import json
import re

from reorg.prompts import render
from reorg.schemas import IdeaList

REPO = "/path/to/original-repo"


def _text() -> str:
    return render("compare", repo=REPO, designs=3)


def test_mentions_required_paths_and_terms():
    text = _text()
    for needle in (REPO, "in/context/", "in/essence.md", "in/designs/", "out/ideas.json", "designs", "evidence"):
        assert needle in text
    assert "at most 30" in text.lower()


def test_design_count_rendered():
    assert "design-3.md" in _text()


def test_embedded_example_validates():
    text = _text()
    m = re.search(r"```json\n(.*?)\n```", text, re.DOTALL)
    assert m
    data = IdeaList.model_validate(json.loads(m.group(1)))
    assert len(data.ideas) == 1


def test_demands_plain_language():
    text = render("compare", repo="/r", designs=3)
    assert "plain language" in text
    assert "only in `evidence`" in text


def test_macro_first():
    text = render("compare", repo="/r", designs=3)
    for s in ('"rebuild"', '"migrate"', '"keep"', "fix inside one part", "Lessons, stated as needs"):
        assert s in text, s


def test_grounds_today_in_current_code():
    text = render("compare", repo="/r", designs=3)
    for s in ("current code wins", "open issues", "owner decisions", '"duplicates"', '"conflicts"'):
        assert s in text, s
