import typer

import uiw.cli.commands.apply as apply_command
import uiw.cli.commands.doctor as doctor_command
import uiw.cli.commands.init as init_command
import uiw.cli.commands.refresh as refresh_command
import uiw.cli.commands.remove as remove_command
import uiw.cli.commands.sync as sync_command
import uiw.cli.commands.workspace as workspace_command

app = typer.Typer(
    no_args_is_help=True,
    add_completion=False,
    help="面向 SVN 团队的本地多工作区编排工具，支持 init、sync、new、list、info、refresh、apply、svn-main-clear、remove、doctor。",
)

apply_command.register(app)
doctor_command.register(app)
init_command.register(app)
refresh_command.register(app)
sync_command.register(app)
workspace_command.register(app)
remove_command.register(app)


@app.callback()
def main_callback() -> None:
    """uiw 根命令。"""


def main() -> None:
    app()
