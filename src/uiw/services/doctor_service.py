from __future__ import annotations

from datetime import datetime, timezone
import os
from pathlib import Path

from uiw.adapters import GitClient, ProcessRunner, SvnClient
from uiw.models import DoctorCheck, DoctorReport, WorkspaceConfig
from uiw.storage import ConfigStore, WorkspaceStore


class DoctorService:
    def __init__(self) -> None:
        self.runner = ProcessRunner()
        self.git = GitClient(self.runner)
        self.svn = SvnClient(self.runner)
        self.config_root = Path(os.environ.get("UIW_CONFIG_ROOT", Path.home() / ".uiw"))

    def run(self) -> dict[str, object]:
        checks: list[DoctorCheck] = []

        git_result = self.runner.run([self.git.binary, "--version"], check=False)
        checks.append(DoctorCheck("git", "pass" if git_result.exit_code == 0 else "fail", "git 可用" if git_result.exit_code == 0 else "git 不可用", "请检查 git 安装" if git_result.exit_code != 0 else ""))

        svn_result = self.runner.run([self.svn.binary, "--version", "--quiet"], check=False)
        checks.append(DoctorCheck("svn", "pass" if svn_result.exit_code == 0 else "fail", "svn 可用" if svn_result.exit_code == 0 else "svn 不可用", "请检查 svn 安装" if svn_result.exit_code != 0 else ""))

        config_path = self.config_root / "workspace.yaml"
        if config_path.exists():
            config = ConfigStore(config_path).load()
            checks.append(DoctorCheck("config", "pass", "配置可读"))
            checks.extend(self._path_checks(config))
            checks.extend(self._workspace_checks(config))
        else:
            checks.append(DoctorCheck("config", "fail", "配置不存在", "请先执行 uiw init"))

        overall = "pass" if all(check.status == "pass" for check in checks) else "fail"
        report = DoctorReport(checks=checks, created_at=datetime.now(timezone.utc).isoformat(), overall_status=overall)
        return report.to_dict()

    def _path_checks(self, config: WorkspaceConfig) -> list[DoctorCheck]:
        checks = [
            DoctorCheck("svn_main", "pass" if Path(config.svn_main).exists() else "fail", "svn-main 路径存在" if Path(config.svn_main).exists() else "svn-main 路径不存在", "请检查 svn-main 路径" if not Path(config.svn_main).exists() else ""),
            DoctorCheck("git_main", "pass" if (Path(config.git_main) / ".git").exists() else "fail", "git-main 是有效 Git 仓库" if (Path(config.git_main) / ".git").exists() else "git-main 不是有效 Git 仓库", "请先执行 uiw init 或 uiw sync" if not (Path(config.git_main) / ".git").exists() else ""),
        ]
        return checks

    def _workspace_checks(self, config: WorkspaceConfig) -> list[DoctorCheck]:
        store = WorkspaceStore(self.config_root / "workspaces.yaml")
        registry = store.load()
        checks: list[DoctorCheck] = []
        for record in registry.workspaces:
            path = Path(record.path)
            checks.append(
                DoctorCheck(
                    f"workspace:{record.name}",
                    "pass" if path.exists() else "fail",
                    "工作区路径存在" if path.exists() else "工作区路径缺失",
                    "请重新创建工作区或修正登记" if not path.exists() else "",
                )
            )
        return checks
