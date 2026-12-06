import os
import subprocess
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from reorg import sandbox


@dataclass(frozen=True)
class AgentSpec:
    name: str
    prompt: str
    expected_outputs: tuple[str, ...]
    add_dirs: tuple[Path, ...] = ()
    model: str = "opus"
    timeout_s: int = 3600

    def __post_init__(self) -> None:
        if not self.expected_outputs:
            raise ValueError("expected_outputs must not be empty")
        for o in self.expected_outputs:
            p = PurePosixPath(o)
            if p.is_absolute() or ".." in p.parts:
                raise ValueError(f"bad expected output: {o}")
        for d in self.add_dirs:
            if not Path(d).is_dir():
                raise ValueError(f"add_dir is not a directory: {d}")


def build_argv(spec: AgentSpec, binary: list[str]) -> list[str]:
    argv = [*binary, "--permission-mode", "auto"]
    for d in spec.add_dirs:
        argv += ["--add-dir", str(d)]
    return argv + ["-p", "--no-session-persistence", "--output-format", "json", "--model", spec.model]


DROP_ENV = ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "CLAUDE_CODE_USE_BEDROCK", "CLAUDE_CODE_USE_VERTEX")


def build_env(base: Mapping[str, str]) -> dict[str, str]:
    return {k: v for k, v in base.items() if k not in DROP_ENV}


@dataclass
class AgentResult:
    ok: bool
    returncode: int
    missing_outputs: list[str]


def run(
    spec: AgentSpec,
    sb: Path,
    *,
    runner: Callable[..., subprocess.CompletedProcess] = subprocess.run,
    binary: Sequence[str] = ("claude",),
    base_env: Mapping[str, str] = os.environ,
) -> AgentResult:
    (sb / "PROMPT.md").write_text(spec.prompt)
    sandbox.write_manifest(sb, extra=[str(d) for d in spec.add_dirs])
    proc = runner(
        build_argv(spec, list(binary)),
        cwd=sb,
        env=build_env(base_env),
        input=spec.prompt,
        capture_output=True,
        text=True,
        timeout=spec.timeout_s,
    )
    (sb / "transcript.json").write_text(proc.stdout or "")
    (sb / "stderr.log").write_text(proc.stderr or "")
    missing = [o for o in spec.expected_outputs if not (sb / "out" / o).exists()]
    return AgentResult(proc.returncode == 0 and not missing, proc.returncode, missing)
