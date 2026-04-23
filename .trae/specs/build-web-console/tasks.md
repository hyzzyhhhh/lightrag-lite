# Tasks
- [x] Task 1: 建立 Web 控制台整体架构与目录结构
  - [x] SubTask 1.1: 为前端选择并初始化 React + Vite 工程结构
  - [x] SubTask 1.2: 为 Python 侧增加最小必要的服务入口与接口分层
  - [x] SubTask 1.3: 明确前后端运行方式、环境变量读取方式与开发代理配置

- [x] Task 2: 实现配置中心
  - [x] SubTask 2.1: 梳理主要参数与高级参数分组及字段元数据
  - [x] SubTask 2.2: 实现配置读取、表单编辑、校验、保存与应用接口
  - [x] SubTask 2.3: 实现前端配置页面的分组表单、默认值展示与保存反馈

- [x] Task 3: 实现文档管理与索引页面
  - [x] SubTask 3.1: 提供文本导入与文件导入接口
  - [x] SubTask 3.2: 提供文档列表、状态查询、track_id 查询与删除接口
  - [x] SubTask 3.3: 实现前端文档上传、列表、状态展示与删除交互

- [x] Task 4: 实现查询工作台
  - [x] SubTask 4.1: 提供统一查询接口，映射 QueryParam 常用与高级参数
  - [x] SubTask 4.2: 支持非流式与流式查询返回
  - [x] SubTask 4.3: 实现前端查询输入区、模式选择、高级选项、结果与引用展示

- [x] Task 5: 实现知识图谱管理与可视化
  - [x] SubTask 5.1: 提供实体、关系、图谱数据的查询与变更接口
  - [x] SubTask 5.2: 实现实体/关系的创建、编辑、删除、合并表单
  - [x] SubTask 5.3: 实现图谱可视化与基础交互

- [x] Task 6: 实现工作区与系统状态页面
  - [x] SubTask 6.1: 提供工作区查看与切换接口
  - [x] SubTask 6.2: 提供处理状态、初始化状态和基础统计接口
  - [x] SubTask 6.3: 实现前端状态仪表区与工作区切换交互

- [x] Task 7: 联调、验证与兼容性保障
  - [x] SubTask 7.1: 验证原有 Python SDK 与示例脚本不受影响
  - [x] SubTask 7.2: 运行前端构建、后端校验及项目既有检查命令
  - [x] SubTask 7.3: 修复联调问题并完善必要的使用入口说明

# Task Dependencies
- [Task 2] depends on [Task 1]
- [Task 3] depends on [Task 1]
- [Task 4] depends on [Task 1]
- [Task 5] depends on [Task 1]
- [Task 6] depends on [Task 1]
- [Task 7] depends on [Task 2]
- [Task 7] depends on [Task 3]
- [Task 7] depends on [Task 4]
- [Task 7] depends on [Task 5]
- [Task 7] depends on [Task 6]
