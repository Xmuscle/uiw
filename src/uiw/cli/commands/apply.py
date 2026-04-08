from __future__ import annotations

import typer

from uiw.core.errors import UiwError
from uiw.core.output import exit_with_error, success
from uiw.services.apply_service import ApplyService
from uiw.services.clear_service import ClearService


def register(app: typer.Typer) -> None:
    @app.command("apply")
    def apply_command(name: str) -> None:
        try:
            result = ApplyService().apply_workspace(name)
        except UiwError as exc:
            exit_with_error(exc)
            return

        success(f"来源工作区：{result['workspace_name']}")
        success(f"目录链接类型：{result['link_type']}")
        success(f"文件链接类型：{result['file_link_type']}")
        success(f"被链接条目：{', '.join(result['linked_entries'])}")
        success(f"目录：{', '.join(result['linked_directories']) or '无'}")
        success(f"文件：{', '.join(result['linked_files']) or '无'}")
        success(f"日志：{result['log_path']}")
        success(f"备份：{result['backup_dir']}")

    @app.command("svn-main-clear")
    def clear_command() -> None:
        try:
            result = ClearService().clear()
        except UiwError as exc:
            exit_with_error(exc)
            return

        success(f"对应 apply：{result['apply_id']}")
        success(f"已取消条目：{', '.join(result['cleared_entries'])}")
        success(f"日志：{result['log_path']}")
