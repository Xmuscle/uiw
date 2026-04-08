# Tasks: UI Workspace CLI 多工作区编排

**Input**: `I:\uiw\uiw\specs\001-uiw-workspace-cli\`
**Prerequisites**: `plan.md`、`spec.md`

**Tests**: 需要。规格中明确要求单元测试、CLI/契约测试、集成测试。

**Organization**: 任务按用户故事分组，保证每个阶段都可独立实现、独立验证。

## Format: `[ID] [P?] [Story] Description`

- **[P]**: 可并行执行（不同文件、无未完成依赖）
- **[Story]**: 任务所属用户故事（如 `US1`、`US2`）
- 描述中包含明确文件路径，便于直接执行

## Phase 1: Setup（项目初始化）

**Purpose**: 建立 uv 可安装的 Python CLI 项目骨架。

- [X] T001 创建 `pyproject.toml`，声明 `uiworkspace` 包、Typer/PyYAML/pytest 依赖与 `uiw` 控制台入口
- [X] T002 创建项目骨架：`src/uiw/__init__.py`、`src/uiw/cli/__init__.py`、`src/uiw/cli/commands/__init__.py`、`tests/unit/`、`tests/contract/`、`tests/integration/`
- [X] T003 [P] 创建根命令入口 `src/uiw/cli/app.py` 与模块运行入口 `src/uiw/cli/__main__.py`
- [X] T004 [P] 在 `pyproject.toml` 与 `tests/conftest.py` 中配置 pytest 发现规则与共享测试夹具

---

## Phase 2: Foundational（阻塞性基础能力）

**Purpose**: 完成所有用户故事都会依赖的公共能力。

**⚠️ CRITICAL**: 这一阶段完成前，不开始任何用户故事实现。

- [X] T005 [P] 在 `src/uiw/core/errors.py` 中实现统一异常模型与错误分类
- [X] T006 [P] 在 `src/uiw/core/output.py` 中实现中文结果输出与错误输出辅助方法
- [X] T007 [P] 在 `src/uiw/core/paths.py` 中实现绝对路径规范化、边界校验与 Windows 路径处理
- [X] T008 [P] 在 `src/uiw/core/validators.py` 中实现工作区名称、路径互异性与前置条件校验
- [X] T009 [P] 在 `src/uiw/models/config.py` 与 `src/uiw/models/workspace.py` 中定义配置与工作区登记模型
- [X] T010 [P] 在 `src/uiw/models/refresh.py`、`src/uiw/models/apply.py`、`src/uiw/models/doctor.py` 中定义刷新、回灌、诊断模型
- [X] T011 在 `src/uiw/storage/config_store.py`、`src/uiw/storage/workspace_store.py`、`src/uiw/storage/audit_store.py`、`src/uiw/storage/backup_store.py` 中实现 YAML/JSON 持久化
- [X] T012 在 `src/uiw/adapters/process_runner.py` 中实现受控 subprocess 执行器（显式 cwd、超时、结构化错误、`shell=False`）
- [X] T013 在 `src/uiw/adapters/git_client.py` 与 `src/uiw/adapters/svn_client.py` 中封装 Git/SVN 调用
- [X] T014 在 `tests/unit/test_paths.py` 与 `tests/unit/test_validators.py` 中补齐路径安全与输入校验单元测试

**Checkpoint**: 公共模型、存储、路径安全、外部命令调用能力全部就绪。

---

## Phase 3: User Story 1 - 初始化并建立可用基线（Priority: P1） 🎯 MVP

**Goal**: 用户可以完成 `init` 与 `sync`，得到可用的 `svn-main` / `git-main` / `worktrees` 体系。

**Independent Test**: 在有效 SVN working copy 上执行 `uiw init <svn-main> <git-main> <worktrees>` 后，再执行 `uiw sync`，应能成功建立配置、更新 `svn-main`、同步到 `git-main`，并在脏基线时直接拒绝。

### Tests for User Story 1

- [X] T015 [P] [US1] 在 `tests/contract/test_init_sync_contracts.py` 中编写 `init` / `sync` CLI 契约测试
- [X] T016 [P] [US1] 在 `tests/integration/test_init_sync_flow.py` 中编写 `init -> sync` 主流程集成测试

### Implementation for User Story 1

- [X] T017 [US1] 在 `src/uiw/services/init_service.py` 中实现初始化流程、目录创建与配置落盘
- [X] T018 [US1] 在 `src/uiw/services/sync_service.py` 中实现 `svn update`、`.ignore` 读取、镜像同步与基线提交逻辑
- [X] T019 [US1] 在 `src/uiw/cli/commands/init.py` 中实现 `uiw init`
- [X] T020 [US1] 在 `src/uiw/cli/commands/sync.py` 与 `src/uiw/cli/app.py` 中实现 `uiw sync` 及命令注册

**Checkpoint**: `init` / `sync` 可单独交付并可验证。

---

## Phase 4: User Story 2 - 创建并管理独立任务工作区（Priority: P1）

**Goal**: 用户可以创建、查看、比较并删除独立工作区。

**Independent Test**: 在已完成初始化和同步的环境中创建两个工作区，执行 `uiw list`、`uiw info`、`uiw diff`、`uiw remove`，应能看到相互独立的状态，并在 dirty 工作区删除时被拒绝。

### Tests for User Story 2

- [X] T021 [P] [US2] 在 `tests/contract/test_workspace_contracts.py` 中编写 `new` / `list` / `info` / `diff` / `remove` 契约测试
- [X] T022 [P] [US2] 在 `tests/integration/test_workspace_lifecycle.py` 中编写工作区生命周期集成测试

### Implementation for User Story 2

- [X] T023 [US2] 在 `src/uiw/services/workspace_service.py` 中实现工作区创建、分支/目录冲突检测与登记写入
- [X] T024 [US2] 在 `src/uiw/services/workspace_service.py` 中实现 `list` / `info` / `diff` 所需的状态聚合与差异摘要
- [X] T025 [US2] 在 `src/uiw/cli/commands/workspace.py` 中实现 `uiw new`、`uiw list`、`uiw info`、`uiw diff`
- [X] T026 [US2] 在 `src/uiw/cli/commands/remove.py` 中实现带 dirty guard 与 `--keep-branch` 的 `uiw remove`

**Checkpoint**: 工作区管理能力可单独交付并可验证。

---

## Phase 5: User Story 4 - 回灌到 SVN 主线并可恢复（Priority: P1）

**Goal**: 用户可以把工作区按“最上层目录整体链接”方式回灌到 `svn-main`，并通过 `svn-main-clear` 撤销当前链接状态。

**Independent Test**: 在存在新增、修改、删除与未提交内容的工作区上执行 `uiw apply <name>`，应把该工作区下所有最上层目录切换为指向 worktree 的 junction；若 `svn-main` 已存在任何 apply 链接则必须拒绝。随后执行 `uiw svn-main-clear`，应取消 `svn-main` 下所有当前 apply 链接并恢复 apply 前内容。

### Tests for User Story 4

- [X] T027 [P] [US4] 在 `tests/contract/test_apply_clear_contracts.py` 中编写 `apply` / `svn-main-clear` CLI 契约测试
- [X] T028 [P] [US4] 在 `tests/unit/test_apply_logic.py` 与 `tests/unit/test_clear_logic.py` 中编写顶层目录选择、链接预检查与恢复依据单元测试
- [X] T029 [P] [US4] 在 `tests/integration/test_apply_clear_flow.py` 中编写 junction apply/clear 闭环集成测试

### Implementation for User Story 4

- [X] T030 [US4] 在 `src/uiw/services/apply_service.py` 中实现工作区最上层目录枚举与 `svn-main` 当前链接状态预检查
- [X] T031 [US4] 在 `src/uiw/services/apply_service.py` 中实现基于 junction 的目录级链接切换、备份采集与 apply 审计日志写入
- [X] T032 [US4] 在 `src/uiw/services/clear_service.py` 中实现移除 `svn-main` 下所有当前 apply 链接并恢复原始内容的 clear 事务
- [X] T033 [US4] 在 `src/uiw/cli/commands/apply.py` 与 `src/uiw/cli/app.py` 中实现 `uiw apply`、`uiw svn-main-clear` 及命令注册

**Checkpoint**: apply/clear 闭环可单独交付并可验证。

---

## Phase 6: User Story 3 - 将主线更新带入任务工作区（Priority: P2）

**Goal**: 用户可以将主线刷新到工作区，并在冲突时继续或放弃。

**Independent Test**: 在已有任务工作区的前提下执行 `uiw refresh <name>`，无冲突时应成功刷新；有冲突时应可通过 `uiw conflicts` 查看冲突，再执行 `uiw refresh-continue` 或 `uiw refresh-abort` 收敛到可理解状态。

### Tests for User Story 3

- [X] T034 [P] [US3] 在 `tests/contract/test_refresh_contracts.py` 中编写 `refresh` / `conflicts` / `refresh-continue` / `refresh-abort` 契约测试
- [X] T035 [P] [US3] 在 `tests/integration/test_refresh_flow.py` 中编写刷新冲突流转集成测试

### Implementation for User Story 3

- [X] T036 [US3] 在 `src/uiw/services/refresh_service.py` 中实现刷新会话状态机、dirty guard 与冲突跟踪
- [X] T037 [US3] 在 `src/uiw/cli/commands/refresh.py` 与 `src/uiw/cli/app.py` 中实现刷新命令族及注册

**Checkpoint**: refresh 冲突处理能力可单独交付并可验证。

---

## Phase 7: User Story 5 - 诊断环境与配置问题（Priority: P3）

**Goal**: 用户可以检查依赖、配置、路径与工作区登记的可用性。

**Independent Test**: 在环境正常与异常两种场景执行 `uiw doctor`，应分别输出通过项和失败项，并附明确建议动作。

### Tests for User Story 5

- [X] T038 [P] [US5] 在 `tests/contract/test_doctor_contracts.py` 中编写 `doctor` CLI 契约测试
- [X] T039 [P] [US5] 在 `tests/integration/test_doctor_flow.py` 中编写诊断场景集成测试

### Implementation for User Story 5

- [X] T040 [US5] 在 `src/uiw/services/doctor_service.py` 中实现依赖、配置、路径、主线仓库与登记检查
- [X] T041 [US5] 在 `src/uiw/cli/commands/doctor.py` 与 `src/uiw/cli/app.py` 中实现 `uiw doctor` 及命令注册

**Checkpoint**: doctor 能单独交付并可验证。

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: 完成跨故事的收尾、文档与最终验证。

- [X] T042 [P] 更新 `README.md`，补充 uv 安装方式、命令总览与不支持 `export` 的说明
- [X] T043 [P] 在 `src/uiw/core/output.py` 与 `src/uiw/cli/app.py` 中统一中文帮助文案、成功输出与错误提示风格
- [X] T044 在 `pyproject.toml` 与 `specs/001-uiw-workspace-cli/quickstart.md` 上验证 uv 安装入口与快速上手命令一致性
- [X] T045 [P] 运行并修复 `tests/unit/`、`tests/contract/`、`tests/integration/` 的全量 pytest 验证

---

## Dependencies & Execution Order

### Phase Dependencies

- **Phase 1: Setup** → 可立即开始
- **Phase 2: Foundational** → 依赖 Phase 1 完成；阻塞全部用户故事
- **Phase 3: US1** → 依赖 Phase 2；建立后续功能运行所需的初始化与基线能力
- **Phase 4: US2** → 依赖 US1；工作区创建依赖已初始化且已同步的基线
- **Phase 5: US4** → 依赖 US1 + US2；apply/clear 需要已存在的工作区与配置
- **Phase 6: US3** → 依赖 US1 + US2；refresh 需要已存在的工作区与主线基线
- **Phase 7: US5** → 依赖 Phase 2；可独立实现，但放在低优先级阶段交付
- **Phase 8: Polish** → 依赖目标范围内的用户故事完成

### User Story Dependencies

- **US1（P1）**: 无其他用户故事依赖，是首个可交付 MVP
- **US2（P1）**: 依赖 US1 提供可用配置与基线
- **US4（P1）**: 依赖 US1 + US2 提供工作区、配置与审计存储能力
- **US3（P2）**: 依赖 US1 + US2 提供主线与工作区环境
- **US5（P3）**: 仅依赖公共基础能力，但按优先级最后交付

### Within Each User Story

- 先写测试任务，再做实现任务
- 先完成服务层，再完成 CLI 命令接线
- 每个故事完成后立即按其独立测试标准验证

### Parallel Opportunities

- Phase 1 中 `T003`、`T004` 可并行
- Phase 2 中 `T005` ~ `T010` 可并行；`T011` 之后串行接 `T012`、`T013`
- US1 中 `T015`、`T016` 可并行
- US2 中 `T021`、`T022` 可并行
- US4 中 `T027`、`T028`、`T029` 可并行
- US3 中 `T034`、`T035` 可并行
- US5 中 `T038`、`T039` 可并行
- Polish 中 `T042`、`T043`、`T045` 可并行

---

## Parallel Example: User Story 4

```bash
# 并行编写 apply/clear 测试
Task: "在 tests/contract/test_apply_clear_contracts.py 中编写 apply / svn-main-clear CLI 契约测试"
Task: "在 tests/unit/test_apply_logic.py 与 tests/unit/test_clear_logic.py 中编写顶层目录选择、链接预检查与恢复依据单元测试"
Task: "在 tests/integration/test_apply_clear_flow.py 中编写 junction apply/clear 闭环集成测试"
```

## Parallel Example: Foundational Phase

```bash
# 并行完成公共能力文件
Task: "在 src/uiw/core/errors.py 中实现统一异常模型与错误分类"
Task: "在 src/uiw/core/output.py 中实现中文结果输出与错误输出辅助方法"
Task: "在 src/uiw/core/paths.py 中实现绝对路径规范化、边界校验与 Windows 路径处理"
Task: "在 src/uiw/core/validators.py 中实现工作区名称、路径互异性与前置条件校验"
```

---

## Implementation Strategy

### MVP First

1. 完成 Phase 1: Setup
2. 完成 Phase 2: Foundational
3. 完成 Phase 3: US1
4. **停止并验证** `init` / `sync` 是否可独立运行

### Closed Loop Increment

如果目标是尽快达到 PRD 主闭环，建议在 MVP 验证后按以下顺序继续：

1. US2：先拿到稳定的工作区管理能力
2. US4：补齐 apply / svn-main-clear 闭环
3. US3：补齐主线刷新冲突流
4. US5：最后补齐自诊断能力

### Parallel Team Strategy

多开发者协作时：

1. 一起完成 Phase 1 + Phase 2
2. 之后按依赖拆分：
   - 开发者 A：US1 / US2
   - 开发者 B：US4
   - 开发者 C：US3 / US5
3. 在每个故事 checkpoint 合流验证

---

## Notes

- 所有核心输出与错误提示保持中文
- `apply` 必须始终采用目录级链接实现，不实现复制式回灌
- 顶层目录链接规则固定为“工作区下最上层目录全部纳入”，不按改动裁剪
- `apply` 前必须检查 `svn-main` 是否已有任何当前 apply 链接；有则直接失败
- `svn-main-clear` 必须清除 `svn-main` 下所有当前 apply 链接并恢复 apply 前内容
- 当前版本明确不实现 `export`
