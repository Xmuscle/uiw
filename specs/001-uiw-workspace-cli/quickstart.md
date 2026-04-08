# Quickstart

## 目标

在本地使用 `uv` 安装并验证 `uiw`，完成最小闭环：初始化、同步主线、创建工作区、查看状态、刷新、回灌、回滚、删除、诊断。

## 前置条件

- 已安装 `uv`
- 本机可执行 `git` 与 `svn`
- 已有一个可用的 `svn-main` 工作副本目录
- 使用 Windows 环境进行验证

## 安装与帮助

```bash
uv tool uninstall uiworkspace
uv tool install --force --refresh --no-cache .
uiw --help
```

开发态验证：

```bash
uv run python -m uiw.cli --help
```

## 初始化

```bash
uiw init <svn-main> <git-main> <worktrees>
```

预期结果：
- 创建配置目录与工作区登记文件
- 初始化或接管本地 `git-main`
- 建立日志、备份和工作区根目录

## 同步主线

```bash
uiw sync
```

预期结果：
- 先更新 `svn-main`
- 再把主线内容同步到 `git-main`
- 如基线有变化，记录新的基线状态

## 创建工作区

```bash
uiw new feature-a
uiw new bugfix-b
```

预期结果：
- 在 `worktrees` 下生成独立目录
- 为每个工作区建立唯一分支
- 工作区被写入登记文件

## 查看状态

```bash
uiw list
uiw info feature-a
uiw diff feature-a
uiw conflicts feature-a
```

预期结果：
- 可查看工作区列表、详情、差异概览与冲突信息

## 刷新主线到工作区

```bash
uiw refresh feature-a
```

如发生冲突：

```bash
uiw conflicts feature-a
uiw refresh-continue feature-a
# 或
uiw refresh-abort feature-a
```

## 回灌到 svn-main

```bash
uiw apply feature-a
```

执行前要求：
- `svn-main` 下不能已有任何当前 apply 链接；如已存在，需先执行 `uiw svn-main-clear`

预期结果：
- `svn-main` 中相关目标被切换为指向该工作区的目录级链接
- 链接目录固定为该工作区下的最上层目录，无论这些目录内是否存在改动
- 生成 apply 审计记录与备份目录

用户随后可手动执行：

```bash
svn status
svn diff
svn commit
```

## 撤销最近一次回灌

```bash
uiw svn-main-clear
```

预期结果：
- 取消 `svn-main` 下所有当前存在的 apply 链接
- 恢复 apply 前原始内容
- 生成 clear 审计记录

## 删除工作区

```bash
uiw remove feature-a
uiw remove bugfix-b --keep-branch
```

预期结果：
- 默认拒绝删除 dirty 工作区
- 可选择保留关联分支

## 环境诊断

```bash
uiw doctor
```

预期结果：
- 输出依赖、配置、路径、基线仓库和登记路径的检查结果

## 测试

```bash
uv run --with pytest pytest
```