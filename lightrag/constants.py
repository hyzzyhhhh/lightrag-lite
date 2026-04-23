"""
LightRAG 集中配置常量。

此模块定义了 LightRAG 系统各部分使用的配置常量默认值。
集中管理这些值可确保一致性并简化维护工作。
"""

# 服务器设置默认值
DEFAULT_WOKERS = 2
DEFAULT_MAX_GRAPH_NODES = 1000

# 提取设置默认值
DEFAULT_SUMMARY_LANGUAGE = "Chinese"  # 文档处理的默认语言
DEFAULT_MAX_GLEANING = 1
DEFAULT_ENTITY_NAME_MAX_LENGTH = 256

# 触发 LLM 摘要的描述片段数量阈值
DEFAULT_FORCE_LLM_SUMMARY_ON_MERGE = 8
# 触发 LLM 摘要的最大描述 token 大小
DEFAULT_SUMMARY_MAX_TOKENS = 1200
# 推荐的 LLM 摘要输出长度（token 数）
DEFAULT_SUMMARY_LENGTH_RECOMMENDED = 600
# 发送给 LLM 进行摘要的最大 token 大小
DEFAULT_SUMMARY_CONTEXT_SIZE = 12000
# 实体提取输入上下文允许的最大 token 大小
DEFAULT_MAX_EXTRACT_INPUT_TOKENS = 32768

# 文档切分配置默认值
DEFAULT_CHUNK_TOKEN_SIZE = 1500  # 每个文档块的最大token数
DEFAULT_CHUNK_OVERLAP_TOKEN_SIZE = 150  # 文档块之间的重叠token数
DEFAULT_MIN_CHUNK_SIZE = 200  # 最小文档块token数，小于此值的碎片将合并

# 如果 .env 中未指定 ENTITY_TYPES，则使用默认实体类型
DEFAULT_ENTITY_TYPES = [
    "基因",
    "基因产物",
    "生物学过程",
    "分子功能",
    "染色体或基因区间",
    "性状和表型",
    "植物部位或器官",
    "发育阶段",
    "具体品种或亚种",
    "物种或分类单元",
    "病害或疾病",
    "病原体或害虫",
    "环境胁迫",
    "育种方法和技术",
    "处理因素或条件",
    "农事操作",
]

# 字段分隔符：用于 description、source_id 和 relation-key 字段（数据插入后不可更改）
GRAPH_FIELD_SEP = "<SEP>"

# 查询和检索配置默认值
DEFAULT_TOP_K = 60
DEFAULT_CHUNK_TOP_K = 20
DEFAULT_MAX_ENTITY_TOKENS = 9000
DEFAULT_MAX_RELATION_TOKENS = 12000
DEFAULT_MAX_TOTAL_TOKENS = 65536
DEFAULT_COSINE_THRESHOLD = 0.2
DEFAULT_RELATED_CHUNK_NUMBER = 5
DEFAULT_KG_CHUNK_PICK_METHOD = "VECTOR"

# TODO: 已弃用。所有 conversation_history 消息都会发送给 LLM。
DEFAULT_HISTORY_TURNS = 0

# 重排序配置默认值
DEFAULT_MIN_RERANK_SCORE = 0.0
DEFAULT_RERANK_BINDING = "null"

# 实体和关系元数据中 source_id 的默认限制
DEFAULT_MAX_SOURCE_IDS_PER_ENTITY = 300
DEFAULT_MAX_SOURCE_IDS_PER_RELATION = 300
### chunk_id 限制方法控制：FIFO, KEEP
###    FIFO: 先进先出
###    KEEP: 保留最旧的（合并操作较少，速度更快）
SOURCE_IDS_LIMIT_METHOD_KEEP = "KEEP"
SOURCE_IDS_LIMIT_METHOD_FIFO = "FIFO"
DEFAULT_SOURCE_IDS_LIMIT_METHOD = SOURCE_IDS_LIMIT_METHOD_FIFO
VALID_SOURCE_IDS_LIMIT_METHODS = {
    SOURCE_IDS_LIMIT_METHOD_KEEP,
    SOURCE_IDS_LIMIT_METHOD_FIFO,
}
# 实体/关系 file_path 字段中存储的最大文件路径数量（仅用于显示，不影响查询性能）
DEFAULT_MAX_FILE_PATHS = 100

# Milvus Schema 中实体和关系的 file_path 字段长度（不应更改）
# file_path 必须在元数据中存储最多 DEFAULT_MAX_FILE_PATHS 限制的所有文件路径。
DEFAULT_MAX_FILE_PATH_LENGTH = 32768
# 实体和关系元数据中更多文件路径的占位符（不应更改）
DEFAULT_FILE_PATH_MORE_PLACEHOLDER = "truncated"

# LLM 默认温度参数
DEFAULT_TEMPERATURE = 1.0

# 异步配置默认值
DEFAULT_MAX_ASYNC = 4  # 默认最大异步操作数
DEFAULT_MAX_PARALLEL_INSERT = 2  # 默认最大并行插入操作数

# Embedding 配置默认值
DEFAULT_EMBEDDING_FUNC_MAX_ASYNC = 8  # Embedding 函数默认最大异步数
DEFAULT_EMBEDDING_BATCH_NUM = 10  # Embedding 计算默认批次大小

# Gunicorn worker 超时时间
DEFAULT_TIMEOUT = 300

# LLM 和 Embedding 默认超时时间
DEFAULT_LLM_TIMEOUT = 180
DEFAULT_EMBEDDING_TIMEOUT = 30

# 日志配置默认值
DEFAULT_LOG_MAX_BYTES = 10485760  # 默认 10MB
DEFAULT_LOG_BACKUP_COUNT = 5  # 默认 5 个备份
DEFAULT_LOG_FILENAME = "lightrag.log"  # 默认日志文件名

# Ollama 服务器配置默认值
DEFAULT_OLLAMA_MODEL_NAME = "lightrag"
DEFAULT_OLLAMA_MODEL_TAG = "latest"
DEFAULT_OLLAMA_MODEL_SIZE = 7365960935
DEFAULT_OLLAMA_CREATED_AT = "2024-01-15T00:00:00Z"
DEFAULT_OLLAMA_DIGEST = "sha256:lightrag"
