# uiw 用户文档

## 1. 工具定位

`uiw` 是一个面向仍以 SVN 为正式提交流程的团队的本地命令行工具。

它通过一套本地目录编排，把以下三部分串起来：

- `svn-main`：正式 SVN working copy
- `git-main`：本地 Git 基线仓库
- `worktrees/`：多个独立任务工作区

目标是让你继续走 `svn commit` 流程，同时获得类似 Git worktree 的多任务并行开发体验。

## 2. 适用场景

适合以下场景：

- 同时处理多个需求或 bugfix
- 需要频繁切换任务，但不想污染同一份目录
- 需要把某个任务工作区的内容回灌到 `svn-main`
- 需要先回灌、后检查，再决定是否提交 SVN

当前版本不支持：

- `export`
- GUI
- 自动解决冲突
- 多次 apply 的历史栈式回滚

## 3. 安装

要求：

- 已安装 `uv`
- 已安装 `git`
- 已安装 `svn`
- 推荐在 Windows 环境使用，尤其是 `apply` 依赖 Windows junction

安装命令：

```bash
uv tool uninstall uiworkspace
uv tool install --force --refresh --no-cache .
uiw --help
```

开发态运行：

```bash
uv run python -m uiw.cli --help
```

运行测试：

```bash
uv run pytest
```

## 4. 核心概念

### 4.1 svn-main

正式 SVN working copy，是你最终执行：

```bash
svn status
svn diff
svn commit
```

的目录。

### 4.2 git-main

本地 Git 基线仓库，用来承接 `svn-main` 同步后的状态。

### 4.3 worktrees

每个任务一个独立目录。`uiw new <name>` 会基于 `git-main` 创建 branch 和 worktree。

### 4.4 apply

`uiw apply <name>` 会把某个工作区下的顶层条目整体切换到 `svn-main`。

当前实现为真实链接：

- 顶层目录会被纳入 apply
- 顶层目录同级文件也会被纳入 apply
- 目录使用 Windows junction
- 文件优先使用 Windows symlink，失败时回退到 hardlink
- apply 前若发现 `svn-main` 下已有当前 apply 链接，会直接拒绝

### 4.5 svn-main-clear

`uiw svn-main-clear` 会清除最近一次 apply 建立的目录链接，并恢复 apply 前备份的原始内容。

## 5. 初始化

首次使用先执行：

```bash
uiw init <svn-main> <git-main> <worktrees>
```

示例：

```bash
uiw init D:/project/svn-main D:/project/git-main D:/project/worktrees
```

行为：

- 校验 `svn` / `git` 是否可用
- 校验三个路径合法且互不重复
- 初始化 `git-main`
- 创建配置目录、日志目录、备份目录、patch 目录
- 写入配置文件和工作区登记文件

成功后会输出：

- 配置目录
- `git-main` 路径
- 工作区根目录

## 6. 同步主线

执行：

```bash
uiw sync
```

行为：

- 在 `svn-main` 执行 `svn update`
- 读取 `svn-main/.ignore`
- 将内容镜像同步到 `git-main`
- 若基线有变化则生成新的 Git commit

限制：

- 若 `git-main` 有未处理改动，会拒绝执行

## 7. 创建和管理工作区

### 7.1 创建工作区

```bash
uiw new <workspace-name>
```

示例：

```bash
uiw new feature-login
```

要求：

- 名称只能包含字母、数字、`.`、`_`、`-`
- 同名工作区不能已存在
- 对应 branch 不能冲突
- 目标目录不能已存在

### 7.2 查看全部工作区

```bash
uiw list
```

输出包含：

- 名称
- 分支
- 状态
- ahead/behind
- 路径

### 7.3 查看单个工作区详情

```bash
uiw info <workspace-name>
```

输出包含：

- 名称
- 分支
- 路径
- 创建时间
- 当前提交
- 最近提交
- 未提交变化
- ahead/behind

### 7.4 查看差异概览

```bash
uiw diff <workspace-name>
```

当前输出偏向摘要：

- 工作区名称
- ahead
- behind
- modified_files

它不是 apply 计划的完整表达，只是一个快速概览。

### 7.5 删除工作区

```bash
uiw remove <workspace-name>
uiw remove <workspace-name> --keep-branch
```

默认行为：

- 若工作区有未提交改动，会拒绝删除
- 默认会删除 worktree 和 branch
- 加 `--keep-branch` 时保留 branch

## 8. 主线刷新

### 8.1 刷新 main 到工作区

```bash
uiw refresh <workspace-name>
```

当前实现基于真实 Git merge。

行为：

- 若工作区有未提交改动，拒绝刷新
- 若当前已有未完成 merge，会拒绝再次刷新
- 无冲突时直接成功
- 有冲突时进入待处理状态

### 8.2 查看冲突

```bash
uiw conflicts <workspace-name>
```

若存在 merge 冲突，会输出未解决文件列表。

### 8.3 继续刷新

```bash
uiw refresh-continue <workspace-name>
```

要求：

- 当前必须处于 merge in progress
- 所有冲突必须已经手工解决并 `git add`

### 8.4 放弃刷新

```bash
uiw refresh-abort <workspace-name>
```

行为：

- 仅在当前存在未完成 merge 时可执行
- 会调用真实 `git merge --abort`

## 9. 回灌到 svn-main

执行：

```bash
uiw apply <workspace-name>
```

行为：

- 枚举工作区下所有顶层条目（忽略 `.git`）
- 对 `svn-main` 中同名目标做备份
- 删除原目录或原文件
- 顶层目录创建指向工作区目录的 Windows junction
- 顶层文件优先创建指向工作区文件的 Windows symlink；若系统权限不允许，则回退为 hardlink
- 写入 apply 审计日志
- 在 `svn-main` 下写入：
  - `.uiw-links.json`
  - `.uiw-last-apply.json`

成功后你可以直接在 `svn-main` 下继续：

```bash
svn status
svn diff
svn commit
```

限制：

- `svn-main` 下如果已经存在 apply 链接，会直接拒绝
- 当前实现要求在 Windows 环境下执行
- apply 不做交互确认
- 顶层目录和顶层同级文件都会被纳入 apply
- 文件链接优先尝试 symlink；若系统不允许创建 symlink，会回退到 hardlink

## 10. 清理 svn-main 链接状态

执行：

```bash
uiw svn-main-clear
```

行为：

- 读取最近一次 apply 记录
- 删除 `svn-main` 下当前链接目录
- 从备份恢复 apply 前原始内容
- 写 clear 审计日志

限制：

- 只支持清理最近一次 apply
- 如果缺少最近一次 apply 日志，会直接失败
- 不执行通用 `svn revert` 或 `svn cleanup`

## 11. 环境检查

执行：

```bash
uiw doctor
```

检查项包括：

- `git` 是否可用
- `svn` 是否可用
- 配置是否存在且可读
- `svn-main` 路径是否存在
- `git-main` 是否是有效 Git 仓库
- registry 中记录的工作区路径是否存在

## 12. 推荐日常流程

### 场景一：开始新任务

```bash
uiw sync
uiw new feature-a
uiw info feature-a
```

然后进入 `worktrees/feature-a` 开发。

### 场景二：主线有更新

```bash
uiw sync
uiw refresh feature-a
uiw conflicts feature-a
```

如果有冲突：

1. 手工解决冲突
2. `git add` 已解决文件
3. 执行：

```bash
uiw refresh-continue feature-a
```

如果不想继续：

```bash
uiw refresh-abort feature-a
```

### 场景三：把工作区回灌到 svn-main

```bash
uiw apply feature-a
```

随后到 `svn-main` 中检查：

```bash
svn status
svn diff
```

确认无误后再执行：

```bash
svn commit
```

如果这次 apply 不想保留：

```bash
uiw svn-main-clear
```

## 13. 常见错误与处理建议

### 13.1 git-main 存在未处理改动

说明：执行 `sync` 前，`git-main` 不是干净状态。

处理：先清理 `git-main` 中未提交内容，再重试。

### 13.2 工作区存在未提交改动，无法刷新

说明：执行 `refresh` 前，当前工作区有未提交内容。

处理：先提交、暂存或清理改动，再执行 `uiw refresh`。

### 13.3 当前仍有未解决冲突

说明：执行 `refresh-continue` 时仍存在未解决 merge 冲突。

处理：先手工解决冲突，并 `git add` 后再继续。

### 13.4 svn-main 下已存在 apply 链接

说明：`svn-main` 仍处于上一次 apply 的链接状态。

处理：先执行：

```bash
uiw svn-main-clear
```

### 13.5 当前没有可清理的 apply 链接

说明：当前 `svn-main` 不在 apply 链接状态。

处理：确认是否真的执行过 `apply`，或检查是否已被人工清理。

## 14. 文件位置说明

默认配置根目录来自：

- 环境变量 `UIW_CONFIG_ROOT`，如果已设置
- 否则使用用户主目录下的 `.uiw`

典型文件：

- `workspace.yaml`：主配置
- `workspaces.yaml`：工作区登记
- `logs/*.json`：审计日志
- `logs/backups/`：apply 备份目录
- `patches/`：补丁目录（当前版本未实现 export）

## 15. 当前版本限制

- 不支持 `export`
- 不支持 `remove --force`
- 不支持 apply dry-run
- 不支持多步 apply 历史栈回滚
- `apply` 只链接顶层目录，不链接顶层文件
- `apply` 依赖 Windows junction
- 帮助文本在部分终端中可能出现中文乱码，但不影响命令执行
