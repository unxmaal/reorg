import shutil
import subprocess
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

from reorg import agent, context, prompts, sandbox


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


def distill(ctx: Ctx) -> Path:
    sb = sandbox.create(ctx.run_dir, "distill")
    context.bundle(sb, ctx.repo, ctx.notes, ctx.gh_run)
    out = _run_agent(ctx, "distill", sb, prompts.render("distill", repo=ctx.repo), "essence.md", (ctx.repo,))
    return _publish(out, ctx.run_dir / "artifacts" / "essence.md")


def design(ctx: Ctx, essence: Path, index: int) -> Path:
    step = f"design-{index}"
    sb = sandbox.create(ctx.run_dir, step)
    sandbox.add_file(sb, essence, "essence.md")
    out = _run_agent(ctx, step, sb, prompts.render("design"), "design.md")
    return _publish(out, ctx.run_dir / "artifacts" / "designs" / f"{step}.md")
