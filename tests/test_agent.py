import subprocess
from pathlib import Path

import pytest

from reorg import sandbox
from reorg.agent import AgentSpec, build_argv, build_env, run


def test_valid_specs(tmp_path: Path):
    s = AgentSpec("a", "p", ("x.md",))
    assert s.model == "opus" and s.timeout_s == 3600 and s.add_dirs == ()
    assert AgentSpec("a", "p", ("x.md",), add_dirs=(tmp_path,)).add_dirs == (tmp_path,)


@pytest.mark.parametrize("outs", [(), ("/abs.md",), ("../x.md",), ("a/../../x.md",)])
def test_invalid_outputs(outs):
    with pytest.raises(ValueError):
        AgentSpec("a", "p", outs)


def test_invalid_add_dir(tmp_path: Path):
    with pytest.raises(ValueError):
        AgentSpec("a", "p", ("x.md",), add_dirs=(tmp_path / "nope",))


TAIL = ["-p", "--no-session-persistence", "--output-format", "json", "--model", "opus"]


def test_build_argv(tmp_path: Path):
    a, b = tmp_path / "a", tmp_path / "b"
    a.mkdir()
    b.mkdir()
    assert build_argv(AgentSpec("a", "p", ("x",)), ["claude"]) == [
        "claude", "--permission-mode", "auto", *TAIL,
    ]
    argv = build_argv(AgentSpec("a", "p", ("x",), add_dirs=(a, b)), ["claude"])
    assert argv == [
        "claude", "--permission-mode", "auto",
        "--add-dir", str(a), "--add-dir", str(b), *TAIL,
    ]
    for bad in ("--bare", "--safe-mode", "--dangerously-skip-permissions"):
        assert bad not in argv


def test_build_env():
    base = {
        "ANTHROPIC_API_KEY": "k",
        "ANTHROPIC_AUTH_TOKEN": "t",
        "CLAUDE_CODE_USE_BEDROCK": "1",
        "CLAUDE_CODE_USE_VERTEX": "1",
        "PATH": "/bin",
        "HOME": "/h",
    }
    assert build_env(base) == {"PATH": "/bin", "HOME": "/h"}


class FakeRunner:
    def __init__(self, files=(), returncode=0):
        self.files, self.returncode, self.kwargs, self.argv = files, returncode, {}, None

    def __call__(self, argv, **kwargs):
        self.argv, self.kwargs = argv, kwargs
        for f in self.files:
            (kwargs["cwd"] / "out" / f).write_text("x")
        return subprocess.CompletedProcess(argv, self.returncode, "OUT", "ERR")


def _sb(tmp_path):
    return sandbox.create(tmp_path / "run", "s")


def test_run_ok(tmp_path: Path):
    sb = _sb(tmp_path)
    d = tmp_path / "d"
    d.mkdir()
    spec = AgentSpec("a", "the prompt", ("x.md",), add_dirs=(d,))
    r = FakeRunner(["x.md"])
    res = run(spec, sb, runner=r, base_env={"ANTHROPIC_API_KEY": "k", "PATH": "/bin"})
    assert res.ok and res.returncode == 0 and res.missing_outputs == []
    assert r.kwargs["cwd"] == sb
    assert r.kwargs["input"] == "the prompt"
    assert r.kwargs["env"] == {"PATH": "/bin"}
    assert r.argv == build_argv(spec, ["claude"])
    assert (sb / "PROMPT.md").read_text() == "the prompt"
    assert f"add-dir: {d}" in (sb / "MANIFEST.txt").read_text()
    assert (sb / "transcript.json").read_text() == "OUT"
    assert (sb / "stderr.log").read_text() == "ERR"


def test_run_missing_outputs(tmp_path: Path):
    res = run(AgentSpec("a", "p", ("x.md",)), _sb(tmp_path), runner=FakeRunner(), base_env={})
    assert not res.ok and res.missing_outputs == ["x.md"]


def test_run_nonzero(tmp_path: Path):
    spec = AgentSpec("a", "p", ("x.md",))
    res = run(spec, _sb(tmp_path), runner=FakeRunner(["x.md"], 1), base_env={})
    assert not res.ok and res.returncode == 1 and res.missing_outputs == []
