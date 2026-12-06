import subprocess
from pathlib import Path


def history(repo: Path, dest: Path, max_commits: int = 2000) -> int:
    """Write `git log --stat` for repo to dest and return the commit count."""
    base = ["git", "-C", str(repo), "log"]
    out = subprocess.run(
        [*base, "--stat", "--date=short", "-n", str(max_commits)],
        check=True, capture_output=True, text=True,
    ).stdout
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(out)
    hashes = subprocess.run(
        [*base, "--format=%H", "-n", str(max_commits)],
        check=True, capture_output=True, text=True,
    ).stdout.split()
    return len(hashes)
