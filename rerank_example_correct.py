"""
LightRAG 重排序功能正确使用示例

本示例展示如何在 LightRAG 中正确配置和使用重排序功能。

配置要求：
1. 配置 LLM API（必需）
   - LLM_API_KEY
   - LLM_BASE_URL
   - LLM_MODEL_NAME

2. 配置 Embedding API（必需）
   - EMBEDDING_API_KEY
   - EMBEDDING_BASE_URL
   - EMBEDDING_MODEL_NAME

3. 配置重排序服务（选择一个）
   - COHERE_API_KEY（Cohere服务）
   - JINA_API_KEY（Jina服务）
   - DASHSCOPE_API_KEY（阿里云服务）
   - 或使用通用配置：RERANK_BINDING_API_KEY、RERANK_BINDING_HOST
"""

import asyncio
import os
from functools import partial
from lightrag import LightRAG, QueryParam
from lightrag.rerank import cohere_rerank, jina_rerank, ali_rerank
from lightrag.utils import EmbeddingFunc
from lightrag.llm.openai import openai_complete_if_cache, openai_embed
import numpy as np


# ============================================
# 示例1：使用 partial 预配置重排序参数
# ============================================
async def example1_partial_config():
    """
    方式1：使用 functools.partial 预配置重排序参数
    
    这是推荐的方式，可以明确指定所有参数
    """
    print("\n" + "="*60)
    print("示例1：使用 partial 预配置重排序参数")
    print("="*60)
    
    # 配置 LLM 函数
    async def llm_model_func(prompt, system_prompt=None, history_messages=[], **kwargs):
        return await openai_complete_if_cache(
            os.getenv("LLM_MODEL_NAME", "gpt-4o-mini"),
            prompt,
            system_prompt=system_prompt,
            history_messages=history_messages,
            api_key=os.getenv("LLM_API_KEY"),
            base_url=os.getenv("LLM_BASE_URL"),
            **kwargs,
        )
    
    # 配置 Embedding 函数
    async def embedding_func(texts: list[str]) -> np.ndarray:
        return await openai_embed(
            texts,
            model=os.getenv("EMBEDDING_MODEL_NAME", "text-embedding-3-small"),
            api_key=os.getenv("EMBEDDING_API_KEY"),
            base_url=os.getenv("EMBEDDING_BASE_URL"),
        )
    
    # 测试 embedding 维度
    test_embedding = await embedding_func(["test"])
    embedding_dim = test_embedding.shape[1]
    
    # ========================================
    # 关键：使用 partial 预配置重排序参数
    # ========================================
    # 方式1：使用 Jina 服务
    rerank_func = partial(
        jina_rerank,
        model=os.getenv("RERANK_MODEL", "jina-reranker-v2-base-multilingual"),
        api_key=os.getenv("JINA_API_KEY") or os.getenv("RERANK_BINDING_API_KEY"),
        base_url=os.getenv("RERANK_BINDING_HOST", "https://api.jina.ai/v1/rerank"),
    )
    
    # 方式2：使用 Cohere 服务
    # rerank_func = partial(
    #     cohere_rerank,
    #     model=os.getenv("RERANK_MODEL", "rerank-v3.5"),
    #     api_key=os.getenv("COHERE_API_KEY") or os.getenv("RERANK_BINDING_API_KEY"),
    #     base_url=os.getenv("RERANK_BINDING_HOST", "https://api.cohere.com/v2/rerank"),
    #     enable_chunking=os.getenv("RERANK_ENABLE_CHUNKING", "false").lower() == "true",
    #     max_tokens_per_doc=int(os.getenv("RERANK_MAX_TOKENS_PER_DOC", "4096")),
    # )
    
    # 方式3：使用阿里云服务
    # rerank_func = partial(
    #     ali_rerank,
    #     model=os.getenv("RERANK_MODEL", "gte-rerank-v2"),
    #     api_key=os.getenv("DASHSCOPE_API_KEY") or os.getenv("RERANK_BINDING_API_KEY"),
    #     base_url=os.getenv("RERANK_BINDING_HOST", "https://dashscope.aliyuncs.com/api/v1/services/rerank/text-rerank/text-rerank"),
    # )
    
    # 初始化 LightRAG
    rag = LightRAG(
        working_dir="./rag_storage",
        llm_model_func=llm_model_func,
        embedding_func=EmbeddingFunc(
            embedding_dim=embedding_dim,
            max_token_size=8192,
            func=embedding_func,
        ),
        rerank_model_func=rerank_func,  # 传入预配置的重排序函数
    )
    await rag.initialize_storages()
    
    # 插入文档
    await rag.ainsert([
        "重排序可以显著提升检索质量，通过重新排序文档相关性。",
        "LightRAG 支持多种查询模式：naive、local、global、hybrid、mix。",
        "向量数据库实现了高效的语义相似度搜索。",
        "知识图谱存储实体和关系，支持复杂的推理查询。",
        "重排序模型对检索结果进行精细排序，提升相关性。",
    ])
    
    # 查询（启用重排序）
    result = await rag.aquery(
        "重排序如何提升检索质量？",
        param=QueryParam(
            mode="mix",
            enable_rerank=True,
            chunk_top_k=10,
        )
    )
    print(f"查询结果: {result[:200]}...")


# ============================================
# 示例2：使用环境变量自动配置
# ============================================
async def example2_env_config():
    """
    方式2：依赖环境变量自动配置
    
    重排序函数会自动从环境变量读取配置
    """
    print("\n" + "="*60)
    print("示例2：使用环境变量自动配置")
    print("="*60)
    
    # 在 .env 文件中配置：
    # JINA_API_KEY=your_jina_api_key
    # 或
    # COHERE_API_KEY=your_cohere_api_key
    # 或
    # DASHSCOPE_API_KEY=your_dashscope_api_key
    
    # 初始化 LightRAG
    # 重排序函数会自动从环境变量读取 API 密钥
    rag = LightRAG(working_dir="./rag_storage")
    await rag.initialize_storages()
    
    # 插入文档
    await rag.ainsert([
        "向量搜索通过高维空间中的相似度计算找到相关文档。",
        "知识图谱存储实体和关系，支持复杂的推理查询。",
        "重排序模型对检索结果进行精细排序，提升相关性。",
    ])
    
    # 查询（启用重排序）
    result = await rag.aquery(
        "向量搜索的原理是什么？",
        param=QueryParam(
            mode="naive",
            enable_rerank=True,
            chunk_top_k=5,
        )
    )
    print(f"查询结果: {result[:200]}...")


# ============================================
# 示例3：自定义重排序函数
# ============================================
async def example3_custom_rerank():
    """
    方式3：实现自定义重排序函数
    
    自定义函数必须符合以下签名：
    async def custom_rerank(
        query: str,
        documents: list[str],
        top_n: int = None,
        **kwargs
    ) -> list[dict]:
        # 返回格式: [{"index": 0, "relevance_score": 0.85}, ...]
    """
    print("\n" + "="*60)
    print("示例3：自定义重排序函数")
    print("="*60)
    
    # 定义自定义重排序函数
    async def custom_rerank(
        query: str,
        documents: list[str],
        top_n: int = None,
        **kwargs
    ) -> list[dict]:
        """
        自定义重排序函数示例
        
        Args:
            query: 查询文本
            documents: 文档列表
            top_n: 返回的文档数量
            **kwargs: 其他参数（会被忽略）
        
        Returns:
            重排序结果列表，格式: [{"index": 0, "relevance_score": 0.85}, ...]
        """
        # 这里可以实现自己的重排序逻辑
        # 例如：使用本地模型、自定义算法等
        
        results = []
        query_words = set(query.lower().split())
        
        for idx, doc in enumerate(documents):
            # 简单示例：基于关键词匹配计算分数
            doc_words = set(doc.lower().split())
            common_words = query_words & doc_words
            score = len(common_words) / max(len(query_words), 1)
            
            results.append({
                "index": idx,
                "relevance_score": score,
            })
        
        # 按分数排序
        results.sort(key=lambda x: x["relevance_score"], reverse=True)
        
        # 返回 top_n 个结果
        return results[:top_n] if top_n else results
    
    # 使用自定义重排序函数
    rag = LightRAG(
        working_dir="./rag_storage",
        rerank_model_func=custom_rerank,
    )
    await rag.initialize_storages()
    
    # 插入文档
    await rag.ainsert([
        "自定义重排序函数可以实现特定的排序逻辑。",
        "LightRAG 支持灵活的重排序配置。",
        "重排序函数需要返回标准的格式。",
    ])
    
    # 查询
    result = await rag.aquery(
        "如何实现自定义重排序？",
        param=QueryParam(
            mode="mix",
            enable_rerank=True,
        )
    )
    print(f"查询结果: {result[:200]}...")


# ============================================
# 示例4：对比启用和禁用重排序
# ============================================
async def example4_compare_rerank():
    """
    示例4：对比启用和禁用重排序的效果
    """
    print("\n" + "="*60)
    print("示例4：对比启用和禁用重排序")
    print("="*60)
    
    # 配置重排序函数
    rerank_func = partial(
        jina_rerank,
        api_key=os.getenv("JINA_API_KEY") or os.getenv("RERANK_BINDING_API_KEY"),
    )
    
    rag = LightRAG(
        working_dir="./rag_storage",
        rerank_model_func=rerank_func,
    )
    await rag.initialize_storages()
    
    # 插入文档
    await rag.ainsert([
        "机器学习算法可以从数据中学习模式，无需显式编程。",
        "深度学习使用神经网络处理复杂的非线性问题。",
        "自然语言处理让计算机理解和生成人类语言。",
        "计算机视觉使机器能够识别和理解图像内容。",
        "强化学习通过试错方式学习最优策略。",
    ])
    
    query = "如何让机器学习？"
    
    # 不使用重排序
    print("\n📊 不使用重排序:")
    result_no_rerank = await rag.aquery(
        query,
        param=QueryParam(
            mode="mix",
            enable_rerank=False,
            chunk_top_k=5,
        )
    )
    print(f"结果: {result_no_rerank[:150]}...")
    
    # 使用重排序
    print("\n📊 使用重排序:")
    result_with_rerank = await rag.aquery(
        query,
        param=QueryParam(
            mode="mix",
            enable_rerank=True,
            chunk_top_k=5,
        )
    )
    print(f"结果: {result_with_rerank[:150]}...")


# ============================================
# 示例5：直接调用重排序函数
# ============================================
async def example5_direct_rerank():
    """
    示例5：直接调用重排序函数（不通过 LightRAG）
    """
    print("\n" + "="*60)
    print("示例5：直接调用重排序函数")
    print("="*60)
    
    # 准备文档和查询
    documents = [
        "向量数据库支持高效的相似度搜索。",
        "重排序模型对检索结果进行精细排序。",
        "知识图谱存储实体和关系信息。",
        "自然语言处理技术发展迅速。",
        "机器学习算法应用广泛。",
    ]
    query = "如何提升检索质量？"
    
    print(f"查询: {query}")
    print(f"文档数量: {len(documents)}")
    
    # 直接调用重排序函数
    try:
        # 使用 partial 预配置参数
        rerank_func = partial(
            jina_rerank,
            api_key=os.getenv("JINA_API_KEY") or os.getenv("RERANK_BINDING_API_KEY"),
        )
        
        reranked = await rerank_func(
            query=query,
            documents=documents,
            top_n=3,
        )
        
        print("\n✅ 重排序结果:")
        for i, result in enumerate(reranked, 1):
            idx = result["index"]
            score = result["relevance_score"]
            print(f"{i}. 相关性分数: {score:.4f}")
            print(f"   文档: {documents[idx]}")
            
    except Exception as e:
        print(f"❌ 重排序失败: {e}")


# ============================================
# 主函数
# ============================================
async def main():
    """运行所有示例"""
    print("🎯 LightRAG 重排序功能正确使用示例")
    print("="*60)
    
    try:
        # 运行示例
        await example1_partial_config()
        await example2_env_config()
        await example3_custom_rerank()
        await example4_compare_rerank()
        await example5_direct_rerank()
        
        print("\n" + "="*60)
        print("✅ 所有示例运行完成！")
        print("="*60)
        
        print("\n💡 关键要点:")
        print("1. 使用 functools.partial 预配置重排序参数（推荐）")
        print("2. 重排序函数需要配置: model、api_key、base_url 等参数")
        print("3. 可以从环境变量自动读取配置")
        print("4. 支持自定义重排序函数")
        print("5. 通过 enable_rerank 参数控制是否启用")
        print("6. 仅在 naive 和 mix 模式下生效")
        print("7. 重排序会提升检索质量，但增加 API 成本")
        
        print("\n📝 环境变量配置示例:")
        print("# Jina 服务")
        print("JINA_API_KEY=your_jina_api_key")
        print("")
        print("# Cohere 服务")
        print("COHERE_API_KEY=your_cohere_api_key")
        print("")
        print("# 阿里云服务")
        print("DASHSCOPE_API_KEY=your_dashscope_api_key")
        print("")
        print("# 通用配置（可选）")
        print("RERANK_BINDING_API_KEY=your_api_key")
        print("RERANK_BINDING_HOST=https://api.example.com/rerank")
        print("RERANK_MODEL=rerank-model-name")
        
    except Exception as e:
        print(f"\n❌ 示例运行失败: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())
