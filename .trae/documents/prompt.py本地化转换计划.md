# prompt.py文件本地化转换计划

## 任务目标

将 `d:\commonly used\LightRAG-main\lightrag_lite\lightrag\prompt.py` 文件中的所有英文提示词完整转换为中文提示词。

## 转换原则

1. **内容完整性**：保持原始提示词的所有内容，不增删任何信息
2. **语义准确性**：确保翻译后的中文准确传达原文含义
3. **结构一致性**：保持提示词的结构、格式和占位符不变
4. **专业性**：使用专业的技术术语和表达方式
5. **可读性**：确保中文表达流畅自然

## 文件分析

### 需要转换的提示词清单

| 序号 | 提示词名称 | 行数 | 字符数 | 主要内容 |
|------|-----------|------|--------|---------|
| 1 | entity_extraction_system_prompt | 11-61 | ~2000 | 实体提取系统提示词（角色、指令、示例） |
| 2 | entity_extraction_user_prompt | 63-82 | ~500 | 实体提取用户提示词（任务、指令、数据） |
| 3 | entity_continue_extraction_user_prompt | 84-100 | ~600 | 继续提取用户提示词（任务、指令） |
| 4 | entity_extraction_examples | 102-183 | ~3000 | 实体提取示例（3个完整示例） |
| 5 | summarize_entity_descriptions | 185-218 | ~800 | 摘要实体描述提示词 |
| 6 | fail_response | 220-222 | ~50 | 失败响应消息 |
| 7 | rag_response | 224-276 | ~1500 | RAG响应提示词 |
| 8 | naive_rag_response | 278-330 | ~1300 | 朴素RAG响应提示词 |
| 9 | kg_query_context | 332-357 | ~200 | 知识图谱查询上下文模板 |
| 10 | naive_query_context | 359-372 | ~100 | 朴素查询上下文模板 |
| 11 | keywords_extraction | 374-396 | ~800 | 关键词提取提示词 |
| 12 | keywords_extraction_examples | 398-432 | ~800 | 关键词提取示例（3个示例） |

### 不需要转换的内容

1. **Python代码结构**：变量定义、字典结构等
2. **分隔符符号**：`<|#|>`、`<|COMPLETE|>`等符号标记
3. **占位符**：`{entity_types}`、`{tuple_delimiter}`等格式化占位符
4. **JSON格式标记**：`{`、`}`、`[`、`]`等JSON结构符号

## 转换策略

### 1. 实体提取系统提示词（entity_extraction_system_prompt）

**转换要点**：
- 角色定义：Knowledge Graph Specialist → 知识图谱专家
- 指令部分：8个主要指令模块，每个模块包含多个子指令
- 术语翻译：
  - Entity → 实体
  - Relationship → 关系
  - tuple_delimiter → 元组分隔符
  - completion_delimiter → 完成分隔符
- 保持示例中的英文原文（示例数据本身不翻译）

**关键术语对照表**：
```
Entity Extraction → 实体提取
Relationship Extraction → 关系提取
N-ary Relationship → N元关系
Binary Relationship → 二元关系
Source Entity → 源实体
Target Entity → 目标实体
Proper Nouns → 专有名词
Third Person → 第三人称
```

### 2. 实体提取用户提示词（entity_extraction_user_prompt）

**转换要点**：
- 任务描述：Extract entities and relationships → 提取实体和关系
- 指令部分：4个主要指令
- 数据部分：保持标签结构不变

### 3. 继续提取用户提示词（entity_continue_extraction_user_prompt）

**转换要点**：
- 任务描述：identify and extract any missed or incorrectly formatted → 识别并提取任何遗漏或格式错误的
- 指令部分：7个主要指令
- 强调不要重复输出已正确提取的内容

### 4. 实体提取示例（entity_extraction_examples）

**转换要点**：
- 标签部分：`<Entity_types>`、`<Input Text>`、`<Output>` → 保持不变
- 示例内容：保持英文原文（示例数据本身不翻译）
- 输出格式：保持格式不变

### 5. 摘要实体描述提示词（summarize_entity_descriptions）

**转换要点**：
- 角色定义：Knowledge Graph Specialist → 知识图谱专家
- 任务描述：synthesize a list of descriptions → 综合描述列表
- 指令部分：8个主要指令
- 术语翻译：
  - Data Curation → 数据整理
  - Synthesis → 综合
  - Conflict Handling → 冲突处理

### 6. 失败响应（fail_response）

**转换要点**：
- 简单翻译：Sorry, I'm not able to provide an answer to that question → 抱歉，我无法回答这个问题

### 7. RAG响应提示词（rag_response）

**转换要点**：
- 角色定义：expert AI assistant → 专业AI助手
- 目标描述：Generate a comprehensive, well-structured answer → 生成全面、结构良好的回答
- 指令部分：6个主要模块
- 术语翻译：
  - Knowledge Graph Data → 知识图谱数据
  - Document Chunks → 文档块
  - Reference Document List → 参考文档列表
  - Context → 上下文

### 8. 朴素RAG响应提示词（naive_rag_response）

**转换要点**：
- 与RAG响应提示词类似，但只涉及文档块
- 移除知识图谱相关内容

### 9. 知识图谱查询上下文（kg_query_context）

**转换要点**：
- 标签翻译：
  - Knowledge Graph Data (Entity) → 知识图谱数据（实体）
  - Knowledge Graph Data (Relationship) → 知识图谱数据（关系）
  - Document Chunks → 文档块
  - Reference Document List → 参考文档列表

### 10. 朴素查询上下文（naive_query_context）

**转换要点**：
- 标签翻译：
  - Document Chunks → 文档块
  - Reference Document List → 参考文档列表

### 11. 关键词提取提示词（keywords_extraction）

**转换要点**：
- 角色定义：expert keyword extractor → 专业关键词提取专家
- 目标描述：identify both high-level and low-level keywords → 识别高层和底层关键词
- 指令部分：5个主要约束
- 术语翻译：
  - high_level_keywords → 高层关键词
  - low_level_keywords → 底层关键词
  - overarching concepts → 总体概念
  - specific entities → 具体实体

### 12. 关键词提取示例（keywords_extraction_examples）

**转换要点**：
- 标签部分：Example 1/2/3 → 示例 1/2/3
- Query → 查询
- Output → 输出
- 示例内容：保持英文原文（示例数据本身不翻译）

## 实施步骤

### 步骤1：准备工作
1. 备份原始文件
2. 创建新的Python文件用于存储转换后的内容
3. 准备术语对照表

### 步骤2：逐个提示词转换
按照上述清单顺序，逐个转换每个提示词：
1. 读取原始英文提示词
2. 进行翻译，确保语义准确
3. 保持格式和占位符不变
4. 检查转换后的内容

### 步骤3：验证和测试
1. 检查所有占位符是否正确保留
2. 检查JSON格式是否正确
3. 检查Python语法是否正确
4. 运行代码确保没有语法错误

### 步骤4：质量检查
1. 检查是否有遗漏的英文内容
2. 检查翻译是否准确
3. 检查术语是否统一
4. 检查表达是否流畅

## 质量保证措施

### 1. 术语一致性检查
确保同一术语在不同提示词中使用相同的翻译：
- Entity → 实体（统一）
- Relationship → 关系（统一）
- Context → 上下文（统一）
- Document Chunks → 文档块（统一）

### 2. 格式完整性检查
确保所有格式元素保持不变：
- 占位符：`{variable_name}`
- 分隔符：`<|#|>`、`<|COMPLETE|>`
- JSON结构：`{`、`}`、`[`、`]`
- Markdown格式：`###`、`-`、`*`

### 3. 语义准确性检查
确保翻译后的内容准确传达原文含义：
- 指令清晰明确
- 条件完整无遗漏
- 示例说明清楚

### 4. 代码可运行性检查
确保转换后的代码可以正常运行：
- Python语法正确
- 字符串格式正确
- 变量引用正确

## 风险控制

### 1. 占位符错误风险
**风险**：翻译时可能误改占位符
**措施**：在翻译前标记所有占位符，翻译后逐一核对

### 2. 格式错误风险
**风险**：翻译时可能破坏原有格式
**措施**：保持原有的缩进、换行、空行等格式

### 3. 语义偏差风险
**风险**：翻译可能导致语义偏差
**措施**：使用专业术语，必要时添加注释说明

### 4. 示例数据风险
**风险**：示例数据中的英文可能被误翻译
**措施**：示例数据保持英文原文，只翻译标签和说明

## 预期成果

转换完成后的文件应满足：
1. ✅ 所有提示词内容为中文
2. ✅ 所有占位符保持不变
3. ✅ 所有格式保持不变
4. ✅ Python代码可正常运行
5. ✅ 语义准确，表达流畅
6. ✅ 术语统一，专业规范

## 验收标准

1. **完整性**：所有英文提示词都已转换为中文
2. **准确性**：翻译准确，无语义偏差
3. **一致性**：术语使用统一，表达方式一致
4. **可运行性**：代码可以正常运行，无语法错误
5. **可读性**：中文表达流畅自然，易于理解

## 后续维护建议

1. 建立术语库，统一管理专业术语翻译
2. 定期检查提示词效果，根据实际使用情况优化翻译
3. 保持与英文版本同步更新
4. 收集用户反馈，持续改进翻译质量
