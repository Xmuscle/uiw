from __future__ import annotations

import typer

from uiw.core.errors import UiwError
from uiw.core.output import exit_with_error, success
from uiw.services.workspace_service import WorkspaceService


def register(app: typer.Typer) -> None:
    @app.command("remove")
    def remove_command(name: str, keep_branch: bool = typer.Option(False, "--keep-branch")) -> None:
        try:
            result = WorkspaceService().remove_workspace(name, keep_branch=keep_branch)
        except UiwError as exc:
            exit_with_error(exc)
            return

        success(f"已删除工作区：{result['name']}")
        success("已保留分支" if result["branch_kept"] else "已删除分支")
