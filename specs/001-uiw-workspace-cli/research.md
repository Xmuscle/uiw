# Phase 0 研究结论

## 决策 1：CLI 技术栈

**Decision**: 使用 Python 3.12 + Typer 构建命令行入口，配合 `pytest` 进行测试，使用 `uv` 作为安装与开发环境管理工具。  
**Rationale**: 用户已明确要求使用 Python 与 uv；Typer 适合具有大量子命令的 CLI，帮助文本清晰，扩展命令树成本低；`pytest` 适合同时覆盖单元、命令行与集成测试。  
**Alternatives considered**: `argparse` 依赖最少，但命令增多后可维护性较差；`click` 稳定但类型化体验不如 Typer。

## 决策 2：配置与运行态文件格式

**Decision**: 用户可编辑配置使用 YAML，运行态状态、审计记录与缓存使用 JSON。  
**Rationale**: 配置文件需要可读、可手改，YAML 更适合；而工作区登记、apply/clear 审计日志、临时状态更适合原子写入与程序解析，JSON 更稳定直接。  
**Alternatives considered**: 全部使用 YAML 会增加程序写入与格式兼容成本；全部使用 JSON 则降低人工维护体验。

## 决策 3：项目结构

**Decision**: 采用单项目 CLI 结构，源码放在 `src/uiw/`，按命令入口、领域服务、外部命令适配、存储模型分层。  
**Rationale**: 当前仓库为空白仓库，最适合从单体 CLI 起步；本产品核心是本地命令编排，不需要拆为多服务；按职责分层有利于把 git/svn 调用与业务规则解耦。  
**Alternatives considered**: 按命令平铺实现虽然更快，但后续 `apply`、`refresh`、`doctor` 等复杂行为会快速耦合。

## 决策 4：测试分层

**Decision**: 使用三层测试：单元测试、CLI 测试、集成测试。  
**Rationale**: 单元测试覆盖路径校验、名称校验、变更归集、回滚边界等纯逻辑；CLI 测试覆盖命令参数与输出；集成测试覆盖真实 git/svn 子进程交互、工作区创建、refresh/apply/clear 主流程。  
**Alternatives considered**: 仅做集成测试会导致定位问题慢；仅做单元测试则无法验证真实命令编排。

## 决策 5：受控 subprocess 策略

**Decision**: 所有 git/svn 命令通过统一进程执行器调用，使用白名单命令、显式工作目录、超时、结构化错误和 `shell=False`。  
**Rationale**: 该产品强依赖外部命令，统一执行入口能降低命令注入、路径污染、编码差异和错误处理不一致问题。  
**Alternatives considered**: 在各模块散落 `subprocess.run` 实现会放大维护与测试成本。

## 决策 6：apply 第一版策略

**Decision**: 第一版直接实现目录级链接 apply，在 Windows 下优先使用 junction，并以工作区下的最上层目录作为固定链接单位；无论这些顶层目录内是否存在改动，apply 都统一建立对应链接。`svn-main-clear` 则负责取消最近一次链接并恢复 apply 前原始内容。  
**Rationale**: 用户已明确要求 apply 就要用链接实现，并进一步明确链接粒度应固定为工作区下的最上层目录，而不是按变更集合裁剪。这样可降低规则复杂度，让用户更容易理解当前 `svn-main` 与工作区的映射关系。为降低误操作风险，第一版仍必须保留完整备份、事务日志和根目录边界校验。  
**Alternatives considered**: 复制式 apply 更容易落地，但不符合当前明确要求，也不能满足用户希望直接在链接状态下执行 SVN 命令的目标。

## 决策 7：日志与恢复边界

**Decision**: apply/clear 必须记录事务编号、时间、来源工作区、目标路径、链接模式、链接类型、被替换目录集合、每个目录的 source/target 映射、备份位置、执行结果；clear 只允许回滚最近一次 apply。  
**Rationale**: 链接式 apply 不仅要知道“改了什么”，还要知道“哪些目录被替换成链接、链接指向哪里、恢复时该还原什么”，这是保证“可审计、可恢复、可理解”的最小集合。  
**Alternatives considered**: 仅记录粗粒度操作摘要不足以支撑目录级恢复和问题定位。

## 决策 8：路径安全策略

**Decision**: 所有写入、删除、恢复操作都必须基于规范化绝对路径进行边界校验，并禁止越出 `svn-main` 根目录。  
**Rationale**: 产品核心风险集中在 apply/clear，尤其在 Windows 路径、盘符和目录替换场景下，路径逃逸必须作为硬性阻断条件。  
**Alternatives considered**: 依赖调用方自行保证路径正确不可接受，会引入误删与不可恢复风险。