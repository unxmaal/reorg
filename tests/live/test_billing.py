import os
import subprocess

import pytest

from reorg import agent, paths, sandbox

pytestmark = [
    pytest.mark.live,
    pytest.mark.skipif(os.environ.get("REORG_LIVE") != "1", reason="set REORG_LIVE=1 to call the real claude"),
]

PROMPT = "Write the word ok to out/ok.txt. Do nothing else."


def _spec():
    return agent.AgentSpec(name="billing", prompt=PROMPT, expected_outputs=("ok.txt",), model="haiku", timeout_s=300)


def test_api_key_would_take_over(tmp_path):
    sb = sandbox.create(paths.create_run(tmp_path, "r"), "raw")
    env = {**os.environ, "ANTHROPIC_API_KEY": "sk-ant-invalid"}
    proc = subprocess.run(
        agent.build_argv(_spec(), ["claude"]), check=False, cwd=sb, env=env, input=PROMPT,
        capture_output=True, text=True, timeout=300,
    )
    assert proc.returncode != 0 or "invalid" in (proc.stdout + proc.stderr).lower()


def test_run_uses_subscription(tmp_path):
    sb = sandbox.create(paths.create_run(tmp_path, "r"), "billing")
    result = agent.run(_spec(), sb, base_env={**os.environ, "ANTHROPIC_API_KEY": "sk-ant-invalid"})
    assert result.ok, (sb / "stderr.log").read_text() + (sb / "transcript.json").read_text()
