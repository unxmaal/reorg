import json
import subprocess

import pytest

from reorg import paths, pipeline, steps
from reorg.schemas import SchemaError

IDEA = {
    "id": "idea-one", "title": "T", "designs": [1], "original_does": "a", "proposal": "b",
    "why_better": "c", "adoption_cost": "S", "risk": "d", "evidence": ["e"], "related": [],
}

ARCH = {"original": "o", "designs": [{"design": 1, "shape": "s"}], "verdict": "keep", "why": "w"}



def gh_fail(cmd, **kwargs):
    return subprocess.CompletedProcess(cmd, 1, stdout="", stderr="no repo")


def make_ctx(tmp_path, repo, runner) -> steps.Ctx:
    run_dir = paths.create_run(tmp_path / "home", "r1")
    return steps.Ctx(
        run_dir=run_dir, repo=repo, runner=runner, binary=("claude",),
        base_env={"PATH": "/usr/bin"}, model="sonnet", notes=None, gh_run=gh_fail,
    )


def fill(runner, designs=3):
    runner.files["distill"] = {"essence.md": "# essence\n"}
    for i in range(1, designs + 1):
        runner.files[f"design-{i}"] = {"design.md": f"# design {i}\n"}
    runner.files["compare"] = {"ideas.json": json.dumps({"architecture": ARCH, "ideas": [IDEA]})}
    runner.files["summary"] = {"summary.md": "plain\n"}


def read_run(ctx):
    return json.loads((ctx.run_dir / "run.json").read_text())


def test_happy_path(tmp_path, git_repo, fake_runner):
    fill(fake_runner)
    ctx = make_ctx(tmp_path, git_repo, fake_runner)
    result = pipeline.run_all(ctx, designs=3)
    art = ctx.run_dir / "artifacts"
    assert (art / "essence.md").exists() and (art / "ideas.json").exists()
    assert all((art / "designs" / f"design-{i}.md").exists() for i in (1, 2, 3))
    assert [c["name"] for c in fake_runner.calls] == ["distill", "design-1", "design-2", "design-3", "compare", "summary"]
    run = read_run(ctx)
    assert run["status"] == "done" and result["status"] == "done"
    assert run["repo"] == str(git_repo) and run["designs"] == 3 and run["model"] == "sonnet"
    head = subprocess.run(
        ["git", "-C", str(git_repo), "rev-parse", "HEAD"], capture_output=True, text=True, check=True
    ).stdout.strip()
    assert run["head_sha"] == head
    assert [s["step"] for s in run["steps"]] == ["distill", "design-1", "design-2", "design-3", "compare", "summary"]
    assert all(s["ok"] and "finished_at" in s for s in run["steps"])


def test_resume_skips_existing(tmp_path, git_repo, fake_runner):
    fill(fake_runner)
    ctx = make_ctx(tmp_path, git_repo, fake_runner)
    pipeline.run_all(ctx, designs=3)
    fake_runner.calls.clear()
    pipeline.run_all(ctx, designs=3)
    assert fake_runner.calls == []
    art = ctx.run_dir / "artifacts"
    (art / "designs" / "design-2.md").unlink()
    (art / "ideas.json").unlink()
    (art / "summary.md").unlink()
    pipeline.run_all(ctx, designs=3)
    assert [c["name"] for c in fake_runner.calls] == ["design-2", "compare", "summary"]
    assert read_run(ctx)["status"] == "done"


def test_failure_recorded(tmp_path, git_repo, fake_runner):
    fill(fake_runner)
    del fake_runner.files["design-2"]
    ctx = make_ctx(tmp_path, git_repo, fake_runner)
    with pytest.raises(steps.StepFailed):
        pipeline.run_all(ctx, designs=3)
    run = read_run(ctx)
    assert run["status"] == "failed" and run["failed_step"] == "design-2"
    assert "design-2" in run["error"]
    assert (ctx.run_dir / "artifacts" / "designs" / "design-1.md").exists()


def test_schema_failure_recorded(tmp_path, git_repo, fake_runner):
    fill(fake_runner)
    fake_runner.files["compare"] = {"ideas.json": "not json"}
    ctx = make_ctx(tmp_path, git_repo, fake_runner)
    with pytest.raises(SchemaError):
        pipeline.run_all(ctx, designs=3)
    run = read_run(ctx)
    assert run["status"] == "failed" and run["failed_step"] == "compare"


def test_resume_keeps_run_history(tmp_path, git_repo, fake_runner):
    fill(fake_runner)
    del fake_runner.files["design-2"]
    ctx = make_ctx(tmp_path, git_repo, fake_runner)
    with pytest.raises(steps.StepFailed):
        pipeline.run_all(ctx, designs=3)
    first = read_run(ctx)
    fake_runner.files["design-2"] = {"design.md": "# design 2\n"}
    pipeline.run_all(ctx, designs=3)
    run = read_run(ctx)
    assert run["started_at"] == first["started_at"]
    assert [s["step"] for s in run["steps"]] == ["distill", "design-1", "design-2", "design-3", "compare", "summary"]
    assert run["status"] == "done" and "failed_step" not in run and "error" not in run
