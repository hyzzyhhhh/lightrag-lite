# LLM 与 Embedding 供应商配置独立管理计划

## 任务目标

在系统设计中，将大模型供应商的 API 密钥、访问网址、认证信息等配置项与 Embedding 供应商的对应配置项完全独立管理，确保两类供应商的配置参数在代码结构、配置文件或环境变量中严格分离，允许用户为 LLM 服务和 Embedding 服务选择不同的供应商。

---

## 一、当前配置结构分析

### 1.1 当前环境变量

| 环境变量 | 用途 | 问题 |
|----------|------|------|
| `OPENAI_API_KEY` | LLM 和 Embedding 共用 | ❌ 无法区分不同供应商 |
| `OPENAI_BASE_URL` | LLM 和 Embedding 共用 | ❌ 无法区分不同供应商 |
| `LLM_MODEL_NAME` | LLM 模型名称 | ✅ 已独立 |
| `LLM_MODEL_MAX_TOKENS` | LLM 最大 token | ✅ 已独立 |
| `EMBEDDING_MODEL_NAME` | Embedding 模型名称 | ✅ 已独立 |
| `EMBEDDING_DIM` | Embedding 维度 | ✅ 已独立 |
| `EMBEDDING_MAX_TOKENS` | Embedding 最大 token | ✅ 已独立 |

### 1.2 当前代码问题

1. **`create_openai_async_client` 函数**：LLM 和 Embedding 共用此函数，默认使用 `OPENAI_API_KEY` 和 `OPENAI_BASE_URL`
2. **`openai_embed` 函数**：在没有显式传入 `api_key` 和 `base_url` 时，会回退到 LLM 的配置
3. **示例代码**：LLM 和 Embedding 使用相同的 `api_key` 变量

---

## 二、新增环境变量设计

### 2.1 LLM 专用配置

```bash
# LLM 供应商配置
LLM_API_KEY=your_llm_api_key_here           # LLM API 密钥
LLM_BASE_URL=https://api.openai.com/v1      # LLM API 基础 URL
LLM_MODEL_NAME=gpt-4o-mini                   # LLM 模型名称
LLM_MODEL_MAX_TOKENS=8192                    # LLM 最大 token 数
```

### 2.2 Embedding 专用配置

```bash
# Embedding 供应商配置
EMBEDDING_API_KEY=your_embedding_api_key_here    # Embedding API 密钥
EMBEDDING_BASE_URL=https://api.openai.com/v1     # Embedding API 基础 URL
EMBEDDING_MODEL_NAME=text-embedding-3-small      # Embedding 模型名称
EMBEDDING_DIM=1536                               # Embedding 维度
EMBEDDING_MAX_TOKENS=8192                        # Embedding 最大 token 数
```

### 2.3 向后兼容性

为保持向后兼容，环境变量读取优先级为：

**LLM 配置优先级**：
1. `LLM_API_KEY` → 2. `OPENAI_API_KEY`
1. `LLM_BASE_URL` → 2. `OPENAI_BASE_URL` → 3. `OPENAI_API_BASE`

**Embedding 配置优先级**：
1. `EMBEDDING_API_KEY` → 2. `OPENAI_API_KEY`
1. `EMBEDDING_BASE_URL` → 2. `OPENAI_BASE_URL` → 3. `OPENAI_API_BASE`

---

## 三、详细修改计划

### 阶段一：更新 .env.example 文件

**文件**：`.env.example`

**修改内容**：
```bash
# ============================================
# LLM 供应商配置
# ============================================
LLM_API_KEY=your_llm_api_key_here
LLM_BASE_URL=https://api.openai.com/v1
LLM_MODEL_NAME=gpt-4o-mini
LLM_MODEL_MAX_TOKENS=8192

# ============================================
# Embedding 供应商配置
# ============================================
EMBEDDING_API_KEY=your_embedding_api_key_here
EMBEDDING_BASE_URL=https://api.openai.com/v1
EMBEDDING_MODEL_NAME=text-embedding-3-small
EMBEDDING_DIM=1536
EMBEDDING_MAX_TOKENS=8192

# ============================================
# 向后兼容配置（可选，优先级低于上述配置）
# ============================================
# OPENAI_API_KEY=your_openai_api_key_here
# OPENAI_BASE_URL=https://api.openai.com/v1
```

---

### 阶段二：修改 lightrag/llm/openai.py

#### 步骤 1：添加 Embedding 专用配置获取函数

**位置**：`lightrag/llm/openai.py`

**新增函数**：
```python
def _get_embedding_api_key() -> str | None:
    """获取 Embedding API Key，优先使用专用配置"""
    return (
        os.getenv("EMBEDDING_API_KEY") 
        or os.getenv("OPENAI_API_KEY")
    )


def _get_embedding_base_url() -> str:
    """获取 Embedding Base URL，优先使用专用配置"""
    return (
        os.getenv("EMBEDDING_BASE_URL") 
        or os.getenv("OPENAI_BASE_URL") 
        or os.getenv("OPENAI_API_BASE", "https://api.openai.com/v1")
    )


def _get_llm_api_key() -> str | None:
    """获取 LLM API Key，优先使用专用配置"""
    return (
        os.getenv("LLM_API_KEY") 
        or os.getenv("OPENAI_API_KEY")
    )


def _get_llm_base_url() -> str:
    """获取 LLM Base URL，优先使用专用配置"""
    return (
        os.getenv("LLM_BASE_URL") 
        or os.getenv("OPENAI_BASE_URL") 
        or os.getenv("OPENAI_API_BASE", "https://api.openai.com/v1")
    )
```

#### 步骤 2：修改 `create_openai_async_client` 函数

**修改内容**：添加 `for_embedding` 参数，区分 LLM 和 Embedding 的默认配置

```python
def create_openai_async_client(
    api_key: str | None = None,
    base_url: str | None = None,
    use_azure: bool = False,
    azure_deployment: str | None = None,
    api_version: str | None = None,
    timeout: int | None = None,
    client_configs: dict[str, Any] | None = None,
    for_embedding: bool = False,  # 新增参数
) -> AsyncOpenAI:
```

#### 步骤 3：修改 `openai_embed` 函数

**修改内容**：在没有显式传入参数时，使用 Embedding 专用配置

```python
async def openai_embed(
    texts: list[str],
    model: str | None = None,
    base_url: str | None = None,
    api_key: str | None = None,
    ...
) -> np.ndarray:
    if model is None:
        model = _get_default_embedding_model()
    
    # 使用 Embedding 专用配置
    if api_key is None:
        api_key = _get_embedding_api_key()
    if base_url is None:
        base_url = _get_embedding_base_url()
    
    # ... 其余代码
```

#### 步骤 4：修改 `gpt_4o_mini_complete` 等函数

**修改内容**：使用 LLM 专用配置

---

### 阶段三：修改示例代码

#### 步骤 1：修改 examples/basic_usage.py

**修改内容**：
```python
# 从环境变量读取配置（支持独立配置）
llm_api_key = os.getenv("LLM_API_KEY") or os.getenv("OPENAI_API_KEY")
llm_base_url = os.getenv("LLM_BASE_URL") or os.getenv("OPENAI_BASE_URL")
embedding_api_key = os.getenv("EMBEDDING_API_KEY") or os.getenv("OPENAI_API_KEY")
embedding_base_url = os.getenv("EMBEDDING_BASE_URL") or os.getenv("OPENAI_BASE_URL")

llm_model = os.getenv("LLM_MODEL_NAME", "gpt-4o-mini")
embedding_model = os.getenv("EMBEDDING_MODEL_NAME", "text-embedding-3-small")

rag = LightRAG(
    working_dir=working_dir,
    llm_model_func=lambda prompt, **kwargs: openai_complete_if_cache(
        llm_model,
        prompt,
        api_key=llm_api_key,
        base_url=llm_base_url,
        **kwargs
    ),
    embedding_func=EmbeddingFunc(
        embedding_dim=embedding_dim,
        max_token_size=embedding_max_tokens,
        model_name=embedding_model,
        func=lambda texts: openai_embed(
            texts,
            model=embedding_model,
            api_key=embedding_api_key,
            base_url=embedding_base_url,
        )
    )
)
```

---

### 阶段四：更新 README.md 文档

**修改内容**：更新配置说明章节，明确说明 LLM 和 Embedding 配置的独立性

---

## 四、修改文件清单

| 文件 | 修改内容 |
|------|----------|
| `.env.example` | 添加 `LLM_API_KEY`、`LLM_BASE_URL`、`EMBEDDING_API_KEY`、`EMBEDDING_BASE_URL` |
| `lightrag/llm/openai.py` | 添加配置获取函数，修改 `openai_embed` 和 LLM 相关函数 |
| `examples/basic_usage.py` | 使用独立的 LLM 和 Embedding 配置 |
| `examples/knowledge_graph_management.py` | 使用独立的 LLM 和 Embedding 配置 |
| `README.md` | 更新配置说明文档 |

---

## 五、环境变量完整清单

### 5.1 LLM 供应商配置

| 环境变量 | 类型 | 默认值 | 说明 |
|----------|------|--------|------|
| `LLM_API_KEY` | string | - | LLM API 密钥（优先级高于 OPENAI_API_KEY） |
| `LLM_BASE_URL` | string | - | LLM API 基础 URL（优先级高于 OPENAI_BASE_URL） |
| `LLM_MODEL_NAME` | string | gpt-4o-mini | LLM 模型名称 |
| `LLM_MODEL_MAX_TOKENS` | int | 8192 | LLM 最大 token 数 |

### 5.2 Embedding 供应商配置

| 环境变量 | 类型 | 默认值 | 说明 |
|----------|------|--------|------|
| `EMBEDDING_API_KEY` | string | - | Embedding API 密钥（优先级高于 OPENAI_API_KEY） |
| `EMBEDDING_BASE_URL` | string | - | Embedding API 基础 URL（优先级高于 OPENAI_BASE_URL） |
| `EMBEDDING_MODEL_NAME` | string | text-embedding-3-small | Embedding 模型名称 |
| `EMBEDDING_DIM` | int | 1536 | Embedding 向量维度 |
| `EMBEDDING_MAX_TOKENS` | int | 8192 | Embedding 最大 token 数 |

### 5.3 向后兼容配置

| 环境变量 | 类型 | 说明 |
|----------|------|------|
| `OPENAI_API_KEY` | string | 通用 API 密钥（当 LLM_API_KEY 或 EMBEDDING_API_KEY 未设置时使用） |
| `OPENAI_BASE_URL` | string | 通用 API 基础 URL（当 LLM_BASE_URL 或 EMBEDDING_BASE_URL 未设置时使用） |

---

## 六、使用场景示例

### 场景 1：LLM 和 Embedding 使用同一供应商

```bash
# .env 文件
OPENAI_API_KEY=sk-xxxxx
OPENAI_BASE_URL=https://api.openai.com/v1
LLM_MODEL_NAME=gpt-4o-mini
EMBEDDING_MODEL_NAME=text-embedding-3-small
```

### 场景 2：LLM 和 Embedding 使用不同供应商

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

### 场景 3：LLM 和 Embedding 使用不同阿里云服务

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

---

## 七、预期成果

### 7.1 配置隔离性

- ✅ LLM 和 Embedding 的 API 密钥完全独立
- ✅ LLM 和 Embedding 的 Base URL 完全独立
- ✅ 支持为两种服务选择不同供应商

### 7.2 向后兼容性

- ✅ 保持现有 `OPENAI_API_KEY` 和 `OPENAI_BASE_URL` 的兼容性
- ✅ 新增配置优先级高于通用配置

### 7.3 灵活性

- ✅ 支持同一供应商不同服务
- ✅ 支持完全不同的供应商
- ✅ 配置清晰，易于理解

---

## 八、风险评估

| 风险 | 级别 | 缓解措施 |
|------|------|----------|
| 向后兼容性问题 | 低 | 保持原有环境变量的回退机制 |
| 配置复杂度增加 | 低 | 提供清晰的文档和示例 |
| 代码修改范围 | 中 | 仅修改配置获取逻辑，不改变核心功能 |

---

## 九、总结

本计划将实现 LLM 和 Embedding 供应商配置的完全独立管理，主要工作：

1. 新增 4 个环境变量：`LLM_API_KEY`、`LLM_BASE_URL`、`EMBEDDING_API_KEY`、`EMBEDDING_BASE_URL`
2. 修改代码以支持配置优先级和独立获取
3. 更新示例代码和文档
4. 保持向后兼容性

修改后的项目将支持为 LLM 服务和 Embedding 服务选择不同的供应商，同时保持配置的简洁性和向后兼容性。
