class UiwError(Exception):
    """uiw 领域错误基类。"""

    def __init__(self, message: str, *, suggestion: str | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.suggestion = suggestion


class ValidationError(UiwError):
    """输入或前置条件校验失败。"""


class DependencyError(UiwError):
    """外部依赖不可用。"""


class ProcessExecutionError(UiwError):
    """外部进程执行失败。"""

    def __init__(
        self,
        message: str,
        *,
        command: list[str],
        exit_code: int,
        stdout: str = "",
        stderr: str = "",
        suggestion: str | None = None,
    ) -> None:
        super().__init__(message, suggestion=suggestion)
        self.command = command
        self.exit_code = exit_code
        self.stdout = stdout
        self.stderr = stderr
