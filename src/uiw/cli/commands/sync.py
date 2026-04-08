from __future__ import annotations

import typer

from uiw.core.errors import UiwError
from uiw.core.output import exit_with_error, success
from uiw.services import SyncService


def register(app: typer.Typer) -> None:
    @app.command("sync")
    def sync_command() -> None:
        try:
            result = SyncService().sync()
        except UiwError as exc:
            exit_with_error(exc)
            return

        success("svn-main 已更新")
        if result["baseline_changed"]:
            success("基线已更新")
        else:
            success("基线无变化")
