# Phase 1 数据模型

## 1. 工作区主配置（WorkspaceConfig）

**用途**: 描述整个 `uiw` 工作区体系的根配置。  
**核心字段**:
- `svn_main`: 正式 SVN working copy 根路径
- `git_main`: 本地 Git 基线仓库路径
- `worktrees_root`: 工作区根目录
- `logs_root`: 审计日志根目录
- `backup_root`: 回灌备份根目录
- `patches_root`: 预留路径，当前版本不启用导出能力
- `config_root`: 配置目录
- `main_branch`: 本地主线分支名，默认 `main`
- `default_new_from`: 新工作区默认来源分支
- `refresh_mode`: 主线刷新策略
- `sync_commit_prefix`: 同步主线时的提交前缀
- `apply_backup_enabled`: 是否启用回灌前备份
- `apply_mode`: 当前版本固定为 `link`

**校验规则**:
- 三个主路径必须存在且互不相同
- 所有路径必须规范化为绝对路径
- `main_branch`、`default_new_from` 不能为空
- 当前版本不得启用 `export`

## 2. 工作区登记项（WorkspaceRecord）

**用途**: 记录单个任务工作区的元信息。  
**核心字段**:
- `name`: 工作区名称
- `branch`: 对应 Git 分支名
- `path`: 工作区目录
- `from_branch`: 创建来源分支
- `created_at`: 创建时间

**校验规则**:
- `name` 只能包含字母、数字、`.`、`_`、`-`
- `branch` 不能与已有工作区冲突
- `path` 不能与现有目录冲突
- `from_branch` 必须在基线仓库中存在

## 3. 基线状态（BaselineState）

**用途**: 表示 `git-main` 当前承接的主线状态。  
**核心字段**:
- `branch`: 当前主线分支
- `head`: 当前提交标识
- `last_synced_at`: 最近同步时间
- `dirty`: 是否存在未处理改动

**状态规则**:
- `dirty=true` 时禁止执行 `sync`
- 基线同步成功后应更新 `head` 与 `last_synced_at`

## 4. 刷新会话（RefreshSession）

**用途**: 表示一次将主线更新带入工作区的过程状态。  
**核心字段**:
- `workspace_name`: 目标工作区
- `started_at`: 开始时间
- `status`: `idle` / `in_progress` / `conflicted`
- `conflicts`: 冲突文件列表
- `base_head`: 刷新前工作区头部状态
- `main_head`: 本次引入的主线状态

**状态转换**:
- `idle -> in_progress`: 开始 refresh
- `in_progress -> idle`: refresh 成功
- `in_progress -> conflicted`: refresh 过程中发现冲突
- `conflicted -> idle`: refresh-continue 成功或 refresh-abort 完成

**校验规则**:
- 工作区 dirty 时不得进入 `in_progress`
- 存在未解决冲突时不得重新开始 refresh

## 5. 工作区差异摘要（WorkspaceDiffSummary）

**用途**: 表示某个工作区相对主线的差异概览。  
**核心字段**:
- `workspace_name`
- `ahead_commits`
- `behind_commits`
- `modified_files`
- `deleted_files`
- `untracked_files`
- `has_conflicts`

**说明**:
- 用于 `list`、`info`、`diff` 展示
- 不直接等同于 apply 日志的完整恢复依据

## 6. 回灌事务（ApplyTransaction）

**用途**: 记录一次从工作区回灌到 `svn-main` 的完整事务。  
**核心字段**:
- `id`: 事务编号
- `workspace_name`: 来源工作区
- `created_at`: 执行时间
- `mode`: 当前版本固定为 `link`
- `link_type`: 当前版本固定为 `junction`
- `source_root`: 工作区路径
- `target_root`: `svn-main` 路径
- `precheck_has_links`: apply 前 `svn-main` 是否已存在链接
- `linked_directories`: 本次被替换为链接的工作区顶层目录集合
- `entries`: 变更项列表
- `backup_dir`: 本次备份目录
- `status`: `success` / `failed`

## 7. 回灌变更项（ApplyEntry）

**用途**: 描述单个文件或目录在本次回灌中的变化。  
**核心字段**:
- `relative_path`: 相对 `svn-main` 的路径
- `change_type`: `add` / `modify` / `delete` / `replace`
- `source_exists`: 来源是否存在
- `target_exists_before`: 回灌前目标是否存在
- `backup_path`: 对应备份位置
- `linked_parent`: 该变更最终归属于哪个工作区顶层目录链接
- `source_path`: 链接来源目录
- `target_path`: `svn-main` 中被替换的目录

**校验规则**:
- `relative_path` 必须位于 `svn-main` 根目录内
- `delete` 与 `replace` 必须具备可恢复依据
- 每个变更项必须能映射到唯一的工作区顶层目录链接

## 8. 最近一次回滚事务（ClearTransaction）

**用途**: 记录一次 `svn-main-clear` 操作。  
**核心字段**:
- `id`: 回滚事务编号
- `apply_id`: 对应最近一次 apply 事务编号
- `created_at`: 执行时间
- `cleared_links`: 本次从 `svn-main` 取消的全部链接目录列表
- `restored_entries`: 恢复项列表
- `status`: `success` / `failed`

**业务规则**:
- 只能引用最近一次成功的 apply 事务
- clear 时必须取消 `svn-main` 下所有当前存在的 apply 链接，再恢复 apply 前原始内容
- 若缺失 apply 日志、链接映射或备份目录则必须失败

## 9. 诊断结果（DoctorCheck / DoctorReport）

**用途**: 表示一次 `doctor` 检查输出。  
**DoctorCheck 字段**:
- `name`: 检查项名称
- `status`: `pass` / `fail`
- `message`: 结果说明
- `suggestion`: 下一步建议

**DoctorReport 字段**:
- `checks`: 检查项列表
- `created_at`: 生成时间
- `overall_status`: `pass` / `fail`

**检查范围**:
- `git` 可用性
- `svn` 可用性
- 配置可读性
- `svn-main` 是否存在
- `git-main` 是否是有效 Git 仓库
- 主线分支是否存在
- 工作区登记路径是否存在