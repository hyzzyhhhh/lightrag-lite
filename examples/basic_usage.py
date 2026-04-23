"""
LightRAG Lite - 基础使用示例

这个示例展示了如何使用LightRAG Lite进行文档索引和查询。

重要：所有配置参数必须通过 .env 文件配置，不要在代码中硬编码。
请复制 .env.example 为 .env 并填写实际配置值。

支持的供应商（兼容 OpenAI API 格式）：
- OpenAI (gpt-4o-mini, gpt-4o, etc.)
- 阿里云通义千问 (qwen3.5-flash, qwen-max, etc.)
- SiliconFlow (Qwen/Qwen2.5-7B-Instruct, BAAI/bge-m3, etc.)
- DeepSeek (deepseek-chat, etc.)
- 智谱 AI (glm-4-flash, etc.)
- 以及其他兼容 OpenAI API 格式的供应商

LLM 和 Embedding 可以使用不同的供应商：
- LLM_API_KEY / LLM_BASE_URL：LLM 供应商配置
- EMBEDDING_API_KEY / EMBEDDING_BASE_URL：Embedding 供应商配置
"""

import asyncio
import os
from dotenv import load_dotenv
from lightrag import LightRAG, QueryParam
from lightrag.llm.openai import openai_complete_if_cache, openai_embed
from lightrag.utils import EmbeddingFunc

load_dotenv()


def get_env_int(key: str, default: int) -> int:
    """从环境变量获取整数值"""
    value = os.getenv(key)
    if value is None:
        return default
    try:
        return int(value)
    except ValueError:
        return default


async def main():
    """
    主函数：演示LightRAG Lite的基本使用流程
    """
    
    # LLM 配置
    llm_api_key = os.getenv("LLM_API_KEY")
    llm_base_url = os.getenv("LLM_BASE_URL")
    llm_model = os.getenv("LLM_MODEL_NAME")
    
    # Embedding 配置
    embedding_api_key = os.getenv("EMBEDDING_API_KEY")
    embedding_base_url = os.getenv("EMBEDDING_BASE_URL")
    embedding_model = os.getenv("EMBEDDING_MODEL_NAME")
    embedding_dim = get_env_int("EMBEDDING_DIM", None)
    embedding_max_tokens = get_env_int("EMBEDDING_MAX_TOKENS", None)
    
    # 其他配置
    working_dir = os.getenv("WORKING_DIR")
    
    # 验证必要配置
    missing_configs = []
    if not llm_api_key:
        missing_configs.append("LLM_API_KEY")
    if not llm_base_url:
        missing_configs.append("LLM_BASE_URL")
    if not llm_model:
        missing_configs.append("LLM_MODEL_NAME")
    if not embedding_api_key:
        missing_configs.append("EMBEDDING_API_KEY")
    if not embedding_base_url:
        missing_configs.append("EMBEDDING_BASE_URL")
    if not embedding_model:
        missing_configs.append("EMBEDDING_MODEL_NAME")
    if embedding_dim is None:
        missing_configs.append("EMBEDDING_DIM")
    if embedding_max_tokens is None:
        missing_configs.append("EMBEDDING_MAX_TOKENS")
    if not working_dir:
        missing_configs.append("WORKING_DIR")
    
    if missing_configs:
        print("错误：缺少必需的配置参数：")
        for config in missing_configs:
            print(f"  - {config}")
        print("\n请在 .env 文件中设置这些参数")
        return
    
    print("=" * 50)
    print("配置信息：")
    print("-" * 50)
    print(f"LLM 配置：")
    print(f"  模型: {llm_model}")
    print(f"  Base URL: {llm_base_url or '默认'}")
    print(f"Embedding 配置：")
    print(f"  模型: {embedding_model}")
    print(f"  维度: {embedding_dim}")
    print(f"  Base URL: {embedding_base_url or '默认'}")
    print(f"存储配置：")
    print(f"  工作目录: {working_dir}")
    print("=" * 50)
    print()
    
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
    
    await rag.initialize_storages()
    
    try:
        print("正在插入文档...")
        with open(r"D:\commonly used\LightRAG-main\lightrag_lite\data\cleaned_DNA克隆.txt", "r", encoding="utf-8") as f:
            await rag.ainsert(f.read(), file_paths="cleaned_DNA克隆.txt")
        # await rag.ainsert(
        #     "LightRAG是一个简单且快速的检索增强生成（RAG）框架。"
        #     "它支持多种查询模式，包括local、global、hybrid、mix和naive模式。"
        #     "LightRAG使用知识图谱来增强检索效果，提供更准确的答案。"
        # )
        print("文档插入完成！")
        
        print("\n执行查询...")
        
        # # 非流式查询示例
        # result_local = await rag.aquery(
        #     "LightRAG支持哪些查询模式？",
        #     param=QueryParam(mode="local", stream=False)
        # )
        # print(f"\nLocal模式结果：\n{result_local}")
        
        # 流式查询示例
        print("\nHybrid模式结果（流式输出）：")
        result_hybrid = await rag.aquery(
            "DNA克隆是什么？",
            param=QueryParam(mode="hybrid", stream=True)
        )
        # 流式响应需要异步迭代
        if hasattr(result_hybrid, '__aiter__'):
            async for chunk in result_hybrid:
                print(chunk, end="", flush=True)
            print()  # 换行
        else:
            print(result_hybrid)
        
        # # Mix模式示例
        # result_mix = await rag.aquery(
        #     "LightRAG如何提升检索效果？",
        #     param=QueryParam(mode="mix", stream=False)
        # )
        # print(f"\nMix模式结果：\n{result_mix}")
        
    finally:
        await rag.finalize_storages()
        print("\n资源清理完成！")


if __name__ == "__main__":
    asyncio.run(main())
