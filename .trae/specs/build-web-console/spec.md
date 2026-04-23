# 构建 LightRAG Web 控制台 Spec

## Why
当前项目是以 Python SDK 和示例脚本为主的 LightRAG Lite 核心库，缺少可供非开发者直接操作的前端界面，导致文档导入、查询调试、知识图谱管理和参数配置主要依赖代码与环境变量。需要新增一个与现有架构匹配的独立 Web 控制台，在不破坏既有功能的前提下，将核心能力以可视化方式完整暴露出来。

## What Changes
- 新增独立的 React + Vite 前端应用，提供多页面或多分栏的 LightRAG Web 控制台
- 新增最小必要的后端接口层，用于封装现有 LightRAG Python 能力供前端调用
- 提供系统配置中心，覆盖主要参数与高级参数分组配置，并支持保存、加载、校验与应用
- 提供文档导入、处理状态查看、文档列表与删除能力
- 提供多模式查询界面，支持基础问答、流式输出、上下文查看、提示词查看与引用展示
- 提供知识图谱管理界面，支持实体/关系查看、创建、编辑、删除、合并与图谱可视化
- 提供工作区与存储状态管理界面，支持查看当前工作区、切换工作区、初始化状态与基础统计
- 提供重排序与查询高级选项界面，保证前端可操作项目已有高级能力
- 保持现有 Python SDK、示例脚本与已有存储逻辑兼容，不替换原有调用方式
- **BREAKING** 无

## Impact
- Affected specs: 前端控制台、接口适配层、参数配置管理、知识图谱可视化、文档管理、查询工作台、工作区管理
- Affected code: README 中的使用说明、Python 服务入口、新增前端工程目录、LightRAG 调用封装层、配置读写与参数校验逻辑

## ADDED Requirements
### Requirement: 提供独立 Web 控制台
系统 SHALL 提供一个基于浏览器访问的独立 Web 控制台，使用户无需直接编写 Python 代码即可操作 LightRAG Lite 的核心功能。

#### Scenario: 成功打开控制台首页
- **WHEN** 用户启动 Web 控制台并访问首页
- **THEN** 系统显示可导航的主界面
- **AND** 用户可以进入查询、文档、知识图谱、配置和工作区等核心模块

### Requirement: 提供配置中心
系统 SHALL 提供参数配置中心，允许用户通过表单界面完成主要参数与高级参数的查看、编辑、校验、保存和应用。

#### Scenario: 修改并保存配置
- **WHEN** 用户在配置中心修改 LLM、Embedding、查询、分块或性能参数并提交
- **THEN** 系统校验字段类型、必填项与枚举值
- **AND** 系统将有效配置保存到后端配置存储
- **AND** 后续操作使用更新后的配置初始化或调用 LightRAG

#### Scenario: 查看高级参数分组
- **WHEN** 用户打开配置中心
- **THEN** 系统按功能分组展示主要参数与高级参数
- **AND** 至少包含 LLM、Embedding、Tokenizer、存储、查询、文档切分、实体提取、摘要、性能、重排序、Source ID、日志与缓存分组

### Requirement: 提供文档管理与索引能力
系统 SHALL 提供文档导入、处理状态查看、文档列表浏览和删除能力，并对接现有文档索引流程。

#### Scenario: 导入并索引文档
- **WHEN** 用户在文档管理界面提交文本内容或文件导入请求
- **THEN** 系统调用现有文档插入/索引流程执行处理
- **AND** 前端可以看到任务状态、track_id 或处理反馈

#### Scenario: 查看与删除文档
- **WHEN** 用户浏览文档列表并删除某个文档
- **THEN** 系统展示文档状态、标识和必要元信息
- **AND** 删除操作调用现有删除能力
- **AND** 删除结果在界面中反馈给用户

### Requirement: 提供多模式查询工作台
系统 SHALL 提供统一的查询工作台，支持项目现有查询模式和常用高级选项。

#### Scenario: 执行查询
- **WHEN** 用户输入问题并选择 local、global、hybrid、naive、mix 或 bypass 模式后发起查询
- **THEN** 系统调用现有查询能力返回结果
- **AND** 前端展示答案、引用、上下文或提示词等输出

#### Scenario: 配置高级查询选项
- **WHEN** 用户在查询工作台中设置 stream、top_k、chunk_top_k、only_need_context、only_need_prompt、response_type、conversation_history、enable_rerank 或 include_references
- **THEN** 系统将这些选项映射为现有 QueryParam 能力
- **AND** 本次查询按对应参数执行

### Requirement: 提供知识图谱管理界面
系统 SHALL 提供知识图谱管理界面，覆盖实体和关系的查看、创建、编辑、删除、合并以及图谱可视化展示。

#### Scenario: 创建或编辑实体关系
- **WHEN** 用户在图谱管理界面新建或编辑实体、关系
- **THEN** 系统调用现有知识图谱管理能力完成写入
- **AND** 更新后的结果在界面中可见

#### Scenario: 查看知识图谱
- **WHEN** 用户进入知识图谱可视化页面
- **THEN** 系统获取图节点与边数据
- **AND** 以可交互图谱方式展示实体关系结构

### Requirement: 提供工作区与运行状态管理
系统 SHALL 提供工作区与运行状态管理页面，用于展示当前工作区、处理状态统计和基础存储状态。

#### Scenario: 切换工作区
- **WHEN** 用户在界面中切换工作区
- **THEN** 系统后续查询、文档和图谱操作均作用于新的工作区上下文
- **AND** 不影响其他工作区的数据隔离

#### Scenario: 查看处理状态
- **WHEN** 用户进入工作区或状态面板
- **THEN** 系统展示文档处理状态计数、初始化状态或相关基础统计信息

### Requirement: 保持现有功能兼容
系统 SHALL 在新增 Web 控制台后保持当前 Python SDK、示例脚本和原有存储行为不受破坏。

#### Scenario: 继续使用现有脚本
- **WHEN** 开发者继续运行当前示例脚本或直接调用 Python SDK
- **THEN** 现有功能行为保持可用
- **AND** Web 控制台仅作为新增入口，不替代原有调用方式

## MODIFIED Requirements
### Requirement: 项目交互方式
系统原本主要通过 Python SDK、环境变量与示例脚本进行交互；修改后，系统同时支持浏览器图形界面与原有编程式调用两种交互方式。

#### Scenario: 用户选择图形界面完成操作
- **WHEN** 用户希望通过浏览器执行配置、导入、查询或图谱管理
- **THEN** 系统允许通过 Web 控制台完成同等核心操作
- **AND** 操作结果与底层 LightRAG 能力保持一致

## REMOVED Requirements
### Requirement: 无
**Reason**: 本次为增量扩展，不移除现有能力。
**Migration**: 无需迁移，原有脚本和配置继续有效。
