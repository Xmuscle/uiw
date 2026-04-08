from __future__ import annotations

from dataclasses import asdict, dataclass, field


@dataclass(slots=True)
class DoctorCheck:
    name: str
    status: str
    message: str
    suggestion: str = ""

    def to_dict(self) -> dict[str, str]:
        return asdict(self)


@dataclass(slots=True)
class DoctorReport:
    checks: list[DoctorCheck] = field(default_factory=list)
    created_at: str = ""
    overall_status: str = "pass"

    def to_dict(self) -> dict[str, object]:
        return {
            "checks": [check.to_dict() for check in self.checks],
            "created_at": self.created_at,
            "overall_status": self.overall_status,
        }
