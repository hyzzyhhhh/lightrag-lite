# README.md 系统性更新计划

## 任务目标

全面阅读并深入理解项目所有内容后，对 README.md 进行系统性更新，确保文档准确反映项目最新状态，便于大模型和新用户快速理解和使用项目。

## 当前项目状态分析

### 项目核心信息
- **项目名称**：LightRAG Lite
- **版本**：1.0.0
- **Python 要求**：3.10+
- **许可协议**：MIT License

### 项目结构（最新状态）
```
lightrag_lite/
├── lightrag/                    # 核心代码
│   ├── kg/                      # 存储实现
│   │   ├── json_kv_impl.py      # JSON KV 存储
│   │   ├── nano_vector_db_impl.py  # 向量存储
│   │   ├── networkx_impl.py     # 图存储
│   │   ├── json_doc_status_impl.py # 文档状态存储
│   │   └── shared_storage.py    # 共享存储管理
│   ├── llm/                     # LLM 接口
│   │   └── openai.py            # OpenAI 兼容 API
│   ├── __init__.py              # 包初始化
│   ├── base.py                  # 基础类和数据结构
│   ├── constants.py             # 常量定义
│   ├── exceptions.py            # 异常定义
│   ├── lightrag.py              # LightRAG 主类
│   ├── namespace.py             # 命名空间管理
│   ├── operate.py               # 核心操作函数
│   ├── prompt.py                # 提示词模板
│   ├── rerank.py                # 重排序功能
│   ├── types.py                 # 类型定义
│   ├── utils.py                 # 工具函数
│   └── utils_graph.py           # 知识图谱管理工具（新增）
├── examples/                    # 示例代码
│   ├── basic_usage.py           # 基础使用示例
│   └── knowledge_graph_management.py  # 知识图谱管理示例
├── docs/                        # 文档目录
├── .env.example                 # 环境变量示例
├── .gitignore                   # Git 忽略规则
├── pyproject.toml               # 项目配置
├── README.md                    # 项目文档
└── requirements.txt             # 依赖清单
```

### 核心依赖（最新）
```
aiohttp>=3.8.0          # 异步 HTTP 请求
networkx>=3.0           # 图数据结构
numpy>=1.24.0,<3.0.0    # 数值计算
tiktoken>=0.5.0         # Token 计数
tenacity>=8.0.0         # 重试机制
pydantic>=2.0.0         # 数据验证
python-dotenv>=1.0.0    # 环境变量管理
nano-vectordb>=0.0.1    # 轻量级向量数据库
pipmaster>=0.1.0        # 包管理工具
json-repair>=0.7.0      # JSON 修复工具
httpx>=0.24.0           # HTTP 客户端
```

### 主要功能模块

#### 1. 核心类
- **LightRAG**：主类，提供文档索引、查询、知识图谱管理等功能
- **QueryParam**：查询参数配置类
- **EmbeddingFunc**：Embedding 函数封装类

#### 2. 存储实现
- **JsonKVStorage**：JSON 文件键值存储
- **NanoVectorDB**：轻量级向量数据库
- **NetworkXGraphStorage**：NetworkX 图存储
- **JsonDocStatusStorage**：文档状态存储

#### 3. LLM 接口
- **openai_complete_if_cache**：OpenAI 完成接口（带缓存）
- **openai_embed**：OpenAI Embedding 接口
- **gpt_4o_mini_complete**：GPT-4o-mini 预配置接口
- **gpt_4o_complete**：GPT-4o 预配置接口

#### 4. 知识图谱管理（新增）
- **acreate_entity**：创建实体
- **aedit_entity**：编辑实体
- **adelete_by_entity**：删除实体
- **amerge_entities**：合并实体
- **acreate_relation**：创建关系
- **aedit_relation**：编辑关系
- **adelete_by_relation**：删除关系
- **get_entity_info**：获取实体信息
- **get_relation_info**：获取关系信息

### 查询模式
- **Local**：关注上下文相关信息
- **Global**：利用全局知识
- **Hybrid**：结合 local 和 global 方法
- **Mix**：集成知识图谱和向量检索（推荐）
- **Naive**：基础搜索，不使用高级技术

## 当前 README.md 存在的问题

### 1. 项目结构过时
- ❌ 第 90-92 行：仍然包含 `tests/` 目录，但该目录已被删除
- ❌ 缺少 `utils_graph.py` 模块的说明

### 2. 开发指南过时
- ❌ 第 730-735 行：仍然提到运行测试，但测试代码已被移除
- ❌ 缺少最新的开发指南

### 3. 技术支持信息过时
- ❌ 第 762 行：仍然提到测试文件目录
- ❌ 缺少最新的技术支持信息

### 4. 缺少最新功能说明
- ❌ 缺少 `utils_graph.py` 模块的详细说明
- ❌ 缺少知识图谱管理功能的完整 API 文档
- ❌ 缺少环境配置的详细说明

### 5. 文档结构不够清晰
- ❌ 部分章节内容重复
- ❌ 缺少快速导航目录
- ❌ 缺少版本更新日志

## 详细更新计划

### 阶段一：更新项目结构

#### 步骤 1：修正项目结构图
**位置**：第 68-102 行

**修改内容**：
1. 移除 `tests/` 目录及其内容
2. 添加 `utils_graph.py` 模块说明
3. 更新目录树结构

**修改后的结构**：
```
lightrag_lite/
├── lightrag/              # 核心代码
│   ├── kg/               # 存储实现
│   │   ├── json_kv_impl.py          # JSON KV 存储
│   │   ├── nano_vector_db_impl.py   # 向量存储
│   │   ├── networkx_impl.py         # 图存储
│   │   ├── json_doc_status_impl.py  # 文档状态存储
│   │   └── shared_storage.py        # 共享存储管理
│   ├── llm/              # LLM 接口
│   │   └── openai.py                # OpenAI 兼容 API
│   ├── __init__.py
│   ├── base.py                       # 基础类和数据结构
│   ├── constants.py                  # 常量定义
│   ├── exceptions.py                 # 异常定义
│   ├── lightrag.py                   # LightRAG 主类
│   ├── namespace.py                  # 命名空间管理
│   ├── operate.py                    # 核心操作函数
│   ├── prompt.py                     # 提示词模板
│   ├── rerank.py                     # 重排序功能
│   ├── types.py                      # 类型定义
│   ├── utils.py                      # 工具函数
│   └── utils_graph.py                # 知识图谱管理工具
├── examples/             # 示例代码
│   ├── basic_usage.py
│   └── knowledge_graph_management.py
├── docs/                 # 文档
├── .env.example          # 配置示例
├── .gitignore
├── pyproject.toml        # 项目配置
├── README.md
└── requirements.txt      # 依赖清单
```

---

### 阶段二：更新核心功能详解

#### 步骤 2：增强知识图谱管理章节
**位置**：第 186-256 行

**修改内容**：
1. 添加 `utils_graph.py` 模块说明
2. 完善实体和关系管理的 API 文档
3. 添加更多使用示例

**新增内容**：
```markdown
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
```

---

### 阶段三：更新开发指南

#### 步骤 3：移除测试相关内容
**位置**：第 728-750 行

**修改内容**：
1. 删除"运行测试"章节
2. 更新代码规范说明
3. 更新贡献指南

**修改后的内容**：
```markdown
## 开发指南

### 项目结构

项目采用清晰的模块化设计：
- `lightrag/` - 核心代码目录
- `examples/` - 示例代码
- `docs/` - 文档目录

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
```

---

### 阶段四：更新技术支持信息

#### 步骤 4：更新技术支持章节
**位置**：第 758-762 行

**修改内容**：
1. 移除测试文件目录的引用
2. 添加最新的技术支持信息

**修改后的内容**：
```markdown
## 技术支持

### 获取帮助

- **项目位置**：`d:\commonly used\LightRAG-main\lightrag_lite\`
- **示例代码**：`examples/` 目录
- **配置示例**：`.env.example` 文件
- **文档目录**：`docs/` 目录

### 常见问题

如遇到问题，请参考：
1. 本文档的"常见问题"章节
2. `examples/` 目录中的示例代码
3. `.env.example` 文件中的配置说明

### 版本信息

- **当前版本**：1.0.0
- **Python 要求**：3.10+
- **许可协议**：MIT License
```

---

### 阶段五：增强文档结构

#### 步骤 5：添加文档目录
**位置**：第 1 行之后

**新增内容**：
```markdown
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
- [API 参考](#api参考)
- [性能优化](#性能优化)
- [常见问题](#常见问题)
- [最佳实践](#最佳实践)
- [注意事项](#注意事项)
- [开发指南](#开发指南)
- [版本信息](#版本信息)
- [技术支持](#技术支持)
```

#### 步骤 6：添加版本更新日志
**位置**：版本信息章节之后

**新增内容**：
```markdown
## 版本更新日志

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
```

---

### 阶段六：完善环境配置说明

#### 步骤 7：增强配置说明
**位置**：第 327-362 行

**修改内容**：
1. 添加环境变量的详细说明
2. 添加配置项的默认值说明
3. 添加配置示例

**修改后的内容**：
```markdown
### 配置说明

#### 环境变量配置

创建 `.env` 文件（参考 `.env.example`）：

```bash
# OpenAI API 配置
OPENAI_API_KEY=your_openai_api_key_here          # 必需：OpenAI API 密钥
OPENAI_BASE_URL=https://api.openai.com/v1        # 可选：API 基础 URL（默认：OpenAI 官方）
OPENAI_MODEL_NAME=gpt-4o-mini                     # 可选：模型名称（默认：gpt-4o-mini）

# Embedding 配置
EMBEDDING_MODEL=text-embedding-3-small            # 可选：Embedding 模型（默认：text-embedding-3-small）
EMBEDDING_DIM=1536                                # 可选：Embedding 维度（默认：1536）

# Reranker 配置（可选）
RERANK_API_KEY=your_rerank_api_key_here          # 可选：Rerank API 密钥
RERANK_MODEL_NAME=cohere-rerank-english          # 可选：Rerank 模型名称

# 存储配置
WORKING_DIR=./rag_storage                         # 可选：工作目录（默认：./rag_storage）
WORKSPACE=default                                 # 可选：工作区名称（默认：default）

# 性能配置
MAX_ASYNC=4                                       # 可选：最大异步操作数（默认：4）
MAX_PARALLEL_INSERT=2                             # 可选：最大并行插入数（默认：2）
TOP_K=60                                          # 可选：检索数量（默认：60）
CHUNK_TOP_K=20                                    # 可选：文本块检索数量（默认：20）
MAX_ENTITY_TOKENS=6000                            # 可选：实体 token 上限（默认：6000）
MAX_RELATION_TOKENS=8000                          # 可选：关系 token 上限（默认：8000）
MAX_TOTAL_TOKENS=30000                            # 可选：总 token 上限（默认：30000）

# 日志配置
LOG_LEVEL=INFO                                    # 可选：日志级别（默认：INFO）
LOG_FILENAME=lightrag.log                         # 可选：日志文件名（默认：lightrag.log）
LOG_MAX_BYTES=10485760                            # 可选：日志文件最大字节数（默认：10MB）
LOG_BACKUP_COUNT=5                                # 可选：日志备份数量（默认：5）

# 缓存配置
ENABLE_LLM_CACHE=true                             # 可选：启用 LLM 缓存（默认：true）
ENABLE_LLM_CACHE_FOR_ENTITY_EXTRACT=true          # 可选：启用实体提取缓存（默认：true）
```

#### 配置项说明

| 配置项 | 类型 | 默认值 | 说明 |
|--------|------|--------|------|
| OPENAI_API_KEY | string | - | OpenAI API 密钥（必需） |
| OPENAI_BASE_URL | string | https://api.openai.com/v1 | API 基础 URL |
| OPENAI_MODEL_NAME | string | gpt-4o-mini | 使用的模型名称 |
| EMBEDDING_MODEL | string | text-embedding-3-small | Embedding 模型名称 |
| EMBEDDING_DIM | int | 1536 | Embedding 向量维度 |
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
```

---

### 阶段七：优化文档格式

#### 步骤 8：统一格式和风格
**操作**：全文检查

**修改内容**：
1. 统一标题层级
2. 统一代码块格式
3. 统一列表格式
4. 统一表格格式
5. 检查并修复所有链接

#### 步骤 9：添加更多示例
**位置**：各功能章节

**修改内容**：
1. 为每个功能添加完整的使用示例
2. 添加常见用例说明
3. 添加最佳实践建议

---

## 修改清单

### 需要删除的内容

| 位置 | 内容 | 原因 |
|------|------|------|
| 第 90-92 行 | tests/ 目录结构 | 测试代码已移除 |
| 第 730-735 行 | 运行测试章节 | 测试代码已移除 |
| 第 762 行 | 测试文件目录引用 | 测试代码已移除 |

### 需要修改的内容

| 位置 | 修改内容 | 说明 |
|------|----------|------|
| 第 68-102 行 | 更新项目结构 | 反映最新状态 |
| 第 186-256 行 | 增强知识图谱管理章节 | 添加 utils_graph.py 说明 |
| 第 327-362 行 | 完善配置说明 | 添加详细的环境变量说明 |
| 第 728-750 行 | 更新开发指南 | 移除测试相关内容 |
| 第 758-762 行 | 更新技术支持 | 移除测试文件引用 |

### 需要新增的内容

| 位置 | 新增内容 | 说明 |
|------|----------|------|
| 第 1 行之后 | 文档目录 | 便于快速导航 |
| 版本信息之后 | 版本更新日志 | 记录版本变更 |
| 知识图谱管理章节 | utils_graph.py 模块说明 | 新增模块文档 |
| 配置说明章节 | 配置项详细说明 | 提高配置可读性 |

---

## 验证标准

### 成功标准
1. ✅ 项目结构准确反映最新状态
2. ✅ 所有功能模块都有完整文档
3. ✅ 环境配置说明清晰完整
4. ✅ 示例代码可运行
5. ✅ 文档格式统一规范
6. ✅ 无过时或错误信息
7. ✅ 便于新用户快速上手

### 质量标准
1. ✅ 文档结构清晰，层次分明
2. ✅ 代码示例完整，可直接运行
3. ✅ 配置说明详细，易于理解
4. ✅ 格式统一，符合 Markdown 规范
5. ✅ 无语法错误和链接错误

---

## 预期成果

### 更新后的 README.md 特点

1. **准确性**：反映项目最新状态
2. **完整性**：覆盖所有核心功能
3. **易用性**：便于新用户快速上手
4. **专业性**：符合技术文档标准
5. **可维护性**：结构清晰，易于更新

### 文档结构

```
README.md
├── 目录
├── 项目简介
├── 核心特性
├── 系统架构
│   ├── 整体架构
│   └── 项目结构（已更新）
├── 核心功能详解
│   ├── 文档索引与知识图谱构建
│   ├── 多模式查询
│   ├── 知识图谱管理（已增强）
│   ├── 文档管理
│   ├── Rerank 重排序
│   └── 工作区隔离
├── 安装与配置
│   ├── 安装方式
│   └── 配置说明（已完善）
├── 快速开始
├── API 参考
├── 性能优化
├── 常见问题
├── 最佳实践
├── 注意事项
├── 开发指南（已更新）
├── 版本信息
├── 版本更新日志（新增）
└── 技术支持（已更新）
```

---

## 时间估算

- 阅读和分析项目：10 分钟
- 更新项目结构：5 分钟
- 增强功能文档：10 分钟
- 完善配置说明：5 分钟
- 更新开发指南：3 分钟
- 添加文档目录和更新日志：5 分钟
- 格式优化和验证：5 分钟

**总计**：约 45 分钟

---

## 注意事项

1. **保持一致性**：确保文档内容与代码实现一致
2. **避免冗余**：删除重复和不必要的内容
3. **注重实用性**：提供实用的示例和建议
4. **维护可读性**：使用清晰的格式和结构
5. **便于维护**：添加版本更新日志，便于追踪变更

---

## 总结

本计划将对 README.md 进行系统性更新，确保：
- ✅ 准确反映项目最新状态
- ✅ 完整覆盖所有核心功能
- ✅ 提供详细的配置说明
- ✅ 便于新用户快速上手
- ✅ 符合技术文档专业标准

更新后的文档将更加清晰、准确、完整，便于大模型和新用户快速理解和使用项目。
