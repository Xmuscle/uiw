from __future__ import annotations

import os
from pathlib import Path

from .process_runner import CommandResult, ProcessRunner


class GitClient:
    def __init__(self, runner: ProcessRunner) -> None:
        self.runner = runner
        self.binary = os.environ.get("UIW_GIT_BIN", "git")

    def run(self, args: list[str], *, cwd: str | Path, check: bool = True) -> CommandResult:
        return self.runner.run([self.binary, *args], cwd=cwd, check=check)

    def is_repo(self, path: str | Path) -> bool:
        result = self.runner.run([self.binary, "rev-parse", "--git-dir"], cwd=path, check=False)
        return result.exit_code == 0

    def is_dirty(self, cwd: str | Path) -> bool:
        result = self.run(["status", "--porcelain"], cwd=cwd)
        return bool(result.stdout.strip())

    def merge(self, cwd: str | Path, target: str, *, check: bool = False) -> CommandResult:
        return self.run(["merge", target], cwd=cwd, check=check)

    def merge_continue(self, cwd: str | Path, *, check: bool = True) -> CommandResult:
        return self.run(["-c", "core.editor=true", "merge", "--continue"], cwd=cwd, check=check)

    def merge_abort(self, cwd: str | Path, *, check: bool = True) -> CommandResult:
        return self.run(["merge", "--abort"], cwd=cwd, check=check)

    def is_merge_in_progress(self, cwd: str | Path) -> bool:
        result = self.run(["rev-parse", "-q", "--verify", "MERGE_HEAD"], cwd=cwd, check=False)
        return result.exit_code == 0

    def list_unmerged_files(self, cwd: str | Path) -> list[str]:
        result = self.run(["diff", "--name-only", "--diff-filter=U"], cwd=cwd)
        return [line.strip() for line in result.stdout.splitlines() if line.strip()]
