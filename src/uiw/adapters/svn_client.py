from __future__ import annotations

import os
from pathlib import Path

from .process_runner import CommandResult, ProcessRunner


class SvnClient:
    def __init__(self, runner: ProcessRunner) -> None:
        self.runner = runner
        self.binary = os.environ.get("UIW_SVN_BIN", "svn")

    def run(self, args: list[str], *, cwd: str | Path, check: bool = True) -> CommandResult:
        return self.runner.run([self.binary, *args], cwd=cwd, check=check)

    def version(self) -> CommandResult:
        return self.runner.run([self.binary, "--version", "--quiet"])
