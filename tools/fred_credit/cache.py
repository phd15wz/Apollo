"""Local JSON cache for FRED Treasury curve and credit spread series.

Default cache directory is ``$FRED_CREDIT_DATA_DIR``, falling back to
``~/.cache/apollo/fred_credit``. Refuses to write inside ``tools/fred_credit/``.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Dict, List, Optional

from .client import Observation

_PACKAGE_ROOT = Path(__file__).resolve().parent


def resolve_cache_dir(cache_dir: Optional[str | Path] = None) -> Path:
    if cache_dir is not None:
        path = Path(cache_dir).expanduser().resolve()
    else:
        env_dir = os.environ.get("FRED_CREDIT_DATA_DIR", "").strip()
        if env_dir:
            path = Path(env_dir).expanduser().resolve()
        else:
            path = (Path.home() / ".cache" / "apollo" / "fred_credit").resolve()

    if path == _PACKAGE_ROOT or _PACKAGE_ROOT in path.parents:
        raise ValueError(
            f"Refusing to write FRED credit cache inside package directory: {path}"
        )
    return path


class FredCreditCache:
    """Per-series atomic JSON cache for Grade A FRED observations."""

    def __init__(self, cache_dir: Optional[str | Path] = None) -> None:
        self.root = resolve_cache_dir(cache_dir)

    def series_path(self, series_id: str) -> Path:
        safe = "".join(ch for ch in series_id.strip().upper() if ch.isalnum() or ch in ("_", "-"))
        if not safe:
            raise ValueError(f"Invalid series_id for cache path: {series_id!r}")
        return self.root / "series" / f"{safe}.json"

    def save_series(self, series_id: str, observations: List[Observation]) -> Path:
        path = self.series_path(series_id)
        path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "series_id": series_id.strip().upper(),
            "grade": "A",
            "status": "official",
            "observations": [o.to_dict() for o in observations],
        }
        tmp = path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        tmp.replace(path)
        return path

    def load_series(self, series_id: str) -> Optional[List[Observation]]:
        path = self.series_path(series_id)
        if not path.exists():
            return None
        payload = json.loads(path.read_text(encoding="utf-8"))
        rows = payload.get("observations", [])
        return [Observation(**row) for row in rows]

    def load_all(self, series_ids: tuple[str, ...]) -> Dict[str, List[Observation]]:
        out: Dict[str, List[Observation]] = {}
        for sid in series_ids:
            obs = self.load_series(sid)
            if obs is not None:
                out[sid] = obs
        return out
