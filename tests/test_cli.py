import json
import subprocess
import sys
from pathlib import Path

from reorg import cli

FAKE = Path(__file__).parent / "fakes" / "fake_claude.py"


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
    run_dir = tmp_path / "home" / "runs" / run_id
    run = json.loads((run_dir / "run.json").read_text())
    assert run["status"] == "done" and run["notes"] == str(notes)
    art = run_dir / "artifacts"
    assert (art / "essence.md").exists() and (art / "ideas.json").exists()
    assert (art / "designs" / "design-2.md").exists()
