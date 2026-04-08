from __future__ import annotations

from pathlib import Path
import subprocess


def _write_fake_svn(bin_dir: Path) -> None:
    script = bin_dir / "svn.bat"
    script.write_text(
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


def test_init_then_sync_flow(runner, cli_app, monkeypatch, tmp_path: Path) -> None:
    config_root = tmp_path / "config-root"
    svn_main = tmp_path / "svn-main"
    git_main = tmp_path / "git-main"
    worktrees_root = tmp_path / "worktrees"
    bin_dir = tmp_path / "bin"

    svn_main.mkdir()
    bin_dir.mkdir()
    _write_fake_svn(bin_dir)

    (svn_main / "kept.txt").write_text("hello", encoding="utf-8")
    (svn_main / "ignored.txt").write_text("skip", encoding="utf-8")
    (svn_main / ".ignore").write_text("ignored.txt\n", encoding="utf-8")

    monkeypatch.setenv("UIW_CONFIG_ROOT", str(config_root))
    monkeypatch.setenv("UIW_SVN_BIN", str(bin_dir / "svn.bat"))

    init_result = runner.invoke(cli_app, ["init", str(svn_main), str(git_main), str(worktrees_root)])
    assert init_result.exit_code == 0, init_result.output
    assert (config_root / "workspace.yaml").exists()
    assert (config_root / "workspaces.yaml").exists()
    assert (git_main / ".git").exists()
    assert worktrees_root.exists()

    sync_result = runner.invoke(cli_app, ["sync"])
    assert sync_result.exit_code == 0, sync_result.output
    assert (git_main / "kept.txt").read_text(encoding="utf-8") == "hello"
    assert not (git_main / "ignored.txt").exists()

    status = subprocess.run(
        ["git", "status", "--porcelain"],
        cwd=git_main,
        check=False,
        capture_output=True,
        text=True,
    )
    assert status.returncode == 0
    assert status.stdout.strip() == ""

    (git_main / "dirty.txt").write_text("dirty", encoding="utf-8")
    dirty_result = runner.invoke(cli_app, ["sync"])
    assert dirty_result.exit_code == 1
    assert "git-main 存在未处理改动" in dirty_result.stderr
