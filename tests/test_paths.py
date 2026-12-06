import re
from datetime import UTC, datetime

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
