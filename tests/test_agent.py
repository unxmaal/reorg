from pathlib import Path

import pytest

from reorg.agent import AgentSpec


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
