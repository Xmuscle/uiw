from __future__ import annotations

from pathlib import Path
import subprocess


def _run(command: list[str], cwd: Path) -> None:
    subprocess.run(command, cwd=cwd, check=True, capture_output=True, text=True)


def test_workspace_lifecycle(runner, cli_app, monkeypatch, tmp_path: Path) -> None:
    config_root = tmp_path / "config-root"
    svn_main = tmp_path / "svn-main"
    git_main = tmp_path / "git-main"
    worktrees_root = tmp_path / "worktrees"
    bin_dir = tmp_path / "bin"

    svn_main.mkdir()
    bin_dir.mkdir()
    (bin_dir / "svn.bat").write_text(
        "@echo off\n"
        "if \"%1\"==\"--version\" (\n"
        "  echo 1.0\n"
        "  exit /b 0\n"
        ")\n"
        "if \"%1\"==\"update\" (\n"
        "  echo Updated to revision 1.\n"
        "  exit /b 0\n"
        ")\n"
        "echo unsupported svn command 1>&2\n"
        "exit /b 1\n",
        encoding="utf-8",
    )

    (svn_main / "app.txt").write_text("base", encoding="utf-8")

    monkeypatch.setenv("UIW_CONFIG_ROOT", str(config_root))
    monkeypatch.setenv("UIW_SVN_BIN", str(bin_dir / "svn.bat"))

    assert runner.invoke(cli_app, ["init", str(svn_main), str(git_main), str(worktrees_root)]).exit_code == 0
    assert runner.invoke(cli_app, ["sync"]).exit_code == 0

    new_result = runner.invoke(cli_app, ["new", "feature-a"])
    assert new_result.exit_code == 0, new_result.output
    workspace_path = worktrees_root / "feature-a"
    assert workspace_path.exists()
    assert (workspace_path / ".git").exists()

    list_result = runner.invoke(cli_app, ["list"])
    assert list_result.exit_code == 0
    assert "feature-a" in list_result.stdout

    info_result = runner.invoke(cli_app, ["info", "feature-a"])
    assert info_result.exit_code == 0
    assert str(workspace_path) in info_result.stdout

    diff_result = runner.invoke(cli_app, ["diff", "feature-a"])
    assert diff_result.exit_code == 0
    assert "ahead" in diff_result.stdout

    (workspace_path / "app.txt").write_text("changed", encoding="utf-8")
    dirty_remove = runner.invoke(cli_app, ["remove", "feature-a"])
    assert dirty_remove.exit_code == 1
    assert "工作区不是干净状态" in dirty_remove.stderr

    _run(["git", "add", "app.txt"], cwd=workspace_path)
    _run(["git", "commit", "-m", "change"], cwd=workspace_path)

    clean_remove = runner.invoke(cli_app, ["remove", "feature-a", "--keep-branch"])
    assert clean_remove.exit_code == 0
    assert not workspace_path.exists()

    branch_check = subprocess.run(
        ["git", "branch", "--list", "workspace/feature-a"],
        cwd=git_main,
        check=True,
        capture_output=True,
        text=True,
    )
    assert "workspace/feature-a" in branch_check.stdout
