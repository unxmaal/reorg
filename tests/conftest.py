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


class FakeRunner:
    """Stands in for subprocess.run: writes `files[cwd.name]` into cwd/out and records calls."""

    def __init__(self, files: dict[str, dict[str, str]] | None = None) -> None:
        self.files = files or {}
        self.calls: list[dict] = []

    def __call__(self, argv, **kwargs):
        cwd = Path(kwargs["cwd"])
        self.calls.append({"argv": list(argv), "name": cwd.name, **kwargs})
        for rel, text in self.files.get(cwd.name, {}).items():
            target = cwd / "out" / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text)
        return subprocess.CompletedProcess(argv, 0, stdout="{}", stderr="")


@pytest.fixture
def fake_runner() -> FakeRunner:
    return FakeRunner()
