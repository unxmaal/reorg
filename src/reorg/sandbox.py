import shutil
from collections.abc import Sequence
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


def add_file(sb: Path, src: Path, dest: str) -> Path:
    root = (sb / "in").resolve()
    target = (root / dest).resolve()
    if not target.is_relative_to(root):
        raise ValueError(f"destination outside sandbox in/: {dest}")
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, target)
    return target


def write_manifest(sb: Path, extra: Sequence[str] = ()) -> list[str]:
    root = sb / "in"
    files = sorted(p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file())
    lines = files + [f"add-dir: {e}" for e in extra]
    (sb / "MANIFEST.txt").write_text("".join(f"{line}\n" for line in lines))
    return lines
