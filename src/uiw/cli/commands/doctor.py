from __future__ import annotations

import typer

from uiw.core.errors import UiwError
from uiw.core.output import exit_with_error, success
from uiw.services.doctor_service import DoctorService


def register(app: typer.Typer) -> None:
    @app.command("doctor")
    def doctor_command() -> None:
        try:
            report = DoctorService().run()
        except UiwError as exc:
            exit_with_error(exc)
            return

        for check in report["checks"]:
            line = f"{check['name']}\t{check['status']}\t{check['message']}"
            if check.get("suggestion"):
                line += f"\t{check['suggestion']}"
            success(line)
        success(f"总体结果：{report['overall_status']}")
