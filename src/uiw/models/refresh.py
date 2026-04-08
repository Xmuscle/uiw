from __future__ import annotations

from dataclasses import asdict, dataclass, field


@dataclass(slots=True)
class RefreshSession:
    workspace_name: str
    started_at: str
    status: str = "idle"
    conflicts: list[str] = field(default_factory=list)
    base_head: str = ""
    main_head: str = ""

    def to_dict(self) -> dict[str, object]:
        return asdict(self)
