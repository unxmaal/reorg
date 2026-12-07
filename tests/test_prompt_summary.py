from reorg.prompts import render


def test_summary_prompt():
    text = render("summary", project="sohot")
    for s in ("in/ideas.json", "out/summary.md", "*(small)*", "*(medium)*", "*(large)*",
              "Should I file these as issues on sohot?", "file paths"):
        assert s in text, s


def test_summary_leads_with_architecture():
    text = render("summary", project="sohot")
    for s in ("architecture", "rebuild", "migrate", "keep"):
        assert s in text, s


def test_summary_names_overlaps():
    text = render("summary", project="p")
    assert "already planned" in text
