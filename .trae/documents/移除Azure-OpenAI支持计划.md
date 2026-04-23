# 移除 Azure OpenAI API 支持计划

## 目标

在当前项目中，仅保留并支持标准 OpenAI API 调用格式，明确移除对 Azure OpenAI API 调用格式的支持。

## 背景

当前项目支持两种 API 调用格式：
1. **标准 OpenAI API 格式** - 使用 `AsyncOpenAI` 客户端
2. **Azure OpenAI 格式** - 使用 `AsyncAzureOpenAI` 客户端

本次改造将移除第二种格式，简化代码结构。

## 需要修改的文件

### 1. `lightrag/llm/openai.py` (核心修改)

#### 1.1 移除的函数
- `azure_openai_complete_if_cache()` - 第 907-948 行
- `azure_openai_complete()` - 第 951-972 行
- `azure_openai_embed()` - 第 975-1051 行

#### 1.2 简化 `create_openai_async_client()` 函数
移除以下参数和逻辑：
- `use_azure: bool = False` 参数
- `azure_deployment: str | None = None` 参数
- `api_version: str | None = None` 参数
- `from openai import AsyncAzureOpenAI` 导入
- Azure 客户端创建逻辑 (第 109-132 行)

#### 1.3 简化 `openai_complete_if_cache()` 函数
移除以下参数和逻辑：
- `use_azure: bool = False` 参数
- `azure_deployment: str | None = None` 参数
- `api_version: str | None = None` 参数
- Azure 模型标识逻辑 (第 305-306 行)
- Azure 内容过滤器注释 (第 361-363 行)

#### 1.4 简化 `openai_embed()` 函数
移除以下参数和逻辑：
- `use_azure: bool = False` 参数
- `azure_deployment: str | None = None` 参数
- `api_version: str | None = None` 参数
- Azure 模型标识逻辑 (第 872-873 行)

### 2. `README.md` (文档更新)

#### 2.1 移除支持的供应商表格中的 Azure OpenAI 行
- 第 387 行：`| Azure OpenAI | gpt-4o-mini | text-embedding-3-small | https://your-resource.openai.azure.com/ |`

#### 2.2 移除示例中的 Azure OpenAI 引用
- 第 670 行：`# 例如：Azure OpenAI、vLLM、Ollama的OpenAI兼容模式等`

### 3. `.env.example` (无需修改)
- 已确认该文件中没有 Azure 相关配置

## 实施步骤

### 步骤 1：简化 `create_openai_async_client()` 函数
- 移除 `use_azure`、`azure_deployment`、`api_version` 参数
- 移除 Azure 客户端创建分支
- 保留标准 OpenAI 客户端创建逻辑
- 更新函数文档字符串

### 步骤 2：简化 `openai_complete_if_cache()` 函数
- 移除 `use_azure`、`azure_deployment`、`api_version` 参数
- 移除 Azure 模型标识逻辑
- 更新函数文档字符串

### 步骤 3：简化 `openai_embed()` 函数
- 移除 `use_azure`、`azure_deployment`、`api_version` 参数
- 移除 Azure 模型标识逻辑
- 更新函数文档字符串

### 步骤 4：删除 Azure 专用函数
- 删除 `azure_openai_complete_if_cache()` 函数
- 删除 `azure_openai_complete()` 函数
- 删除 `azure_openai_embed()` 函数

### 步骤 5：更新 README.md 文档
- 移除支持的供应商表格中的 Azure OpenAI 行
- 更新示例代码中的注释

### 步骤 6：验证测试
- 运行 Python 语法检查
- 确认代码可以正常导入

## 预期结果

### 修改后的代码结构

```python
# create_openai_async_client 简化后
def create_openai_async_client(
    api_key: str | None = None,
    base_url: str | None = None,
    timeout: int | None = None,
    client_configs: dict[str, Any] | None = None,
) -> AsyncOpenAI:
    """Create an AsyncOpenAI client with the given configuration."""
    # 仅支持标准 OpenAI 客户端
    ...

# openai_complete_if_cache 简化后
async def openai_complete_if_cache(
    model: str,
    prompt: str,
    system_prompt: str | None = None,
    history_messages: list[dict[str, Any]] | None = None,
    enable_cot: bool = False,
    base_url: str | None = None,
    api_key: str | None = None,
    token_tracker: Any | None = None,
    stream: bool | None = None,
    timeout: int | None = None,
    keyword_extraction: bool = False,
    **kwargs: Any,
) -> str:
    """Complete a prompt using OpenAI's API."""
    # 移除所有 Azure 相关参数
    ...

# openai_embed 简化后
async def openai_embed(
    texts: list[str],
    model: str | None = None,
    base_url: str | None = None,
    api_key: str | None = None,
    embedding_dim: int | None = None,
    max_token_size: int | None = None,
    client_configs: dict[str, Any] | None = None,
    token_tracker: Any | None = None,
) -> np.ndarray:
    """Generate embeddings using OpenAI's API."""
    # 移除所有 Azure 相关参数
    ...
```

### 影响范围

| 影响项 | 说明 |
|--------|------|
| API 调用格式 | 仅支持标准 OpenAI API 格式 |
| 兼容供应商 | OpenAI、阿里云、SiliconFlow、DeepSeek 等标准格式供应商 |
| Azure 用户 | 需要迁移到标准 OpenAI API 或使用其他兼容供应商 |
| 代码复杂度 | 降低，移除约 150 行 Azure 相关代码 |

## 风险评估

- **低风险**：Azure OpenAI 用户在项目中占比较少
- **向后兼容性**：移除 Azure 支持是破坏性变更，需要在版本说明中明确标注
- **核心功能**：不受影响，标准 OpenAI API 调用功能保持不变
