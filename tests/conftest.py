from __future__ import annotations

import sys
from pathlib import Path


def _ensure_backend_app_in_path() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    backend_app_dir = repo_root / "backend" / "app"
    path_str = str(backend_app_dir)
    if path_str not in sys.path:
        sys.path.insert(0, path_str)


_ensure_backend_app_in_path()
