import re
import shutil
import subprocess
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

from reorg import agent, context, prompts, sandbox, schemas
from reorg.schemas import IdeaList, SchemaError


@dataclass
class Ctx:
    run_dir: Path
    repo: Path
    runner: Callable[..., subprocess.CompletedProcess]
    binary: tuple[str, ...]
    base_env: Mapping[str, str]
    model: str
    notes: Path | None
    gh_run: Callable[..., subprocess.CompletedProcess]


class StepFailed(Exception):
    def __init__(self, step: str, result: agent.AgentResult) -> None:
        super().__init__(f"{step} failed: returncode={result.returncode} missing={result.missing_outputs}")
        self.step = step
        self.result = result


def _run_agent(ctx: Ctx, step: str, sb: Path, prompt: str, output: str, add_dirs: Sequence[Path] = ()) -> Path:
    spec = agent.AgentSpec(
        name=step, prompt=prompt, expected_outputs=(output,), add_dirs=tuple(add_dirs), model=ctx.model,
    )
    result = agent.run(spec, sb, runner=ctx.runner, binary=ctx.binary, base_env=ctx.base_env)
    if not result.ok:
        raise StepFailed(step, result)
    return sb / "out" / output


def _publish(src: Path, dest: Path) -> Path:
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dest)
    return dest


def without_lessons(text: str) -> str:
    return re.sub(r"(?ms)^## Lessons\b.*?(?=^## |\Z)", "", text)


def distill(ctx: Ctx) -> Path:
    sb = sandbox.create(ctx.run_dir, "distill")
    context.bundle(sb, ctx.repo, ctx.notes, ctx.gh_run)
    out = _run_agent(ctx, "distill", sb, prompts.render("distill", repo=ctx.repo), "essence.md", (ctx.repo,))
    return _publish(out, ctx.run_dir / "artifacts" / "essence.md")


def design(ctx: Ctx, essence: Path, index: int) -> Path:
    step = f"design-{index}"
    sb = sandbox.create(ctx.run_dir, step)
    stripped = ctx.run_dir / "artifacts" / "essence-for-designers.md"
    stripped.write_text(without_lessons(essence.read_text()))
    sandbox.add_file(sb, stripped, "essence.md")
    out = _run_agent(ctx, step, sb, prompts.render("design"), "design.md")
    return _publish(out, ctx.run_dir / "artifacts" / "designs" / f"{step}.md")


def compare(ctx: Ctx, essence: Path, designs: list[Path]) -> IdeaList:
    sb = sandbox.create(ctx.run_dir, "compare")
    context.bundle(sb, ctx.repo, ctx.notes, ctx.gh_run)
    sandbox.add_file(sb, essence, "essence.md")
    for i, d in enumerate(designs, start=1):
        sandbox.add_file(sb, d, f"designs/design-{i}.md")
    prompt = prompts.render("compare", repo=ctx.repo, designs=len(designs))
    out = _run_agent(ctx, "compare", sb, prompt, "ideas.json", (ctx.repo,))
    ideas = schemas.load(out, IdeaList)
    for idea in ideas.ideas:
        bad = [n for n in idea.designs if n > len(designs)]
        if bad:
            raise SchemaError(f"idea {idea.id} cites design {bad[0]} of {len(designs)}")
    _publish(out, ctx.run_dir / "artifacts" / "ideas.json")
    return ideas


def summarize(ctx: Ctx, ideas: Path) -> Path:
    sb = sandbox.create(ctx.run_dir, "summary")
    sandbox.add_file(sb, ideas, "ideas.json")
    out = _run_agent(ctx, "summary", sb, prompts.render("summary", project=ctx.repo.name), "summary.md")
    return _publish(out, ctx.run_dir / "artifacts" / "summary.md")
