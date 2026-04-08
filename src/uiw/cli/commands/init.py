from __future__ import annotations

import typer

from uiw.core.errors import UiwError
from uiw.core.output import exit_with_error, success
from uiw.services import InitService


def register(app: typer.Typer) -> None:
    @app.command("init")
    def init_command(svn_main: str, git_main: str, worktrees: str) -> None:
        try:
            result = InitService().initialize(svn_main, git_main, worktrees)
        except UiwError as exc:
            exit_with_error(exc)
            return

        success("初始化完成")
        success(f"配置目录：{result['config_root']}")
        success(f"基线路径：{result['git_main']}")
        success(f"工作区根目录：{result['worktrees_root']}")
