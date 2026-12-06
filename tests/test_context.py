import subprocess
from pathlib import Path

from reorg.context import github, history


def test_history_writes_all_commits(git_repo: Path, tmp_path: Path) -> None:
    dest = tmp_path / "history.txt"
    assert history(git_repo, dest) == 3
    text = dest.read_text()
    for subject in ("first commit", "second commit", "third commit"):
        assert subject in text


def test_history_max_commits(git_repo: Path, tmp_path: Path) -> None:
    assert history(git_repo, tmp_path / "h.txt", max_commits=1) == 1


def _fake_run(fail_view=False, missing=False):
    calls = []

    def run(cmd, **kw):
        calls.append(cmd)
        if missing:
            raise FileNotFoundError("gh")
        if cmd[1:3] == ["repo", "view"]:
            code = 1 if fail_view else 0
            return subprocess.CompletedProcess(cmd, code, "", "")
        return subprocess.CompletedProcess(cmd, 0, f"OUT-{cmd[1]}", "")

    return run, calls


def test_github_writes_files(tmp_path: Path) -> None:
    run, _ = _fake_run()
    dest = tmp_path / "ctx"
    assert sorted(github(tmp_path, dest, run=run)) == ["issues.json", "prs.json"]
    assert (dest / "issues.json").read_text() == "OUT-issue"
    assert (dest / "prs.json").read_text() == "OUT-pr"


def test_github_repo_view_failure(tmp_path: Path) -> None:
    run, _ = _fake_run(fail_view=True)
    dest = tmp_path / "ctx"
    assert github(tmp_path, dest, run=run) == []
    assert not dest.exists() or not any(dest.iterdir())


def test_github_gh_missing(tmp_path: Path) -> None:
    run, _ = _fake_run(missing=True)
    assert github(tmp_path, tmp_path / "ctx", run=run) == []


def test_bundle_writes_history_and_notes(git_repo: Path, tmp_path: Path) -> None:
    from reorg import sandbox
    from reorg.context import bundle

    sb = sandbox.create(tmp_path, "distill")
    notes = tmp_path / "mynotes.txt"
    notes.write_text("my notes")
    run, _ = _fake_run(fail_view=True)
    assert bundle(sb, git_repo, notes, run=run) == ["history.txt", "notes.md"]
    assert (sb / "in/context/history.txt").exists()
    assert (sb / "in/context/notes.md").read_text() == "my notes"
