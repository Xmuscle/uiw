from __future__ import annotations

from dataclasses import asdict, dataclass, field


@dataclass(slots=True)
class WorkspaceRecord:
    name: str
    branch: str
    path: str
    from_branch: str
    created_at: str

    def to_dict(self) -> dict[str, str]:
        return asdict(self)


@dataclass(slots=True)
class WorkspaceRegistry:
    workspaces: list[WorkspaceRecord] = field(default_factory=list)

    def to_dict(self) -> dict[str, list[dict[str, str]]]:
        return {"workspaces": [item.to_dict() for item in self.workspaces]}
