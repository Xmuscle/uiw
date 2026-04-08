# uiw 技术文档

## 1. 项目概览

`uiw` 是一个基于 Python 3.12、Typer、PyYAML 和 pytest 的本地 CLI 工具。

目标是在 SVN 仍为正式提交流程的前提下，用本地 Git 基线仓库和 Git worktree 提供多工作区编排能力。

安装入口由 `pyproject.toml` 定义：

- 包名：`uiworkspace`
- 控制台命令：`uiw`
- 入口函数：`uiw.cli.app:main`

源码目录：

- `src/uiw/`
- `tests/`

## 2. 架构分层

项目采用较直接的分层结构：

- `src/uiw/cli/`：命令行入口与命令注册
- `src/uiw/core/`：错误、输出、路径和校验等基础能力
- `src/uiw/models/`：配置、工作区、apply/refresh/doctor 等数据模型
- `src/uiw/storage/`：YAML / JSON 持久化
- `src/uiw/adapters/`：Git / SVN / subprocess 适配层
- `src/uiw/services/`：核心业务逻辑
- `tests/`：单元、契约、集成测试

这种结构的特点是：

- CLI 只负责接收参数和输出
- 业务逻辑集中在 service
- 外部进程统一通过 adapter 和 `ProcessRunner`
- 配置与登记文件通过 storage 统一读写

## 3. 入口与命令注册

根入口在 `src/uiw/cli/app.py`。

主要职责：

- 创建 `Typer` 应用
- 注册各命令模块
- 作为 `uiw` 和 `python -m uiw.cli` 的统一入口

模块运行入口在 `src/uiw/cli/__main__.py`。

当前命令包括：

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

每个命令模块的典型模式都是：

1. 调用 service
2. 捕获 `UiwError`
3. 通过 `exit_with_error()` 统一输出错误并退出
4. 通过 `success()` 输出中文成功信息

## 4. 基础设施层

### 4.1 统一错误模型

`src/uiw/core/errors.py` 提供统一错误类型：

- `UiwError`
- `ValidationError`
- `DependencyError`
- `ProcessExecutionError`

这样 CLI 层不需要关心底层细节，只处理统一异常。

### 4.2 统一输出

`src/uiw/core/output.py` 提供：

- `success()`
- `info()`
- `error()`
- `exit_with_error()`

输出统一使用中文前缀，例如：

- `成功：`
- `错误：`
- `建议：`

### 4.3 路径与校验

- `src/uiw/core/paths.py`：路径规范化与边界控制
- `src/uiw/core/validators.py`：名称与前置条件校验

其中工作区名称校验是整个工具的基础约束之一。

## 5. 外部命令执行设计

### 5.1 ProcessRunner

`src/uiw/adapters/process_runner.py` 是所有外部命令的统一执行入口。

关键约束：

- 显式 `cwd`
- `shell=False`
- 有超时
- 统一捕获 stdout / stderr
- 非零退出码可转换为 `ProcessExecutionError`

这满足了稳定性和安全性要求，避免各 service 自行直接调用 `subprocess.run`。

### 5.2 GitClient

`src/uiw/adapters/git_client.py` 对 Git 命令做了轻量语义封装。

当前已包含：

- `run()`
- `is_repo()`
- `is_dirty()`
- `merge()`
- `merge_continue()`
- `merge_abort()`
- `is_merge_in_progress()`
- `list_unmerged_files()`

其中 refresh 流程依赖这些方法来表达真实 Git merge 状态机，而不是直接散落在 service 中拼命令。

### 5.3 SvnClient

`src/uiw/adapters/svn_client.py` 负责封装 SVN 命令调用。

当前使用场景较集中：

- `init` 前检查依赖
- `sync` 时执行 `svn update`
- `doctor` 检查 SVN 可用性

## 6. 存储设计

### 6.1 ConfigStore

`src/uiw/storage/config_store.py` 负责 `workspace.yaml` 的读写。

配置模型在 `src/uiw/models/config.py`，核心字段包括：

- `svn_main`
- `git_main`
- `worktrees_root`
- `logs_root`
- `backup_root`
- `patches_root`
- `config_root`
- `main_branch`
- `default_new_from`
- `refresh_mode`
- `sync_commit_prefix`
- `apply_backup_enabled`
- `apply_mode`

### 6.2 WorkspaceStore

`src/uiw/storage/workspace_store.py` 负责 `workspaces.yaml` 的读写。

它持久化的是工作区登记信息，包括：

- 名称
- 分支
- 路径
- 来源分支
- 创建时间

### 6.3 AuditStore

`src/uiw/storage/audit_store.py` 负责把运行态审计信息写入 JSON 文件。

主要用于：

- apply 日志
- clear 日志

### 6.4 BackupStore

`src/uiw/storage/backup_store.py` 负责 apply 期间的备份目录和文件/目录备份。

当前 clear 恢复依赖其输出结构。

## 7. 核心业务流程

### 7.1 init

实现位于 `src/uiw/services/init_service.py`。

核心流程：

1. 校验路径合法且互不重复
2. 检查 `git` / `svn` 可用
3. 创建配置目录、日志目录、备份目录、patch 目录
4. 初始化 `git-main`
5. 自动补本地 Git identity
6. 写入 `workspace.yaml` 和 `workspaces.yaml`

说明：

- 配置根目录优先读 `UIW_CONFIG_ROOT`
- 默认回落到用户主目录下的 `.uiw`

### 7.2 sync

实现位于 `src/uiw/services/sync_service.py`。

核心流程：

1. 检查 `git-main` 是否干净
2. 在 `svn-main` 执行 `svn update`
3. 读取 `svn-main/.ignore`
4. 镜像复制 `svn-main -> git-main`
5. `git add -A`
6. 检查 staged 变化
7. 有变化则生成 baseline commit

特点：

- `.ignore` 是当前版本唯一生效的同步忽略来源
- 镜像同步会重建 `git-main` 工作树内容，但保留 `.git`

### 7.3 workspace 生命周期

实现位于 `src/uiw/services/workspace_service.py`。

#### 创建工作区

- 校验名称
- 校验 registry 不冲突
- 校验 branch 不冲突
- 调用 `git worktree add -b`
- 自动补充 worktree 的本地 Git identity
- 写入 registry

#### list / info / diff

- `list`：汇总状态、ahead/behind、路径
- `info`：读取 HEAD、最后提交、工作区状态
- `diff`：输出摘要信息

#### remove

- 默认要求工作区必须干净
- 删除 worktree
- 可选删除 branch
- 更新 registry

### 7.4 refresh

实现位于 `src/uiw/services/refresh_service.py`。

当前已从占位版升级为真实 Git merge 流程。

核心流程：

1. 读取目标工作区
2. 若当前已有 merge in progress，则拒绝新的 refresh
3. 若工作区 dirty，则拒绝
4. 执行 `git merge main`
5. 若成功，返回 success
6. 若失败但 merge in progress，则返回 conflicted 和冲突文件列表
7. 若失败且没有 merge in progress，则抛出 `ProcessExecutionError`

相关命令：

- `conflicts`：实时读取未解决冲突文件
- `refresh-continue`：要求无未解决冲突，然后执行 `git merge --continue`
- `refresh-abort`：执行 `git merge --abort`

这部分不再依赖 `.uiw-conflicts.json`。

### 7.5 apply

实现位于 `src/uiw/services/apply_service.py`。

当前版本已升级为真实混合链接实现。

核心规则：

- 处理工作区下顶层目录和顶层同级文件
- 忽略 `.git`
- 顶层目录目标是 `svn-main` 下同名目录
- 顶层文件目标是 `svn-main` 下同名文件
- 目录链接类型固定为 Windows junction
- 文件链接类型优先为 Windows symlink；若受系统权限限制则回退到 hardlink

核心流程：

1. 读取工作区记录
2. 检查 `svn-main` 当前是否已存在 apply 链接
3. 枚举工作区顶层条目
4. 为每个目标目录或文件准备备份路径
5. 若 `svn-main` 里目标已存在，则先备份再删除
6. 目录调用 `cmd /c mklink /J` 创建真实 junction
7. 文件先尝试调用 `cmd /c mklink` 创建真实 symlink；失败时回退到 `cmd /c mklink /H` 创建 hardlink
8. 写 apply 审计日志
9. 在 `svn-main` 写入：
   - `.uiw-links.json`
   - `.uiw-last-apply.json`

关键辅助逻辑：

- `enumerate_top_level_entries()`：枚举可 apply 的顶层条目集合
- `enumerate_top_level_directories()` / `enumerate_top_level_files()`：按目录与文件拆分
- `is_directory_link()` / `is_file_link()`：识别目录链接与文件链接
- `detect_apply_links()`：阻止重复 apply

### 7.6 svn-main-clear

实现位于 `src/uiw/services/clear_service.py`。

核心流程：

1. 检查 `.uiw-links.json` 是否存在
2. 读取 `.uiw-last-apply.json`
3. 按最近一次 apply 的 `entries` 遍历恢复
4. 对目标路径：
   - 若是目录链接，则 `rmdir`
   - 若是文件链接，则 `unlink`
   - 若是普通目录，则 `rmtree`
   - 若是普通文件，则 `unlink`
5. 若存在备份，则恢复目录或文件
6. 删除 manifest 和最近一次 apply 文件
7. 写 clear 审计日志

这个流程只支持最近一次 apply，不维护历史栈。

### 7.7 doctor

实现位于 `src/uiw/services/doctor_service.py`。

当前检查项包括：

- Git 可用性
- SVN 可用性
- 配置可读性
- `svn-main` 路径是否存在
- `git-main` 是否是有效 Git 仓库
- registry 中记录的工作区路径是否存在

输出模型位于 `src/uiw/models/doctor.py`。

## 8. 数据与审计文件

### 8.1 配置文件

- `workspace.yaml`
- `workspaces.yaml`

### 8.2 apply 运行态文件

位于 `svn-main`：

- `.uiw-links.json`
- `.uiw-last-apply.json`

用途：

- 描述当前 apply 链接状态
- 描述最近一次 apply 的恢复依据

### 8.3 日志与备份

默认位于配置根目录下：

- `logs/*.json`
- `logs/backups/<apply-id>/`

apply/clear 都会向 `logs/` 写审计 JSON。

## 9. 测试策略

测试分为三层：

### 9.1 单元测试

目录：`tests/unit/`

覆盖：

- 路径规范化和边界控制
- 输入校验
- apply/clear 的辅助逻辑

### 9.2 契约测试

目录：`tests/contract/`

覆盖：

- CLI 命令输出和错误契约
- 各命令对 service 的接线行为

### 9.3 集成测试

目录：`tests/integration/`

覆盖主闭环：

- `init -> sync`
- workspace 生命周期
- apply / clear 闭环
- refresh 冲突流程
- doctor 检查

最新增强后：

- refresh 集成测试已改为真实 Git merge 冲突流
- apply/clear 集成测试已改为验证真实目录链接与真实文件链接

## 10. 已知限制与实现取舍

### 10.1 apply 处理顶层条目

当前实现会处理工作区下的顶层目录和顶层同级文件，而不是按更深层级做最小粒度裁剪。

现状是：

- 规则直接
- 更符合当前代码和测试
- apply 粒度固定在工作区根下一层

### 10.2 仅支持最近一次 clear

`svn-main-clear` 当前只恢复最近一次 apply，不支持多步历史回滚。

### 10.3 Windows 优先

apply 当前依赖：

```bash
cmd /c mklink /J
cmd /c mklink
cmd /c mklink /H
```

因此真实目录/文件链接能力只在 Windows 路径上成立；文件会优先尝试 symlink，若系统不允许创建符号链接，则回退到 hardlink。

### 10.4 帮助文本编码

CLI 帮助文案在部分终端环境下可能显示乱码，属于终端编码展示问题，当前不影响功能与测试。

## 11. 开发与验证命令

安装：

```bash
uv tool install --force --refresh --no-cache .
uiw --help
```

开发态运行：

```bash
uv run python -m uiw.cli --help
```

全量测试：

```bash
uv run pytest
```

针对增强行为的测试：

```bash
uv run pytest tests/contract/test_refresh_contracts.py tests/integration/test_refresh_flow.py
uv run pytest tests/unit/test_apply_logic.py tests/unit/test_clear_logic.py tests/integration/test_apply_clear_flow.py
```

## 12. 后续可扩展点

如果继续演进，比较自然的方向包括：

- 为 `remove` 增加更明确的确认或强制模式
- 为 `apply` 增加 dry-run
- 扩大 `doctor` 的一致性检查范围
- 统一 `diff` 与 `apply` 的语义表达
- 处理顶层文件 apply 的规则
- 继续补强真实 SVN 集成测试
