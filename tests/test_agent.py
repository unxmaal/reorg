from pathlib import Path

import pytest

from reorg.agent import AgentSpec, build_argv, build_env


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
