import subprocess
from pathlib import Path

from reorg import sandbox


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


def github(repo: Path, dest_dir: Path, run=subprocess.run) -> list[str]:
    """Write GitHub issues and PRs for repo into dest_dir; return names written, or [] without gh."""
    queries = {
        "issues.json": ["gh", "issue", "list", "--state", "all", "--limit", "10000",
                        "--json", "number,title,body,state,comments,closedAt"],
        "prs.json": ["gh", "pr", "list", "--state", "all", "--limit", "10000",
                     "--json", "number,title,body,state,mergedAt,comments"],
    }
    outputs = {}
    try:
        view = run(["gh", "repo", "view"], cwd=repo, capture_output=True, text=True)
        if view.returncode != 0:
            return []
        for name, cmd in queries.items():
            res = run(cmd, cwd=repo, capture_output=True, text=True)
            if res.returncode != 0:
                return []
            outputs[name] = res.stdout
    except FileNotFoundError:
        return []
    dest_dir.mkdir(parents=True, exist_ok=True)
    for name, text in outputs.items():
        (dest_dir / name).write_text(text)
    return list(outputs)


def bundle(sb: Path, repo: Path, notes: Path | None = None, run=subprocess.run) -> list[str]:
    """Write the context bundle into sb/in/context and return sorted names written."""
    ctx = sb / "in" / "context"
    history(repo, ctx / "history.txt")
    names = ["history.txt", *github(repo, ctx, run=run)]
    if notes is not None:
        sandbox.add_file(sb, notes, "context/notes.md")
        names.append("notes.md")
    return sorted(names)
