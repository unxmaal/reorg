import subprocess
from pathlib import Path

import pytest

from reorg import paths, steps


def gh_fail(cmd, **kwargs):
    return subprocess.CompletedProcess(cmd, 1, stdout="", stderr="no repo")


def make_ctx(tmp_path: Path, repo: Path, runner) -> steps.Ctx:
    run_dir = paths.create_run(tmp_path / "home", "r1")
    return steps.Ctx(
        run_dir=run_dir, repo=repo, runner=runner, binary=("claude",),
        base_env={"PATH": "/usr/bin"}, model="sonnet", notes=None, gh_run=gh_fail,
    )


def manifest(ctx: steps.Ctx, name: str) -> list[str]:
    return (ctx.run_dir / "sandboxes" / name / "MANIFEST.txt").read_text().splitlines()


def test_distill(tmp_path, git_repo, fake_runner):
    fake_runner.files["distill"] = {"essence.md": "# essence\n"}
    ctx = make_ctx(tmp_path, git_repo, fake_runner)
    out = steps.distill(ctx)
    assert out == ctx.run_dir / "artifacts" / "essence.md"
    assert out.read_text() == "# essence\n"
    argv = fake_runner.calls[0]["argv"]
    assert argv[argv.index("--add-dir") + 1] == str(git_repo)
    assert argv[argv.index("--model") + 1] == "sonnet"
    lines = manifest(ctx, "distill")
    assert "context/history.txt" in lines
    assert f"add-dir: {git_repo}" in lines


def test_distill_nothing_written(tmp_path, git_repo, fake_runner):
    ctx = make_ctx(tmp_path, git_repo, fake_runner)
    with pytest.raises(steps.StepFailed):
        steps.distill(ctx)


def test_design(tmp_path, git_repo, fake_runner):
    ctx = make_ctx(tmp_path, git_repo, fake_runner)
    essence = ctx.run_dir / "artifacts" / "essence.md"
    essence.write_text("# essence\n")
    fake_runner.files["design-2"] = {"design.md": "# design\n"}
    out = steps.design(ctx, essence, 2)
    assert out == ctx.run_dir / "artifacts" / "designs" / "design-2.md"
    assert out.read_text() == "# design\n"
    assert manifest(ctx, "design-2") == ["essence.md"]
    assert "--add-dir" not in fake_runner.calls[0]["argv"]
