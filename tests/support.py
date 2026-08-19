from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def prepare_root(path: Path) -> Path:
    path = Path(path)
    path.mkdir(parents=True, exist_ok=True)
    for name in ("mapping.yaml", "checks.yaml"):
        (path / name).write_text((ROOT / name).read_text(encoding="utf-8"), encoding="utf-8")
    return path

