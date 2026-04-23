# Tasks
- [x] Task 1: 重构查询工作台前端布局为聊天式界面
  - [x] SubTask 1.1: 将当前查询模块拆分为会话侧边栏、聊天消息区、输入区和高级设置区
  - [x] SubTask 1.2: 实现会话列表的收起/展开、新建、切换、删除和重命名交互
  - [x] SubTask 1.3: 实现聊天消息流展示、流式回复展示和基础消息操作反馈

- [x] Task 2: 实现会话持久化存储与索引
  - [x] SubTask 2.1: 设计并实现工作区级会话索引文件与单会话文件的数据结构
  - [x] SubTask 2.2: 提供会话列表、会话详情、新建、修改、删除的后端接口
  - [x] SubTask 2.3: 确保会话文件在服务重启后可恢复，并与工作区隔离一致

- [x] Task 3: 实现会话内查询与自动上下文构造
  - [x] SubTask 3.1: 新增基于 `session_id` 的会话查询接口，替代前端手工传递 `conversation_history`
  - [x] SubTask 3.2: 实现会话完整历史、持久记忆和最近窗口的上下文组装逻辑
  - [x] SubTask 3.3: 将当前用户问题、会话记忆和最近上下文正确映射为最终 LLM 输入

- [x] Task 4: 实现会话记忆压缩与最近窗口摘要
  - [x] SubTask 4.1: 为会话维护持久记忆摘要、摘要覆盖轮次和相关 token 统计信息
  - [x] SubTask 4.2: 在未压缩历史超阈值时生成或更新持久记忆摘要
  - [x] SubTask 4.3: 在最近窗口超阈值时生成最近对话摘要并用于回答上下文

- [x] Task 5: 实现会话上下文驱动的问题改写
  - [x] SubTask 5.1: 在 RAG 检索前新增 standalone query rewrite 流程
  - [x] SubTask 5.2: 将改写后的问题用于检索召回，保留原始问题用于最终回答生成
  - [x] SubTask 5.3: 为改写失败或不适用场景提供安全回退逻辑

- [x] Task 6: 保留高级查询能力并修正缓存策略
  - [x] SubTask 6.1: 将现有查询模式、rerank、token 上限、user_prompt 等能力迁移到聊天界面的高级设置中
  - [x] SubTask 6.2: 调整查询缓存键，使其能够感知实际参与问答的会话上下文
  - [x] SubTask 6.3: 保证原有查询模式、工作区隔离和 Python SDK 不受破坏

- [x] Task 7: 联调、验证与稳定性修复
  - [x] SubTask 7.1: 验证非流式与流式会话查询均能正确展示并持久化消息
  - [x] SubTask 7.2: 验证会话切换、服务重启恢复、自动命名、手动重命名和删除流程
  - [x] SubTask 7.3: 运行前端构建、后端校验及项目既有检查命令，修复发现的问题

# Task Dependencies
- [Task 2] depends on [Task 1]
- [Task 3] depends on [Task 2]
- [Task 4] depends on [Task 3]
- [Task 5] depends on [Task 3]
- [Task 6] depends on [Task 3]
- [Task 7] depends on [Task 1]
- [Task 7] depends on [Task 2]
- [Task 7] depends on [Task 3]
- [Task 7] depends on [Task 4]
- [Task 7] depends on [Task 5]
- [Task 7] depends on [Task 6]