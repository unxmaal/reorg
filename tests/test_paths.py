import re
from datetime import UTC, datetime

import pytest

from reorg import paths


def test_reorg_home_uses_env_and_creates(monkeypatch, tmp_path):
    target = tmp_path / "home"
    monkeypatch.setenv("REORG_HOME", str(target))
    assert paths.reorg_home() == target
    assert target.is_dir()


def test_run_id_format_unique_and_sorted(monkeypatch):
    a = paths.new_run_id()
    b = paths.new_run_id()
    assert re.fullmatch(r"\d{8}T\d{6}Z-[0-9a-f]{6}", a)
    assert a != b

    class Clock:
        now_val = datetime(2026, 1, 1, 0, 0, 59, tzinfo=UTC)

        @classmethod
        def now(cls, tz=None):
            return cls.now_val

    monkeypatch.setattr(paths, "datetime", Clock)
    first = paths.new_run_id()
    Clock.now_val = datetime(2026, 1, 1, 0, 1, 0, tzinfo=UTC)
    second = paths.new_run_id()
    assert first < second


def test_create_run_makes_dirs_and_rejects_duplicate(tmp_path):
    run = paths.create_run(tmp_path, "r1")
    assert run == tmp_path / "runs" / "r1"
    for sub in ("sandboxes", "artifacts", "artifacts/designs"):
        assert (run / sub).is_dir()
    with pytest.raises(FileExistsError):
        paths.create_run(tmp_path, "r1")
