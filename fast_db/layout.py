# layout.py
from pathlib import Path
from config import DATA_ROOT

def batch_dir(year: int, batch_id: int) -> Path:
    path = Path(DATA_ROOT) / f"year={year}" / f"batch={batch_id:03d}"
    path.mkdir(parents=True, exist_ok=True)
    return path
