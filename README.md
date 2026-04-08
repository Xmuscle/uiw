# uiw

面向 SVN 团队的本地多工作区命令行工具。

## 安装

```bash
uv tool uninstall uiworkspace
uv tool install --force --refresh --no-cache .
uiw --help
```

开发态运行：

```bash
uv run python -m uiw.cli --help
```

## 当前支持的命令

- `init`
- `sync`
- `new`
- `list`
- `info`
- `diff`
- `refresh`
- `conflicts`
- `refresh-continue`
- `refresh-abort`
- `apply`
- `svn-main-clear`
- `remove`
- `doctor`

## 当前不支持

- `export`

## 测试

```bash
uv run pytest
```
