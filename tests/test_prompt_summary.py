from reorg.prompts import render


def test_summary_prompt():
    text = render("summary", project="sohot")
    for s in ("in/ideas.json", "out/summary.md", "*(small)*", "*(medium)*", "*(large)*",
              "Should I file these as issues on sohot?", "file paths"):
        assert s in text, s
