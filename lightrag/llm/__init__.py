"""
LightRAG Lite LLM module - OpenAI compatible API

支持所有兼容 OpenAI API 格式的供应商，包括但不限于：
- OpenAI
- 阿里云通义千问
- SiliconFlow
- DeepSeek
- 智谱 AI
- 以及其他兼容 OpenAI API 格式的供应商
"""

from lightrag.llm.openai import (
    openai_complete_if_cache,
    openai_embed,
    llm_complete,
    gpt_4o_mini_complete,
    gpt_4o_complete,
)
from lightrag.exceptions import ConfigurationError

__all__ = [
    "openai_complete_if_cache",
    "openai_embed",
    "llm_complete",
    "gpt_4o_mini_complete",
    "gpt_4o_complete",
    "ConfigurationError",
]
