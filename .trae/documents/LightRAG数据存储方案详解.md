# LightRAG数据存储方案详解

> **版本**：LightRAG Lite 1.1.0
> **更新日期**：2026-04-19
> **文档定位**：全面解析LightRAG的数据存储架构、文件内容和配置方法

---

## 目录

- [1. 存储架构概览](#1-存储架构概览)
- [2. 五种存储类型详解](#2-五种存储类型详解)
- [3. 默认存储文件详解](#3-默认存储文件详解)
- [4. 存储方案建议](#4-存储方案建议)

---

## 1. 存储架构概览

### 1.1 存储层次结构

LightRAG采用五层存储架构，每层负责不同类型的数据：

```
┌─────────────────────────────────────────────────────────┐
│                    LightRAG Storage                      │
├─────────────────────────────────────────────────────────┤
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐ │
│  │  KV Storage  │  │Vector Storage│  │Graph Storage │ │
│  │  (键值存储)   │  │ (向量存储)    │  │ (图存储)      │ │
│  └──────────────┘  └──────────────┘  └──────────────┘ │
│  ┌──────────────┐  ┌──────────────┐                    │
│  │Doc Status    │  │Session Storage│                    │
│  │Storage       │  │(会话存储)      │                    │
│  │(文档状态存储) │  │              │                    │
│  └──────────────┘  └──────────────┘                    │
└─────────────────────────────────────────────────────────┘
```

### 1.2 存储类型对比

| 存储类型 | 默认存储方案 | 文件格式 | 主要用途 | 数据特点 |
|---------|----------------|---------|---------|---------|
| **KV存储** | JsonKVStorage（自定义类） | JSON | 文档、实体、关系、缓存 | 键值对，结构化数据 |
| **向量存储** | NanoVectorDBStorage（自定义类） | JSON | 向量索引 | 高维向量，相似度搜索 |
| **图存储** | NetworkXStorage（自定义类） | GraphML | 知识图谱 | 节点和边，图结构 |
| **文档状态存储** | JsonDocStatusStorage（自定义类） | JSON | 文档处理状态 | 状态跟踪，元数据 |
| **会话存储** | JSON文件存储 | JSON | Web Console 会话管理 | 会话数据、消息历史、持久摘要 |

当前项目五种存储类型都是依赖自定义类的处理逻辑将不同数据存为json或graphml格式的文件，本质上都是文件存储。



### 1.3 数据流向

```
文档插入流程：
原始文档 → 文档状态存储 → KV存储(文档) → KV存储(块) → 向量存储(块向量)
                                    ↓
                              实体提取 → KV存储(实体) → 向量存储(实体向量)
                                    ↓
                              关系提取 → KV存储(关系) → 向量存储(关系向量)
                                    ↓
                              图构建 → 图存储(知识图谱)
```

---

## 2. 五种存储类型详解

### 2.1 KV存储（Key-Value Storage）

#### 作用
存储 文档、文本块、实体、关系、缓存 等数据经过 lightrag-lite 处理之后的结构化数据（包含相应字段值）。

#### 默认实现
- **类名**：`JsonKVStorage`
- **文件位置**：`lightrag/kg/json_kv_impl.py`
- **存储格式**：JSON文件
- **文件命名**：`kv_store_{namespace}.json`

#### 核心方法
```python
class JsonKVStorage(BaseKVStorage):
    async def initialize(self):
        """初始化存储，加载JSON文件到内存"""
        
    async def get_by_id(self, id: str) -> dict | None:
        """根据ID获取数据"""
        
    async def get_by_ids(self, ids: list[str]) -> list[dict]:
        """批量获取数据"""
        
    async def filter_keys(self, keys: set[str]) -> set[str]:
        """过滤存在的键"""
        
    async def upsert(self, data: dict[str, dict]):
        """插入或更新数据"""
        
    async def index_done_callback(self):
        """持久化数据到磁盘"""
```

#### 特点
- ✅ **简单易用**：JSON格式，易于查看和调试
- ✅ **零配置**：无需额外数据库依赖
- ✅ **跨平台**：纯文本文件，可跨平台迁移
- ⚠️ **性能限制**：全量加载到内存，适合中小规模数据
- ⚠️ **并发限制**：文件锁机制，多进程写入需协调

---

### 2.2 向量存储（Vector Storage）

#### 作用
存储文本块、实体、关系的向量表示，支持语义相似度检索。

#### 默认实现
- **类名**：`NanoVectorDBStorage`
- **文件位置**：`lightrag/kg/nano_vector_db_impl.py`
- **存储格式**：JSON文件（包含向量数据）
- **文件命名**：`vdb_{namespace}.json`

#### 核心方法
```python
class NanoVectorDBStorage(BaseVectorStorage):
    async def initialize(self):
        """初始化向量数据库"""
        
    async def query(self, query: str, top_k: int) -> list[dict]:
        """向量相似度查询"""
        
    async def upsert(self, data: dict[str, dict]):
        """插入或更新向量"""
        
    async def index_done_callback(self):
        """持久化向量数据到磁盘"""
```

#### 特点
- ✅ **轻量级**：基于NanoVectorDB，无需外部依赖
- ✅ **高效检索**：支持余弦相似度检索
- ✅ **自动压缩**：向量数据使用base64+zlib压缩
- ⚠️ **向量维度**：需与embedding模型匹配
- ⚠️ **内存占用**：向量数据占用内存较大

#### 向量数据格式
```json
{
  "embedding_dim": 1024,
  "data": [
    {
      "__id__": "chunk-xxx",
      "__created_at__": 1775651045,
      "content": "文本内容",
      "vector": "eJwN0ol7jGcCAHAaQYQcksgkZibf9X7f+81M..." // base64压缩
    }
  ]
}
```

---

### 2.3 图存储（Graph Storage）

#### 作用
存储知识图谱的节点（实体）和边（关系），支持图遍历和查询。

#### 默认实现
- **类名**：`NetworkXStorage`
- **文件位置**：`lightrag/kg/networkx_impl.py`
- **存储格式**：GraphML（XML格式）
- **文件命名**：`graph_{namespace}.graphml`

#### 核心方法
```python
class NetworkXStorage(BaseGraphStorage):
    async def initialize(self):
        """初始化图存储"""
        
    async def has_node(self, node_id: str) -> bool:
        """检查节点是否存在"""
        
    async def has_edge(self, source_node_id: str, target_node_id: str) -> bool:
        """检查边是否存在"""
        
    async def get_node(self, node_id: str) -> dict:
        """获取节点数据"""
        
    async def get_edge(self, source_node_id: str, target_node_id: str) -> dict:
        """获取边数据"""
        
    async def upsert_node(self, node_id: str, node_data: dict):
        """插入或更新节点"""
        
    async def upsert_edge(self, source_node_id: str, target_node_id: str, edge_data: dict):
        """插入或更新边"""
        
    async def index_done_callback(self):
        """持久化图数据到磁盘"""
```

#### 特点
- ✅ **图遍历**：支持深度优先、广度优先遍历
- ✅ **图算法**：支持最短路径、连通分量等算法
- ✅ **可视化**：GraphML格式可导入Gephi等工具
- ⚠️ **内存占用**：全图加载到内存
- ⚠️ **性能限制**：大规模图性能下降

#### GraphML格式示例
```xml
<?xml version="1.0" encoding="UTF-8"?>
<graphml>
  <graph id="G" edgedefault="undirected">
    <node id="LightRAG">
      <data key="entity_type">Artifact</data>
      <data key="description">LightRAG is a RAG framework</data>
    </node>
    <edge source="LightRAG" target="Knowledge Graph">
      <data key="description">uses</data>
      <data key="weight">1.0</data>
    </edge>
  </graph>
</graphml>
```

---

### 2.4 文档状态存储（Document Status Storage）

#### 作用
跟踪文档的处理状态，防止重复处理，记录处理历史。

#### 默认实现
- **类名**：`JsonDocStatusStorage`
- **文件位置**：`lightrag/kg/json_doc_status_impl.py`
- **存储格式**：JSON文件
- **文件命名**：`kv_store_doc_status.json`

#### 核心方法
```python
class JsonDocStatusStorage(BaseDocStatusStorage):
    async def get_docs_by_status(self, status: str) -> list[dict]:
        """根据状态获取文档"""
        
    async def get_doc_status(self, doc_id: str) -> dict | None:
        """获取文档状态"""
        
    async def upsert_doc_status(self, doc_id: str, status_data: dict):
        """更新文档状态"""
```

#### 特点
- ✅ **状态跟踪**：记录文档处理进度
- ✅ **去重机制**：防止重复处理相同文档
- ✅ **错误恢复**：记录失败文档，支持重试
- ✅ **元数据**：记录处理时间、块数量等信息

---

### 2.5 会话存储（Session Storage）

#### 作用
存储 Web Console 查询工作台的会话数据，包括消息历史、持久化摘要等，支持聊天式查询体验。

#### 默认实现
- **存储方式**：JSON文件存储
- **文件位置**：`{working_dir}/_web_sessions/`
- **存储格式**：JSON文件
- **文件命名**：`{session_id}.json`

#### 存储位置
```
{working_dir}/_web_sessions/
├── {session_id}.json      # 会话数据文件
├── {session_id}.json      # 会话数据文件
└── sessions_index.json    # 会话索引文件
```

#### 会话数据结构
```json
{
  "session_id": "session-xxx",
  "title": "会话标题",
  "persistent_summary": "持久化摘要内容",
  "persistent_summary_updated_at": "2026-04-19T10:00:00",
  "summary_message_upto": 5,
  "messages": [
    {
      "role": "user",
      "content": "用户消息"
    },
    {
      "role": "assistant",
      "content": "助手回复"
    }
  ],
  "workspace": "default",
  "created_at": "2026-04-19T09:00:00",
  "updated_at": "2026-04-19T10:30:00",
  "message_count": 10
}
```

#### 字段说明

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

#### 会话索引文件
```json
{
  "sessions": [
    {
      "session_id": "session-xxx",
      "title": "会话标题",
      "workspace": "default",
      "created_at": "2026-04-19T09:00:00",
      "updated_at": "2026-04-19T10:30:00",
      "message_count": 10
    }
  ],
  "updated_at": "2026-04-19T10:30:00"
}
```

#### 特点
- ✅ **会话管理**：支持多会话创建、切换、删除
- ✅ **持久化摘要**：压缩长对话历史，减少 token 消耗
- ✅ **自动上下文构建**：查询时自动组装历史消息
- ✅ **工作区隔离**：会话与工作区关联

#### 持久化摘要机制

**设计目的**：
- 压缩长对话历史，减少 token 消耗
- 保留关键信息，避免上下文溢出

**触发条件**：
- 消息数量超过阈值时自动触发
- 用户手动触发

**摘要边界**：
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

## 3. 默认存储文件详解

### 3.1 存储文件清单

```
rag_storage/default/
├── kv_store_full_docs.json              # 完整文档存储
├── kv_store_text_chunks.json            # 文本块存储
├── kv_store_full_entities.json          # 实体存储
├── kv_store_full_relations.json         # 关系存储
├── kv_store_entity_chunks.json          # 实体-块映射
├── kv_store_relation_chunks.json        # 关系-块映射
├── kv_store_llm_response_cache.json     # LLM响应缓存
├── kv_store_doc_status.json             # 文档状态
├── vdb_chunks.json                      # 块向量索引
├── vdb_entities.json                    # 实体向量索引
├── vdb_relationships.json               # 关系向量索引
├── graph_chunk_entity_relation.graphml  # 知识图谱
└── _web_sessions/                       # 会话存储目录
    ├── {session_id}.json                # 会话数据文件
    └── sessions_index.json              # 会话索引文件
```

---

### 3.2 KV存储文件详解

#### 3.2.1 kv_store_full_docs.json

**作用**：存储完整的原始文档内容

**数据结构**：
```json
{
  "doc-{hash}": {
    "content": "完整的文档文本内容",
    "file_path": "文档来源路径",
    "create_time": 1775651045,
    "update_time": 1775651045,
    "_id": "doc-{hash}"
  }
}
```

**字段说明**：
- `content`：文档的完整文本内容
- `file_path`：文档的来源路径（如"unknown_source"、"README.md"）
- `create_time`：文档创建时间（Unix时间戳）
- `update_time`：文档最后更新时间
- `_id`：文档唯一标识符（格式：`doc-{content_hash}`）

**用途**：
- 文档去重：通过内容hash判断是否重复
- 文档检索：支持全文检索
- 文档删除：删除文档时需要此文件

---

#### 3.2.2 kv_store_text_chunks.json

**作用**：存储文档分块后的文本块

**数据结构**：
```json
{
  "chunk-{hash}": {
    "tokens": 1200,
    "content": "文本块内容",
    "chunk_order_index": 0,
    "full_doc_id": "doc-{hash}",
    "file_path": "文档来源路径",
    "llm_cache_list": [
      "default:extract:{hash}",
      "default:extract:{hash}"
    ],
    "create_time": 1775651045,
    "update_time": 1775651177,
    "_id": "chunk-{hash}"
  }
}
```

**字段说明**：
- `tokens`：文本块的token数量
- `content`：文本块的实际内容
- `chunk_order_index`：块在文档中的顺序索引（从0开始）
- `full_doc_id`：所属文档的ID
- `file_path`：文档来源路径
- `llm_cache_list`：与此块相关的LLM缓存键列表
- `create_time`：块创建时间
- `update_time`：块最后更新时间
- `_id`：块唯一标识符（格式：`chunk-{content_hash}`）

**用途**：
- 向量检索：查询时返回相关文本块
- 上下文构建：为LLM提供上下文
- 实体提取：从文本块中提取实体和关系

---

#### 3.2.3 kv_store_full_entities.json

**作用**：存储实体的详细信息和关联的文本块

**数据结构**：
```json
{
  "doc-{hash}": {
    "entity_names": [
      "LightRAG",
      "Knowledge Graph",
      "Query Modes"
    ],
    "count": 9,
    "create_time": 1775651181,
    "update_time": 1775651181,
    "_id": "doc-{hash}"
  }
}
```

**字段说明**：
- `entity_names`：从该文档中提取的所有实体名称列表
- `count`：实体数量
- `create_time`：实体创建时间
- `update_time`：实体最后更新时间
- `_id`：关联的文档ID

**用途**：
- 实体查询：快速查找文档中的所有实体
- 实体管理：支持实体的增删改查
- 图谱构建：为知识图谱提供节点

**注意**：实际的实体详细信息（描述、类型等）存储在图存储中。

---

#### 3.2.4 kv_store_full_relations.json

**作用**：存储关系的详细信息和关联的文本块

**数据结构**：
```json
{
  "doc-{hash}": {
    "relation_pairs": [
      ["LightRAG", "Knowledge Graph"],
      ["LightRAG", "Query Modes"]
    ],
    "count": 7,
    "create_time": 1775651181,
    "update_time": 1775651181,
    "_id": "doc-{hash}"
  }
}
```

**字段说明**：
- `relation_pairs`：关系对列表，每个元素是`[源实体, 目标实体]`
- `count`：关系数量
- `create_time`：关系创建时间
- `update_time`：关系最后更新时间
- `_id`：关联的文档ID

**用途**：
- 关系查询：快速查找文档中的所有关系
- 关系管理：支持关系的增删改查
- 图谱构建：为知识图谱提供边

**注意**：实际的关系详细信息（描述、权重等）存储在图存储中。

---

#### 3.2.5 kv_store_entity_chunks.json

**作用**：存储实体与文本块的映射关系

**数据结构**：
```json
{
  "实体名称": {
    "chunk_ids": [
      "chunk-{hash1}",
      "chunk-{hash2}"
    ],
    "create_time": 1775651181,
    "update_time": 1775651181
  }
}
```

**字段说明**：
- `chunk_ids`：包含该实体的文本块ID列表
- `create_time`：映射创建时间
- `update_time`：映射最后更新时间

**用途**：
- 实体溯源：查找实体来自哪些文本块
- 上下文检索：查询时获取实体的原始上下文
- 实体删除：删除实体时清理相关块

---

#### 3.2.6 kv_store_relation_chunks.json

**作用**：存储关系与文本块的映射关系

**数据结构**：
```json
{
  "源实体<SEP>关系<SEP>目标实体": {
    "chunk_ids": [
      "chunk-{hash1}",
      "chunk-{hash2}"
    ],
    "create_time": 1775651181,
    "update_time": 1775651181
  }
}
```

**字段说明**：
- 键格式：`{source}<SEP>{relation}<SEP>{target}`（使用`<SEP>`分隔）
- `chunk_ids`：包含该关系的文本块ID列表
- `create_time`：映射创建时间
- `update_time`：映射最后更新时间

**用途**：
- 关系溯源：查找关系来自哪些文本块
- 上下文检索：查询时获取关系的原始上下文
- 关系删除：删除关系时清理相关块

---

#### 3.2.7 kv_store_llm_response_cache.json

**作用**：缓存LLM的响应结果，避免重复调用

**数据结构**：
```json
{
  "default:extract:{hash}": {
    "return": "entity<|#|>LightRAG<|#|>Artifact<|#|>描述...",
    "cache_type": "extract",
    "chunk_id": "chunk-{hash}",
    "original_prompt": "完整的提示词内容...",
    "queryparam": null,
    "create_time": 1775651126,
    "update_time": 1775651126,
    "_id": "default:extract:{hash}"
  },
  "local:keywords:{hash}": {
    "return": "{\"high_level_keywords\": [...], \"low_level_keywords\": [...]}",
    "cache_type": "keywords",
    "chunk_id": null,
    "original_prompt": "查询问题",
    "queryparam": {
      "mode": "local",
      "response_type": "Multiple Paragraphs",
      "top_k": 60
    },
    "create_time": 1775651126,
    "update_time": 1775651126,
    "_id": "local:keywords:{hash}"
  }
}
```

**字段说明**：
- 键格式：`{workspace}:{cache_type}:{hash}`
- `return`：LLM返回的结果
- `cache_type`：缓存类型（`extract`实体提取、`keywords`关键词提取等）
- `chunk_id`：关联的文本块ID（可为null）
- `original_prompt`：原始的提示词或查询问题
- `queryparam`：查询参数（仅查询缓存有）
- `create_time`：缓存创建时间
- `update_time`：缓存最后更新时间
- `_id`：缓存唯一标识符

**用途**：
- 成本节约：避免重复调用LLM API
- 性能提升：直接返回缓存结果
- 调试分析：查看LLM的响应内容

**缓存类型**：
- `extract`：实体提取缓存
- `keywords`：关键词提取缓存
- `query`：查询回答缓存

---

#### 3.2.8 kv_store_doc_status.json

**作用**：跟踪文档的处理状态和历史

**数据结构**：
```json
{
  "doc-{hash}": {
    "status": "processed",
    "chunks_count": 9,
    "chunks_list": [
      "chunk-{hash1}",
      "chunk-{hash2}"
    ],
    "content_summary": "文档内容摘要...",
    "content_length": 22177,
    "created_at": "2026-04-08T16:29:21.038126+00:00",
    "updated_at": "2026-04-08T16:35:03.189495+00:00",
    "file_path": "README.md",
    "track_id": "insert_20260409_002921_ea9a082d",
    "metadata": {
      "processing_start_time": 1775665761,
      "processing_end_time": 1775666103
    }
  },
  "dup-{hash}": {
    "status": "failed",
    "content_summary": "[DUPLICATE] Original document: doc-{hash}",
    "content_length": 22177,
    "chunks_count": 0,
    "chunks_list": [],
    "created_at": "2026-04-08T16:38:59.395379+00:00",
    "updated_at": "2026-04-08T16:38:59.395379+00:00",
    "file_path": "README.md",
    "track_id": "insert_20260409_003859_01d13dfb",
    "error_msg": "Content already exists. Original doc_id: doc-{hash}, Status: processed",
    "metadata": {
      "is_duplicate": true,
      "original_doc_id": "doc-{hash}",
      "original_track_id": "insert_20260409_002921_ea9a082d"
    }
  }
}
```

**字段说明**：
- `status`：文档状态（`processed`已处理、`failed`失败、`pending`待处理）
- `chunks_count`：分块数量
- `chunks_list`：块ID列表
- `content_summary`：内容摘要（前200字符）
- `content_length`：内容长度（字符数）
- `created_at`：创建时间（ISO格式）
- `updated_at`：最后更新时间
- `file_path`：文档来源路径
- `track_id`：追踪ID（格式：`insert_{timestamp}_{random}`）
- `metadata`：元数据（处理时间、重复信息等）
- `error_msg`：错误信息（仅失败状态）

**用途**：
- 去重检查：防止重复处理相同文档
- 状态跟踪：监控文档处理进度
- 错误恢复：识别失败文档，支持重试
- 历史记录：记录文档处理历史

---

### 3.3 向量存储文件详解

#### 3.3.1 vdb_chunks.json

**作用**：存储文本块的向量索引

**数据结构**：
```json
{
  "embedding_dim": 1024,
  "data": [
    {
      "__id__": "chunk-{hash}",
      "__created_at__": 1775651045,
      "content": "文本块内容",
      "full_doc_id": "doc-{hash}",
      "file_path": "文档来源",
      "vector": "eJwN0ol7jGcCAHAaQYQcksgkZibf9X7f+81M..."
    }
  ]
}
```

**字段说明**：
- `embedding_dim`：向量维度（需与embedding模型匹配）
- `data`：向量数据列表
  - `__id__`：文本块ID
  - `__created_at__`：创建时间
  - `content`：文本块内容（用于显示）
  - `full_doc_id`：所属文档ID
  - `file_path`：文档来源路径
  - `vector`：文本块内容的向量数据（对content字段进行embedding得到的向量，base64+zlib压缩）

**用途**：
- 向量检索：根据查询向量找到相似的文本块
- 语义搜索：支持语义级别的文本检索
- Naive模式：纯向量检索模式的数据源

---

#### 3.3.2 vdb_entities.json

**作用**：存储实体的向量索引

**数据结构**：
```json
{
  "embedding_dim": 1024,
  "data": [
    {
      "__id__": "实体名称",
      "__created_at__": 1775651181,
      "content": "实体描述",
      "entity_type": "Artifact",
      "vector": "eJwN0ol7jGcCAHAaQYQcksgkZibf9X7f+81M..."
    }
  ]
}
```

**字段说明**：
- `embedding_dim`：向量维度
- `data`：向量数据列表
  - `__id__`：实体名称
  - `__created_at__`：创建时间
  - `content`：实体描述（用于向量化）
  - `entity_type`：实体类型
  - `vector`：实体描述的向量数据（对content字段进行embedding得到的向量）

**用途**：
- 实体检索：Local模式中检索相关实体
- 实体去重：通过向量相似度判断实体是否重复
- 实体推荐：推荐相关实体

---

#### 3.3.3 vdb_relationships.json

**作用**：存储关系的向量索引

**数据结构**：
```json
{
  "embedding_dim": 1024,
  "data": [
    {
      "__id__": "源实体<SEP>关系<SEP>目标实体",
      "__created_at__": 1775651181,
      "content": "关系描述",
      "keywords": "关键词",
      "weight": 1.0,
      "vector": "eJwN0ol7jGcCAHAaQYQcksgkZibf9X7f+81M..."
    }
  ]
}
```

**字段说明**：
- `embedding_dim`：向量维度
- `data`：向量数据列表
  - `__id__`：关系键（格式：`{source}<SEP>{relation}<SEP>{target}`）
  - `__created_at__`：创建时间
  - `content`：关系描述（用于向量化）
  - `keywords`：关系关键词
  - `weight`：关系权重
  - `vector`：关系描述的向量数据（对content字段进行embedding得到的向量）

**用途**：
- 关系检索：Global模式中检索相关关系
- 关系推荐：推荐相关关系
- 图谱遍历：辅助图谱遍历

---

### 3.4 图存储文件详解

#### 3.4.1 graph_chunk_entity_relation.graphml

**作用**：存储完整的知识图谱结构

**文件格式**：GraphML（基于XML的图描述语言）

**数据结构**：
```xml
<?xml version="1.0" encoding="UTF-8"?>
<graphml>
  <key id="entity_type" for="node" attr.name="entity_type" attr.type="string"/>
  <key id="description" for="node" attr.name="description" attr.type="string"/>
  <key id="source_id" for="node" attr.name="source_id" attr.type="string"/>
  <key id="description" for="edge" attr.name="description" attr.type="string"/>
  <key id="keywords" for="edge" attr.name="keywords" attr.type="string"/>
  <key id="weight" for="edge" attr.name="weight" attr.type="double"/>
  <key id="source_id" for="edge" attr.name="source_id" attr.type="string"/>
  
  <graph id="G" edgedefault="undirected">
    <!-- 节点（实体） -->
    <node id="LightRAG">
      <data key="entity_type">Artifact</data>
      <data key="description">LightRAG is a simple and fast RAG framework</data>
      <data key="source_id">["chunk-xxx"]</data>
    </node>
    
    <!-- 边（关系） -->
    <edge source="LightRAG" target="Knowledge Graph">
      <data key="description">LightRAG uses Knowledge Graph</data>
      <data key="keywords">tool usage, enhancement strategy</data>
      <data key="weight">1.0</data>
      <data key="source_id">["chunk-xxx"]</data>
    </edge>
  </graph>
</graphml>
```

**节点属性**：
- `id`：实体名称（唯一标识）
- `entity_type`：实体类型（Person、Organization、Concept等）
- `description`：实体描述
- `source_id`：来源文本块ID列表（JSON格式）

**边属性**：
- `source`：源实体名称
- `target`：目标实体名称
- `description`：关系描述
- `keywords`：关系关键词
- `weight`：关系权重（数值）
- `source_id`：来源文本块ID列表（JSON格式）

**用途**：
- 图遍历：Local/Global/Hybrid/Mix模式的图谱遍历
- 图算法：最短路径、社区发现等
- 可视化：导入Gephi、Cytoscape等工具
- 图分析：图谱统计分析

**可视化工具**：
- **Gephi**：开源图可视化工具
- **Cytoscape**：生物网络分析工具
- **yEd**：通用图编辑器
- **Neo4j Browser**：Neo4j自带可视化

---

## 4. 存储方案建议

### 4.1 KV存储方案建议

#### JsonKVStorage（默认推荐）

**存储本质**：JSON文件存储
- 数据以JSON格式存储在本地文件中（`kv_store_*.json`）
- 全量加载到内存中进行查询和更新
- 简单的键值对结构，易于查看和调试
- 无需外部数据库服务

**适用场景**：
- ✅ 个人项目、原型开发
- ✅ 小团队内部工具
- ✅ 文档数量 < 10,000
- ✅ 单机部署
- ✅ 快速验证想法
- ✅ 无需专业运维

**推荐理由**：
- 零配置，开箱即用
- JSON格式易于查看和调试
- 无需额外依赖
- 易于备份和迁移

**性能指标**：
- 文档数量：1 - 10,000
- 内存占用：< 2GB
- 查询延迟：< 100ms
- 写入速度：100-500 docs/min

---

#### RedisKVStorage

**存储本质**：内存数据库存储
- 数据存储在Redis内存数据库中
- 支持跨进程、跨机器共享数据
- 支持RDB和AOF持久化机制
- 需要独立部署Redis服务

**适用场景**：
- ✅ 企业级应用
- ✅ 多进程/多机器部署
- ✅ 文档数量 > 10,000
- ✅ 需要高性能读写
- ✅ 需要数据持久化
- ✅ 有专业运维团队

**推荐理由**：
- 高性能内存数据库
- 支持分布式部署
- 丰富的数据结构
- 成熟的生态系统

**性能指标**：
- 文档数量：10,000 - 1,000,000+
- 内存占用：根据数据量动态调整
- 查询延迟：< 10ms
- 写入速度：1000-5000 docs/min

**部署要求**：
- Redis服务器：至少4GB内存
- 网络：低延迟网络连接
- 运维：需要Redis运维经验

---

### 4.2 向量存储方案建议

#### NanoVectorDBStorage（默认推荐）

**存储本质**：JSON文件存储
- 向量数据以JSON格式存储在本地文件中（`vdb_*.json`）
- 向量数据经过base64编码和zlib压缩后存储
- 全量加载到内存中进行检索
- 无需外部数据库服务

**适用场景**：
- ✅ 中小规模向量检索
- ✅ 文档数量 < 50,000
- ✅ 单机部署
- ✅ 原型开发和测试
- ✅ 资源受限环境

**推荐理由**：
- 轻量级，无外部依赖
- 自动向量压缩
- 足够的检索性能
- 易于使用和调试

**性能指标**：
- 向量数量：1 - 50,000
- 向量维度：512 - 3072
- 检索延迟：< 200ms
- 内存占用：向量数量 × 维度 × 4字节

---

#### MilvusVectorDBStorage

**存储本质**：分布式向量数据库存储
- 向量数据存储在Milvus分布式向量数据库中
- 支持多种索引类型（IVF、HNSW、ANNOY等）
- 数据持久化到磁盘，支持分布式部署
- 需要独立部署Milvus服务

**适用场景**：
- ✅ 大规模向量检索（百万级以上）
- ✅ 需要高性能向量搜索
- ✅ 分布式部署
- ✅ 企业级生产环境
- ✅ 需要多种索引类型

**推荐理由**：
- 专为向量检索优化
- 支持分布式扩展
- 丰富的索引类型
- 云原生架构

**性能指标**：
- 向量数量：100,000 - 100,000,000+
- 向量维度：128 - 2048
- 检索延迟：< 50ms
- 吞吐量：10,000+ QPS

**部署要求**：
- 服务器：至少8核CPU，32GB内存
- 存储：SSD推荐
- 运维：需要Milvus运维经验

---

#### QdrantVectorDBStorage

**存储本质**：云原生向量数据库存储
- 向量数据存储在Qdrant向量数据库中
- Rust实现，高性能且内存安全
- 支持丰富的过滤条件和负载均衡
- 需要独立部署Qdrant服务

**适用场景**：
- ✅ 中大规模向量检索
- ✅ 需要高性能和易用性平衡
- ✅ 云原生部署
- ✅ 需要过滤查询

**推荐理由**：
- 高性能且易用
- 支持丰富的过滤条件
- Rust实现，性能优异
- 良好的云原生支持

**性能指标**：
- 向量数量：10,000 - 10,000,000
- 向量维度：128 - 2048
- 检索延迟：< 100ms
- 吞吐量：5,000+ QPS

**部署要求**：
- 服务器：至少4核CPU，16GB内存
- 存储：SSD推荐
- 运维：中等运维要求

---

### 4.3 图存储方案建议

#### NetworkXStorage（默认推荐）

**存储本质**：GraphML文件存储
- 图数据以GraphML格式（XML）存储在本地文件中
- 全图加载到内存中进行遍历和查询
- 支持丰富的图算法（最短路径、连通分量等）
- 无需外部数据库服务

**适用场景**：
- ✅ 中小规模知识图谱
- ✅ 节点数量 < 100,000
- ✅ 单机部署
- ✅ 研究和原型开发
- ✅ 需要图算法支持

**推荐理由**：
- Python原生，易于使用
- 丰富的图算法库
- GraphML格式易于可视化
- 无需额外依赖

**性能指标**：
- 节点数量：1 - 100,000
- 边数量：1 - 500,000
- 图遍历延迟：< 500ms
- 内存占用：节点数 × 1KB + 边数 × 0.5KB

---

#### Neo4JStorage

**存储本质**：专业图数据库存储
- 图数据存储在Neo4j图数据库中
- 支持Cypher查询语言，强大的图查询能力
- 数据持久化到磁盘，支持分布式部署
- 需要独立部署Neo4j服务

**适用场景**：
- ✅ 大规模知识图谱
- ✅ 节点数量 > 100,000
- ✅ 需要复杂图查询（Cypher）
- ✅ 企业级生产环境
- ✅ 需要图可视化

**推荐理由**：
- 专业图数据库
- 强大的Cypher查询语言
- 内置图算法
- 优秀的可视化工具

**性能指标**：
- 节点数量：100,000 - 100,000,000+
- 边数量：500,000 - 1,000,000,000+
- 图遍历延迟：< 100ms
- 吞吐量：10,000+ traversals/sec

**部署要求**：
- 服务器：至少4核CPU，16GB内存
- 存储：SSD必需
- 运维：需要Neo4j运维经验
- 成本：企业版收费

---

### 4.4 文档状态存储方案建议

#### JsonDocStatusStorage（默认推荐）

**存储本质**：JSON文件存储
- 文档状态数据以JSON格式存储在本地文件中
- 全量加载到内存中进行查询
- 简单的键值对结构，易于查看和调试
- 无需外部数据库服务

**适用场景**：
- ✅ 单机部署
- ✅ 文档数量 < 50,000
- ✅ 简单状态跟踪
- ✅ 无需跨进程共享

**推荐理由**：
- 与KV存储一致
- 简单易用
- 无额外依赖

---

#### RedisDocStatusStorage

**存储本质**：内存数据库存储
- 文档状态数据存储在Redis内存数据库中
- 支持跨进程、跨机器共享状态
- 原子操作保证数据一致性
- 需要独立部署Redis服务

**适用场景**：
- ✅ 多进程部署
- ✅ 需要跨进程状态共享
- ✅ 文档数量 > 50,000
- ✅ 需要高性能状态查询

**推荐理由**：
- 高性能状态存储
- 支持跨进程共享
- 原子操作保证一致性

---

### 4.5 组合方案建议

#### 方案一：轻量级单机方案（推荐新手）

```
KV存储：JsonKVStorage
向量存储：NanoVectorDBStorage
图存储：NetworkXStorage
文档状态存储：JsonDocStatusStorage

适用场景：
- 个人学习项目
- 原型验证
- 小规模应用（< 10,000文档）
- 单机部署

优势：
✅ 零配置，开箱即用
✅ 无需额外服务
✅ 易于学习和调试
✅ 资源占用少

劣势：
⚠️ 性能有限
⚠️ 不支持分布式
⚠️ 内存限制
```

---

#### 方案二：中等规模生产方案

```
KV存储：JsonKVStorage 或 RedisKVStorage
向量存储：NanoVectorDBStorage 或 QdrantVectorDBStorage
图存储：NetworkXStorage
文档状态存储：JsonDocStatusStorage 或 RedisDocStatusStorage

适用场景：
- 中型企业应用
- 文档数量 10,000 - 100,000
- 需要一定性能保障
- 可能有多个Worker进程

优势：
✅ 性能和成本平衡
✅ 可逐步升级
✅ 支持多进程

劣势：
⚠️ 需要部分运维
⚠️ 可能需要外部服务
```

---

#### 方案三：大规模企业方案

```
KV存储：RedisKVStorage
向量存储：MilvusVectorDBStorage 或 QdrantVectorDBStorage
图存储：Neo4JStorage
文档状态存储：RedisDocStatusStorage

适用场景：
- 大型企业应用
- 文档数量 > 100,000
- 需要高性能和高可用
- 分布式部署

优势：
✅ 高性能
✅ 可扩展
✅ 高可用
✅ 企业级支持

劣势：
⚠️ 复杂度高
⚠️ 运维成本高
⚠️ 资源占用大
⚠️ 部分服务收费
```

---

### 4.6 选择决策树

```
开始
  ↓
文档数量 < 10,000?
  ├─ 是 → 单机部署?
  │        ├─ 是 → 使用默认JSON方案（方案一）
  │        └─ 否 → 考虑Redis方案
  │
  └─ 否 → 文档数量 < 100,000?
           ├─ 是 → 需要多进程?
           │        ├─ 是 → Redis + NanoVectorDB + NetworkX（方案二）
           │        └─ 否 → 保持默认方案
           │
           └─ 否 → 需要分布式?
                    ├─ 是 → Redis + Milvus + Neo4j（方案三）
                    └─ 否 → Redis + Qdrant + NetworkX
```

---

### 4.7 迁移建议

#### 从JSON迁移到Redis

**迁移时机**：
- 文档数量超过10,000
- 需要多进程部署
- 查询性能成为瓶颈

**迁移步骤**：
1. 部署Redis服务
2. 修改配置使用RedisKVStorage
3. 导出JSON数据
4. 导入到Redis
5. 验证数据完整性
6. 切换生产环境

---

#### 从NanoVectorDB迁移到Milvus

**迁移时机**：
- 向量数量超过50,000
- 检索延迟超过200ms
- 需要分布式部署

**迁移步骤**：
1. 部署Milvus服务
2. 创建Collection
3. 导出向量数据
4. 批量导入Milvus
5. 构建索引
6. 切换生产环境

---

#### 从NetworkX迁移到Neo4j

**迁移时机**：
- 节点数量超过100,000
- 图遍历性能下降
- 需要复杂图查询

**迁移步骤**：
1. 部署Neo4j服务
2. 导出GraphML文件
3. 编写迁移脚本
4. 导入节点和边
5. 创建索引
6. 验证数据完整性
7. 切换生产环境

---

## 总结

### 核心要点

1. **默认方案适合大多数场景**：JSON + NanoVectorDB + NetworkX，零配置，易上手
2. **按需升级**：根据文档数量和性能需求选择合适的存储方案
3. **关注运维成本**：外部存储方案需要专业运维支持
4. **数据迁移有成本**：提前规划，避免后期大规模迁移

### 最佳实践

- ✅ 从默认方案开始，根据需求逐步升级
- ✅ 监控性能指标，及时发现瓶颈
- ✅ 定期备份数据，确保数据安全
- ✅ 测试环境验证后再迁移生产环境
- ✅ 保持配置灵活性，便于方案切换

---

> **文档结束**
>
> **存储文件总数**：12个基础文件 + 会话存储目录（8个KV + 3个向量 + 1个图 + 会话文件）
>
> **核心特点**：轻量级、零配置、易扩展
