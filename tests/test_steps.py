import json
import subprocess
from pathlib import Path

import pytest

from reorg import paths, steps
from reorg.schemas import SchemaError

ARCH = {"original": "o", "designs": [{"design": 1, "shape": "s"}], "verdict": "keep", "why": "w"}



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


IDEA = {
    "id": "idea-one", "title": "T", "designs": [1], "original_does": "a", "proposal": "b",
    "why_better": "c", "adoption_cost": "S", "risk": "d", "evidence": ["e"], "related": [],
}


def compare_ctx(tmp_path, git_repo, fake_runner, ideas: str):
    ctx = make_ctx(tmp_path, git_repo, fake_runner)
    essence = ctx.run_dir / "artifacts" / "essence.md"
    essence.write_text("# essence\n")
    designs = []
    for i in (1, 2, 3):
        d = ctx.run_dir / "artifacts" / "designs" / f"design-{i}.md"
        d.write_text(f"design {i}\n")
        designs.append(d)
    fake_runner.files["compare"] = {"ideas.json": ideas}
    return ctx, essence, designs


def test_compare(tmp_path, git_repo, fake_runner):
    ideas = json.dumps({"architecture": ARCH, "ideas": [IDEA]})
    ctx, essence, designs = compare_ctx(tmp_path, git_repo, fake_runner, ideas)
    result = steps.compare(ctx, essence, designs)
    assert [i.id for i in result.ideas] == ["idea-one"]
    assert (ctx.run_dir / "artifacts" / "ideas.json").read_text() == ideas
    lines = manifest(ctx, "compare")
    assert "context/history.txt" in lines
    assert "essence.md" in lines
    assert all(f"designs/design-{i}.md" in lines for i in (1, 2, 3))
    assert f"add-dir: {git_repo}" in lines


def test_compare_invalid_json(tmp_path, git_repo, fake_runner):
    ctx, essence, designs = compare_ctx(tmp_path, git_repo, fake_runner, "not json")
    with pytest.raises(SchemaError):
        steps.compare(ctx, essence, designs)


def test_compare_design_out_of_range(tmp_path, git_repo, fake_runner):
    ideas = json.dumps({"architecture": ARCH, "ideas": [{**IDEA, "designs": [1, 4]}]})
    ctx, essence, designs = compare_ctx(tmp_path, git_repo, fake_runner, ideas)
    with pytest.raises(SchemaError):
        steps.compare(ctx, essence, designs)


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


def test_summarize(tmp_path, git_repo, fake_runner):
    fake_runner.files["summary"] = {"summary.md": "plain words\n"}
    ctx = make_ctx(tmp_path, git_repo, fake_runner)
    ideas = tmp_path / "ideas.json"
    ideas.write_text('{"ideas": []}')
    out = steps.summarize(ctx, ideas)
    assert out == ctx.run_dir / "artifacts" / "summary.md"
    assert out.read_text() == "plain words\n"
    assert manifest(ctx, "summary") == ["ideas.json"]
    assert "Should I file these as issues on repo?" in fake_runner.calls[0]["input"]


def test_design_gets_essence_without_lessons(tmp_path, git_repo, fake_runner):
    fake_runner.files["design-1"] = {"design.md": "# design\n"}
    ctx = make_ctx(tmp_path, git_repo, fake_runner)
    essence = tmp_path / "essence.md"
    essence.write_text("## Purpose\n\np\n\n## Lessons, stated as needs\n\n- lesson\n\n## Essential constraints\n\nc\n")
    steps.design(ctx, essence, 1)
    given = (ctx.run_dir / "sandboxes" / "design-1" / "in" / "essence.md").read_text()
    assert "## Purpose" in given and "## Essential constraints" in given
    assert "Lessons" not in given and "- lesson" not in given
