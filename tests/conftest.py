import subprocess
from pathlib import Path

import pytest


@pytest.fixture
def git_repo(tmp_path: Path) -> Path:
    repo = tmp_path / "repo"
    repo.mkdir()

    def git(*args: str) -> None:
        subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True)

    git("init")
    git("config", "user.name", "Test")
    git("config", "user.email", "test@example.com")
    for i, subject in enumerate(["first commit", "second commit", "third commit"]):
        (repo / f"f{i}.txt").write_text(subject)
        git("add", ".")
        git("commit", "-m", subject)
    return repo
