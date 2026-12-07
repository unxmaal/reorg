import json
import shutil
import subprocess
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

from reorg import steps
from reorg.schemas import SchemaError
from reorg.steps import Ctx, StepFailed


def _now() -> str:
    return datetime.now(UTC).isoformat()


def _write(ctx: Ctx, run: dict) -> None:
    (ctx.run_dir / "run.json").write_text(json.dumps(run, indent=2))


def _head_sha(repo: Path) -> str:
    proc = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], capture_output=True, text=True, check=True)
    return proc.stdout.strip()


def run_all(ctx: Ctx, designs: int = 3) -> dict:
    path = ctx.run_dir / "run.json"
    run = json.loads(path.read_text()) if path.exists() else {
        "repo": str(ctx.repo), "head_sha": _head_sha(ctx.repo), "designs": designs, "model": ctx.model,
        "started_at": _now(), "steps": [],
    }
    run.pop("failed_step", None)
    run.pop("error", None)
    run["status"] = "running"
    _write(ctx, run)

    def do(step: str, artifact: Path, fn: Callable[[], object]) -> Path:
        if not artifact.exists():
            shutil.rmtree(ctx.run_dir / "sandboxes" / step, ignore_errors=True)
            try:
                fn()
            except (StepFailed, SchemaError) as e:
                run.update(status="failed", failed_step=step, error=str(e))
                _write(ctx, run)
                raise
            run["steps"].append({"step": step, "ok": True, "finished_at": _now()})
            _write(ctx, run)
        return artifact

    art = ctx.run_dir / "artifacts"
    essence = do("distill", art / "essence.md", lambda: steps.distill(ctx))
    designs = [
        do(f"design-{i}", art / "designs" / f"design-{i}.md", lambda i=i: steps.design(ctx, essence, i))
        for i in range(1, designs + 1)
    ]
    ideas = do("compare", art / "ideas.json", lambda: steps.compare(ctx, essence, designs))
    do("summary", art / "summary.md", lambda: steps.summarize(ctx, ideas))
    run["status"] = "done"
    _write(ctx, run)
    return run
