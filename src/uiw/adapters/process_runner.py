from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import subprocess

from uiw.core.errors import ProcessExecutionError


@dataclass(slots=True)
class CommandResult:
    command: list[str]
    exit_code: int
    stdout: str
    stderr: str


class ProcessRunner:
    def run(
        self,
        command: list[str],
        *,
        cwd: str | Path | None = None,
        timeout: int = 120,
        check: bool = True,
    ) -> CommandResult:
        completed = subprocess.run(
            command,
            cwd=str(cwd) if cwd is not None else None,
            timeout=timeout,
            check=False,
            capture_output=True,
            text=True,
            shell=False,
            encoding="utf-8",
            errors="replace",
        )
        result = CommandResult(
            command=command,
            exit_code=completed.returncode,
            stdout=completed.stdout,
            stderr=completed.stderr,
        )
        if check and completed.returncode != 0:
            raise ProcessExecutionError(
                "外部命令执行失败",
                command=command,
                exit_code=completed.returncode,
                stdout=completed.stdout,
                stderr=completed.stderr,
            )
        return result
