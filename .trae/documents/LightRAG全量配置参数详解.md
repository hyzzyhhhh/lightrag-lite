# LightRAG全量配置参数详解

> **版本**：LightRAG Lite 1.1.0
> **更新日期**：2026-04-19
> **文档定位**：以配置参数为核心，每个参数包含完整的配置层级说明
> **配置项总数**：145个（按功能分类）

---

## 目录

- [配置优先级与读取机制](#配置优先级与读取机制)
- [第1章 LLM配置参数](#第1章-llm配置参数)
- [第2章 Embedding配置参数](#第2章-embedding配置参数)
- [第3章 Tokenizer配置参数](#第3章-tokenizer配置参数)
- [第4章 存储配置参数](#第4章-存储配置参数)
- [第5章 查询参数](#第5章-查询参数)
- [第6章 文档分块参数](#第6章-文档分块参数)
- [第7章 实体提取参数](#第7章-实体提取参数)
- [第8章 摘要生成参数](#第8章-摘要生成参数)
- [第9章 性能调优参数](#第9章-性能调优参数)
- [第10章 重排序参数](#第10章-重排序参数)
- [第11章 Source ID管理参数](#第11章-source-id管理参数)
- [第12章 日志配置参数](#第12章-日志配置参数)
- [第13章 缓存配置参数](#第13章-缓存配置参数)
- [第14章 会话管理配置参数](#第14章-会话管理配置参数)
- [第15章 其他参数](#第15章-其他参数)

---

## 配置优先级与读取机制

LightRAG的配置参数分为四个层级，优先级从高到低：

```
最高优先级 ↓
┌─────────────────────────────────────┐
│ 1. 查询时动态参数（QueryParam）      │  ← 每次查询可指定
│    例：rag.query("Q", QueryParam(top_k=100))
├─────────────────────────────────────┤
│ 2. 构造函数参数（LightRAG类字段）    │  ← 初始化时设置
│    例：LightRAG(chunk_token_size=800)
├─────────────────────────────────────┤
│ 3. 环境变量（.env / OS环境变量）     │  ← 可覆盖默认值
│    例：.env中 CHUNK_SIZE=800
├─────────────────────────────────────┤
│ 4. 系统常量（constants.py）         │  ← 硬编码fallback
│    例：DEFAULT_CHUNK_TOKEN_SIZE = 1500
└─────────────────────────────────────┘
最低优先级 ↑
```

### 读取逻辑

高优先级的值总是覆盖低优先级。**但注意**：环境变量只在参数使用默认值时生效，显式传入构造函数的参数不会查看环境变量。

### 典型读取示例

以`top_k`为例：

```python
# constants.py (第4层 - fallback)
DEFAULT_TOP_K = 60

# .env文件 (第3层 - 环境变量)
TOP_K=100

# LightRAG初始化 (第2层 - 构造函数)
rag = LightRAG()  # 未指定top_k → 读取环境变量 → top_k=100
rag = LightRAG(top_k=80)  # 显式指定 → top_k=80（忽略环境的100）

# 查询时 (第1层 - 动态参数)
rag.query("问题", QueryParam(top_k=120))  # 本次查询top_k=120（忽略类的80）
```

### 参数分类速查

| 参数类别 | 配置时机 | 典型使用场景 | 数量 |
|---------|---------|-------------|------|
| **环境变量** | 部署前（.env文件） | 固定的基础设施配置（API密钥、路径、全局默认值） | 25+ |
| **系统常量** | 开发时（修改代码） | 项目级默认值调整（需重新发布） | 50+ |
| **类参数** | 初始化时（Python代码） | 应用级配置（不同实例不同设置） | 45+ |
| **查询参数** | 运行时（每次查询） | 用户级定制（不同查询不同策略） | 18 |

**每个参数的说明将包含所有配置层级的信息。**

---

## 第1章 LLM配置参数

### 1.1 LLM_API_KEY（LLM API密钥）

- **类型**：str
- **配置层级**：
  - **环境变量**：`LLM_API_KEY`（必填，无默认值）
  - **类参数**：通过`llm_model_func`传入
- **配置位置**：
  - 环境变量：[.env.example:5](/.env.example#L5)
  - 类参数：[lightrag.py:346](lightrag/lightrag.py#L346)
- **作用说明**：大语言模型API的访问密钥，用于实体提取、摘要生成和查询回答。
- **影响环节**：
  - ✅ **文档处理** → 阶段4（知识提取）：LLM调用必需的认证信息
  - ✅ **查询执行** → 阶段7（LLM生成）：查询回答的模型调用
  - ✅ **结果输出** → 决定使用哪个LLM服务提供商（OpenAI/Anthropic等）
- **配置示例**：
  ```python
  # .env文件
  LLM_API_KEY=sk-xxxxx
  
  # 或在代码中通过llm_model_func传入
  ```

### 1.2 LLM_BASE_URL（LLM API端点）

- **类型**：str
- **配置层级**：
  - **环境变量**：`LLM_BASE_URL`
  - **默认值**：`https://api.openai.com/v1`
  - **类参数**：通过`llm_model_func`传入
- **配置位置**：
  - 环境变量：[.env.example:6](/.env.example#L6)
  - 类参数：[lightrag.py:346](lightrag/lightrag.py#L346)
- **作用说明**：LLM服务的API端点URL，支持自定义端点（如代理、私有部署）。
- **影响环节**：
  - ✅ **文档处理** → 影响所有LLM调用的目标地址
  - ✅ **查询执行** → 同上
  - ✅ **结果输出** → 可能影响响应速度（取决于服务器位置）
- **配置示例**：
  ```python
  # .env文件
  LLM_BASE_URL=https://api.openai.com/v1
  
  # 或使用其他供应商
  LLM_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1  # 阿里云
  LLM_BASE_URL=https://api.deepseek.com/v1  # DeepSeek
  ```

### 1.3 LLM_MODEL_NAME（LLM模型名称）

- **类型**：str
- **配置层级**：
  - **环境变量**：`LLM_MODEL_NAME`（必填）
  - **默认值**：`gpt-4o-mini`
  - **类参数**：`llm_model_name`
- **配置位置**：
  - 环境变量：[.env.example:7](/.env.example#L7)
  - 类参数：[lightrag.py:349](lightrag/lightrag.py#L349)
- **作用说明**：LLM模型的名称标识，用于日志记录、缓存键生成和模型选择。
- **影响环节**：
  - ✅ **文档处理** → 决定实体提取质量（强模型更准确但成本高）
  - ✅ **查询执行** → 决定回答生成的质量和速度
  - ✅ **结果输出** → 不同模型的输出风格和长度可能不同
- **配置示例**：
  ```python
  # .env文件
  LLM_MODEL_NAME=gpt-4o-mini
  
  # 或在代码中
  rag = LightRAG(llm_model_name="gpt-4o")
  ```

### 1.4 LLM_MODEL_MAX_TOKENS（LLM最大响应token数）

- **类型**：int
- **配置层级**：
  - **环境变量**：`LLM_MODEL_MAX_TOKENS`
  - **默认值**：`16384`
  - **类参数**：通过`llm_model_kwargs`传入
- **配置位置**：
  - 环境变量：[.env.example:8](/.env.example#L8)
- **作用说明**：LLM单次响应的最大token数限制，控制生成长度。
- **影响环节**：
  - ○ **文档处理** → 间接影响摘要长度
  - ✅ **结果输出** → 直接限制最终回答的最大长度

### 1.5 LLM_TIMEOUT（LLM调用超时时间）

- **类型**：int（秒）
- **配置层级**：
  - **环境变量**：`LLM_TIMEOUT`
  - **系统常量**：`DEFAULT_LLM_TIMEOUT = 180`
  - **类参数**：`default_llm_timeout`
- **配置位置**：
  - 环境变量：[.env.example:11](/.env.example#L11)
  - 常量：[constants.py:99](lightrag/constants.py#L99)
  - 类参数：[lightrag.py:381](lightrag/lightrag.py#L381)
- **作用说明**：LLM API调用的超时时间，防止长时间阻塞。
- **影响环节**：
  - ✅ **文档处理** → 实体提取和摘要生成的容错机制
  - ✅ **查询执行** → 复杂查询的超时保护
- **调优建议**：
  - 简单查询：60-120秒
  - 复杂文档处理：180-300秒
  - 大规模提取任务：300-600秒

### 1.6 llm_model_func（LLM模型函数）

- **类型**：Callable | None
- **配置层级**：
  - **类参数**：`llm_model_func`（必填）
  - **默认值**：None
- **配置位置**：[lightrag.py:346](lightrag/lightrag.py#L346)
- **作用说明**：LLM模型调用函数，接收prompt和kwargs，返回生成结果。
- **影响环节**：
  - ✅ **文档处理** → 实体提取、摘要生成
  - ✅ **查询执行** → 最终答案生成
- **⚠️ 必须提供**，否则无法进行任何LLM相关操作
- **配置示例**：
  ```python
  from lightrag.llm import openai_complete_if_cache, openai_embedding
  
  rag = LightRAG(
      llm_model_func=openai_complete_if_cache
  )
  ```

### 1.7 llm_model_max_async（LLM最大并发数）

- **类型**：int
- **配置层级**：
  - **环境变量**：`MAX_ASYNC`
  - **系统常量**：`DEFAULT_MAX_ASYNC = 4`
  - **类参数**：`llm_model_max_async`
- **配置位置**：
  - 常量：[constants.py:88](lightrag/constants.py#L88)
  - 类参数：[lightrag.py:372](lightrag/lightrag.py#L372)
- **作用说明**：最大并发LLM API调用数，控制实体提取和摘要生成的并行度。
- **影响环节**：
  - ✅ **文档处理** → 直接影响多chunk并行提取的速度（增大→更快但可能触发限流）
  - ✅ **查询执行** → 间接影响复杂查询的处理速度
- **调优建议**：
  - 小规模个人应用：2-4
  - 中等规模生产：8-16
  - 大规模高性能：16-32（需确认API提供商限额）

### 1.8 llm_model_kwargs（LLM额外参数）

- **类型**：dict[str, Any]
- **配置层级**：
  - **类参数**：`llm_model_kwargs`
  - **默认值**：`{}`
- **配置位置**：[lightrag.py:377](lightrag/lightrag.py#L377)
- **作用说明**：传递给LLM模型函数的额外关键字参数（如temperature、top_p等）。
- **影响环节**：
  - ✅ **文档处理** → 控制实体提取和摘要生成的随机性
  - ✅ **查询执行** → 控制回答生成的多样性
- **配置示例**：
  ```python
  rag = LightRAG(
      llm_model_kwargs={"temperature": 0.7, "top_p": 0.9}
  )
  ```

### 1.9 DEFAULT_TEMPERATURE（LLM默认温度）

- **类型**：float
- **配置层级**：
  - **系统常量**：`DEFAULT_TEMPERATURE = 1.0`
- **配置位置**：[constants.py:85](lightrag/constants.py#L85)
- **作用说明**：LLM默认温度参数，控制生成的随机性。
- **影响环节**：
  - ✅ **文档处理** → 实体提取和摘要生成的创造性
  - ✅ **结果输出** → 回答的多样性和一致性

---

## 第2章 Embedding配置参数

### 2.1 EMBEDDING_API_KEY（Embedding API密钥）

- **类型**：str
- **配置层级**：
  - **环境变量**：`EMBEDDING_API_KEY`（必填，无默认值）
  - **类参数**：通过`embedding_func`传入
- **配置位置**：
  - 环境变量：[.env.example:17](/.env.example#L17)
  - 类参数：[lightrag.py:312](lightrag/lightrag.py#L312)
- **作用说明**：文本嵌入模型的API密钥，用于文档插入时的向量化和查询时的语义匹配。
- **影响环节**：
  - ✅ **文档处理** → 阶段3（向量化）：chunk和实体的embedding计算
  - ✅ **数据存储** → 向量数据库中的向量值来源
  - ✅ **查询执行** → 阶段2（向量检索）：查询文本的向量化

### 2.2 EMBEDDING_BASE_URL（Embedding API端点）

- **类型**：str
- **配置层级**：
  - **环境变量**：`EMBEDDING_BASE_URL`
  - **默认值**：`https://api.openai.com/v1`
  - **类参数**：通过`embedding_func`传入
- **配置位置**：
  - 环境变量：[.env.example:18](/.env.example#L18)
- **作用说明**：Embedding服务的API端点URL。
- **影响环节**：
  - ✅ **文档处理** → 所有embedding调用的目标地址
  - ✅ **查询执行** → 查询向量化的目标地址

### 2.3 EMBEDDING_MODEL_NAME（Embedding模型名称）

- **类型**：str
- **配置层级**：
  - **环境变量**：`EMBEDDING_MODEL_NAME`
  - **默认值**：`text-embedding-3-small`
  - **类参数**：通过`embedding_func`传入
- **配置位置**：
  - 环境变量：[.env.example:19](/.env.example#L19)
- **作用说明**：使用的embedding模型名称，决定向量维度和质量。
- **影响环节**：
  - ✅ **文档处理** → 决定向量维度（如1536d vs 1024d）和检索精度
  - ✅ **数据存储** → 向量数据库中存储的向量维度必须一致
  - ✅ **查询执行** → 影响语义匹配的质量

### 2.4 EMBEDDING_DIM（Embedding向量维度）

- **类型**：int
- **配置层级**：
  - **环境变量**：`EMBEDDING_DIM`
  - **默认值**：`1536`
  - **类参数**：通过`embedding_func.embedding_dim`设置
- **配置位置**：
  - 环境变量：[.env.example:20](/.env.example#L20)
- **作用说明**：embedding向量的维度大小，需与实际模型输出的维度一致。
- **影响环节**：
  - ✅ **数据存储** → 直接决定向量数据库的存储空间和索引结构
  - ✅ **查询执行** → 影响相似度计算的性能和准确性
- **⚠️ 重要**：向量维度一旦确定，后续无法更改，需重新构建索引

### 2.5 EMBEDDING_MAX_TOKENS（Embedding最大token数）

- **类型**：int
- **配置层级**：
  - **环境变量**：`EMBEDDING_MAX_TOKENS`
  - **默认值**：`8192`
  - **类参数**：通过`embedding_func.max_token_size`设置
- **配置位置**：
  - 环境变量：[.env.example:21](/.env.example#L21)
- **作用说明**：Embedding模型单次处理的最大token数限制。
- **影响环节**：
  - ✅ **文档处理** → 限制单个chunk的最大长度（超出需截断）
  - ✅ **查询执行** → 限制查询文本的最大长度

### 2.6 EMBEDDING_TIMEOUT（Embedding超时时间）

- **类型**：int（秒）
- **配置层级**：
  - **环境变量**：`EMBEDDING_TIMEOUT`
  - **系统常量**：`DEFAULT_EMBEDDING_TIMEOUT = 30`
  - **类参数**：`default_embedding_timeout`
- **配置位置**：
  - 环境变量：[.env.example:24](/.env.example#L24)
  - 常量：[constants.py:100](lightrag/constants.py#L100)
  - 类参数：[lightrag.py:340](lightrag/lightrag.py#L340)
- **作用说明**：Embedding API调用的超时时间。
- **影响环节**：
  - ✅ **文档处理** → 向量化阶段的容错机制
  - ✅ **查询执行** → 查询向量化的超时保护

### 2.7 embedding_func（Embedding函数）

- **类型**：EmbeddingFunc | None
- **配置层级**：
  - **类参数**：`embedding_func`（必填）
  - **默认值**：None
- **配置位置**：[lightrag.py:312](lightrag/lightrag.py#L312)
- **作用说明**：向量化函数实例，提供batch_embed()方法将文本转为向量。
- **影响环节**：
  - ✅ **文档处理** → 阶段3（向量化）：chunk和entity/relation的embedding计算
  - ✅ **查询执行** → 查询文本的向量化
- **⚠️ 必须提供**，否则无法进行任何向量相关操作
- **配置示例**：
  ```python
  from lightrag.llm import openai_embedding
  
  rag = LightRAG(
      embedding_func=openai_embedding
  )
  ```

### 2.8 embedding_token_limit（Embedding token限制）

- **类型**：int | None
- **配置层级**：
  - **类参数**：`embedding_token_limit`（自动设置）
  - **默认值**：None（自动从embedding_func.max_token_size获取）
  - **初始化方式**：`init=False`（不可通过构造函数传入，由系统自动设置）
- **配置位置**：[lightrag.py:315](lightrag/lightrag.py#L315)
- **作用说明**：Embedding模型的token限制，从embedding_func的max_token_size属性自动提取。
- **影响环节**：
  - ✅ **文档处理** → 控制单个文本embedding时的最大长度
  - ✅ **查询执行** → 限制查询文本的最大长度

### 2.9 embedding_batch_num（Embedding批次大小）

- **类型**：int
- **配置层级**：
  - **环境变量**：`EMBEDDING_BATCH_NUM`
  - **系统常量**：`DEFAULT_EMBEDDING_BATCH_NUM = 10`
  - **类参数**：`embedding_batch_num`
- **配置位置**：
  - 环境变量：[.env.example:27](/.env.example#L27)
  - 常量：[constants.py:93](lightrag/constants.py#L93)
  - 类参数：[lightrag.py:318](lightrag/lightrag.py#L318)
- **作用说明**：Embedding计算的批次大小，控制每次API调用处理的文本数量。
- **影响环节**：
  - ✅ **文档处理** → 向量化吞吐量和延迟
- **调优建议**：
  - 小批次（5-10）：更稳定，适合不稳定网络
  - 大批次（20-50）：更高吞吐，适合稳定网络

### 2.10 embedding_func_max_async（Embedding最大并发数）

- **类型**：int
- **配置层级**：
  - **环境变量**：`EMBEDDING_FUNC_MAX_ASYNC`
  - **系统常量**：`DEFAULT_EMBEDDING_FUNC_MAX_ASYNC = 8`
  - **类参数**：`embedding_func_max_async`
- **配置位置**：
  - 环境变量：[.env.example:30](/.env.example#L30)
  - 常量：[constants.py:92](lightrag/constants.py#L92)
  - 类参数：[lightrag.py:322](lightrag/lightrag.py#L322)
- **作用说明**：最大并发Embedding API调用数。
- **影响环节**：
  - ✅ **文档处理** → 向量化吞吐量和延迟
- **调优建议**：
  - 小规模：4-8
  - 中等规模：8-16
  - 大规模：16-32

### 2.11 embedding_cache_config（Embedding缓存配置）

- **类型**：dict[str, Any]
- **配置层级**：
  - **类参数**：`embedding_cache_config`
  - **默认值**：`{"enabled": False, "similarity_threshold": 0.95, "use_llm_check": False}`
- **配置位置**：[lightrag.py:326-332](lightrag/lightrag.py#L326-L332)
- **作用说明**：Embedding缓存的详细配置字典。
- **影响环节**：
  - ✅ **文档处理** → 避免重复计算相同文本的embedding
- **子字段说明**：
  - `enabled`：是否启用缓存
  - `similarity_threshold`：缓存命中的相似度阈值（0.0-1.0）
  - `use_llm_check`：是否用LLM验证缓存结果

---

## 第3章 Tokenizer配置参数

### 3.1 TIKTOKEN_MODEL_NAME（Tokenizer模型名称）

- **类型**：str
- **配置层级**：
  - **环境变量**：`TIKTOKEN_MODEL_NAME`（必填）
  - **类参数**：`tiktoken_model_name`
  - **默认值**：None（从环境变量读取）
- **配置位置**：
  - 环境变量：[.env.example:38](/.env.example#L38)
  - 类参数：[lightrag.py:268](lightrag/lightrag.py#L268)
- **作用说明**：Tiktoken编码器的模型名称，用于精确计算文本的token数量。
- **影响环节**：
  - ✅ **文档处理** → 阶段2（分块）：决定如何将文本切分为固定大小的块
  - ✅ **数据存储** → chunk的tokens字段值来源
- **⚠️ 重要**：必须与实际使用的LLM模型匹配，否则token计数不准导致分块异常
- **配置示例**：
  ```python
  # .env文件
  TIKTOKEN_MODEL_NAME=gpt-4o-mini
  
  # 或在代码中
  rag = LightRAG(tiktoken_model_name="gpt-4o")
  ```

### 3.2 tokenizer（自定义Tokenizer）

- **类型**：Tokenizer | None
- **配置层级**：
  - **类参数**：`tokenizer`
  - **默认值**：None（自动根据tiktoken_model_name创建）
- **配置位置**：[lightrag.py:261](lightrag/lightrag.py#L261)
- **作用说明**：自定义Tokenizer实例，高级用户可替换默认实现。
- **影响环节**：
  - ✅ **文档处理** → token计数的精确性
- **配置示例**：
  ```python
  from lightrag.utils import TiktokenTokenizer
  
  rag = LightRAG(
      tokenizer=TiktokenTokenizer("gpt-4o")
  )
  ```

---

## 第4章 存储配置参数

### 4.1 WORKING_DIR（工作目录）

- **类型**：str
- **配置层级**：
  - **环境变量**：`WORKING_DIR`
  - **默认值**：`./rag_storage`
  - **类参数**：`working_dir`
- **配置位置**：
  - 环境变量：[.env.example:68](/.env.example#L68)
  - 类参数：[lightrag.py:159](lightrag/lightrag.py#L159)
- **作用说明**：LightRAG工作目录的根路径，所有存储文件（向量库、图谱、KV存储等）都保存在此目录下。
- **影响环节**：
  - ✅ **数据存储** → 决定所有持久化数据的物理位置
  - ✅ **文档处理** → 文档状态、chunks、entities等数据的保存位置
- **📌 注意**：生产环境建议使用绝对路径确保可靠性
- **配置示例**：
  ```python
  # .env文件
  WORKING_DIR=/data/lightrag/storage
  
  # 或在代码中
  rag = LightRAG(working_dir="/data/lightrag/storage")
  ```

### 4.2 WORKSPACE（命名空间）

- **类型**：str
- **配置层级**：
  - **环境变量**：`WORKSPACE`
  - **默认值**：`""`（空字符串表示共享命名空间）
  - **类参数**：`workspace`
- **配置位置**：
  - 环境变量：[.env.example:69](/.env.example#L69)
  - 类参数：[lightrag.py:180](lightrag/lightrag.py#L180)
- **作用说明**：命名空间标识符，用于在working_dir下隔离不同项目或租户的数据。
- **影响环节**：
  - ✅ **数据存储** → 数据保存在`{working_dir}/{workspace}/`下
  - ✅ **文档处理** → 支持多项目或多用户的数据隔离
- **配置示例**：
  ```python
  # .env文件
  WORKSPACE=project_a
  
  # 或在代码中
  rag = LightRAG(workspace="tenant_001")
  ```

### 4.3 kv_storage / vector_storage / graph_storage / doc_status_storage（存储后端类型）

- **类型**：str
- **配置层级**：
  - **类参数**：`kv_storage` / `vector_storage` / `graph_storage` / `doc_status_storage`
  - **默认值**：
    - `kv_storage`：`"JsonKVStorage"`
    - `vector_storage`：`"NanoVectorDBStorage"`
    - `graph_storage`：`"NetworkXStorage"`
    - `doc_status_storage`：`"JsonDocStatusStorage"`
- **配置位置**：[lightrag.py:165-174](lightrag/lightrag.py#L165-L174)
- **作用说明**：四种存储后端的类型名称，运行时动态加载对应的实现类。
- **影响环节**：
  - ✅ **数据存储** → 决定底层存储引擎（JSON文件/Redis/Milvus/Neo4j等）
  - ✅ **文档处理/查询执行** → IO性能、并发能力、扩展性
- **可选值**：
  - **KV存储**：JsonKVStorage, RedisKVStorage
  - **向量存储**：NanoVectorDBStorage, MilvusVectorDBStorage, QdrantVectorDBStorage
  - **图存储**：NetworkXStorage, Neo4JStorage
  - **文档状态存储**：JsonDocStatusStorage, RedisDocStatusStorage

### 4.4 vector_db_storage_cls_kwargs（向量存储额外参数）

- **类型**：dict[str, Any]
- **配置层级**：
  - **类参数**：`vector_db_storage_cls_kwargs`
  - **默认值**：`{}`
- **配置位置**：[lightrag.py:398](lightrag/lightrag.py#L398)
- **作用说明**：传递给向量数据库存储类的额外参数（如Milvus的连接串、索引类型等）。
- **影响环节**：
  - ✅ **数据存储** → 向量库的高级配置
- **配置示例**：
  ```python
  rag = LightRAG(
      vector_storage="MilvusVectorDBStorage",
      vector_db_storage_cls_kwargs={
          "uri": "http://localhost:19530",
          "collection_name": "lightrag_vectors"
      }
  )
  ```

### 4.5 auto_manage_storages_states（自动管理存储状态）

- **类型**：bool
- **配置层级**：
  - **类参数**：`auto_manage_storages_states`
  - **默认值**：`False`
- **配置位置**：[lightrag.py:468](lightrag/lightrag.py#L468)
- **作用说明**：是否自动管理存储状态（自动调用initialize_storages和finalize_storages）。
- **影响环节**：
  - ✅ **数据存储** → 控制存储生命周期的自动化程度
- **⚠️ 已弃用**：LightRAG不再在创建时自动初始化存储，建议手动调用initialize_storages()和finalize_storages()

---

## 第5章 查询参数

### 5.1 TOP_K（检索数量）

- **类型**：int
- **配置层级**：
  - **环境变量**：`TOP_K`
  - **系统常量**：`DEFAULT_TOP_K = 60`
  - **类参数**：`top_k`
  - **QueryParam参数**：`top_k`
- **配置位置**：
  - 环境变量：[.env.example:82](/.env.example#L82)
  - 常量：[constants.py:46](lightrag/constants.py#L46)
  - 类参数：[lightrag.py:191](lightrag/lightrag.py#L191)
  - QueryParam：[base.py:76](lightrag/base.py#L76)
- **作用说明**：KG模式下的基础检索数量（Local模式为实体数，Global模式为关系数）。
- **影响环节**：
  - ✅ **查询执行** → 阶段2（图谱检索）：从向量库返回的候选实体/关系数量
  - ✅ **结果输出** → 间接影响最终答案的信息丰富度
- **调优建议**：
  - 增大（100-150）：更高召回率，但增加后续处理开销
  - 减小（20-30）：更快响应，但可能遗漏相关信息
- **配置示例**：
  ```python
  # .env文件
  TOP_K=100
  
  # 或在代码中
  rag = LightRAG(top_k=80)
  
  # 或在查询时
  rag.query("问题", QueryParam(top_k=120))
  ```

### 5.2 CHUNK_TOP_K（向量检索块数量）

- **类型**：int
- **配置层级**：
  - **环境变量**：`CHUNK_TOP_K`
  - **系统常量**：`DEFAULT_CHUNK_TOP_K = 20`
  - **类参数**：`chunk_top_k`
  - **QueryParam参数**：`chunk_top_k`
- **配置位置**：
  - 环境变量：[.env.example:83](/.env.example#L83)
  - 常量：[constants.py:47](lightrag/constants.py#L47)
  - 类参数：[lightrag.py:194](lightrag/lightrag.py#L194)
  - QueryParam：[base.py:79](lightrag/base.py#L79)
- **作用说明**：Mix模式下直接向量检索返回的文本块数量。
- **影响环节**：
  - ✅ **查询执行** → Mix模式的vector_chunks数量
  - ✅ **结果输出** → 影响提供给LLM的直接相关文本量

### 5.3 MAX_ENTITY_TOKENS（实体token预算）

- **类型**：int
- **配置层级**：
  - **环境变量**：`MAX_ENTITY_TOKENS`
  - **系统常量**：`DEFAULT_MAX_ENTITY_TOKENS = 9000`
  - **类参数**：`max_entity_tokens`
  - **QueryParam参数**：`max_entity_tokens`
- **配置位置**：
  - 环境变量：[.env.example:84](/.env.example#L84)
  - 常量：[constants.py:48](lightrag/constants.py#L48)
  - 类参数：[lightrag.py:199](lightrag/lightrag.py#L199)
  - QueryParam：[base.py:84](lightrag/base.py#L84)
- **作用说明**：查询上下文中实体描述部分的最大token预算。
- **影响环节**：
  - ✅ **查询执行** → 阶段4（Token截断）：实体描述超出此值时会被截断
  - ✅ **结果输出** → 影响LLM能看到的实体信息详细程度
- **💡 约束关系**：max_total_tokens ≥ max_entity_tokens + max_relation_tokens + ...

### 5.4 MAX_RELATION_TOKENS（关系token预算）

- **类型**：int
- **配置层级**：
  - **环境变量**：`MAX_RELATION_TOKENS`
  - **系统常量**：`DEFAULT_MAX_RELATION_TOKENS = 12000`
  - **类参数**：`max_relation_tokens`
  - **QueryParam参数**：`max_relation_tokens`
- **配置位置**：
  - 环境变量：[.env.example:85](/.env.example#L85)
  - 常量：[constants.py:49](lightrag/constants.py#L49)
  - 类参数：[lightrag.py:204](lightrag/lightrag.py#L204)
  - QueryParam：[base.py:89](lightrag/base.py#L89)
- **作用说明**：查询上下文中关系描述部分的最大token预算。
- **影响环节**：
  - ✅ **查询执行** → Token截断时关系描述的上限
  - ✅ **结果输出** → 影响LLM能看到的关联关系详细程度

### 5.5 MAX_TOTAL_TOKENS（总token预算）

- **类型**：int
- **配置层级**：
  - **环境变量**：`MAX_TOTAL_TOKENS`
  - **系统常量**：`DEFAULT_MAX_TOTAL_TOKENS = 65536`
  - **类参数**：`max_total_tokens`
  - **QueryParam参数**：`max_total_tokens`
- **配置位置**：
  - 环境变量：[.env.example:86](/.env.example#L86)
  - 常量：[constants.py:50](lightrag/constants.py#L50)
  - 类参数：[lightrag.py:209](lightrag/lightrag.py#L209)
  - QueryParam：[base.py:94](lightrag/base.py#L94)
- **作用说明**：发送给LLM的总上下文最大token数（不含system prompt）。
- **影响环节**：
  - ✅ **查询执行** → 阶段4（Token截断）：整体budget控制
  - ✅ **结果输出** → 直接限制输入给LLM的信息量，影响回答质量
- **调优建议**：
  - GPT-4o (128K)：可增至50000+
  - 小模型 (8K)：必须减小至6000以下
  - 默认30000：平衡大多数场景

### 5.6 COSINE_THRESHOLD（向量相似度阈值）

- **类型**：float
- **配置层级**：
  - **环境变量**：`COSINE_THRESHOLD`
  - **系统常量**：`DEFAULT_COSINE_THRESHOLD = 0.2`
  - **类参数**：`cosine_threshold` / `cosine_better_than_threshold`
- **配置位置**：
  - 环境变量：[.env.example:89](/.env.example#L89)
  - 常量：[constants.py:51](lightrag/constants.py#L51)
  - 类参数：[lightrag.py:214](lightrag/lightrag.py#L214), [lightrag.py:471](lightrag/lightrag.py#L471)
- **作用说明**：向量检索的最小余弦相似度阈值，低于此值的候选结果被过滤。
- **影响环节**：
  - ✅ **查询执行** → 阶段2（向量检索）：精确度控制
- **调优建议**：
  - 0.1-0.15：宽泛召回，可能有噪声
  - 0.2（默认）：平衡
  - 0.3-0.4：高精确，可能遗漏边缘案例

### 5.7 RELATED_CHUNK_NUMBER（关联块数量）

- **类型**：int
- **配置层级**：
  - **环境变量**：`RELATED_CHUNK_NUMBER`
  - **系统常量**：`DEFAULT_RELATED_CHUNK_NUMBER = 5`
  - **类参数**：`related_chunk_number`
- **配置位置**：
  - 环境变量：[.env.example:92](/.env.example#L92)
  - 常量：[constants.py:52](lightrag/constants.py#L52)
  - 类参数：[lightrag.py:219](lightrag/lightrag.py#L219)
- **作用说明**：每个实体/关系通过source_id选取的关联文本块数量。
- **影响环节**：
  - ✅ **查询执行** → 阶段3（块提取）：影响最终上下文的多样性
  - ✅ **结果输出** → 提供给LLM的相关文本量

### 5.8 KG_CHUNK_PICK_METHOD（块选择策略）

- **类型**：str
- **配置层级**：
  - **环境变量**：`KG_CHUNK_PICK_METHOD`
  - **系统常量**：`DEFAULT_KG_CHUNK_PICK_METHOD = "VECTOR"`
  - **类参数**：`kg_chunk_pick_method`
- **配置位置**：
  - 环境变量：[.env.example:95](/.env.example#L95)
  - 常量：[constants.py:53](lightrag/constants.py#L53)
  - 类参数：[lightrag.py:224](lightrag/lightrag.py#L224)
- **作用说明**：默认的块选择策略（"WEIGHT"频率加权 或 "VECTOR"向量相似度）。
- **影响环节**：
  - ✅ **查询执行** → 从source_id中选择哪些chunk
- **策略对比**：
  - **VECTOR（默认）**：语义精准，需额外向量计算
  - **WEIGHT**：快速轻量，基于出现频次

### 5.9 MAX_GRAPH_NODES（图谱节点限制）

- **类型**：int
- **配置层级**：
  - **环境变量**：`MAX_GRAPH_NODES`
  - **系统常量**：`DEFAULT_MAX_GRAPH_NODES = 1000`
  - **类参数**：`max_graph_nodes`
- **配置位置**：
  - 环境变量：[.env.example:98](/.env.example#L98)
  - 常量：[constants.py:10](lightrag/constants.py#L10)
  - 类参数：[lightrag.py:415](lightrag/lightrag.py#L415)
- **作用说明**：图谱查询时返回的最大节点数限制。
- **影响环节**：
  - ✅ **查询执行** → 图谱遍历深度控制，防止返回过多节点

### 5.10 mode（查询模式）

- **类型**：Literal["local", "global", "hybrid", "mix", "naive", "bypass"]
- **配置层级**：
  - **QueryParam参数**：`mode`
  - **默认值**：`"mix"`
- **配置位置**：[base.py:55](lightrag/base.py#L55)
- **作用说明**：查询模式选择，决定检索策略。
- **影响环节**：
  - ✅ **查询执行** → 整个检索流程的路由
- **模式对比**：
  - **local**：实体中心，细节导向
  - **global**：关系中心，主题导向
  - **hybrid**：双路合并，通用场景
  - **mix**：三源合并，最全面（**默认推荐**）
  - **naive**：纯向量检索，最快最省
  - **bypass**：跳过检索，纯LLM生成

### 5.11 only_need_context / only_need_prompt（特殊输出模式）

- **类型**：bool
- **配置层级**：
  - **QueryParam参数**：`only_need_context` / `only_need_prompt`
  - **默认值**：`False` / `False`
- **配置位置**：[base.py:64-67](lightrag/base.py#L64-L67)
- **作用说明**：特殊输出模式，跳过LLM生成。
- **影响环节**：
  - ✅ **结果输出** → 返回检索到的上下文或组装好的提示词，用于调试或外部LLM调用

### 5.12 response_type（响应格式）

- **类型**：str
- **配置层级**：
  - **QueryParam参数**：`response_type`
  - **默认值**：`"Multiple Paragraphs"`
- **配置位置**：[base.py:70](lightrag/base.py#L70)
- **作用说明**：控制LLM回答的格式。
- **影响环节**：
  - ✅ **结果输出** → 回答的结构化程度
- **可选值**：
  - `"Multiple Paragraphs"`：多段落
  - `"Single Paragraph"`：单段落
  - `"Bullet Points"`：项目符号

### 5.13 stream（流式输出）

- **类型**：bool
- **配置层级**：
  - **QueryParam参数**：`stream`
  - **默认值**：`False`
- **配置位置**：[base.py:73](lightrag/base.py#L73)
- **作用说明**：是否启用流式输出，逐步产生token而非等待完整响应。
- **影响环节**：
  - ✅ **结果输出** → 用户体验（实时看到生成进度）

### 5.14 hl_keywords / ll_keywords（关键词引导）

- **类型**：list[str]
- **配置层级**：
  - **QueryParam参数**：`hl_keywords` / `ll_keywords`
  - **默认值**：`[]` / `[]`
- **配置位置**：[base.py:99-102](lightrag/base.py#L99-L102)
- **作用说明**：高级/低级关键词列表，引导检索方向。
- **影响环节**：
  - ✅ **查询执行** → 在检索时提升这些词的权重

### 5.15 conversation_history（对话历史）

- **类型**：list[dict[str, str]]
- **配置层级**：
  - **QueryParam参数**：`conversation_history`
  - **默认值**：`[]`
- **配置位置**：[base.py:106](lightrag/base.py#L106)
- **作用说明**：多轮对话历史列表，格式：`[{"role": "user/assistant", "content": "消息内容"}, ...]`。
- **影响环节**：
  - ✅ **结果输出** → 注入到LLM prompt中提供上下文（**注意：不参与检索**）
- **Web Console 自动构建**：
  - 在 Web Console 查询工作台中，系统通过 `build_auto_context()` 函数自动构建对话历史
  - 构建逻辑：
    1. 添加持久化摘要（如有）作为 system message
    2. 添加未摘要化的历史消息（`messages[summary_message_upto:]`）
    3. 添加当前用户消息
  - 相关函数：`lightrag_web/app.py` 中的 `build_auto_context()`、`normalize_session_message()`
- **配置示例**：
  ```python
  # 手动设置对话历史
  rag.query(
      "继续讨论刚才的话题",
      QueryParam(
          conversation_history=[
              {"role": "user", "content": "什么是知识图谱？"},
              {"role": "assistant", "content": "知识图谱是一种结构化的知识表示..."},
          ]
      )
  )
  ```

### 5.16 model_func / user_prompt（查询级定制）

- **类型**：Callable | None / str | None
- **配置层级**：
  - **QueryParam参数**：`model_func` / `user_prompt`
  - **默认值**：`None` / `None`
- **配置位置**：[base.py:115-122](lightrag/base.py#L115-L122)
- **作用说明**：本次查询使用的自定义LLM函数 / 追加到prompt末尾的用户指令。
- **影响环节**：
  - ✅ **结果输出** → 模型选择和输出风格控制

### 5.17 enable_rerank（启用重排序）

- **类型**：bool
- **配置层级**：
  - **环境变量**：`RERANK_BY_DEFAULT`
  - **默认值**：`"true"`（字符串）
  - **QueryParam参数**：`enable_rerank`
  - **默认值**：`True`
- **配置位置**：
  - 环境变量：[.env.example:104](/.env.example#L104)
  - QueryParam：[base.py:127](lightrag/base.py#L127)
- **作用说明**：是否启用重排序（需同时配置rerank_model_func才生效）。
- **影响环节**：
  - ✅ **查询执行** → 是否执行重排序步骤
  - ✅ **结果输出** → 结果排序质量

### 5.18 include_references（包含引用）

- **类型**：bool
- **配置层级**：
  - **QueryParam参数**：`include_references`
  - **默认值**：`False`
- **配置位置**：[base.py:133](lightrag/base.py#L133)
- **作用说明**：是否在响应中附加引用列表（文件路径等溯源信息）。
- **影响环节**：
  - ✅ **结果输出** → 返回数据中包含references字段

### 5.19 history_turns（历史对话轮数）

- **类型**：int
- **配置层级**：
  - **环境变量**：`HISTORY_TURNS`
  - **系统常量**：`DEFAULT_HISTORY_TURNS = 0`
  - **QueryParam参数**：`history_turns`
- **配置位置**：
  - 环境变量：[.env.example:101](/.env.example#L101)
  - 常量：[constants.py:56](lightrag/constants.py#L56)
  - QueryParam：[base.py:112](lightrag/base.py#L112)
- **作用说明**：历史对话轮数。
- **影响环节**：
  - ⚠️ **已弃用**：无实际作用，保留仅为兼容性

---

## 第6章 文档分块参数

### 6.1 CHUNK_TOKEN_SIZE（分块大小）

- **类型**：int
- **配置层级**：
  - **环境变量**：`CHUNK_TOKEN_SIZE` / `CHUNK_SIZE`
  - **系统常量**：`DEFAULT_CHUNK_TOKEN_SIZE = 1500`
  - **类参数**：`chunk_token_size`
- **配置位置**：
  - 环境变量：[.env.example:82](/.env.example#L82)
  - 常量：[constants.py:29](lightrag/constants.py#L29)
  - 类参数：[lightrag.py:253](lightrag/lightrag.py#L253)
- **作用说明**：文档分块时每个文本块的最大token数量，同时也是小文件保护阈值（总token ≤ 此值时不切分）。
- **影响环节**：
  - ✅ **文档处理** → 阶段2（分块）：决定块的大小和数量
  - ✅ **数据存储** → chunks_vdb中存储的块数量和总token数
  - ✅ **查询执行** → 间接影响召回粒度和上下文完整性
- **调优建议**：
  - 增大（1500-2000）：保留更多上下文，适合长文档；但可能导致实体提取输入超限
  - 减小（500-800）：更细粒度，适合精确定位；但可能丢失跨块语义

### 6.2 CHUNK_OVERLAP_TOKEN_SIZE（分块重叠）

- **类型**：int
- **配置层级**：
  - **环境变量**：`CHUNK_OVERLAP_TOKEN_SIZE` / `CHUNK_OVERLAP_SIZE`
  - **系统常量**：`DEFAULT_CHUNK_OVERLAP_TOKEN_SIZE = 150`
  - **类参数**：`chunk_overlap_token_size`
- **配置位置**：
  - 环境变量：[.env.example:84](/.env.example#L84)
  - 常量：[constants.py:30](lightrag/constants.py#L30)
  - 类参数：[lightrag.py:257](lightrag/lightrag.py#L257)
- **作用说明**：相邻文本块之间的重叠token数量，保证跨块的语义连续性。
- **影响环节**：
  - ✅ **文档处理** → 分块时的滑动窗口重叠部分
  - ✅ **数据存储** → 总存储token数增加（overlap部分重复存储）
- **调优建议**：
  - 增大（200-300）：增强上下文连贯性，减少信息丢失
  - 减小（50）：减少冗余存储，节省空间
  - **典型设置**：一般为chunk_token_size的5-15%

### 6.3 MIN_CHUNK_SIZE（最小分块大小）

- **类型**：int
- **配置层级**：
  - **环境变量**：`MIN_CHUNK_SIZE`
  - **系统常量**：`DEFAULT_MIN_CHUNK_SIZE = 200`
  - **类参数**：`min_chunk_size`
- **配置位置**：
  - 环境变量：[.env.example:86](/.env.example#L86)
  - 常量：[constants.py:31](lightrag/constants.py#L31)
  - 类参数：[lightrag.py:262](lightrag/lightrag.py#L262)
- **作用说明**：最小文档块token数，切分后小于此值的碎片会自动合并到相邻块。
- **影响环节**：
  - ✅ **文档处理** → 阶段2（分块）：控制碎片的合并策略
  - ✅ **数据存储** → 减少过小的chunk记录
  - ✅ **查询执行** → 提高每个chunk的信息密度
- **调优建议**：
  - 增大（300-500）：更少的小碎片，但可能合并不相关内容
  - 减小（100-150）：更精细的切分，但可能产生信息稀疏的块

### 6.4 split_by_character（切分分隔符）

- **类型**：str
- **配置层级**：
  - **类参数**：`split_by_character`
  - **默认值**：`"## "`
- **配置位置**：
  - 类参数：[lightrag.py:1187](lightrag/lightrag.py#L1187)
- **作用说明**：文档切分时使用的分隔符，用于识别语义边界。默认按Markdown章节标题切分。
- **影响环节**：
  - ✅ **文档处理** → 阶段2（分块）：决定语义边界的识别方式
- **使用示例**：
  ```python
  # 默认按章节切分
  rag.insert(content)
  
  # 自定义分隔符
  rag.insert(content, split_by_character="\n\n")  # 按段落切分
  rag.insert(content, split_by_character="===")   # 按特定标记切分
  ```

### 6.5 chunking_func（自定义分块函数）

- **类型**：Callable
- **配置层级**：
  - **类参数**：`chunking_func`
  - **默认值**：`chunking_by_semantic_boundary`
- **配置位置**：[lightrag.py:284](lightrag/lightrag.py#L284)
- **作用说明**：自定义分块函数，实现基于语义边界的智能切分策略。
- **影响环节**：
  - ✅ **文档处理** → 阶段2（分块）的算法选择
- **函数签名**：
  ```python
  def chunking_func(
      tokenizer: Tokenizer,
      content: str,
      split_by_character: str,
      chunk_overlap_token_size: int,
      chunk_token_size: int,
      min_chunk_size: int
  ) -> Union[List[Dict[str, Any]], Awaitable[List[Dict[str, Any]]]]
  ```
- **返回格式**：
  ```python
  [
      {
          "tokens": int,       # 该块的token数
          "content": str,      # 该块的文本内容
          "chunk_order_index": int  # 块的顺序索引
      },
      ...
  ]
  ```

### 6.6 切分策略说明

默认的 `chunking_by_semantic_boundary` 函数实现以下切分策略：

| 条件 | 处理方式 |
|------|----------|
| 总token ≤ chunk_token_size | 不切分，保持完整 |
| 总token > chunk_token_size | 按分隔符切分 |
| 章节token > chunk_token_size | 滑动窗口切分 |
| 章节token < min_chunk_size | 非最后章节与下一章节合并，最后章节与前一个章节合并 |
| min_chunk_size ≤ 章节token ≤ chunk_token_size | 保持独立 |

---

## 第7章 实体提取参数

### 7.1 MAX_GLEANING（实体提取轮数）

- **类型**：int
- **配置层级**：
  - **环境变量**：`MAX_GLEANING`
  - **系统常量**：`DEFAULT_MAX_GLEANING = 1`
  - **类参数**：`entity_extract_max_gleaning`
- **配置位置**：
  - 环境变量：[.env.example:110](/.env.example#L110)
  - 常量：[constants.py:14](lightrag/constants.py#L14)
  - 类参数：[lightrag.py:232](lightrag/lightrag.py#L232)
- **作用说明**：实体提取的默认最大轮次（gleaning机制）。
- **影响环节**：
  - ✅ **文档处理** → 多轮提取发现更多隐含实体，但API成本线性增长
- **调优建议**：
  - **=1**：快速低成本
  - **=2-3**：更全面
  - **>3**：边际收益递减

### 7.2 MAX_EXTRACT_INPUT_TOKENS（提取输入token限制）

- **类型**：int
- **配置层级**：
  - **环境变量**：`MAX_EXTRACT_INPUT_TOKENS`
  - **系统常量**：`DEFAULT_MAX_EXTRACT_INPUT_TOKENS = 32768`
  - **类参数**：`max_extract_input_tokens`
- **配置位置**：
  - 环境变量：[.env.example:113](/.env.example#L113)
  - 常量：[constants.py:26](lightrag/constants.py#L26)
  - 类参数：[lightrag.py:237](lightrag/lightrag.py#L237)
- **作用说明**：实体提取任务发送给LLM的最大输入token数（含prompt + chunk文本）。
- **影响环节**：
  - ✅ **文档处理** → 限制单个chunk提取时的上下文窗口
- **💡 需小于LLM的context window**，否则会报错

### 7.3 FORCE_LLM_SUMMARY_ON_MERGE（触发摘要的合并次数）

- **类型**：int
- **配置层级**：
  - **环境变量**：`FORCE_LLM_SUMMARY_ON_MERGE`
  - **系统常量**：`DEFAULT_FORCE_LLM_SUMMARY_ON_MERGE = 8`
  - **类参数**：`force_llm_summary_on_merge`
- **配置位置**：
  - 环境变量：[.env.example:113](/.env.example#L113)
  - 常量：[constants.py:18](lightrag/constants.py#L18)
  - 类参数：[lightrag.py:244](lightrag/lightrag.py#L244)
- **作用说明**：当实体被合并N次后强制重新调用LLM生成摘要（防止描述过长或过时）。
- **影响环节**：
  - ✅ **文档处理** → 合并阶段触发LLM摘要更新的频率
  - ✅ **数据存储** → entity.description的更新频率

### 7.4 DEFAULT_ENTITY_NAME_MAX_LENGTH（实体名称最大长度）

- **类型**：int
- **配置层级**：
  - **系统常量**：`DEFAULT_ENTITY_NAME_MAX_LENGTH = 256`
- **配置位置**：[constants.py:15](lightrag/constants.py#L15)
- **作用说明**：实体名称的最大字符长度限制。
- **影响环节**：
  - ✅ **文档处理** → 超长实体名会被截断
  - ✅ **数据存储** → 图谱节点名的长度上限

### 7.5 DEFAULT_ENTITY_TYPES（实体类型白名单）

- **类型**：list[str]
- **配置层级**：
  - **环境变量**：`ENTITY_TYPES`
  - **系统常量**：`DEFAULT_ENTITY_TYPES`
  - **类参数**：`addon_params["entity_types"]`
- **配置位置**：
  - 环境变量：[.env.example:116](/.env.example#L116)
  - 常量：[constants.py:28-40](lightrag/constants.py#L28-L40)
  - 类参数：[lightrag.py:460](lightrag/lightrag.py#L460)
- **默认值**：`["基因", "基因产物", "生物学过程", "分子功能", "染色体或基因区间", "性状和表型", "植物部位或器官", "发育阶段", "具体品种或亚种", "物种或分类单元", "病害或疾病", "病原体或害虫", "环境胁迫", "育种方法和技术", "处理因素或条件", "农事操作"]`
- **作用说明**：允许LLM提取的实体类型白名单，限制提取范围以降低噪声。
- **影响环节**：
  - ✅ **文档处理** → 实体提取时只保留列表中的类型
  - ✅ **数据存储** → 图谱节点的type字段值域
- **💡 自定义建议**：可根据业务场景调整，如通用领域可使用"Person"、"Organization"、"Location"等，医疗领域可添加"Disease"、"Symptom"、"Drug"等

---

## 第8章 摘要生成参数

### 8.1 SUMMARY_MAX_TOKENS（描述最大token数）

- **类型**：int
- **配置层级**：
  - **环境变量**：`SUMMARY_MAX_TOKENS`
  - **系统常量**：`DEFAULT_SUMMARY_MAX_TOKENS = 1200`
  - **类参数**：`summary_max_tokens`
- **配置位置**：
  - 环境变量：[.env.example:125](/.env.example#L125)
  - 常量：[constants.py:19](lightrag/constants.py#L19)
  - 类参数：[lightrag.py:356](lightrag/lightrag.py#L356)
- **作用说明**：实体/关系描述的最大token数，超出则触发LLM摘要。
- **影响环节**：
  - ✅ **文档处理** → 控制描述字段的长度上限
  - ✅ **数据存储** → 单个entity/relation记录的大小

### 8.2 SUMMARY_CONTEXT_SIZE（摘要输入上下文大小）

- **类型**：int
- **配置层级**：
  - **环境变量**：`SUMMARY_CONTEXT_SIZE`
  - **系统常量**：`DEFAULT_SUMMARY_CONTEXT_SIZE = 12000`
  - **类参数**：`summary_context_size`
- **配置位置**：
  - 环境变量：[.env.example:128](/.env.example#L128)
  - 常量：[constants.py:23](lightrag/constants.py#L23)
  - 类参数：[lightrag.py:361](lightrag/lightrag.py#L361)
- **作用说明**：发送给LLM进行摘要的最大输入token数。
- **影响环节**：
  - ✅ **文档处理** → 摘要任务的input token限制

### 8.3 SUMMARY_LENGTH_RECOMMENDED（推荐摘要长度）

- **类型**：int
- **配置层级**：
  - **环境变量**：`SUMMARY_LENGTH_RECOMMENDED`
  - **系统常量**：`DEFAULT_SUMMARY_LENGTH_RECOMMENDED = 600`
  - **类参数**：`summary_length_recommended`
- **配置位置**：
  - 环境变量：[.env.example:131](/.env.example#L131)
  - 常量：[constants.py:21](lightrag/constants.py#L21)
  - 类参数：[lightrag.py:366](lightrag/lightrag.py#L366)
- **作用说明**：推荐LLM生成的摘要输出长度（token数）。
- **影响环节**：
  - ✅ **文档处理** → 摘要任务的output token目标

### 8.4 SUMMARY_LANGUAGE（摘要目标语言）

- **类型**：str
- **配置层级**：
  - **环境变量**：`SUMMARY_LANGUAGE`
  - **系统常量**：`DEFAULT_SUMMARY_LANGUAGE = "Chinese"`
  - **类参数**：`addon_params["language"]`
- **配置位置**：
  - 环境变量：[.env.example:134](/.env.example#L134)
  - 常量：[constants.py:13](lightrag/constants.py#L13)
  - 类参数：[lightrag.py:457](lightrag/lightrag.py#L457)
- **作用说明**：实体/关系描述摘要的默认生成语言。
- **影响环节**：
  - ✅ **文档处理** → 阶段4（摘要生成）：LLM生成摘要的目标语言
  - ✅ **数据存储** → 存储在entity/relation的description字段
- **配置示例**：
  ```python
  # .env文件
  SUMMARY_LANGUAGE=Chinese
  
  # 或在代码中
  rag = LightRAG(
      addon_params={"language": "Chinese"}
  )
  ```

---

## 第9章 性能调优参数

### 9.1 MAX_ASYNC（LLM最大并发数）

- **类型**：int
- **配置层级**：
  - **环境变量**：`MAX_ASYNC`
  - **系统常量**：`DEFAULT_MAX_ASYNC = 4`
  - **类参数**：`llm_model_max_async`
- **配置位置**：
  - 环境变量：[.env.example:74](/.env.example#L74)
  - 常量：[constants.py:88](lightrag/constants.py#L88)
  - 类参数：[lightrag.py:372](lightrag/lightrag.py#L372)
- **作用说明**：最大并发LLM API调用数，控制实体提取和摘要生成的并行度。
- **影响环节**：
  - ✅ **文档处理** → 直接影响多chunk并行提取的速度（增大→更快但可能触发限流）
  - ✅ **查询执行** → 间接影响复杂查询的处理速度
- **调优建议**：
  - 小规模个人应用：2-4
  - 中等规模生产：8-16
  - 大规模高性能：16-32（需确认API提供商限额）

### 9.2 MAX_PARALLEL_INSERT（最大并行插入数）

- **类型**：int
- **配置层级**：
  - **环境变量**：`MAX_PARALLEL_INSERT`
  - **系统常量**：`DEFAULT_MAX_PARALLEL_INSERT = 2`
  - **类参数**：`max_parallel_insert`
- **配置位置**：
  - 环境变量：[.env.example:75](/.env.example#L75)
  - 常量：[constants.py:89](lightrag/constants.py#L89)
  - 类参数：[lightrag.py:410](lightrag/lightrag.py#L410)
- **作用说明**：最大并行文档插入数，允许多个文档同时进入处理流水线。
- **影响环节**：
  - ✅ **文档处理** → 批量导入时提高吞吐量（增大→更多文档同时处理）
  - ✅ **数据存储** → 并发写入可能导致IO竞争（需配合存储后端的并发能力）
- **调优建议**：
  - 内存受限环境：1（串行处理）
  - 标准生产环境：4-8
  - 高性能集群：8-16

### 9.3 DEFAULT_WOKERS（服务器工作线程数）

- **类型**：int
- **配置层级**：
  - **系统常量**：`DEFAULT_WOKERS = 2`
- **配置位置**：[constants.py:9](lightrag/constants.py#L9)
- **作用说明**：Gunicorn等WSGI服务器的工作线程/进程数。
- **影响环节**：
  - ○ **全局** → 仅影响HTTP服务器部署时的并发处理能力

### 9.4 DEFAULT_TIMEOUT（服务器超时时间）

- **类型**：int（秒）
- **配置层级**：
  - **系统常量**：`DEFAULT_TIMEOUT = 300`
- **配置位置**：[constants.py:96](lightrag/constants.py#L96)
- **作用说明**：Gunicorn worker超时时间。
- **影响环节**：
  - ○ **全局** → 仅影响HTTP服务器部署时的超时保护

---

## 第10章 重排序参数

### 10.1 MIN_RERANK_SCORE（重排序最小分数）

- **类型**：float
- **配置层级**：
  - **环境变量**：`MIN_RERANK_SCORE`
  - **系统常量**：`DEFAULT_MIN_RERANK_SCORE = 0.0`
  - **类参数**：`min_rerank_score`
- **配置位置**：
  - 环境变量：[.env.example:45](/.env.example#L45)
  - 常量：[constants.py:59](lightrag/constants.py#L59)
  - 类参数：[lightrag.py:390](lightrag/lightrag.py#L390)
- **作用说明**：重排序结果的最低分数阈值，低于此值的结果被过滤。
- **影响环节**：
  - ✅ **查询执行** → 阶段6（重排序）：质量控制
  - ✅ **结果输出** → 过滤低相关性内容

### 10.2 COHERE_API_KEY（Cohere重排序API密钥）

- **类型**：str
- **配置层级**：
  - **环境变量**：`COHERE_API_KEY`（可选，无默认值）
- **配置位置**：
  - 环境变量：[.env.example:48](/.env.example#L48)
  - 代码位置：[rerank.py:431](lightrag/rerank.py#L431)
- **作用说明**：Cohere重排序服务的API密钥。
- **影响环节**：
  - ✅ **查询执行** → 阶段6（重排序）：使用Cohere服务进行重排序
- **💡 提示**：如果同时设置了`RERANK_BINDING_API_KEY`，会优先使用`COHERE_API_KEY`

### 10.3 JINA_API_KEY（Jina重排序API密钥）

- **类型**：str
- **配置层级**：
  - **环境变量**：`JINA_API_KEY`（可选，无默认值）
- **配置位置**：
  - 环境变量：[.env.example:49](/.env.example#L49)
  - 代码位置：[rerank.py:473](lightrag/rerank.py#L473)
- **作用说明**：Jina重排序服务的API密钥。
- **影响环节**：
  - ✅ **查询执行** → 阶段6（重排序）：使用Jina服务进行重排序
- **💡 提示**：如果同时设置了`RERANK_BINDING_API_KEY`，会优先使用`JINA_API_KEY`

### 10.4 DASHSCOPE_API_KEY（阿里云DashScope重排序API密钥）

- **类型**：str
- **配置层级**：
  - **环境变量**：`DASHSCOPE_API_KEY`（可选，无默认值）
- **配置位置**：
  - 环境变量：[.env.example:50](/.env.example#L50)
  - 代码位置：[rerank.py:513](lightrag/rerank.py#L513)
- **作用说明**：阿里云DashScope重排序服务的API密钥。
- **影响环节**：
  - ✅ **查询执行** → 阶段6（重排序）：使用阿里云DashScope服务进行重排序
- **💡 提示**：如果同时设置了`RERANK_BINDING_API_KEY`，会优先使用`DASHSCOPE_API_KEY`

### 10.5 RERANK_BINDING_API_KEY（通用重排序API密钥）

- **类型**：str
- **配置层级**：
  - **环境变量**：`RERANK_BINDING_API_KEY`（可选，无默认值）
- **配置位置**：
  - 环境变量：[.env.example:51](/.env.example#L51)
  - 代码位置：[rerank.py:431,473,513](lightrag/rerank.py#L431)
- **作用说明**：通用重排序服务的API密钥，作为备用密钥使用。
- **影响环节**：
  - ✅ **查询执行** → 阶段6（重排序）：当特定服务的API密钥未设置时使用此密钥
- **💡 提示**：这是一个备用密钥，优先级低于特定服务的API密钥

### 10.6 rerank_model_func（重排序模型函数）

- **类型**：Callable | None
- **配置层级**：
  - **类参数**：`rerank_model_func`（可选）
  - **默认值**：None
- **配置位置**：[lightrag.py:387](lightrag/lightrag.py#L387)
- **作用说明**：重排序模型函数，对检索结果重新打分排序。
- **影响环节**：
  - ✅ **查询执行** → 阶段6（重排序）：提升最终排序质量
  - ✅ **结果输出** → 更相关的结果排在前面

### 10.7 DEFAULT_RERANK_BINDING（重排序绑定配置）

- **类型**：str
- **配置层级**：
  - **系统常量**：`DEFAULT_RERANK_BINDING = "null"`
- **配置位置**：[constants.py:60](lightrag/constants.py#L60)
- **作用说明**：默认重排序模型绑定配置。
- **影响环节**：
  - ✅ **查询执行** → 选择内置还是自定义rerank实现

---

## 第11章 Source ID管理参数

### 11.1 MAX_SOURCE_IDS_PER_ENTITY（实体最大source_id数）

- **类型**：int
- **配置层级**：
  - **环境变量**：`MAX_SOURCE_IDS_PER_ENTITY`
  - **系统常量**：`DEFAULT_MAX_SOURCE_IDS_PER_ENTITY = 300`
  - **类参数**：`max_source_ids_per_entity`
- **配置位置**：
  - 环境变量：[.env.example:57](/.env.example#L57)
  - 常量：[constants.py:63](lightrag/constants.py#L63)
  - 类参数：[lightrag.py:420](lightrag/lightrag.py#L420)
- **作用说明**：每个实体最多保留的source_id（关联的chunk ID）数量。
- **影响环节**：
  - ✅ **文档处理** → 合并阶段控制source_id列表的增长
  - ✅ **数据存储** → 单个entity记录的大小上限
  - ✅ **查询执行** → 限制可回溯的原始文本范围

### 11.2 MAX_SOURCE_IDS_PER_RELATION（关系最大source_id数）

- **类型**：int
- **配置层级**：
  - **环境变量**：`MAX_SOURCE_IDS_PER_RELATION`
  - **系统常量**：`DEFAULT_MAX_SOURCE_IDS_PER_RELATION = 300`
  - **类参数**：`max_source_ids_per_relation`
- **配置位置**：
  - 环境变量：[.env.example:60](/.env.example#L60)
  - 常量：[constants.py:64](lightrag/constants.py#L64)
  - 类参数：[lightrag.py:427](lightrag/lightrag.py#L427)
- **作用说明**：每个关系最多保留的source_id（关联的chunk ID）数量。
- **影响环节**：
  - ✅ **文档处理** → 合并阶段控制source_id列表的增长
  - ✅ **数据存储** → 单个relation记录的大小上限
  - ✅ **查询执行** → 限制可回溯的原始文本范围

### 11.3 SOURCE_IDS_LIMIT_METHOD（Source ID限制策略）

- **类型**：str
- **配置层级**：
  - **环境变量**：`SOURCE_IDS_LIMIT_METHOD`
  - **系统常量**：`DEFAULT_SOURCE_IDS_LIMIT_METHOD = "FIFO"`
  - **类参数**：`source_ids_limit_method`
- **配置位置**：
  - 环境变量：[.env.example:63](/.env.example#L63)
  - 常量：[constants.py:70](lightrag/constants.py#L70)
  - 类参数：[lightrag.py:437](lightrag/lightrag.py#L437)
- **作用说明**：默认的Source ID限制策略。
- **影响环节**：
  - ✅ **文档处理** → 控制新文档信息的覆盖策略
- **可选值**：
  - **FIFO（默认推荐）**：先进先出，移除最早的，保留最新的
  - **KEEP**：保留最早的source_id，拒绝新增（合并操作较少，速度更快）

### 11.4 SOURCE_IDS_LIMIT_METHOD_KEEP / SOURCE_IDS_LIMIT_METHOD_FIFO（策略标识符）

- **类型**：str（常量）
- **配置层级**：
  - **系统常量**：
    - `SOURCE_IDS_LIMIT_METHOD_KEEP = "KEEP"`
    - `SOURCE_IDS_LIMIT_METHOD_FIFO = "FIFO"`
- **配置位置**：[constants.py:68-69](lightrag/constants.py#L68-L69)
- **作用说明**：Source ID限制策略的标识符常量，用于枚举有效值。

### 11.5 VALID_SOURCE_IDS_LIMIT_METHODS（有效策略集合）

- **类型**：set[str]
- **配置层级**：
  - **系统常量**：`VALID_SOURCE_IDS_LIMIT_METHODS = {"KEEP", "FIFO"}`
- **配置位置**：[constants.py:71-74](lightrag/constants.py#L71-L74)
- **作用说明**：有效的Source ID限制方法集合，用于参数验证。
- **影响环节**：
  - ✅ **文档处理** → 初始化时验证source_ids_limit_method参数是否合法

---

## 第12章 日志配置参数

### 12.1 LOG_LEVEL（日志级别）

- **类型**：str
- **配置层级**：
  - **环境变量**：`LOG_LEVEL`
  - **默认值**：`INFO`
- **配置位置**：[.env.example:60](/.env.example#L60)
- **作用说明**：日志级别，控制输出的详细程度（DEBUG/INFO/WARNING/ERROR）。
- **影响环节**：
  - ○ **全局** → 仅影响日志输出，不影响功能逻辑
- **💡 调试时**设为DEBUG可查看详细的内部处理过程

### 12.2 LOG_FILENAME（日志文件名）

- **类型**：str
- **配置层级**：
  - **环境变量**：`LOG_FILENAME`
  - **系统常量**：`DEFAULT_LOG_FILENAME = "lightrag.log"`
- **配置位置**：
  - 常量：[constants.py:105](lightrag/constants.py#L105)
  - 环境变量：[.env.example:140](/.env.example#L140)
- **作用说明**：日志文件的名称。
- **影响环节**：
  - ○ **全局** → 日志保存在`{working_dir}/{LOG_FILENAME}`

### 12.3 LOG_MAX_BYTES（日志文件最大大小）

- **类型**：int（字节）
- **配置层级**：
  - **环境变量**：`LOG_MAX_BYTES`
  - **系统常量**：`DEFAULT_LOG_MAX_BYTES = 10485760` (10MB)
- **配置位置**：
  - 常量：[constants.py:103](lightrag/constants.py#L103)
  - 环境变量：[.env.example:141](/.env.example#L141)
- **作用说明**：单个日志文件的最大字节数，超出后自动轮转。
- **影响环节**：
  - ○ **全局** → 控制磁盘空间占用

### 12.4 LOG_BACKUP_COUNT（日志备份数量）

- **类型**：int
- **配置层级**：
  - **环境变量**：`LOG_BACKUP_COUNT`
  - **系统常量**：`DEFAULT_LOG_BACKUP_COUNT = 5`
- **配置位置**：
  - 常量：[constants.py:104](lightrag/constants.py#L104)
  - 环境变量：[.env.example:142](/.env.example#L142)
- **作用说明**：保留的历史日志文件数量。
- **影响环节**：
  - ○ **全局** → 轮转后的备份文件数

### 12.5 LOG_DIR（日志文件目录）

- **类型**：str
- **配置层级**：
  - **环境变量**：`LOG_DIR`
  - **默认值**：当前工作目录（os.getcwd()）
- **配置位置**：
  - 环境变量：[.env.example:145](/.env.example#L145)
  - 代码位置：[utils.py:356](lightrag/utils.py#L356)
- **作用说明**：日志文件的保存目录。
- **影响环节**：
  - ○ **全局** → 日志文件的物理存储位置
- **配置示例**：
  ```python
  # .env文件
  LOG_DIR=./logs
  ```

### 12.6 VERBOSE（详细调试模式）

- **类型**：str
- **配置层级**：
  - **环境变量**：`VERBOSE`
  - **默认值**：`"false"`
- **配置位置**：
  - 环境变量：[.env.example:148](/.env.example#L148)
  - 代码位置：[utils.py:238](lightrag/utils.py#L238)
- **作用说明**：启用详细调试模式，输出更详细的调试信息。
- **影响环节**：
  - ○ **全局** → 仅影响日志输出的详细程度
- **可选值**：
  - `"true"`：启用详细调试
  - `"false"`：关闭详细调试

### 12.7 log_level / log_file_path（已弃用参数）

- **类型**：int | None / str | None
- **配置层级**：
  - **类参数**：`log_level` / `log_file_path`
  - **默认值**：None / None
- **配置位置**：[lightrag.py:185-186](lightrag/lightrag.py#L185-L186)
- **作用说明**：日志级别和日志文件路径配置。
- **影响环节**：
  - ○ **全局** → 仅影响日志输出
- **⚠️ 已弃用**：请使用utils.py中的setup_logger()函数替代

---

## 第13章 缓存配置参数

### 13.1 ENABLE_LLM_CACHE（启用LLM缓存）

- **类型**：bool
- **配置层级**：
  - **环境变量**：`ENABLE_LLM_CACHE`
  - **默认值**：`true`（字符串）
  - **类参数**：`enable_llm_cache`
- **配置位置**：
  - 环境变量：[.env.example:153](/.env.example#L153)
  - 类参数：[lightrag.py:401](lightrag/lightrag.py#L401)
- **作用说明**：是否启用LLM响应缓存，相同输入复用之前的结果以节省API成本。
- **影响环节**：
  - ✅ **文档处理** → 实体提取时避免重复调用（相同chunk内容命中缓存）
  - ✅ **查询执行** → 相似查询复用之前的LLM响应
- **💡 强烈建议开启**，可降低30-50%的API调用成本

### 13.2 ENABLE_LLM_CACHE_FOR_ENTITY_EXTRACT（实体提取缓存）

- **类型**：bool
- **配置层级**：
  - **环境变量**：`ENABLE_LLM_CACHE_FOR_ENTITY_EXTRACT`
  - **默认值**：`true`（字符串）
  - **类参数**：`enable_llm_cache_for_entity_extract`
- **配置位置**：
  - 环境变量：[.env.example:154](/.env.example#L154)
  - 类参数：[lightrag.py:404](lightrag/lightrag.py#L404)
- **作用说明**：是否单独为实体提取步骤启用缓存（即使全局缓存关闭也可独立开启）。
- **影响环节**：
  - ✅ **文档处理** → 实体提取是成本最高的步骤，单独控制更灵活

---

## 第14章 会话管理配置参数

本章介绍 Web Console 会话管理相关的配置参数。会话管理功能支持聊天式查询体验，包括持久化摘要、自动上下文构建等特性。

### 14.1 SESSION_STORAGE_DIR（会话存储目录）

- **类型**：str
- **配置层级**：
  - **默认值**：`_web_sessions`（相对于 working_dir）
- **作用说明**：会话数据存储的目录名称。
- **影响环节**：
  - ✅ **数据存储** → 会话文件保存在 `{working_dir}/{SESSION_STORAGE_DIR}/` 目录下
- **存储结构**：
  ```
  {working_dir}/_web_sessions/
  ├── {session_id}.json      # 会话数据文件
  ├── {session_id}.json      # 会话数据文件
  └── sessions_index.json    # 会话索引文件
  ```

### 14.2 SESSION_ID_PREFIX（会话ID前缀）

- **类型**：str
- **配置层级**：
  - **默认值**：`session-`
- **作用说明**：会话ID的前缀标识。
- **影响环节**：
  - ✅ **数据存储** → 会话文件命名格式：`{SESSION_ID_PREFIX}{uuid}.json`

### 14.3 MAX_SESSION_TITLE_LENGTH（会话标题最大长度）

- **类型**：int
- **配置层级**：
  - **默认值**：`50`
- **作用说明**：会话标题的最大字符长度。
- **影响环节**：
  - ✅ **数据存储** → 自动生成的会话标题会被截断到此长度
- **自动生成规则**：从首条用户消息的前50个字符生成标题

### 14.4 PERSISTENT_SUMMARY_MAX_TOKENS（持久摘要最大token数）

- **类型**：int
- **配置层级**：
  - **默认值**：`2000`
- **作用说明**：持久化摘要的最大token数限制。
- **影响环节**：
  - ✅ **查询执行** → 控制注入到上下文的摘要长度
  - ✅ **结果输出** → 影响LLM对历史对话的理解

### 14.5 SUMMARY_TRIGGER_MESSAGE_COUNT（摘要触发消息数）

- **类型**：int
- **配置层级**：
  - **默认值**：`20`
- **作用说明**：触发自动摘要的消息数量阈值。
- **影响环节**：
  - ✅ **查询执行** → 当消息数超过此值时，自动触发摘要生成
- **调优建议**：
  - 小模型（8K上下文）：10-15
  - 大模型（32K+上下文）：20-30

### 14.6 会话数据结构

会话数据以JSON格式存储，包含以下字段：

| 字段 | 类型 | 说明 |
|------|------|------|
| `session_id` | string | 会话唯一标识符 |
| `title` | string | 会话标题（自动从首条消息生成） |
| `persistent_summary` | string | 持久化摘要（压缩历史对话） |
| `persistent_summary_updated_at` | string | 摘要最后更新时间（ISO格式） |
| `summary_message_upto` | int | 已摘要化的消息边界索引 |
| `messages` | array | 消息列表 |
| `workspace` | string | 所属工作区 |
| `created_at` | string | 创建时间（ISO格式） |
| `updated_at` | string | 最后更新时间（ISO格式） |
| `message_count` | int | 消息总数 |

### 14.7 会话索引文件结构

会话索引文件 `sessions_index.json` 用于快速查询会话列表：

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

### 14.8 自动上下文构建机制

Web Console 查询时，系统自动构建上下文：

```
会话数据 (session_data)
    │
    ├─→ persistent_summary（持久化摘要）
    │       │
    │       └─→ 作为 system message 添加
    │           格式: {"role": "system", "content": "会话持久摘要:\n{摘要内容}"}
    │
    ├─→ messages[summary_message_upto:]（未摘要化的历史消息）
    │       │
    │       └─→ 直接添加到上下文
    │           格式: [{"role": "user/assistant", "content": "..."}]
    │
    └─→ 当前用户消息
            │
            └─→ 添加到上下文末尾
    │
    ▼
完整上下文消息列表 → 作为 conversation_history 发送给 LLM
```

### 14.9 相关函数（lightrag_web/app.py）

| 函数 | 职责 |
|------|------|
| `build_auto_context()` | 自动上下文构建 |
| `build_default_session()` | 创建默认会话 |
| `normalize_session_message()` | 消息格式标准化 |
| `trim_summary_tokens()` | 摘要 token 裁剪 |
| `get_session_file_path()` | 获取会话文件路径 |
| `load_session()` | 加载会话数据 |
| `save_session()` | 保存会话数据 |
| `get_sessions_index()` | 获取会话索引 |
| `update_sessions_index()` | 更新会话索引 |

---

## 第15章 其他参数

### 15.1 GRAPH_FIELD_SEP（字段分隔符）

- **类型**：str
- **配置层级**：
  - **系统常量**：`GRAPH_FIELD_SEP = "<SEP>"`
- **配置位置**：[constants.py:43](lightrag/constants.py#L43)
- **作用说明**：用于拼接关系键、描述片段的字段分隔符。
- **影响环节**：
  - ✅ **数据存储** → relation_key格式：`src<SEP>relation<SEP>tgt`
- **⚠️ 不可更改**：数据一旦插入后，修改此常量将导致无法读取已有数据

### 15.2 MAX_FILE_PATHS（最大文件路径数）

- **类型**：int
- **配置层级**：
  - **环境变量**：`MAX_FILE_PATHS`
  - **系统常量**：`DEFAULT_MAX_FILE_PATHS = 100`
  - **类参数**：`max_file_paths`
- **配置位置**：
  - 环境变量：[.env.example:160](/.env.example#L160)
  - 常量：[constants.py:76](lightrag/constants.py#L76)
  - 类参数：[lightrag.py:448](lightrag/lightrag.py#L448)
- **作用说明**：实体/关系的file_path字段最多记录的文件路径数。
- **影响环节**：
  - ✅ **数据存储** → 仅用于显示目的（UI展示来源），不影响查询

### 15.3 DEFAULT_MAX_FILE_PATH_LENGTH（文件路径字段长度）

- **类型**：int
- **配置层级**：
  - **系统常量**：`DEFAULT_MAX_FILE_PATH_LENGTH = 32768`
- **配置位置**：[constants.py:80](lightrag/constants.py#L80)
- **作用说明**：Milvus等向量库schema中file_path字段的最大长度。
- **影响环节**：
  - ✅ **数据存储** → 特定存储后端的字段长度限制

### 15.4 DEFAULT_FILE_PATH_MORE_PLACEHOLDER（文件路径占位符）

- **类型**：str
- **配置层级**：
  - **系统常量**：`DEFAULT_FILE_PATH_MORE_PLACEHOLDER = "truncated"`
- **配置位置**：[constants.py:82](lightrag/constants.py#L82)
- **作用说明**：当file_path超出上限时的占位符文本。
- **影响环节**：
  - ✅ **结果输出** → 显示给用户的提示信息

### 15.5 addon_params（扩展参数字典）

- **类型**：dict[str, Any]
- **配置层级**：
  - **类参数**：`addon_params`
  - **默认值**：`{"language": "Chinese", "entity_types": [...]}`
- **配置位置**：[lightrag.py:455](lightrag/lightrag.py#L455)
- **作用说明**：扩展参数字典，当前支持language（摘要语言）和entity_types（允许的实体类型）。
- **影响环节**：
  - ✅ **文档处理** → 实体提取的语言和类型约束

### 15.6 ollama_server_infos（Ollama服务器信息）

- **类型**：OllamaServerInfos | None
- **配置层级**：
  - **类参数**：`ollama_server_infos`
  - **默认值**：None（自动创建默认配置）
- **配置位置**：[lightrag.py:475](lightrag/lightrag.py#L475)
- **作用说明**：Ollama本地模型服务的配置信息。
- **影响环节**：
  - ✅ **文档处理/查询执行** → 使用Ollama作为LLM后端时的默认参数

### 15.7 Ollama系列常量

- **配置层级**：
  - **系统常量**：
    - `DEFAULT_OLLAMA_MODEL_NAME = "lightrag"`
    - `DEFAULT_OLLAMA_MODEL_TAG = "latest"`
    - `DEFAULT_OLLAMA_MODEL_SIZE = 7365960935`
    - `DEFAULT_OLLAMA_CREATED_AT = "2024-01-15T00:00:00Z"`
    - `DEFAULT_OLLAMA_DIGEST = "sha256:lightrag"`
- **配置位置**：[constants.py:108-112](lightrag/constants.py#L108-L112)
- **作用说明**：Ollama本地模型服务的默认配置。
- **影响环节**：
  - ✅ **文档处理/查询执行** → 使用Ollama作为LLM后端时的默认参数

---
> **文档结束**
>
> **总计配置项**：145个（按功能分类）
>
> **核心特点**：每个参数包含完整的配置层级说明，避免重复
