# LightRAG Lite 项目文档

## 目录

- [项目简介](#项目简介)
- [核心特性](#核心特性)
- [系统架构](#系统架构)
- [安装与配置](#安装与配置)
- [快速开始](#快速开始)
- [核心功能详解](#核心功能详解)
  - [文档索引与知识图谱构建](#1-文档索引与知识图谱构建)
  - [多模式查询](#2-多模式查询)
  - [知识图谱管理](#3-知识图谱管理)
  - [文档管理](#4-文档管理)
  - [Rerank 重排序](#5-rerank重排序)
  - [工作区隔离](#6-工作区隔离)
  - [Web Console](#7-web-console)
  - [会话管理](#8-会话管理)
- [API 参考](#api参考)
- [性能优化](#性能优化)
- [常见问题](#常见问题)
- [最佳实践](#最佳实践)
- [注意事项](#注意事项)
- [开发指南](#开发指南)
- [版本信息](#版本信息)
- [技术支持](#技术支持)

## 项目简介

LightRAG Lite 是一个轻量级、易于集成的RAG（检索增强生成）框架，专注于核心功能，移除了不必要的复杂性，使其更适合嵌入到应用中使用。

## 核心特性

### 功能特性
- ✨ **轻量级设计**：代码量减少约60%，仅保留核心RAG功能，代码简洁易懂
- 🚀 **易于集成**：提供清晰的Python SDK接口，便于嵌入到应用中
- 💾 **简单存储**：使用JSON文件存储，无需额外数据库依赖
- 🔧 **灵活配置**：支持OpenAI兼容API，易于扩展
- 📊 **知识图谱管理**：支持实体和关系的创建、编辑、删除、合并
- 🎯 **多模式查询**：支持Local、Global、Hybrid、Mix、Naive、Bypass六种查询模式
- 🔄 **Rerank支持**：可选的重排序功能，提升检索质量
- 🔐 **工作区隔离**：支持多工作区数据隔离
- 🖥️ **Web Console**：提供图形化管理界面，支持配置管理、文档管理、查询工作台、图谱可视化和工作区管理
- 💬 **会话管理**：支持多会话管理，持久化摘要，自动上下文构建
- 📈 **图谱可视化**：SVG画布渲染知识图谱，支持实体/关系的可视化展示和交互

### 技术特点
- **Python版本**：3.10+
- **存储方案**：JSON文件存储（轻量级，零配置）
- **LLM支持**：OpenAI兼容API
- **性能范围**：支持1000-10000个文档处理
- **内存占用**：< 4GB（10000个文档）
- **查询响应**：< 5秒（中等复杂度查询）

## 系统架构

### 整体架构
```
┌─────────────────────────────────────────────────────────┐
│                    Web Console Layer                     │
│  ┌──────────────────────────────────────────────────┐   │
│  │              React Frontend (Vite)                │   │
│  │  - Config Tab: 配置管理                           │   │
│  │  - Documents Tab: 文档管理                        │   │
│  │  - Query Tab: 查询工作台（聊天式界面）             │   │
│  │  - Graph Tab: 图谱可视化                          │   │
│  │  - Workspace Tab: 工作区管理                      │   │
│  └──────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────┐
│                    Web API Layer                         │
│  ┌──────────────────────────────────────────────────┐   │
│  │              FastAPI Backend (app.py)             │   │
│  │  - /api/config: 配置管理 API                      │   │
│  │  - /api/documents: 文档管理 API                   │   │
│  │  - /api/query: 查询 API                          │   │
│  │  - /api/graph: 图谱管理 API                       │   │
│  │  - /api/workspace: 工作区管理 API                 │   │
│  │  - /api/sessions: 会话管理 API                    │   │
│  └──────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────┘
                           │
┌─────────────────────────────────────────────────────────┐
│                    Application Layer                     │
│  ┌──────────────────────────────────────────────────┐   │
│  │              LightRAG SDK Interface               │   │
│  │  - insert() / ainsert()                          │   │
│  │  - query() / aquery()                            │   │
│  │  - delete_by_doc_id()                            │   │
│  │  - create/edit/delete entities & relations       │   │
│  └──────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────┘
                           │
┌─────────────────────────────────────────────────────────┐
│                    Core Engine Layer                     │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐ │
│  │   Indexing   │  │   Querying   │  │   Graph Mgmt │ │
│  │   Pipeline   │  │   Engine     │  │   Module     │ │
│  └──────────────┘  └──────────────┘  └──────────────┘ │
└─────────────────────────────────────────────────────────┘
                           │
┌─────────────────────────────────────────────────────────┐
│                    Storage Layer                         │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐ │
│  │  JsonKVStore │  │ NanoVectorDB │  │  NetworkX    │ │
│  │              │  │              │  │  GraphStore  │ │
│  └──────────────┘  └──────────────┘  └──────────────┘ │
└─────────────────────────────────────────────────────────┘
                           │
┌─────────────────────────────────────────────────────────┐
│                    External Services                     │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐ │
│  │  OpenAI API  │  │   Embedding  │  │   Reranker   │ │
│  │   (LLM)      │  │    Service   │  │   (Optional) │ │
│  └──────────────┘  └──────────────┘  └──────────────┘ │
└─────────────────────────────────────────────────────────┘
```

### 项目结构
```
lightrag_lite/
├── lightrag/              # 核心代码
│   ├── kg/               # 存储实现
│   │   ├── json_kv_impl.py          # JSON KV存储
│   │   ├── nano_vector_db_impl.py   # 向量存储
│   │   ├── networkx_impl.py         # 图存储
│   │   ├── json_doc_status_impl.py  # 文档状态存储
│   │   └── shared_storage.py        # 共享存储管理
│   ├── llm/              # LLM接口
│   │   └── openai.py                # OpenAI兼容API
│   ├── __init__.py
│   ├── base.py                       # 基础类和数据结构
│   ├── constants.py                  # 常量定义
│   ├── exceptions.py                 # 异常定义
│   ├── lightrag.py                   # LightRAG主类
│   ├── namespace.py                  # 命名空间管理
│   ├── operate.py                    # 核心操作函数
│   ├── prompt.py                     # 提示词模板
│   ├── rerank.py                     # 重排序功能
│   ├── types.py                      # 类型定义
│   ├── utils.py                      # 工具函数
│   └── utils_graph.py                # 知识图谱管理工具
├── lightrag_web/          # Web API 服务
│   ├── app.py             # FastAPI 后端服务
│   └── ...
├── web_console/           # Web 控制台
│   ├── src/
│   │   └── App.jsx        # React 前端应用
│   └── ...
├── examples/             # 示例代码
│   ├── basic_usage.py
│   └── knowledge_graph_management.py
├── .env.example          # 配置示例
├── .gitignore
├── pyproject.toml        # 项目配置
├── README.md
└── requirements.txt      # 依赖清单
```

## 核心功能详解

### 1. 文档索引与知识图谱构建

**功能说明：**
- 支持纯文本文档插入
- 自动实体识别和关系抽取
- 知识图谱自动构建
- 文档分块处理（基于token大小）
- LLM响应缓存

**使用方法：**
```python
# 插入单个文档
await rag.ainsert("Your text content here")

# 批量插入文档
await rag.ainsert(["Document 1", "Document 2", "Document 3"])

# 带ID插入
await rag.ainsert("Document content", ids=["doc-001"])
```

### 2. 多模式查询

**支持的查询模式：**

#### Local模式
- **特点**：关注上下文相关信息
- **适用场景**：需要具体细节的查询
- **使用示例**：
```python
result = await rag.aquery(
    "具体问题",
    param=QueryParam(mode="local")
)
```

#### Global模式
- **特点**：利用全局知识
- **适用场景**：需要整体理解的查询
- **使用示例**：
```python
result = await rag.aquery(
    "整体性问题",
    param=QueryParam(mode="global")
)
```

#### Hybrid模式
- **特点**：结合local和global方法
- **适用场景**：需要平衡细节和全局的查询
- **使用示例**：
```python
result = await rag.aquery(
    "综合性问题",
    param=QueryParam(mode="hybrid")
)
```

#### Mix模式（推荐）
- **特点**：集成知识图谱和向量检索
- **适用场景**：大多数查询场景
- **使用示例**：
```python
result = await rag.aquery(
    "一般性问题",
    param=QueryParam(mode="mix")
)
```

#### Naive模式
- **特点**：基础搜索，不使用高级技术
- **适用场景**：简单查询或对比测试
- **使用示例**：
```python
result = await rag.aquery(
    "简单问题",
    param=QueryParam(mode="naive")
)
```

### 3. 知识图谱管理

LightRAG Lite 提供了完整的知识图谱管理功能，通过 `utils_graph.py` 模块实现。

#### 模块说明

**utils_graph.py** 提供以下核心功能：
- 实体管理：创建、编辑、删除、合并实体
- 关系管理：创建、编辑、删除关系
- 信息查询：获取实体和关系的详细信息

#### 实体管理

**创建实体：**
```python
entity = await rag.acreate_entity(
    "实体名称",
    {
        "description": "实体描述",
        "entity_type": "类型"
    }
)
```

**编辑实体：**
```python
updated_entity = await rag.aedit_entity(
    "实体名称",
    {
        "description": "更新后的描述",
        "entity_type": "新类型"
    }
)
```

**删除实体：**
```python
await rag.adelete_by_entity("实体名称")
```

**合并实体：**
```python
merged_entity = await rag.amerge_entities(
    source_entities=["实体A", "实体B"],
    target_entity="合并后的实体",
    merge_strategy={"description": "concatenate"}
)
```

**获取实体信息：**
```python
entity_info = await rag.get_entity_info("实体名称", include_vector_data=True)
```

#### 关系管理

**创建关系：**
```python
relation = await rag.acreate_relation(
    "源实体",
    "目标实体",
    {
        "description": "关系描述",
        "keywords": "关键词",
        "weight": 1.0
    }
)
```

**编辑关系：**
```python
updated_relation = await rag.aedit_relation(
    "源实体",
    "目标实体",
    {
        "description": "更新后的描述",
        "weight": 2.0
    }
)
```

**删除关系：**
```python
await rag.adelete_by_relation("源实体", "目标实体")
```

**获取关系信息：**
```python
relation_info = await rag.get_relation_info("源实体", "目标实体", include_vector_data=True)
```

#### 完整示例

参见 `examples/knowledge_graph_management.py` 文件。

### 4. 文档管理

**文档删除：**
```python
# 删除文档并自动重建知识图谱
await rag.adelete_by_doc_id("doc-001")
```

**删除特性：**
- 智能清理：自动识别并删除仅属于该文档的实体和关系
- 保留共享知识：如果实体或关系在其他文档中也存在，则会保留并重新构建
- 缓存优化：清理相关的LLM缓存
- 增量重建：从剩余文档中重新构建受影响的实体和关系描述

### 5. Rerank重排序

**功能说明：**
- 对检索结果进行重排序，提升检索质量
- 支持Cohere、Jina、阿里云等Reranker服务
- 可配置是否启用

**使用方法：**
```python
# 查询时启用Rerank
result = await rag.aquery(
    "Your question",
    param=QueryParam(
        mode="hybrid",
        enable_rerank=True
    )
)
```

### 6. 工作区隔离

**功能说明：**
- 支持多工作区创建
- 工作区数据隔离
- 工作区切换

**使用方法：**
```python
# 创建不同工作区的LightRAG实例
rag_workspace_a = LightRAG(
    working_dir="./workspace_a",
    workspace="project_a"
)

rag_workspace_b = LightRAG(
    working_dir="./workspace_b",
    workspace="project_b"
)
```

### 7. Web Console

LightRAG Lite 提供了完整的 Web Console 图形化管理界面，基于 React + Vite 构建，通过 FastAPI 后端提供服务。

#### 功能模块

**配置管理（Config Tab）**
- 运行时配置查看与修改
- 配置校验与持久化
- 支持动态更新配置参数

**文档管理（Documents Tab）**
- 文档上传与删除
- 分页查询与过滤
- 按 ID/路径查找文档
- 文档状态监控

**查询工作台（Query Tab）**
- 聊天式查询界面
- 会话列表管理
- 多查询模式支持（local/global/hybrid/mix/naive/bypass）
- 查询结果展示（支持流式输出）
- 历史消息记录

**图谱可视化（Graph Tab）**
- SVG 画布渲染知识图谱
- 实体/关系节点展示
- 支持缩放、拖拽、搜索
- 实体合并功能
- 实体/关系的创建、编辑、删除

**工作区管理（Workspace Tab）**
- 工作区创建、切换、删除
- 工作区状态监控
- 数据隔离管理

#### 启动方式

```bash
# 启动后端服务
cd lightrag_web
python app.py

# 启动前端开发服务器
cd web_console
npm install
npm run dev
```

#### 访问地址

- 前端界面：http://localhost:5173
- 后端 API：http://localhost:8000
- API 文档：http://localhost:8000/docs

### 8. 会话管理

Web Console 的查询工作台支持会话管理功能，提供聊天式的查询体验。

#### 会话模型

会话数据包含以下字段：

| 字段 | 类型 | 说明 |
|------|------|------|
| `session_id` | string | 会话唯一标识符 |
| `title` | string | 会话标题（自动从首条消息生成） |
| `persistent_summary` | string | 持久化摘要（压缩历史对话） |
| `persistent_summary_updated_at` | string | 摘要最后更新时间 |
| `summary_message_upto` | int | 已摘要化的消息边界索引 |
| `messages` | array | 消息列表 |
| `workspace` | string | 所属工作区 |
| `created_at` | string | 创建时间 |
| `updated_at` | string | 最后更新时间 |
| `message_count` | int | 消息总数 |

#### 持久化摘要机制

**设计目的：**
- 压缩长对话历史，减少 token 消耗
- 保留关键信息，避免上下文溢出

**触发条件：**
- 消息数量超过阈值时自动触发
- 用户手动触发

**摘要边界：**
- `summary_message_upto` 记录已摘要化的消息索引
- 未摘要化的消息保留原始内容

#### 自动上下文构建

查询时，系统自动构建上下文：

```
会话数据 (session_data)
    │
    ├─→ persistent_summary（持久化摘要）
    │       │
    │       └─→ 作为 system message 添加
    │
    ├─→ messages[summary_message_upto:]（未摘要化的历史消息）
    │       │
    │       └─→ 直接添加到上下文
    │
    └─→ 当前用户消息
            │
            └─→ 添加到上下文末尾
    │
    ▼
完整上下文消息列表 → 发送给 LLM
```

#### 会话存储位置

会话数据存储在工作目录下的 `_web_sessions/` 目录：

```
{working_dir}/_web_sessions/
├── {session_id}.json      # 会话数据文件
├── {session_id}.json      # 会话数据文件
└── sessions_index.json    # 会话索引文件
```

## 安装与配置

### 安装方式

#### 方式一：从源码安装（推荐）
```bash
cd lightrag_lite
pip install -e .
```

#### 方式二：使用pip安装
```bash
pip install lightrag-lite
```

### 配置说明

#### 支持的供应商

LightRAG Lite 支持所有兼容 OpenAI API 格式的供应商，包括但不限于：

| 供应商 | LLM 模型示例 | Embedding 模型示例 | Base URL |
|--------|--------------|-------------------|----------|
| OpenAI | gpt-4o-mini, gpt-4o | text-embedding-3-small | https://api.openai.com/v1 |
| 阿里云通义千问 | qwen3.5-flash, qwen-max | text-embedding-v3 | https://dashscope.aliyuncs.com/compatible-mode/v1 |
| SiliconFlow | Qwen/Qwen2.5-7B-Instruct | BAAI/bge-m3 | https://api.siliconflow.cn/v1 |
| DeepSeek | deepseek-chat | deepseek-embedding | https://api.deepseek.com/v1 |
| 智谱 AI | glm-4-flash | embedding-3 | https://open.bigmodel.cn/api/paas/v4 |
| 月之暗面 | moonshot-v1-8k | - | https://api.moonshot.cn/v1 |
| 百川智能 | Baichuan4 | Baichuan-embedding | https://api.baichuan-ai.com/v1 |
| MiniMax | abab6.5s-chat | - | https://api.minimax.chat/v1 |
| 零一万物 | yi-large | - | https://api.lingyiwanwu.com/v1 |

**特点**：
- ✅ 不需要指定供应商名称，只需配置 API Key、Base URL 和模型名称
- ✅ LLM 和 Embedding 可以使用不同的供应商
- ✅ 完全兼容 OpenAI API 格式

#### 环境变量配置

**重要**：所有配置参数必须通过 `.env` 文件配置，不要在代码中硬编码敏感信息。

**LLM 和 Embedding 支持独立配置**：可以为 LLM 服务和 Embedding 服务选择不同的供应商。

创建`.env`文件（参考`.env.example`）：

```bash
# ============================================
# LLM 供应商配置
# 支持所有兼容 OpenAI API 格式的供应商
# ============================================
LLM_API_KEY=your_llm_api_key_here                 # LLM API 密钥
LLM_BASE_URL=https://api.openai.com/v1            # LLM API 基础 URL
LLM_MODEL_NAME=gpt-4o-mini                        # LLM 模型名称
LLM_MODEL_MAX_TOKENS=8192                         # LLM 最大 token 数

# ============================================
# Embedding 供应商配置
# 支持所有兼容 OpenAI API 格式的供应商
# ============================================
EMBEDDING_API_KEY=your_embedding_api_key_here     # Embedding API 密钥
EMBEDDING_BASE_URL=https://api.openai.com/v1      # Embedding API 基础 URL
EMBEDDING_MODEL_NAME=text-embedding-3-small       # Embedding 模型名称
EMBEDDING_DIM=1536                                # Embedding 维度
EMBEDDING_MAX_TOKENS=8192                         # Embedding 最大 token 数

# ============================================
# Tokenizer 配置
# 对于非 OpenAI 模型，会自动回退到 cl100k_base 编码器
# ============================================
TIKTOKEN_MODEL_NAME=gpt-4o-mini                   # Tiktoken 模型名称

# ============================================
# Reranker 配置（可选）
# ============================================
# RERANK_API_KEY=your_rerank_api_key_here         # Rerank API 密钥
# RERANK_MODEL_NAME=cohere-rerank-english         # Rerank 模型名称

# ============================================
# 存储配置
# ============================================
WORKING_DIR=./rag_storage                         # 工作目录
WORKSPACE=default                                 # 工作区名称

# ============================================
# 性能配置
# ============================================
MAX_ASYNC=4                                       # 最大异步操作数
MAX_PARALLEL_INSERT=2                             # 最大并行插入数
TOP_K=60                                          # 检索数量
CHUNK_TOP_K=20                                    # 文本块检索数量
MAX_ENTITY_TOKENS=6000                            # 实体 token 上限
MAX_RELATION_TOKENS=8000                          # 关系 token 上限
MAX_TOTAL_TOKENS=30000                            # 总 token 上限

# ============================================
# 日志配置
# ============================================
LOG_LEVEL=INFO                                    # 日志级别
LOG_FILENAME=lightrag.log                         # 日志文件名
LOG_MAX_BYTES=10485760                            # 日志文件最大字节数
LOG_BACKUP_COUNT=5                                # 日志备份数量

# ============================================
# 缓存配置
# ============================================
ENABLE_LLM_CACHE=true                             # 启用 LLM 缓存
ENABLE_LLM_CACHE_FOR_ENTITY_EXTRACT=true          # 启用实体提取缓存
```

#### 配置项说明

##### LLM 供应商配置

| 配置项 | 类型 | 默认值 | 说明 |
|--------|------|--------|------|
| LLM_API_KEY | string | - | LLM API 密钥 |
| LLM_BASE_URL | string | - | LLM API 基础 URL |
| LLM_MODEL_NAME | string | gpt-4o-mini | LLM 模型名称 |
| LLM_MODEL_MAX_TOKENS | int | 8192 | LLM 最大 token 数 |

##### Embedding 供应商配置

| 配置项 | 类型 | 默认值 | 说明 |
|--------|------|--------|------|
| EMBEDDING_API_KEY | string | - | Embedding API 密钥 |
| EMBEDDING_BASE_URL | string | - | Embedding API 基础 URL |
| EMBEDDING_MODEL_NAME | string | text-embedding-3-small | Embedding 模型名称 |
| EMBEDDING_DIM | int | 1536 | Embedding 向量维度 |
| EMBEDDING_MAX_TOKENS | int | 8192 | Embedding 最大 token 数 |

##### 其他配置

| 配置项 | 类型 | 默认值 | 说明 |
|--------|------|--------|------|
| TIKTOKEN_MODEL_NAME | string | gpt-4o-mini | Tiktoken 模型名称 |
| WORKING_DIR | string | ./rag_storage | 数据存储目录 |
| WORKSPACE | string | default | 工作区名称 |
| MAX_ASYNC | int | 4 | 最大异步操作数 |
| MAX_PARALLEL_INSERT | int | 2 | 最大并行插入数 |
| TOP_K | int | 60 | 检索数量 |
| CHUNK_TOP_K | int | 20 | 文本块检索数量 |
| MAX_ENTITY_TOKENS | int | 6000 | 实体 token 上限 |
| MAX_RELATION_TOKENS | int | 8000 | 关系 token 上限 |
| MAX_TOTAL_TOKENS | int | 30000 | 总 token 上限 |
| LOG_LEVEL | string | INFO | 日志级别 |
| ENABLE_LLM_CACHE | bool | true | 启用 LLM 缓存 |

#### 使用场景示例

**场景 1：LLM 和 Embedding 使用同一供应商**

```bash
# .env 文件
LLM_API_KEY=sk-xxxxx
LLM_BASE_URL=https://api.openai.com/v1
LLM_MODEL_NAME=gpt-4o-mini
EMBEDDING_API_KEY=sk-xxxxx
EMBEDDING_BASE_URL=https://api.openai.com/v1
EMBEDDING_MODEL_NAME=text-embedding-3-small
```

**场景 2：LLM 和 Embedding 使用不同供应商**

```bash
# .env 文件
# LLM 使用阿里云通义千问
LLM_API_KEY=sk-aliyun-xxxxx
LLM_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
LLM_MODEL_NAME=qwen3.5-flash

# Embedding 使用 OpenAI
EMBEDDING_API_KEY=sk-openai-xxxxx
EMBEDDING_BASE_URL=https://api.openai.com/v1
EMBEDDING_MODEL_NAME=text-embedding-3-small
```

**场景 3：同一供应商不同服务**

```bash
# .env 文件
# LLM 使用阿里云通义千问
LLM_API_KEY=sk-aliyun-xxxxx
LLM_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
LLM_MODEL_NAME=qwen3.5-flash

# Embedding 使用阿里云 BGE-M3
EMBEDDING_API_KEY=sk-aliyun-xxxxx
EMBEDDING_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
EMBEDDING_MODEL_NAME=BAAI/bge-m3
EMBEDDING_DIM=1024
```

#### 配置错误处理

如果环境变量未正确配置，程序会提供清晰的错误提示：

```
错误：请设置 LLM_API_KEY 环境变量
请在 .env 文件中配置相应的 API 密钥
```

#### 核心依赖

```
aiohttp>=3.8.0          # 异步HTTP请求
networkx>=3.0           # 图数据结构
numpy>=1.24.0,<3.0.0    # 数值计算
tiktoken>=0.5.0         # Token计数
tenacity>=8.0.0         # 重试机制
pydantic>=2.0.0         # 数据验证
python-dotenv>=1.0.0    # 环境变量管理
nano-vectordb>=0.0.1    # 轻量级向量数据库
pipmaster>=0.1.0        # 包管理工具
json-repair>=0.7.0      # JSON修复工具
httpx>=0.24.0           # HTTP客户端
```

## 快速开始

### 基础示例

```python
import asyncio
from lightrag import LightRAG, QueryParam
from lightrag.llm.openai import openai_complete_if_cache, openai_embed
from lightrag.utils import EmbeddingFunc
from functools import partial
import os

async def main():
    # 1. 初始化LightRAG
    rag = LightRAG(
        working_dir="./rag_storage",
        llm_model_func=lambda prompt, **kwargs: openai_complete_if_cache(
            "gpt-4o-mini",
            prompt,
            api_key=os.getenv("OPENAI_API_KEY"),
            **kwargs
        ),
        embedding_func=EmbeddingFunc(
            embedding_dim=1536,
            max_token_size=8192,
            model_name="text-embedding-3-small",
            func=partial(
                openai_embed.func,
                model="text-embedding-3-small",
                api_key=os.getenv("OPENAI_API_KEY"),
            )
        )
    )
    
    # 2. 初始化存储
    await rag.initialize_storages()
    
    try:
        # 3. 插入文档
        print("正在插入文档...")
        await rag.ainsert(
            "LightRAG是一个简单且快速的检索增强生成（RAG）框架。"
            "它支持多种查询模式，包括local、global、hybrid、mix和naive模式。"
            "LightRAG使用知识图谱来增强检索效果，提供更准确的答案。"
        )
        print("文档插入完成！")
        
        # 4. 执行查询
        print("\n执行查询...")
        
        # Mix模式查询（推荐）
        result = await rag.aquery(
            "LightRAG支持哪些查询模式？",
            param=QueryParam(mode="mix")
        )
        print(f"查询结果：\n{result}")
        
    finally:
        # 5. 清理资源
        await rag.finalize_storages()
        print("\n资源清理完成！")

if __name__ == "__main__":
    asyncio.run(main())
```

### 高级示例

#### 自定义Embedding模型

```python
from lightrag.utils import EmbeddingFunc
import numpy as np

async def custom_embed(texts: list[str]) -> np.ndarray:
    # 您的自定义embedding逻辑
    # 例如：调用其他embedding服务
    embeddings = []
    for text in texts:
        # 实现您的embedding逻辑
        embedding = your_embedding_service(text)
        embeddings.append(embedding)
    return np.array(embeddings)

embedding_func = EmbeddingFunc(
    embedding_dim=768,
    max_token_size=512,
    model_name="custom-model",
    func=custom_embed
)
```

#### 使用OpenAI兼容API

```python
# 支持任何OpenAI兼容的API服务
# 例如：vLLM、Ollama的OpenAI兼容模式等

rag = LightRAG(
    working_dir="./rag_storage",
    llm_model_func=lambda prompt, **kwargs: openai_complete_if_cache(
        "your-model-name",
        prompt,
        api_key="your-api-key",
        base_url="https://your-api-endpoint.com/v1",  # 自定义端点
        **kwargs
    ),
    embedding_func=EmbeddingFunc(
        embedding_dim=1536,
        max_token_size=8192,
        model_name="your-embedding-model",
        func=partial(
            openai_embed.func,
            model="your-embedding-model",
            api_key="your-api-key",
            base_url="https://your-api-endpoint.com/v1"
        )
    )
)
```

## API参考

### LightRAG类

#### 初始化参数

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| working_dir | str | "./rag_storage" | 存储目录 |
| workspace | str | "" | 工作区名称 |
| llm_model_func | Callable | - | LLM生成函数 |
| embedding_func | EmbeddingFunc | - | Embedding函数 |
| rerank_model_func | Callable | None | Rerank函数（可选） |
| chunk_token_size | int | 1200 | 文档分块大小 |
| chunk_overlap_token_size | int | 100 | 分块重叠大小 |
| top_k | int | 60 | 检索数量 |
| enable_llm_cache | bool | True | 启用LLM缓存 |

#### 主要方法

**文档管理：**
- `ainsert(text, **kwargs)` - 异步插入文档
- `adelete_by_doc_id(doc_id)` - 异步删除文档

**查询：**
- `aquery(query, param=None)` - 异步查询

**知识图谱管理：**
- `acreate_entity(entity_name, entity_data)` - 创建实体
- `aedit_entity(entity_name, entity_data)` - 编辑实体
- `adelete_by_entity(entity_name)` - 删除实体
- `amerge_entities(source_entities, target_entity, **kwargs)` - 合并实体
- `acreate_relation(src_id, tgt_id, relation_data)` - 创建关系
- `aedit_relation(src_id, tgt_id, relation_data)` - 编辑关系
- `adelete_by_relation(src_id, tgt_id)` - 删除关系

**存储管理：**
- `initialize_storages()` - 初始化存储
- `finalize_storages()` - 清理存储

### Web API 端点

#### 配置管理 API

| 端点 | 方法 | 说明 |
|------|------|------|
| `/api/config` | GET | 获取当前配置 |
| `/api/config` | PUT | 更新配置 |
| `/api/config/validate` | POST | 校验配置 |

#### 文档管理 API

| 端点 | 方法 | 说明 |
|------|------|------|
| `/api/documents` | GET | 获取文档列表（支持分页、过滤） |
| `/api/documents` | POST | 上传文档 |
| `/api/documents/{doc_id}` | GET | 获取文档详情 |
| `/api/documents/{doc_id}` | DELETE | 删除文档 |
| `/api/documents/lookup` | GET | 按 ID/路径查找文档 |

#### 查询 API

| 端点 | 方法 | 说明 |
|------|------|------|
| `/api/query` | POST | 执行查询（支持流式输出） |
| `/api/query/stream` | POST | 流式查询 |

#### 图谱管理 API

| 端点 | 方法 | 说明 |
|------|------|------|
| `/api/graph/entities` | GET | 获取实体列表 |
| `/api/graph/entities` | POST | 创建实体 |
| `/api/graph/entities/{name}` | PUT | 编辑实体 |
| `/api/graph/entities/{name}` | DELETE | 删除实体 |
| `/api/graph/entities/merge` | POST | 合并实体 |
| `/api/graph/relations` | GET | 获取关系列表 |
| `/api/graph/relations` | POST | 创建关系 |
| `/api/graph/relations` | PUT | 编辑关系 |
| `/api/graph/relations` | DELETE | 删除关系 |

#### 工作区管理 API

| 端点 | 方法 | 说明 |
|------|------|------|
| `/api/workspace` | GET | 获取当前工作区信息 |
| `/api/workspace/list` | GET | 获取工作区列表 |
| `/api/workspace/switch` | POST | 切换工作区 |
| `/api/workspace` | POST | 创建工作区 |
| `/api/workspace/{name}` | DELETE | 删除工作区 |

#### 会话管理 API

| 端点 | 方法 | 说明 |
|------|------|------|
| `/api/sessions` | GET | 获取会话列表 |
| `/api/sessions` | POST | 创建新会话 |
| `/api/sessions/{session_id}` | GET | 获取会话详情 |
| `/api/sessions/{session_id}` | PUT | 更新会话（如修改标题） |
| `/api/sessions/{session_id}` | DELETE | 删除会话 |
| `/api/sessions/{session_id}/messages` | POST | 发送消息并获取响应 |
| `/api/sessions/{session_id}/summarize` | POST | 生成/更新持久摘要 |

### QueryParam类

#### 参数说明

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| mode | str | "mix" | 查询模式 |
| only_need_context | bool | False | 仅返回上下文 |
| stream | bool | False | 流式输出 |
| top_k | int | 60 | 检索数量 |
| chunk_top_k | int | 20 | 文本块检索数量 |
| max_entity_tokens | int | 6000 | 实体token上限 |
| max_relation_tokens | int | 8000 | 关系token上限 |
| max_total_tokens | int | 30000 | 总token上限 |
| enable_rerank | bool | True | 启用Rerank |
| conversation_history | list | [] | 对话历史（Web Console自动构建） |

## 性能优化

### 内存优化

1. **调整并发参数：**
```python
rag = LightRAG(
    max_parallel_insert=2,  # 降低并发数
    llm_model_max_async=2
)
```

2. **启用LLM缓存：**
```python
rag = LightRAG(
    enable_llm_cache=True,
    enable_llm_cache_for_entity_extract=True
)
```

### 查询优化

1. **调整检索参数：**
```python
param = QueryParam(
    mode="mix",
    top_k=40,  # 降低检索数量
    chunk_top_k=15,
    enable_rerank=True
)
```

2. **使用合适的查询模式：**
- 简单查询：使用naive模式
- 细节查询：使用local模式
- 全局查询：使用global模式
- 综合查询：使用hybrid或mix模式

### 存储优化

1. **定期清理缓存：**
```python
await rag.aclear_cache()
```

2. **合理设置工作目录：**
- 使用SSD存储
- 定期备份重要数据
- 避免在网络驱动器上运行

## 常见问题

### Q1: 如何选择查询模式？

**A:** 根据查询需求选择：
- **需要具体细节**：使用local模式
- **需要全局理解**：使用global模式
- **需要平衡细节和全局**：使用hybrid模式
- **一般查询**：使用mix模式（推荐）
- **简单查询或测试**：使用naive模式

### Q2: 如何处理大规模文档？

**A:** 建议采取以下措施：
1. 分批插入文档，避免一次性插入过多
2. 调整并发参数，降低内存占用
3. 定期清理LLM缓存
4. 考虑使用更强大的LLM模型

### Q3: 如何自定义Embedding模型？

**A:** 通过`EmbeddingFunc`自定义：
```python
from lightrag.utils import EmbeddingFunc
import numpy as np

async def custom_embed(texts: list[str]) -> np.ndarray:
    # 您的自定义embedding逻辑
    return embeddings

embedding_func = EmbeddingFunc(
    embedding_dim=768,
    max_token_size=512,
    model_name="custom-model",
    func=custom_embed
)
```

### Q4: 如何使用其他OpenAI兼容API？

**A:** 只需修改`base_url`参数：
```python
llm_model_func=lambda prompt, **kwargs: openai_complete_if_cache(
    "model-name",
    prompt,
    api_key="your-key",
    base_url="https://your-endpoint.com/v1",
    **kwargs
)
```

### Q5: 如何提高查询质量？

**A:** 建议采取以下措施：
1. 使用mix或hybrid查询模式
2. 启用Rerank功能
3. 调整top_k和chunk_top_k参数
4. 使用更强大的LLM模型
5. 优化文档分块大小

### Q6: 数据存储在哪里？

**A:** 所有数据存储在`working_dir`指定的目录中：
- JSON文件存储文档和文本块
- NanoVectorDB存储向量
- NetworkX存储知识图谱

### Q7: 如何备份数据？

**A:** 直接备份`working_dir`目录即可：
```bash
cp -r ./rag_storage ./rag_storage_backup
```

## 最佳实践

### 1. 文档处理

- **合理分块**：根据文档特点调整`chunk_token_size`
- **批量插入**：使用批量插入提高效率
- **文档去重**：插入前检查是否已存在

### 2. 查询优化

- **选择合适的模式**：根据查询类型选择合适的查询模式
- **调整参数**：根据实际需求调整检索参数
- **启用缓存**：启用LLM缓存提高响应速度

### 3. 知识图谱管理

- **定期维护**：定期检查和清理无效实体和关系
- **合并重复**：合并重复的实体和关系
- **更新描述**：及时更新实体和关系的描述

### 4. 性能监控

- **监控内存**：监控内存使用情况
- **监控响应时间**：监控查询响应时间
- **定期清理**：定期清理缓存和临时文件

## 注意事项

### 重要提示

1. **初始化要求**：创建LightRAG实例后，必须调用`await rag.initialize_storages()`
2. **资源清理**：使用完毕后，必须调用`await rag.finalize_storages()`
3. **API密钥安全**：不要将API密钥硬编码在代码中，使用环境变量
4. **数据备份**：定期备份`working_dir`目录
5. **并发控制**：合理设置并发参数，避免资源耗尽

### 限制说明

1. **文档规模**：建议不超过10000个文档
2. **内存要求**：建议至少4GB可用内存
3. **存储格式**：仅支持纯文本输入
4. **LLM要求**：需要支持OpenAI兼容API的LLM服务

### 错误处理

1. **初始化错误**：确保调用了`initialize_storages()`
2. **API错误**：检查API密钥和网络连接
3. **内存错误**：降低并发参数或增加内存
4. **存储错误**：检查磁盘空间和权限

## 开发指南

### 项目结构

项目采用清晰的模块化设计：
- `lightrag/` - 核心代码目录
- `examples/` - 示例代码

### 代码规范

- 遵循 PEP 8 编码规范
- 使用类型注解
- 编写文档字符串
- 保持代码简洁

### 开发环境设置

1. 克隆项目：
```bash
git clone https://github.com/yourusername/lightrag-lite.git
cd lightrag-lite
```

2. 安装依赖：
```bash
pip install -e .
```

3. 配置环境变量：
```bash
cp .env.example .env
# 编辑 .env 文件，填入您的 API Key
```

### 贡献指南

1. Fork 项目
2. 创建特性分支
3. 提交变更
4. 推送到分支
5. 创建 Pull Request

## 版本信息

- **当前版本**：1.1.0
- **Python 要求**：3.10+
- **许可协议**：MIT License

## 版本更新日志

### v1.1.0 (2026-04-19)

#### 新增功能
- ✨ 新增 Web Console 图形化管理界面
- ✨ 新增会话管理功能，支持聊天式查询体验
- ✨ 新增持久化摘要机制，优化长对话处理
- ✨ 新增图谱可视化功能，支持 SVG 画布渲染
- ✨ 新增 Bypass 查询模式

#### 优化改进
- 🚀 优化查询工作台界面，提供更好的用户体验
- 🚀 优化会话上下文构建，自动组装历史消息
- 🚀 完善 API 端点，支持完整的 CRUD 操作

#### 文档更新
- 📝 新增 Web Console 功能说明
- 📝 新增会话管理功能说明
- 📝 更新 API 参考文档
- 📝 更新系统架构图

### v1.0.0 (2026-04-08)

#### 新增功能
- ✨ 新增 `utils_graph.py` 模块，提供完整的知识图谱管理功能
- ✨ 支持实体的创建、编辑、删除、合并操作
- ✨ 支持关系的创建、编辑、删除操作
- ✨ 支持获取实体和关系的详细信息

#### 优化改进
- 🚀 移除测试代码，简化项目结构
- 🚀 优化依赖管理，移除测试依赖
- 🚀 更新项目文档，提高可读性

#### 文档更新
- 📝 更新项目结构说明
- 📝 完善知识图谱管理功能文档
- 📝 更新开发指南
- 📝 添加版本更新日志

## 技术支持

### 获取帮助

- **项目位置**：`d:\commonly used\LightRAG-main\lightrag_lite\`
- **示例代码**：`examples/` 目录
- **配置示例**：`.env.example` 文件
- **项目文档**：`README.md` 文件

### 常见问题

如遇到问题，请参考：
1. 本文档的"常见问题"章节
2. `examples/` 目录中的示例代码
3. `.env.example` 文件中的配置说明

---

**最后更新时间**：2026-04-19
