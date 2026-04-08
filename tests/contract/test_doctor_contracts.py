from __future__ import annotations


def test_doctor_command_contract(runner, cli_app, monkeypatch):
    from uiw.cli.commands import doctor as doctor_command

    class StubDoctorService:
        def run(self) -> dict[str, object]:
            return {
                "overall_status": "pass",
                "checks": [
                    {"name": "git", "status": "pass", "message": "git 可用", "suggestion": ""},
                    {"name": "svn", "status": "pass", "message": "svn 可用", "suggestion": ""},
                ],
            }

    monkeypatch.setattr(doctor_command, "DoctorService", StubDoctorService)

    result = runner.invoke(cli_app, ["doctor"])

    assert result.exit_code == 0
    assert "git" in result.stdout
    assert "pass" in result.stdout
    assert "总体结果：pass" in result.stdout
