from __future__ import annotations

import typer

from uiw.core.errors import UiwError
from uiw.core.output import exit_with_error, success
from uiw.services.workspace_service import WorkspaceService


def register(app: typer.Typer) -> None:
    @app.command("new")
    def new_command(name: str) -> None:
        try:
            result = WorkspaceService().create_workspace(name)
        except UiwError as exc:
            exit_with_error(exc)
            return
        success(f"已创建工作区：{result['name']}")
        success(f"分支：{result['branch']}")
        success(f"路径：{result['path']}")

    @app.command("list")
    def list_command() -> None:
        try:
            items = WorkspaceService().list_workspaces()
        except UiwError as exc:
            exit_with_error(exc)
            return
        for item in items:
            success(f"{item['name']}\t{item['branch']}\t{item['status']}\t{item['ahead']}/{item['behind']}\t{item['path']}")

    @app.command("info")
    def info_command(name: str) -> None:
        try:
            info = WorkspaceService().get_workspace_info(name)
        except UiwError as exc:
            exit_with_error(exc)
            return
        success(f"名称：{info['name']}")
        success(f"分支：{info['branch']}")
        success(f"路径：{info['path']}")
        success(f"创建时间：{info['created_at']}")
        success(f"当前提交：{info['head']}")
        success(f"最近提交：{info['last_commit']}")
        success(f"未提交变化：{info['changes']}")
        success(f"ahead/behind：{info['ahead']}/{info['behind']}")

    @app.command("diff")
    def diff_command(name: str) -> None:
        try:
            diff = WorkspaceService().diff_workspace(name)
        except UiwError as exc:
            exit_with_error(exc)
            return
        success(f"工作区：{diff['name']}")
        success(f"ahead：{diff['ahead']}")
        success(f"behind：{diff['behind']}")
        success(f"modified_files：{diff['modified_files']}")
