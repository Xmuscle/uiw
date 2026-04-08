from __future__ import annotations

import typer

from uiw.core.errors import UiwError
from uiw.core.output import exit_with_error, success
from uiw.services.refresh_service import RefreshService


def register(app: typer.Typer) -> None:
    @app.command("refresh")
    def refresh_command(name: str) -> None:
        try:
            result = RefreshService().refresh(name)
        except UiwError as exc:
            exit_with_error(exc)
            return

        if result["status"] == "conflicted":
            success("刷新进入冲突待处理状态")
            for conflict in result["conflicts"]:
                success(conflict)
            return

        success("刷新成功")

    @app.command("conflicts")
    def conflicts_command(name: str) -> None:
        try:
            conflicts = RefreshService().conflicts(name)
        except UiwError as exc:
            exit_with_error(exc)
            return

        if not conflicts:
            success("无冲突")
            return
        for conflict in conflicts:
            success(conflict)

    @app.command("refresh-continue")
    def continue_command(name: str) -> None:
        try:
            RefreshService().continue_refresh(name)
        except UiwError as exc:
            exit_with_error(exc)
            return
        success("继续成功")

    @app.command("refresh-abort")
    def abort_command(name: str) -> None:
        try:
            RefreshService().abort(name)
        except UiwError as exc:
            exit_with_error(exc)
            return
        success("已放弃刷新")
