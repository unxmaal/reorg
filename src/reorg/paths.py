import os
import secrets
from datetime import UTC, datetime
from pathlib import Path


def reorg_home() -> Path:
    home = Path(os.environ.get("REORG_HOME") or Path.home() / ".reorg")
    home.mkdir(parents=True, exist_ok=True)
    return home


def new_run_id() -> str:
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    return f"{stamp}-{secrets.token_hex(3)}"


def create_run(home: Path, run_id: str) -> Path:
    run = home / "runs" / run_id
    run.mkdir(parents=True)
    (run / "sandboxes").mkdir()
    (run / "artifacts" / "designs").mkdir(parents=True)
    return run
