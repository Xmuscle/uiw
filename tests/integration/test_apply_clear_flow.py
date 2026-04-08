from __future__ import annotations

from pathlib import Path
import subprocess


from uiw.services.apply_service import is_directory_link


def _run(command: list[str], cwd: Path) -> None:
    subprocess.run(command, cwd=cwd, check=True, capture_output=True, text=True)


def test_apply_then_clear_flow(runner, cli_app, monkeypatch, tmp_path: Path) -> None:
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

    (svn_main / "src").mkdir()
    (svn_main / "src" / "main.txt").write_text("base", encoding="utf-8")
    (svn_main / "assets").mkdir()
    (svn_main / "assets" / "icon.txt").write_text("icon", encoding="utf-8")
    (svn_main / "README.md").write_text("base readme", encoding="utf-8")

    monkeypatch.setenv("UIW_CONFIG_ROOT", str(config_root))
    monkeypatch.setenv("UIW_SVN_BIN", str(bin_dir / "svn.bat"))

    assert runner.invoke(cli_app, ["init", str(svn_main), str(git_main), str(worktrees_root)]).exit_code == 0
    assert runner.invoke(cli_app, ["sync"]).exit_code == 0
    assert runner.invoke(cli_app, ["new", "feature-a"]).exit_code == 0

    workspace_path = worktrees_root / "feature-a"
    (workspace_path / "src" / "main.txt").write_text("changed", encoding="utf-8")
    (workspace_path / "README.md").write_text("workspace readme", encoding="utf-8")
    _run(["git", "add", "src/main.txt", "README.md"], cwd=workspace_path)
    _run(["git", "commit", "-m", "change"], cwd=workspace_path)

    apply_result = runner.invoke(cli_app, ["apply", "feature-a"])
    assert apply_result.exit_code == 0, apply_result.output
    assert (svn_main / ".uiw-links.json").exists()
    assert (svn_main / ".uiw-last-apply.json").exists()
    assert is_directory_link(svn_main / "src")
    assert (svn_main / "README.md").read_text(encoding="utf-8") == "workspace readme"
    assert (svn_main / "src" / "main.txt").read_text(encoding="utf-8") == "changed"
    assert (svn_main / "README.md").samefile(workspace_path / "README.md")

    blocked_apply = runner.invoke(cli_app, ["apply", "feature-a"])
    assert blocked_apply.exit_code == 1
    assert "svn-main 下已存在 apply 链接" in blocked_apply.stderr

    clear_result = runner.invoke(cli_app, ["svn-main-clear"])
    assert clear_result.exit_code == 0, clear_result.output
    assert not (svn_main / ".uiw-links.json").exists()
    assert not is_directory_link(svn_main / "src")
    assert not (svn_main / "README.md").is_symlink()
    assert (svn_main / "src" / "main.txt").read_text(encoding="utf-8") == "base"
    assert (svn_main / "README.md").read_text(encoding="utf-8") == "base readme"
