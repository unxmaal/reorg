from dataclasses import dataclass
from pathlib import Path, PurePosixPath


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
