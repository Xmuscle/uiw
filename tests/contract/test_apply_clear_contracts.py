from __future__ import annotations

from uiw.core.errors import ValidationError


def test_apply_command_contract(runner, cli_app, monkeypatch, tmp_path):
    from uiw.cli.commands import apply as apply_command

    class StubApplyService:
        def apply_workspace(self, name: str) -> dict[str, object]:
            return {
                "workspace_name": name,
                "link_type": "junction",
                "file_link_type": "symlink",
                "linked_directories": ["src", "assets"],
                "linked_files": ["README.md"],
                "linked_entries": ["README.md", "assets", "src"],
                "log_path": str(tmp_path / "apply.json"),
                "backup_dir": str(tmp_path / "backup"),
            }

    monkeypatch.setattr(apply_command, "ApplyService", StubApplyService)

    result = runner.invoke(cli_app, ["apply", "feature-a"])

    assert result.exit_code == 0
    assert "feature-a" in result.stdout
    assert "junction" in result.stdout
    assert "symlink" in result.stdout
    assert "README.md" in result.stdout


def test_apply_command_contract_rejects_existing_links(runner, cli_app, monkeypatch):
    from uiw.cli.commands import apply as apply_command

    class StubApplyService:
        def apply_workspace(self, name: str) -> dict[str, object]:
            raise ValidationError("svn-main 下已存在 apply 链接", suggestion="请先执行 uiw svn-main-clear")

    monkeypatch.setattr(apply_command, "ApplyService", StubApplyService)

    result = runner.invoke(cli_app, ["apply", "feature-a"])

    assert result.exit_code == 1
    assert "svn-main 下已存在 apply 链接" in result.stderr


def test_clear_command_contract(runner, cli_app, monkeypatch, tmp_path):
    from uiw.cli.commands import apply as apply_command

    class StubClearService:
        def clear(self) -> dict[str, object]:
            return {
                "apply_id": "apply-1",
                "cleared_links": ["src", "assets", "README.md"],
                "cleared_entries": ["src", "assets", "README.md"],
                "log_path": str(tmp_path / "clear.json"),
            }

    monkeypatch.setattr(apply_command, "ClearService", StubClearService)

    result = runner.invoke(cli_app, ["svn-main-clear"])

    assert result.exit_code == 0
    assert "apply-1" in result.stdout
    assert "README.md" in result.stdout
