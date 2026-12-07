import json
import subprocess
import sys
from pathlib import Path

from reorg import cli

FAKE = Path(__file__).parent / "fakes" / "fake_claude.py"

ARCH = {"original": "o", "designs": [{"design": 1, "shape": "s"}], "verdict": "keep", "why": "w"}



def gh_fail(cmd, **kwargs):
    return subprocess.CompletedProcess(cmd, 1, stdout="", stderr="no repo")


def test_run_end_to_end(tmp_path, git_repo, monkeypatch, capsys):
    monkeypatch.setenv("REORG_HOME", str(tmp_path / "home"))
    monkeypatch.setenv("REORG_AGENT_BIN", f"{sys.executable} {FAKE}")
    monkeypatch.setattr(cli, "gh_run", gh_fail)
    notes = tmp_path / "notes.txt"
    notes.write_text("my notes")
    rc = cli.main(["run", str(git_repo), "--designs", "2", "--notes", str(notes)])
    assert rc == 0
    lines = capsys.readouterr().out.strip().splitlines()
    run_id = lines[0]
    assert lines[-1] == "done"
    assert "Should I file these as issues on repo?" in lines
    run_dir = tmp_path / "home" / "runs" / run_id
    run = json.loads((run_dir / "run.json").read_text())
    assert run["status"] == "done" and run["notes"] == str(notes)
    art = run_dir / "artifacts"
    assert (art / "essence.md").exists() and (art / "ideas.json").exists()
    assert (art / "designs" / "design-2.md").exists()


IDEA = {
    "id": "idea-one", "title": "T", "designs": [1], "original_does": "a", "proposal": "b",
    "why_better": "c", "adoption_cost": "S", "risk": "d", "evidence": ["e"], "related": [],
}


def make_run(home, run_id, repo, status, designs, ideas=None):
    d = home / "runs" / run_id
    (d / "artifacts").mkdir(parents=True)
    (d / "run.json").write_text(json.dumps({"repo": repo, "status": status, "designs": designs}))
    if ideas is not None:
        (d / "artifacts" / "ideas.json").write_text(json.dumps({"architecture": ARCH, "ideas": ideas}))
    return d


def three_ideas():
    return [
        {**IDEA, "id": "alpha", "title": "Alpha", "designs": [1, 3], "adoption_cost": "M"},
        {**IDEA, "id": "beta", "title": "Beta", "designs": [2], "adoption_cost": "L"},
        {**IDEA, "id": "gamma", "title": "Gamma", "designs": [3]},
    ]


def test_ideas(tmp_path, monkeypatch, capsys):
    home = tmp_path / "home"
    monkeypatch.setenv("REORG_HOME", str(home))
    make_run(home, "r1", "/x/old", "done", 3, three_ideas())
    assert cli.main(["ideas", "r1"]) == 0
    assert capsys.readouterr().out.splitlines() == [
        "alpha  Alpha  [M]  designs: 1,3 *",
        "beta  Beta  [L]  designs: 2",
        "gamma  Gamma  [S]  designs: 3",
    ]


def test_ideas_full(tmp_path, monkeypatch, capsys):
    home = tmp_path / "home"
    monkeypatch.setenv("REORG_HOME", str(home))
    make_run(home, "r1", "/x/old", "done", 3, three_ideas()[:1])
    assert cli.main(["ideas", "r1", "--full"]) == 0
    assert capsys.readouterr().out.splitlines() == [
        "alpha  Alpha  [M]  designs: 1,3 *",
        "    original_does: a",
        "    proposal: b",
        "    why_better: c",
        "    risk: d",
        "    evidence: e",
    ]


def test_runs_lists_newest_first(tmp_path, monkeypatch, capsys):
    home = tmp_path / "home"
    monkeypatch.setenv("REORG_HOME", str(home))
    make_run(home, "20260101T000000Z-aaaaaa", "/x/old", "done", 3, [IDEA])
    make_run(home, "20260202T000000Z-bbbbbb", "/y/new", "failed", 2)
    assert cli.main(["runs"]) == 0
    assert capsys.readouterr().out.splitlines() == [
        "20260202T000000Z-bbbbbb  failed  new  designs=2  ideas=0",
        "20260101T000000Z-aaaaaa  done  old  designs=3  ideas=1",
    ]


def test_report_writes_readable_markdown(tmp_path, monkeypatch, capsys):
    home = tmp_path / "home"
    monkeypatch.setenv("REORG_HOME", str(home))
    ideas = three_ideas()
    ideas[0]["original_does"] = "x" * 2000
    make_run(home, "r1", "/x/old", "done", 3, ideas)
    assert cli.main(["report", "r1"]) == 0
    path = home / "runs" / "r1" / "artifacts" / "report.md"
    assert capsys.readouterr().out.strip() == str(path)
    text = path.read_text()
    assert text.startswith("# reorg: old\n")
    assert "## 1. Alpha" in text and "## 2. Beta" in text and "## 3. Gamma" in text
    assert "Proposed by designs 1 and 3 of 3" in text
    assert "**Today:** " + "x" * 2000 in text
    for label in ("**Instead:**", "**Why it is better:**", "**Risk:**", "**Evidence:**"):
        assert label in text
    assert "- e" in text


def test_summary_prints_it(tmp_path, monkeypatch, capsys):
    home = tmp_path / "home"
    monkeypatch.setenv("REORG_HOME", str(home))
    d = make_run(home, "r1", "/x/old", "done", 3, three_ideas())
    (d / "artifacts" / "summary.md").write_text("plain words\n")
    assert cli.main(["summary", "r1"]) == 0
    assert capsys.readouterr().out == "plain words\n"
