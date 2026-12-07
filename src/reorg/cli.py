import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

from reorg import paths, pipeline, schemas
from reorg.schemas import IdeaList, SchemaError
from reorg.steps import Ctx, StepFailed

gh_run = subprocess.run


def _run(args: argparse.Namespace) -> int:
    home = paths.reorg_home()
    if args.resume:
        run_id = args.resume
        run_dir = home / "runs" / run_id
        if not run_dir.is_dir():
            print(f"no such run: {run_id}", file=sys.stderr)
            return 2
        prior = json.loads((run_dir / "run.json").read_text()) if (run_dir / "run.json").exists() else {}
        designs = args.designs or prior.get("designs", 3)
    else:
        run_id = paths.new_run_id()
        run_dir = paths.create_run(home, run_id)
        designs = args.designs or 3
    print(run_id, flush=True)
    ctx = Ctx(
        run_dir=run_dir, repo=Path(args.repo).resolve(), runner=subprocess.run, binary=_binary(),
        base_env=os.environ, model=args.model, notes=Path(args.notes) if args.notes else None, gh_run=gh_run,
    )
    status = "failed"
    try:
        status = pipeline.run_all(ctx, designs=designs)["status"]
    except (StepFailed, SchemaError) as e:
        print(f"error: {e}", file=sys.stderr)
    run_json = run_dir / "run.json"
    run = json.loads(run_json.read_text())
    run["notes"] = str(args.notes) if args.notes else None
    run_json.write_text(json.dumps(run, indent=2))
    summary = run_dir / "artifacts" / "summary.md"
    if summary.exists():
        print(summary.read_text().rstrip())
    print(status)
    return 0 if status == "done" else 1


def _runs(args: argparse.Namespace) -> int:
    runs_dir = paths.reorg_home() / "runs"
    for d in sorted((p for p in runs_dir.glob("*") if (p / "run.json").exists()), reverse=True):
        run = json.loads((d / "run.json").read_text())
        ideas_json = d / "artifacts" / "ideas.json"
        count = len(json.loads(ideas_json.read_text())["ideas"]) if ideas_json.exists() else 0
        name = Path(run["repo"]).name
        print(f"{d.name}  {run['status']}  {name}  designs={run['designs']}  ideas={count}")
    return 0


def _ideas(args: argparse.Namespace) -> int:
    path = paths.reorg_home() / "runs" / args.run_id / "artifacts" / "ideas.json"
    try:
        ideas = schemas.load(path, IdeaList).ideas
    except SchemaError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    for i in ideas:
        star = " *" if len(i.designs) > 1 else ""
        print(f"{i.id}  {i.title}  [{i.adoption_cost}]  designs: {','.join(map(str, i.designs))}{star}")
        if args.full:
            for field in ("original_does", "proposal", "why_better", "risk"):
                print(f"    {field}: {getattr(i, field)}")
            print(f"    evidence: {'; '.join(i.evidence)}")
    return 0


def _designs_phrase(nums: list[int], total: int) -> str:
    names = [str(n) for n in nums]
    joined = names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]
    word = "design" if len(names) == 1 else "designs"
    return f"Proposed by {word} {joined} of {total}"


def _report(args: argparse.Namespace) -> int:
    run_dir = paths.reorg_home() / "runs" / args.run_id
    try:
        ideas = schemas.load(run_dir / "artifacts" / "ideas.json", IdeaList).ideas
    except SchemaError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    run = json.loads((run_dir / "run.json").read_text())
    total = run["designs"]
    out = [f"# reorg: {Path(run['repo']).name}", "",
           f"Run {args.run_id}, {len(ideas)} ideas from {total} designs, best first.", ""]
    for n, i in enumerate(ideas, start=1):
        out += [f"## {n}. {i.title}", "",
                f"Cost {i.adoption_cost}. {_designs_phrase(i.designs, total)}.", "",
                f"**Today:** {i.original_does}", "",
                f"**Instead:** {i.proposal}", "",
                f"**Why it is better:** {i.why_better}", "",
                f"**Risk:** {i.risk}", "",
                "**Evidence:**", "", *[f"- {e}" for e in i.evidence], ""]
    path = run_dir / "artifacts" / "report.md"
    path.write_text("\n".join(out))
    print(path)
    return 0


def _summary(args: argparse.Namespace) -> int:
    path = paths.reorg_home() / "runs" / args.run_id / "artifacts" / "summary.md"
    if not path.exists():
        print(f"no summary for run {args.run_id}", file=sys.stderr)
        return 1
    print(path.read_text(), end="")
    return 0


def _binary() -> tuple[str, ...]:
    return tuple(os.environ.get("REORG_AGENT_BIN", "").split()) or ("claude",)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="reorg")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("run")
    p.add_argument("repo")
    p.add_argument("--designs", type=int)
    p.add_argument("--model", default="opus")
    p.add_argument("--notes")
    p.add_argument("--resume")
    p.set_defaults(fn=_run)
    sub.add_parser("runs").set_defaults(fn=_runs)
    p = sub.add_parser("ideas")
    p.add_argument("run_id")
    p.add_argument("--full", action="store_true")
    p.set_defaults(fn=_ideas)
    p = sub.add_parser("summary")
    p.add_argument("run_id")
    p.set_defaults(fn=_summary)
    p = sub.add_parser("report")
    p.add_argument("run_id")
    p.set_defaults(fn=_report)
    args = parser.parse_args(argv)
    return args.fn(args)
