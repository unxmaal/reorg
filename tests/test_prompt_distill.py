from reorg.prompts import render

HEADINGS = [
    "## Purpose",
    "## People and what they are trying to do",
    "## Values and priorities",
    "## Tensions and trade-offs",
    "## Non-goals",
    "## Lessons, stated as needs",
    "## Essential constraints",
]


def test_distill_prompt_demands():
    text = render("distill", repo="/some/target/repo")
    assert "/some/target/repo" in text
    for h in HEADINGS:
        assert h in text
    positions = [text.index(h) for h in HEADINGS]
    assert positions == sorted(positions)
    for needle in ("out/essence.md", "in/context/", "justification"):
        assert needle in text


def test_purpose_is_outcomes_not_process():
    text = render("distill", repo="/r")
    assert "outcomes, not the process" in text


def test_constraints_carry_measured_limits():
    text = render("distill", repo="/r")
    assert "measured resource limits" in text
