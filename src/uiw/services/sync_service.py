from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
import shutil

from uiw.adapters import GitClient, SvnClient, ProcessRunner
from uiw.core.errors import ValidationError
from uiw.models import WorkspaceConfig
from uiw.storage import ConfigStore


class SyncService:
    def __init__(self) -> None:
        self.runner = ProcessRunner()
        self.git = GitClient(self.runner)
        self.svn = SvnClient(self.runner)
        self.config = self._load_config()

    def sync(self) -> dict[str, object]:
        git_main = Path(self.config.git_main)
        svn_main = Path(self.config.svn_main)

        if self._is_git_dirty(git_main):
            raise ValidationError("git-main 存在未处理改动", suggestion="请先清理基线状态")

        self.svn.run(["update"], cwd=svn_main)
        ignored = self._load_ignore_rules(svn_main)
        self._mirror_svn_to_git(svn_main, git_main, ignored)
        self.git.run(["add", "-A"], cwd=git_main)

        changed = self._has_staged_changes(git_main)
        if changed:
            self.git.run(
                [
                    "commit",
                    "-m",
                    f"{self.config.sync_commit_prefix}{datetime.now(timezone.utc).isoformat()}",
                ],
                cwd=git_main,
            )

        return {
            "svn_updated": True,
            "baseline_changed": changed,
        }

    def _load_config(self) -> WorkspaceConfig:
        config_root = Path(__import__("os").environ.get("UIW_CONFIG_ROOT", Path.home() / ".uiw"))
        return ConfigStore(config_root / "workspace.yaml").load()

    def _is_git_dirty(self, git_main: Path) -> bool:
        result = self.git.run(["status", "--porcelain"], cwd=git_main)
        return bool(result.stdout.strip())

    def _has_staged_changes(self, git_main: Path) -> bool:
        result = self.git.run(["diff", "--cached", "--quiet"], cwd=git_main, check=False)
        return result.exit_code != 0

    def _load_ignore_rules(self, svn_main: Path) -> set[str]:
        ignore_file = svn_main / ".ignore"
        if not ignore_file.exists():
            return set()
        return {
            line.strip()
            for line in ignore_file.read_text(encoding="utf-8").splitlines()
            if line.strip() and not line.strip().startswith("#")
        }

    def _mirror_svn_to_git(self, svn_main: Path, git_main: Path, ignored: set[str]) -> None:
        for item in list(git_main.iterdir()):
            if item.name == ".git":
                continue
            if item.is_dir():
                shutil.rmtree(item)
            else:
                item.unlink()

        for source in svn_main.iterdir():
            if source.name in ignored or source.name == ".svn":
                continue
            target = git_main / source.name
            if source.is_dir():
                shutil.copytree(source, target, dirs_exist_ok=True, ignore=shutil.ignore_patterns(".svn"))
            else:
                shutil.copy2(source, target)
