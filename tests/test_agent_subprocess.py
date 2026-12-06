import json
import sys
from pathlib import Path

from reorg import sandbox
from reorg.agent import AgentSpec, run

FAKE = Path(__file__).parent / "fakes" / "fake_claude.py"
BINARY = (sys.executable, str(FAKE))


def _go(tmp_path: Path, spec: AgentSpec, plan: dict | None = None):
    sb = sandbox.create(tmp_path / "run", "s")
    if plan is not None:
        (sb / "fake_plan.json").write_text(json.dumps(plan))
    res = run(spec, sb, binary=BINARY, base_env={"ANTHROPIC_API_KEY": "k", "PATH": "/usr/bin"})
    return sb, res


def test_real_subprocess_ok(tmp_path: Path):
    d = tmp_path / "d"
    d.mkdir()
    spec = AgentSpec("a", "p", ("x.md",), add_dirs=(d,))
    sb, res = _go(tmp_path, spec, {"files": {"out/x.md": "content"}, "exit": 0})
    assert res.ok
    obs = json.loads((sb / "out" / "observed.json").read_text())
    assert Path(obs["cwd"]).resolve() == sb.resolve()
    assert "ANTHROPIC_API_KEY" not in obs["env_keys"]
    assert obs["argv"][obs["argv"].index("--add-dir") + 1] == str(d)
    assert json.loads((sb / "transcript.json").read_text()) == {"result": "ok"}


def test_no_add_dir_flag(tmp_path: Path):
    sb, res = _go(tmp_path, AgentSpec("a", "p", ("observed.json",)))
    assert res.ok
    assert "--add-dir" not in json.loads((sb / "out" / "observed.json").read_text())["argv"]


def test_exit_code_propagates(tmp_path: Path):
    _, res = _go(tmp_path, AgentSpec("a", "p", ("x.md",)), {"files": {"out/x.md": "c"}, "exit": 3})
    assert not res.ok and res.returncode == 3
