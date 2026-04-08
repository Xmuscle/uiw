from __future__ import annotations

import json
from pathlib import Path


class AuditStore:
    def __init__(self, root: str | Path) -> None:
        self.root = Path(root)

    def write(self, file_name: str, payload: dict[str, object]) -> Path:
        self.root.mkdir(parents=True, exist_ok=True)
        target = self.root / file_name
        target.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        return target
