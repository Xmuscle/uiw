from __future__ import annotations

from dataclasses import dataclass

import typer

from .errors import UiwError


@dataclass(slots=True)
class CommandMessage:
    level: str
    text: str
    suggestion: str | None = None


def success(text: str) -> None:
    typer.echo(f"成功：{text}")


def info(text: str) -> None:
    typer.echo(f"信息：{text}")


def error(text: str) -> None:
    typer.echo(f"错误：{text}", err=True)


def render_error(exc: UiwError) -> CommandMessage:
    return CommandMessage(level="error", text=exc.message, suggestion=exc.suggestion)


def exit_with_error(exc: UiwError) -> None:
    message = render_error(exc)
    error(message.text)
    if message.suggestion:
        error(f"建议：{message.suggestion}")
    raise typer.Exit(code=1)
