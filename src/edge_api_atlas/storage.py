from __future__ import annotations

import json
from pathlib import Path

from .models import AtlasReport


def load_atlas(path: Path) -> AtlasReport:
    with path.open("r", encoding="utf-8") as handle:
        return AtlasReport.from_dict(json.load(handle))


def save_atlas(path: Path, atlas: AtlasReport) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        json.dump(atlas.to_dict(), handle, indent=2, ensure_ascii=False)
        handle.write("\n")


def save_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
