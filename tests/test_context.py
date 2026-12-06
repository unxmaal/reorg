from pathlib import Path

from reorg.context import history


def test_history_writes_all_commits(git_repo: Path, tmp_path: Path) -> None:
    dest = tmp_path / "history.txt"
    assert history(git_repo, dest) == 3
    text = dest.read_text()
    for subject in ("first commit", "second commit", "third commit"):
        assert subject in text


def test_history_max_commits(git_repo: Path, tmp_path: Path) -> None:
    assert history(git_repo, tmp_path / "h.txt", max_commits=1) == 1
