# Implementation Plan: UI Workspace CLI 多工作区编排

**Branch**: `001-uiw-workspace-cli` | **Date**: 2026-04-07 | **Spec**: `I:\uiw\uiw\specs\001-uiw-workspace-cli\spec.md`
**Input**: Feature specification from `/specs/001-uiw-workspace-cli/spec.md`

## Summary

实现一个面向 SVN 团队的本地多工作区 CLI，使用 Python 构建并通过 uv 安装，覆盖初始化、主线同步、工作区创建与管理、主线刷新、冲突处理、差异查看、回灌、最近一次回滚、删除与环境诊断等主流程。第一版直接实现目录级链接 apply/clear 闭环，在 Windows 下优先使用 junction，并确保操作可恢复、可审计、受路径边界保护。

## Technical Context

**Language/Version**: Python 3.12  
**Primary Dependencies**: Typer、PyYAML、pytest  
**Storage**: 本地 YAML 配置文件 + JSON 运行态与审计文件  
**Testing**: pytest（单元测试、CLI 测试、集成测试）  
**Target Platform**: Windows 优先，本地命令行环境  
**Project Type**: CLI 工具  
**Performance Goals**: 对常规本地仓库操作保持可理解、可接受的交互响应；主要命令在普通中型仓库下应在用户可接受时间内完成  
**Constraints**: 必须通过受控 subprocess 调用 git/svn；apply/clear 必须可恢复、可审计、受根目录边界保护；核心输出使用中文；当前版本不实现 export；apply 必须直接使用目录级链接实现，Windows 下优先使用 junction；若 `svn-main` 下已存在任何 apply 链接则必须拒绝新的 apply  
**Scale/Scope**: 单机本地使用场景，支持多个并行工作区，覆盖 init/sync/new/list/info/refresh/refresh-continue/refresh-abort/conflicts/diff/apply/svn-main-clear/remove/doctor

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

当前 `.specify/memory/constitution.md` 仍为未定制模板，未提供可执行的项目宪章条款，因此本次按显式规格与仓库约束进行检查。

### 初始检查

- **规格一致性**: 通过。计划仅覆盖 spec 中定义的命令范围，并明确排除 export。
- **最小实现原则**: 通过。采用单项目 CLI 结构，不引入额外服务、远端组件或 GUI。
- **安全边界**: 通过。计划将路径边界校验、apply/clear 审计与恢复机制列为硬约束。
- **可验证性**: 通过。计划包含单元、CLI 与集成测试三层验证。
- **实现风险控制**: 通过。第一版直接采用目录级链接 apply，但要求 apply 前先检测 `svn-main` 当前是否已有链接；若有则直接报告。clear 则负责清空 `svn-main` 下所有 apply 链接并恢复原始内容。

### Phase 1 后复核

- **设计是否偏离 spec**: 否。
- **是否引入无必要复杂度**: 否。
- **是否保留关键恢复与审计要求**: 是。
- **是否保持后续目录链接演进空间**: 是。

## Project Structure

### Documentation (this feature)

```text
specs/001-uiw-workspace-cli/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── cli-commands.md
└── tasks.md
```

### Source Code (repository root)

```text
src/
└── uiw/
    ├── cli/
    │   ├── app.py
    │   └── commands/
    │       ├── init.py
    │       ├── sync.py
    │       ├── workspace.py
    │       ├── refresh.py
    │       ├── apply.py
    │       ├── remove.py
    │       └── doctor.py
    ├── core/
    │   ├── paths.py
    │   ├── errors.py
    │   ├── output.py
    │   └── validators.py
    ├── models/
    │   ├── config.py
    │   ├── workspace.py
    │   ├── refresh.py
    │   ├── apply.py
    │   └── doctor.py
    ├── services/
    │   ├── init_service.py
    │   ├── sync_service.py
    │   ├── workspace_service.py
    │   ├── refresh_service.py
    │   ├── apply_service.py
    │   ├── clear_service.py
    │   └── doctor_service.py
    ├── storage/
    │   ├── config_store.py
    │   ├── workspace_store.py
    │   ├── audit_store.py
    │   └── backup_store.py
    └── adapters/
        ├── process_runner.py
        ├── git_client.py
        └── svn_client.py

tests/
├── unit/
│   ├── test_validators.py
│   ├── test_paths.py
│   ├── test_apply_logic.py
│   └── test_clear_logic.py
├── contract/
│   └── test_cli_contracts.py
└── integration/
    ├── test_init_sync_flow.py
    ├── test_workspace_lifecycle.py
    ├── test_refresh_flow.py
    └── test_apply_clear_flow.py
```

**Structure Decision**: 采用单项目 CLI 结构。仓库当前为空白仓库，最适合从 `src/uiw` + `tests` 启动；命令入口、领域服务、外部进程适配和持久化分层，可直接支撑后续目录链接 apply 的演进。

## Phase 0: Research Output

已完成，见 `I:\uiw\uiw\specs\001-uiw-workspace-cli\research.md`。

核心结论：
- 使用 Python 3.12 + Typer + pytest + uv
- 配置用 YAML，运行态和审计用 JSON
- 第一版 apply 直接采用目录级链接策略，Windows 下优先使用 junction
- 所有 git/svn 调用走统一受控 subprocess
- 路径边界校验为强制门禁

## Phase 1: Design Output

### 1. 数据模型

见 `I:\uiw\uiw\specs\001-uiw-workspace-cli\data-model.md`。

### 2. 接口契约

见 `I:\uiw\uiw\specs\001-uiw-workspace-cli\contracts\cli-commands.md`。

### 3. 快速上手

见 `I:\uiw\uiw\specs\001-uiw-workspace-cli\quickstart.md`。

## Phase 2: Implementation Planning

### 实施切分

1. **项目骨架与打包**
   - 建立 `pyproject.toml`
   - 配置 uv 安装入口 `uiw`
   - 建立 `src/uiw` 与 `tests` 目录结构

2. **基础能力层**
   - 错误模型、中文输出、路径规范化与边界校验
   - 统一 subprocess 执行器
   - Git/SVN 适配层

3. **配置与存储层**
   - 主配置读写
   - 工作区登记读写
   - apply/clear 审计日志读写
   - 备份目录管理

4. **工作区基础命令**
   - `init`
   - `sync`
   - `new`
   - `list`
   - `info`
   - `diff`
   - `remove`
   - `doctor`

5. **主线刷新流程**
   - `refresh`
   - `conflicts`
   - `refresh-continue`
   - `refresh-abort`

6. **回灌与回滚闭环**
   - 工作区顶层目录枚举与链接目标解析
   - apply 前的 `svn-main` 链接状态检测
   - 基于 junction 的目录级链接 apply
   - `svn-main-clear`（取消 `svn-main` 下所有 apply 链接 + 恢复原始内容）
   - 审计、备份与恢复校验

7. **测试与验收**
   - 单元测试覆盖校验与路径安全
   - CLI 测试覆盖命令契约
   - 集成测试覆盖主流程闭环

### 风险控制点

- apply/clear 必须先完成路径边界、工作区顶层目录识别、`svn-main` 链接状态检测与恢复机制，再接入真实链接切换。
- refresh 必须把“dirty 阻断”和“冲突待处理状态”作为先决条件。
- `doctor` 与错误输出必须为用户提供下一步建议，避免黑盒失败。
- 目录级链接 apply 必须以 junction 为优先实现，并确保当 `svn-main` 下已有任何 apply 链接时拒绝新的 apply；clear 必须执行“取消 svn-main 下所有当前 apply 链接 + 恢复原始内容”。

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| 无 | N/A | N/A |