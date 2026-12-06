import shutil
from pathlib import Path


def create(run_dir: Path, name: str, replace: bool = False) -> Path:
    sb = run_dir / "sandboxes" / name
    if sb.exists():
        if not replace:
            raise FileExistsError(sb)
        shutil.rmtree(sb)
    (sb / "in").mkdir(parents=True)
    (sb / "out").mkdir()
    return sb
