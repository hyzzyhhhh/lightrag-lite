from __future__ import annotations

import asyncio
import hashlib
import json
import os
import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from aiohttp import web
import tiktoken
from dotenv import load_dotenv

from lightrag import LightRAG, ConfigurationError
from lightrag.base import DeletionResult, QueryParam, DocStatus
from lightrag.constants import (
    DEFAULT_CHUNK_OVERLAP_TOKEN_SIZE,
    DEFAULT_CHUNK_TOKEN_SIZE,
    DEFAULT_COSINE_THRESHOLD,
    DEFAULT_EMBEDDING_BATCH_NUM,
    DEFAULT_EMBEDDING_FUNC_MAX_ASYNC,
    DEFAULT_EMBEDDING_TIMEOUT,
    DEFAULT_ENTITY_TYPES,
    DEFAULT_FORCE_LLM_SUMMARY_ON_MERGE,
    DEFAULT_KG_CHUNK_PICK_METHOD,
    DEFAULT_LOG_BACKUP_COUNT,
    DEFAULT_LOG_FILENAME,
    DEFAULT_LOG_MAX_BYTES,
    DEFAULT_LLM_TIMEOUT,
    DEFAULT_MAX_ASYNC,
    DEFAULT_MAX_ENTITY_TOKENS,
    DEFAULT_MAX_EXTRACT_INPUT_TOKENS,
    DEFAULT_MAX_FILE_PATHS,
    DEFAULT_MAX_GLEANING,
    DEFAULT_MAX_GRAPH_NODES,
    DEFAULT_MAX_PARALLEL_INSERT,
    DEFAULT_MAX_RELATION_TOKENS,
    DEFAULT_MAX_SOURCE_IDS_PER_ENTITY,
    DEFAULT_MAX_SOURCE_IDS_PER_RELATION,
    DEFAULT_MAX_TOTAL_TOKENS,
    DEFAULT_MIN_CHUNK_SIZE,
    DEFAULT_MIN_RERANK_SCORE,
    DEFAULT_RELATED_CHUNK_NUMBER,
    DEFAULT_SOURCE_IDS_LIMIT_METHOD,
    DEFAULT_SUMMARY_CONTEXT_SIZE,
    DEFAULT_SUMMARY_LANGUAGE,
    DEFAULT_SUMMARY_LENGTH_RECOMMENDED,
    DEFAULT_SUMMARY_MAX_TOKENS,
    DEFAULT_TOP_K,
    DEFAULT_CHUNK_TOP_K,
    GRAPH_FIELD_SEP,
)
from lightrag.llm.openai import openai_complete_if_cache, openai_embed
from lightrag.utils import EmbeddingFunc

load_dotenv(dotenv_path=".env", override=False)

API_BASE_PATH = "/api"
DEFAULT_HOST = os.getenv("LIGHTRAG_WEB_HOST", "127.0.0.1")
DEFAULT_PORT = int(os.getenv("LIGHTRAG_WEB_PORT", "8000"))
DEFAULT_WORKING_DIR = os.getenv("LIGHTRAG_WORKING_DIR", "./rag_storage")
ENV_FILE_PATH = Path(".env")
REQUIRED_LIGHRAG_ENV_KEYS = [
    "TIKTOKEN_MODEL_NAME",
    "LLM_MODEL_NAME",
    "LLM_API_KEY",
    "EMBEDDING_MODEL_NAME",
    "EMBEDDING_API_KEY",
]

CONFIG_FIELD_GROUPS: list[dict[str, Any]] = [
    {
        "key": "llm",
        "title": "LLM",
        "description": "大模型供应商与推理参数。",
        "fields": [
            {
                "key": "LLM_API_KEY",
                "label": "LLM API Key",
                "type": "string",
                "input": "password",
                "required": True,
                "placeholder": "your_llm_api_key_here",
            },
            {
                "key": "LLM_BASE_URL",
                "label": "LLM Base URL",
                "type": "string",
                "required": True,
                "placeholder": "https://api.openai.com/v1",
            },
            {
                "key": "LLM_MODEL_NAME",
                "label": "LLM 模型名称",
                "type": "string",
                "required": True,
                "placeholder": "gpt-4o-mini",
            },
        ],
    },
    {
        "key": "embedding",
        "title": "Embedding",
        "description": "Embedding 服务与向量维度配置。",
        "fields": [
            {
                "key": "EMBEDDING_API_KEY",
                "label": "Embedding API Key",
                "type": "string",
                "input": "password",
                "required": True,
                "placeholder": "your_embedding_api_key_here",
            },
            {
                "key": "EMBEDDING_BASE_URL",
                "label": "Embedding Base URL",
                "type": "string",
                "required": True,
                "placeholder": "https://api.openai.com/v1",
            },
            {
                "key": "EMBEDDING_MODEL_NAME",
                "label": "Embedding 模型名称",
                "type": "string",
                "required": True,
                "placeholder": "text-embedding-3-small",
            },
            {
                "key": "EMBEDDING_DIM",
                "label": "Embedding 维度",
                "type": "int",
                "required": True,
                "default": 1536,
                "min": 1,
            },
        ],
    },
    {
        "key": "tokenizer",
        "title": "Tokenizer",
        "description": "Token 估算与文本切分的分词配置。",
        "fields": [
            {
                "key": "TIKTOKEN_MODEL_NAME",
                "label": "Tokenizer 模型名称",
                "type": "string",
                "required": True,
                "placeholder": "gpt-4o-mini",
            }
        ],
    },
    {
        "key": "storage",
        "title": "存储",
        "description": "工作目录与工作区隔离配置。",
        "fields": [
            {
                "key": "WORKING_DIR",
                "label": "工作目录",
                "type": "string",
                "required": True,
                "default": "./rag_storage",
            },
            {
                "key": "WORKSPACE",
                "label": "工作区",
                "type": "string",
                "required": True,
                "default": "default",
            },
        ],
    },
    {
        "key": "rerank",
        "title": "重排序",
        "description": "控制默认启用重排序与供应商访问凭据。",
        "fields": [
            {
                "key": "RERANK_BY_DEFAULT",
                "label": "默认启用重排序",
                "type": "bool",
                "required": True,
                "default": True,
            },
            {
                "key": "MIN_RERANK_SCORE",
                "label": "最小重排序分数",
                "type": "float",
                "required": True,
                "default": DEFAULT_MIN_RERANK_SCORE,
                "min": 0,
            },
            {
                "key": "RERANK_BINDING_API_KEY",
                "label": "通用重排序 API Key",
                "type": "string",
                "input": "password",
                "required": False,
            },
            {
                "key": "COHERE_API_KEY",
                "label": "Cohere API Key",
                "type": "string",
                "input": "password",
                "required": False,
            },
            {
                "key": "JINA_API_KEY",
                "label": "Jina API Key",
                "type": "string",
                "input": "password",
                "required": False,
            },
            {
                "key": "DASHSCOPE_API_KEY",
                "label": "DashScope API Key",
                "type": "string",
                "input": "password",
                "required": False,
            },
        ],
    },
]

CONFIG_FIELDS = {
    field["key"]: {**field, "groupKey": group["key"], "groupTitle": group["title"]}
    for group in CONFIG_FIELD_GROUPS
    for field in group["fields"]
}
CONFIG_KEYS = [field["key"] for group in CONFIG_FIELD_GROUPS for field in group["fields"]]
GRAPH_REQUIRED_KEYS = [
    "LLM_API_KEY",
    "LLM_BASE_URL",
    "LLM_MODEL_NAME",
    "EMBEDDING_API_KEY",
    "EMBEDDING_BASE_URL",
    "EMBEDDING_MODEL_NAME",
    "EMBEDDING_DIM",
    "WORKING_DIR",
]


def parse_bool(value: str) -> bool:
    normalized = value.strip().lower()
    if normalized in {"true", "1", "yes", "on"}:
        return True
    if normalized in {"false", "0", "no", "off"}:
        return False
    raise ValueError("必须为 true/false")


def serialize_env_value(value: Any, field_type: str) -> str:
    if value is None:
        return ""
    if field_type == "bool":
        return "true" if value else "false"
    if field_type == "json":
        return json.dumps(value, ensure_ascii=False)
    return str(value)


def coerce_field_value(field: dict[str, Any], raw_value: Any) -> Any:
    field_type = field["type"]
    if raw_value is None:
        return None
    if isinstance(raw_value, str):
        raw_value = raw_value.strip()
        if raw_value == "":
            return None
    if field_type == "string":
        return str(raw_value)
    if field_type == "password":
        return str(raw_value)
    if field_type == "int":
        return int(raw_value)
    if field_type == "float":
        return float(raw_value)
    if field_type == "bool":
        if isinstance(raw_value, bool):
            return raw_value
        return parse_bool(str(raw_value))
    if field_type == "enum":
        value = str(raw_value)
        options = field.get("options", [])
        if options and value not in options:
            raise ValueError(f"必须是以下值之一：{', '.join(options)}")
        return value
    if field_type == "json":
        if isinstance(raw_value, (list, dict)):
            return raw_value
        return json.loads(str(raw_value))
    raise ValueError(f"不支持的字段类型：{field_type}")


def read_env_file() -> dict[str, str]:
    if not ENV_FILE_PATH.exists():
        return {}
    result: dict[str, str] = {}
    for raw_line in ENV_FILE_PATH.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        result[key.strip()] = value.strip()
    return result


def build_config_values() -> dict[str, Any]:
    file_values = read_env_file()
    values: dict[str, Any] = {}
    for key, field in CONFIG_FIELDS.items():
        raw_value = os.getenv(key)
        if raw_value is None:
            raw_value = file_values.get(key)
        if raw_value is None:
            values[key] = field.get("default")
            continue
        try:
            values[key] = coerce_field_value(field, raw_value)
        except (TypeError, ValueError, json.JSONDecodeError):
            values[key] = raw_value
    return values


def normalize_payload(payload: dict[str, Any]) -> dict[str, Any]:
    values = payload.get("values")
    if values is None:
        values = payload
    if not isinstance(values, dict):
        raise web.HTTPBadRequest(
            text=json.dumps({"message": "请求体必须为对象或包含 values 对象"}, ensure_ascii=False),
            content_type="application/json",
        )
    return values


def validate_config_values(values: dict[str, Any]) -> tuple[dict[str, Any], list[dict[str, str]]]:
    normalized: dict[str, Any] = {}
    errors: list[dict[str, str]] = []
    for key, field in CONFIG_FIELDS.items():
        raw_value = values.get(key)
        if raw_value is None:
            raw_value = field.get("default")
        if field.get("required") and (raw_value is None or str(raw_value).strip() == ""):
            errors.append({"field": key, "message": "该字段为必填项"})
            continue
        if raw_value is None:
            normalized[key] = None
            continue
        try:
            normalized[key] = coerce_field_value(field, raw_value)
        except (TypeError, ValueError, json.JSONDecodeError) as exc:
            errors.append({"field": key, "message": str(exc)})
            continue

        min_value = field.get("min")
        if min_value is not None and isinstance(normalized[key], (int, float)) and normalized[key] < min_value:
            errors.append({"field": key, "message": f"值不能小于 {min_value}"})

    if not errors:
        if normalized["WORKING_DIR"]:
            working_dir = Path(str(normalized["WORKING_DIR"]))
            normalized["WORKING_DIR"] = str(working_dir)

    return normalized, errors


def persist_env_values(values: dict[str, Any]) -> None:
    existing_lines = ENV_FILE_PATH.read_text(encoding="utf-8").splitlines() if ENV_FILE_PATH.exists() else []
    rendered: dict[str, str] = {}
    for key in CONFIG_KEYS:
        field = CONFIG_FIELDS[key]
        value = values.get(key)
        if value is None:
            continue
        rendered[key] = f"{key}={serialize_env_value(value, field['type'])}"

    updated_lines: list[str] = []
    handled_keys: set[str] = set()
    for line in existing_lines:
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in line:
            updated_lines.append(line)
            continue
        key = line.split("=", 1)[0].strip()
        if key in rendered:
            updated_lines.append(rendered[key])
            handled_keys.add(key)
        else:
            updated_lines.append(line)

    missing_keys = [key for key in CONFIG_KEYS if key in rendered and key not in handled_keys]
    if updated_lines and updated_lines[-1].strip() != "":
        updated_lines.append("")
    updated_lines.extend(rendered[key] for key in missing_keys)
    ENV_FILE_PATH.write_text("\n".join(updated_lines).rstrip() + "\n", encoding="utf-8")


def apply_runtime_env(values: dict[str, Any]) -> dict[str, Any]:
    for key in CONFIG_KEYS:
        value = values.get(key)
        if value is None:
            os.environ.pop(key, None)
            continue
        os.environ[key] = serialize_env_value(value, CONFIG_FIELDS[key]["type"])
    return build_system_summary()


def build_system_summary() -> dict[str, Any]:
    missing_env = [key for key in REQUIRED_LIGHRAG_ENV_KEYS if not os.getenv(key)]
    workspace = os.getenv("WORKSPACE", "")
    return {
        "name": "LightRAG Web Service",
        "apiBasePath": API_BASE_PATH,
        "defaultWorkingDir": str(Path(DEFAULT_WORKING_DIR).resolve()),
        "workspace": workspace,
        "lightRagConfigured": len(missing_env) == 0,
        "missingEnv": missing_env,
        "health": {
            "status": "ok",
            "service": "aiohttp",
        },
    }


def build_config_metadata() -> dict[str, Any]:
    return {
        "groups": CONFIG_FIELD_GROUPS,
        "fieldCount": len(CONFIG_KEYS),
        "visibleFieldCount": len(CONFIG_KEYS),
        "requiredKeys": REQUIRED_LIGHRAG_ENV_KEYS,
    }


def require_string(value: Any, field_name: str) -> str:
    if value is None:
        raise web.HTTPBadRequest(
            text=json.dumps({"message": f"{field_name} 不能为空"}, ensure_ascii=False),
            content_type="application/json",
        )
    text = str(value).strip()
    if not text:
        raise web.HTTPBadRequest(
            text=json.dumps({"message": f"{field_name} 不能为空"}, ensure_ascii=False),
            content_type="application/json",
        )
    return text


def parse_optional_string(value: Any) -> str:
    if value is None:
        return ""
    return str(value).strip()


def parse_optional_float(value: Any, field_name: str, default: float = 0.0) -> float:
    if value is None or str(value).strip() == "":
        return default
    try:
        return float(value)
    except (TypeError, ValueError) as exc:
        raise web.HTTPBadRequest(
            text=json.dumps({"message": f"{field_name} 必须是数值"}, ensure_ascii=False),
            content_type="application/json",
        ) from exc


def split_source_ids(value: Any) -> list[str]:
    if value is None:
        return []
    return [item for item in str(value).split(GRAPH_FIELD_SEP) if item]


def to_number(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def get_graph_runtime_values() -> dict[str, Any]:
    values = build_config_values()
    missing = [key for key in GRAPH_REQUIRED_KEYS if values.get(key) in (None, "")]
    if missing:
        raise web.HTTPServiceUnavailable(
            text=json.dumps(
                {
                    "message": "图谱管理依赖的配置尚未完整，请先在配置中心补齐。",
                    "missingKeys": missing,
                },
                ensure_ascii=False,
            ),
            content_type="application/json",
        )
    return values


def create_graph_rag_instance() -> LightRAG:
    values = get_graph_runtime_values()
    embedding_model_name = str(values["EMBEDDING_MODEL_NAME"])
    embedding_api_key = str(values["EMBEDDING_API_KEY"])
    embedding_base_url = str(values["EMBEDDING_BASE_URL"])
    embedding_dim = int(values["EMBEDDING_DIM"])
    embedding_max_tokens = int(values.get("EMBEDDING_MAX_TOKENS") or 8192)
    llm_model_name = str(values["LLM_MODEL_NAME"])
    llm_api_key = str(values["LLM_API_KEY"])
    llm_base_url = str(values["LLM_BASE_URL"])
    workspace = parse_optional_string(values.get("WORKSPACE"))
    return LightRAG(
        working_dir=str(values["WORKING_DIR"]),
        workspace=workspace,
        llm_model_func=lambda prompt, **kwargs: openai_complete_if_cache(
            llm_model_name,
            prompt,
            api_key=llm_api_key,
            base_url=llm_base_url,
            **kwargs,
        ),
        embedding_func=EmbeddingFunc(
            embedding_dim=embedding_dim,
            max_token_size=embedding_max_tokens,
            model_name=embedding_model_name,
            func=lambda texts: openai_embed(
                texts,
                model=embedding_model_name,
                api_key=embedding_api_key,
                base_url=embedding_base_url,
                embedding_dim=embedding_dim,
                max_token_size=embedding_max_tokens,
            ),
        ),
    )


@asynccontextmanager
async def rag_session():
    rag = create_graph_rag_instance()
    await rag.initialize_storages()
    try:
        yield rag
    finally:
        await rag.finalize_storages()


async def persist_graph_changes(rag: LightRAG) -> None:
    await asyncio.gather(
        rag.chunk_entity_relation_graph.index_done_callback(),
        rag.entities_vdb.index_done_callback(),
        rag.relationships_vdb.index_done_callback(),
    )


def normalize_node_payload(node: dict[str, Any], degree: int) -> dict[str, Any]:
    entity_name = str(node.get("entity_name") or node.get("id") or "")
    description = parse_optional_string(node.get("description"))
    entity_type = parse_optional_string(node.get("entity_type")) or "unknown"
    source_ids = split_source_ids(node.get("source_id"))
    return {
        "id": entity_name,
        "label": entity_name,
        "entityName": entity_name,
        "entityType": entity_type,
        "description": description,
        "sourceId": parse_optional_string(node.get("source_id")),
        "sourceCount": len(source_ids),
        "degree": degree,
        "raw": node,
    }


def normalize_edge_payload(edge: dict[str, Any]) -> dict[str, Any]:
    source = str(edge.get("src_id") or edge.get("source") or "")
    target = str(edge.get("tgt_id") or edge.get("target") or "")
    description = parse_optional_string(edge.get("description"))
    keywords = parse_optional_string(edge.get("keywords"))
    source_ids = split_source_ids(edge.get("source_id"))
    return {
        "id": f"{source}::{target}",
        "source": source,
        "target": target,
        "description": description,
        "keywords": keywords,
        "weight": to_number(edge.get("weight"), 1.0),
        "sourceId": parse_optional_string(edge.get("source_id")),
        "sourceCount": len(source_ids),
        "raw": edge,
    }


async def build_graph_snapshot(rag: LightRAG) -> dict[str, Any]:
    nodes_raw = await rag.chunk_entity_relation_graph.get_all_nodes()
    edges_raw = await rag.chunk_entity_relation_graph.get_all_edges()

    degree_map: dict[str, int] = {}
    for edge in edges_raw:
        source = str(edge.get("src_id") or edge.get("source") or "")
        target = str(edge.get("tgt_id") or edge.get("target") or "")
        if source:
            degree_map[source] = degree_map.get(source, 0) + 1
        if target:
            degree_map[target] = degree_map.get(target, 0) + 1

    nodes = [
        normalize_node_payload(node, degree_map.get(str(node.get("id") or node.get("entity_name") or ""), 0))
        for node in nodes_raw
    ]
    edges = [normalize_edge_payload(edge) for edge in edges_raw]

    nodes.sort(key=lambda item: (-item["degree"], item["entityName"].lower()))
    edges.sort(key=lambda item: (item["source"].lower(), item["target"].lower()))

    entity_types: dict[str, int] = {}
    for node in nodes:
        entity_types[node["entityType"]] = entity_types.get(node["entityType"], 0) + 1

    top_entities = [
        {
            "entityName": node["entityName"],
            "entityType": node["entityType"],
            "degree": node["degree"],
        }
        for node in nodes[:8]
    ]

    return {
        "summary": {
            "entityCount": len(nodes),
            "relationCount": len(edges),
            "entityTypes": entity_types,
            "topEntities": top_entities,
            "workspace": rag.workspace or "default",
            "workingDir": str(Path(rag.working_dir).resolve()),
        },
        "nodes": nodes,
        "edges": edges,
    }


async def build_entity_detail(rag: LightRAG, entity_name: str) -> dict[str, Any] | None:
    snapshot = await build_graph_snapshot(rag)
    node = next((item for item in snapshot["nodes"] if item["entityName"] == entity_name), None)
    if node is None:
        return None
    info = await rag.get_entity_info(entity_name, include_vector_data=False)
    relations = [
        edge
        for edge in snapshot["edges"]
        if edge["source"] == entity_name or edge["target"] == entity_name
    ]
    return {
        **node,
        "nodeData": info.get("node_data"),
        "relations": relations,
    }


async def build_relation_detail(rag: LightRAG, source_entity: str, target_entity: str) -> dict[str, Any] | None:
    snapshot = await build_graph_snapshot(rag)
    edge = next(
        (
            item
            for item in snapshot["edges"]
            if item["source"] == source_entity and item["target"] == target_entity
        ),
        None,
    )
    if edge is None:
        return None
    info = await rag.get_relation_info(source_entity, target_entity, include_vector_data=False)
    return {
        **edge,
        "edgeData": info.get("edge_data"),
    }


def deletion_result_payload(result: DeletionResult) -> dict[str, Any]:
    return {
        "status": result.status,
        "docId": result.doc_id,
        "message": result.message,
        "statusCode": result.status_code,
        "filePath": result.file_path,
    }


def read_doc_status_field(status_obj: Any, field: str, default: Any = None) -> Any:
    if isinstance(status_obj, dict):
        return status_obj.get(field, default)
    return getattr(status_obj, field, default)


def serialize_doc_status(doc_id: str, status_obj: Any) -> dict[str, Any]:
    raw_status = read_doc_status_field(status_obj, "status", "")
    status = raw_status.value if isinstance(raw_status, DocStatus) else raw_status
    return {
        "docId": doc_id,
        "contentSummary": read_doc_status_field(status_obj, "content_summary", ""),
        "contentLength": read_doc_status_field(status_obj, "content_length", 0),
        "filePath": read_doc_status_field(status_obj, "file_path", ""),
        "status": str(status or ""),
        "createdAt": read_doc_status_field(status_obj, "created_at", ""),
        "updatedAt": read_doc_status_field(status_obj, "updated_at", ""),
        "trackId": read_doc_status_field(status_obj, "track_id", None),
        "chunksCount": read_doc_status_field(status_obj, "chunks_count", None),
        "chunksList": read_doc_status_field(status_obj, "chunks_list", []) or [],
        "errorMessage": read_doc_status_field(status_obj, "error_msg", None),
        "metadata": read_doc_status_field(status_obj, "metadata", {}) or {},
    }


def get_int_query_param(
    request: web.Request,
    name: str,
    default: int,
    minimum: int | None = None,
    maximum: int | None = None,
) -> int:
    raw_value = request.query.get(name)
    if raw_value is None or str(raw_value).strip() == "":
        value = default
    else:
        try:
            value = int(str(raw_value))
        except (TypeError, ValueError) as exc:
            raise web.HTTPBadRequest(
                text=json.dumps({"message": f"{name} 必须为整数"}, ensure_ascii=False),
                content_type="application/json",
            ) from exc
    if minimum is not None and value < minimum:
        raise web.HTTPBadRequest(
            text=json.dumps({"message": f"{name} 不能小于 {minimum}"}, ensure_ascii=False),
            content_type="application/json",
        )
    if maximum is not None and value > maximum:
        raise web.HTTPBadRequest(
            text=json.dumps({"message": f"{name} 不能大于 {maximum}"}, ensure_ascii=False),
            content_type="application/json",
        )
    return value


def normalize_sort_direction(value: str | None) -> str:
    return "asc" if parse_optional_string(value).lower() == "asc" else "desc"


def build_pagination_payload(page: int, page_size: int, total: int) -> dict[str, Any]:
    normalized_page_size = max(10, min(page_size, 200))
    total_count = max(0, total)
    total_pages = max(1, (total_count + normalized_page_size - 1) // normalized_page_size)
    normalized_page = 1 if total_count == 0 else min(max(1, page), total_pages)
    return {
        "page": normalized_page,
        "pageSize": normalized_page_size,
        "total": total_count,
        "totalPages": total_pages,
    }


def parse_document_status_filter(status_filter: str | None) -> tuple[str, DocStatus | None]:
    normalized_filter = parse_optional_string(status_filter)
    if not normalized_filter:
        return "", None

    normalized_key = normalized_filter.lower()
    for status in DocStatus:
        if status.value.lower() == normalized_key:
            return status.value, status

    supported = "\u3001".join(status.value for status in DocStatus)
    raise web.HTTPBadRequest(
        text=json.dumps({"message": f"status \u4ec5\u652f\u6301: {supported}"}, ensure_ascii=False),
        content_type="application/json",
    )


async def fetch_paginated_doc_items(
    rag: LightRAG,
    status_enum: DocStatus | None,
    page: int,
    page_size: int,
    sort_field: str,
    sort_direction: str,
    file_path_filter: str | None = None,
) -> tuple[list[tuple[str, Any]], dict[str, Any]]:
    normalized_page_size = max(10, min(page_size, 200))
    items, total = await rag.doc_status.get_docs_paginated(
        status_filter=status_enum,
        page=page,
        page_size=normalized_page_size,
        sort_field=sort_field,
        sort_direction=sort_direction,
        file_path_filter=file_path_filter,
    )
    pagination = build_pagination_payload(page, normalized_page_size, total)
    normalized_page = pagination["page"]
    if total > 0 and normalized_page != page:
        items, total = await rag.doc_status.get_docs_paginated(
            status_filter=status_enum,
            page=normalized_page,
            page_size=normalized_page_size,
            sort_field=sort_field,
            sort_direction=sort_direction,
            file_path_filter=file_path_filter,
        )
        pagination = build_pagination_payload(normalized_page, normalized_page_size, total)
    return items, pagination


def build_document_list_payload(
    items: list[tuple[str, Any]],
    pagination: dict[str, Any],
    status_filter: str,
    sort_field: str,
    sort_direction: str,
    status_counts: dict[str, Any],
    extra: dict[str, Any] | None = None,
) -> dict[str, Any]:
    documents = [serialize_doc_status(doc_id, status_obj) for doc_id, status_obj in items]
    payload = {
        "items": documents,
        "documents": documents,
        "pagination": pagination,
        "statusFilter": status_filter,
        "sortField": sort_field,
        "sortDirection": sort_direction,
        "statusCounts": status_counts,
    }
    if extra:
        payload.update(extra)
    return payload



def build_workspace_summary() -> dict[str, Any]:
    values = build_config_values()
    working_dir = Path(str(values.get("WORKING_DIR") or DEFAULT_WORKING_DIR)).resolve()
    workspace = parse_optional_string(values.get("WORKSPACE")) or "default"
    return {
        "workspace": workspace,
        "workingDir": str(working_dir),
        "envFilePath": str(ENV_FILE_PATH.resolve()),
        "exists": working_dir.exists(),
        "lightRagConfigured": build_system_summary()["lightRagConfigured"],
    }


async def build_runtime_status() -> dict[str, Any]:
    summary = build_workspace_summary()
    pipeline_status = {}
    try:
        pipeline_status = await get_namespace_data("pipeline_status", workspace=summary["workspace"])
    except NameError:
        pipeline_status = {}
    except Exception as exc:
        pipeline_status = {"warning": str(exc)}
    runtime_status = {
        "busy": bool(pipeline_status.get("busy", False)),
        "jobName": pipeline_status.get("job_name"),
        "jobStart": pipeline_status.get("job_start"),
        "docs": pipeline_status.get("docs", 0),
        "batches": pipeline_status.get("batchs", 0),
        "currentBatch": pipeline_status.get("cur_batch", 0),
        "requestPending": bool(pipeline_status.get("request_pending", False)),
        "cancellationRequested": bool(pipeline_status.get("cancellation_requested", False)),
        "latestMessage": pipeline_status.get("latest_message", ""),
        "historyMessages": list(pipeline_status.get("history_messages", []))[-20:],
    }
    if pipeline_status.get("warning"):
        runtime_status["warning"] = pipeline_status["warning"]

    try:
        async with rag_session() as rag:
            processing = await rag.get_processing_status()
            graph_snapshot = await build_graph_snapshot(rag)
            runtime_status["processingStatus"] = processing
            runtime_status["graphSummary"] = graph_snapshot["summary"]
    except web.HTTPException:
        runtime_status["processingStatus"] = {}
        runtime_status["graphSummary"] = None
    except Exception as exc:
        runtime_status["processingStatus"] = {}
        runtime_status["graphSummary"] = None
        runtime_status["warning"] = str(exc)
    return {**summary, "runtime": runtime_status}


async def build_document_overview(
    rag: LightRAG,
    status_filter: str | None = None,
    page: int = 1,
    page_size: int = 20,
    sort_field: str = "updated_at",
    sort_direction: str = "desc",
) -> dict[str, Any]:
    normalized_filter, status_enum = parse_document_status_filter(status_filter)
    normalized_direction = normalize_sort_direction(sort_direction)
    items, pagination = await fetch_paginated_doc_items(
        rag,
        status_enum,
        page,
        page_size,
        sort_field,
        normalized_direction,
    )
    processing = await rag.get_processing_status()
    return build_document_list_payload(
        items,
        pagination,
        normalized_filter,
        sort_field,
        normalized_direction,
        processing,
    )

async def document_metadata_handler(request: web.Request) -> web.Response:
    return web.json_response(
        {
            "statusOptions": [status.value for status in DocStatus],
            "defaultPageSize": 20,
            "pageSizeOptions": [10, 20, 50, 100],
            "sortFieldOptions": ["updated_at", "created_at", "id"],
            "sortDirectionOptions": ["desc", "asc"],
        }
    )



async def document_file_insert_handler(request: web.Request) -> web.Response:
    payload = await request.json()
    file_path = require_string(payload.get("file_path"), "文件路径")
    content = require_string(payload.get("content"), "文件内容")
    if not file_path.lower().endswith(".txt"):
        raise web.HTTPBadRequest(
            text=json.dumps({"message": "仅支持导入 .txt 文件"}, ensure_ascii=False),
            content_type="application/json",
        )
    async with rag_session() as rag:
        created_track_id = await rag.ainsert(content, file_paths=file_path)
        overview = await build_document_overview(rag)
        docs = await rag.aget_docs_by_track_id(created_track_id)
        return web.json_response(
            {
                "message": "文件导入任务已提交",
                "trackId": created_track_id,
                "documents": [serialize_doc_status(doc_key, doc_status) for doc_key, doc_status in docs.items()],
                "overview": overview,
            }
        )


async def documents_handler(request: web.Request) -> web.Response:
    page = get_int_query_param(request, "page", 1, minimum=1)
    page_size = get_int_query_param(request, "page_size", 20, minimum=10, maximum=200)
    status_filter = request.query.get("status")
    sort_field = parse_optional_string(request.query.get("sort_field")) or "updated_at"
    sort_direction = (parse_optional_string(request.query.get("sort_direction")) or "desc").lower()
    async with rag_session() as rag:
        overview = await build_document_overview(rag, status_filter, page, page_size, sort_field, sort_direction)
        return web.json_response(overview)


async def document_lookup_handler(request: web.Request) -> web.Response:
    lookup_type = require_string(request.query.get("type"), "\u67e5\u8be2\u7c7b\u578b").lower()
    lookup_value = require_string(request.query.get("value"), "\u67e5\u8be2\u5185\u5bb9")
    page = get_int_query_param(request, "page", 1, minimum=1)
    page_size = get_int_query_param(request, "page_size", 20, minimum=10, maximum=200)
    status_filter = request.query.get("status")
    sort_field = parse_optional_string(request.query.get("sort_field")) or "updated_at"
    sort_direction = normalize_sort_direction(request.query.get("sort_direction"))
    normalized_filter, status_enum = parse_document_status_filter(status_filter)

    async with rag_session() as rag:
        processing = await rag.get_processing_status()

        if lookup_type == "doc_id":
            docs = await rag.aget_docs_by_ids(lookup_value)
            status_obj = docs.get(lookup_value)
            matched_items: list[tuple[str, Any]] = []
            if status_obj is not None:
                raw_status = read_doc_status_field(status_obj, "status", "")
                status_text = raw_status.value if isinstance(raw_status, DocStatus) else str(raw_status or "")
                if status_enum is None or status_text == status_enum.value:
                    matched_items.append((lookup_value, status_obj))
            pagination = build_pagination_payload(page, page_size, len(matched_items))
            start_index = (pagination["page"] - 1) * pagination["pageSize"]
            end_index = start_index + pagination["pageSize"]
            items = matched_items[start_index:end_index]
        elif lookup_type == "file_path":
            items, pagination = await fetch_paginated_doc_items(
                rag,
                status_enum,
                page,
                page_size,
                sort_field,
                sort_direction,
                file_path_filter=lookup_value,
            )
        else:
            raise web.HTTPBadRequest(
                text=json.dumps(
                    {"message": "\u67e5\u8be2\u7c7b\u578b\u4ec5\u652f\u6301 doc_id \u6216 file_path"},
                    ensure_ascii=False,
                ),
                content_type="application/json",
            )

        return web.json_response(
            build_document_list_payload(
                items,
                pagination,
                normalized_filter,
                sort_field,
                sort_direction,
                processing,
                extra={
                    "lookupType": lookup_type,
                    "lookupValue": lookup_value,
                },
            )
        )

async def document_detail_handler(request: web.Request) -> web.Response:
    doc_id = require_string(request.match_info.get("doc_id"), "文档 ID")
    async with rag_session() as rag:
        docs = await rag.aget_docs_by_ids(doc_id)
        status_obj = docs.get(doc_id)
        if status_obj is None:
            raise web.HTTPNotFound(
                text=json.dumps({"message": f"文档 {doc_id} 不存在"}, ensure_ascii=False),
                content_type="application/json",
            )
        return web.json_response(serialize_doc_status(doc_id, status_obj))


async def document_track_handler(request: web.Request) -> web.Response:
    track_id = require_string(request.match_info.get("track_id"), "Track ID")
    async with rag_session() as rag:
        docs = await rag.aget_docs_by_track_id(track_id)
        return web.json_response(
            {
                "trackId": track_id,
                "documents": [serialize_doc_status(doc_id, status_obj) for doc_id, status_obj in docs.items()],
            }
        )


async def document_delete_handler(request: web.Request) -> web.Response:
    doc_id = require_string(request.match_info.get("doc_id"), "文档 ID")
    async with rag_session() as rag:
        result = await rag.adelete_by_doc_id(doc_id)
        overview = await build_document_overview(rag)
        status_code = 404 if result.status == "not_found" else result.status_code
        return web.json_response(
            {
                "message": result.message,
                "result": deletion_result_payload(result),
                "overview": overview,
            },
            status=status_code,
        )


async def workspace_summary_handler(request: web.Request) -> web.Response:
    return web.json_response(build_workspace_summary())


async def workspace_status_handler(request: web.Request) -> web.Response:
    return web.json_response(await build_runtime_status())


async def workspace_switch_handler(request: web.Request) -> web.Response:
    payload = await request.json()
    workspace = require_string(payload.get("workspace"), "工作区")
    working_dir = require_string(payload.get("working_dir"), "工作目录")
    values = build_config_values()
    values["WORKSPACE"] = workspace
    values["WORKING_DIR"] = working_dir
    normalized, errors = validate_config_values(values)
    if errors:
        return web.json_response({"message": "工作区切换参数校验失败", "errors": errors}, status=400)
    persist_env_values(normalized)
    summary = apply_runtime_env(normalized)
    instance = _rag_runtime.get("instance")
    if instance is not None:
        try:
            await instance.finalize_storages()
        except Exception:
            pass
        finally:
            _rag_runtime["instance"] = None
            _rag_runtime["signature"] = None
    _query_result_cache.clear()
    refresh_session_index()
    return web.json_response(
        {
            "message": f"已切换到工作区 {workspace}",
            "system": summary,
            "workspace": build_workspace_summary(),
        }
    )


QUERY_MODE_OPTIONS = ["local", "global", "hybrid", "naive", "mix", "bypass"]
QUERY_RESPONSE_TYPE_OPTIONS = ["Multiple Paragraphs", "Single Paragraph", "Bullet Points"]
QUERY_PAYLOAD_FIELDS = [
    "mode",
    "only_need_context",
    "only_need_prompt",
    "response_type",
    "stream",
    "top_k",
    "chunk_top_k",
    "max_entity_tokens",
    "max_relation_tokens",
    "max_total_tokens",
    "conversation_history",
    "enable_rerank",
    "include_references",
    "hl_keywords",
    "ll_keywords",
    "user_prompt",
]
RAG_RUNTIME_KEYS = [
    "WORKING_DIR",
    "WORKSPACE",
    "TIKTOKEN_MODEL_NAME",
    "LLM_MODEL_NAME",
    "LLM_API_KEY",
    "LLM_BASE_URL",
    "LLM_MODEL_MAX_TOKENS",
    "LLM_TIMEOUT",
    "EMBEDDING_MODEL_NAME",
    "EMBEDDING_API_KEY",
    "EMBEDDING_BASE_URL",
    "EMBEDDING_DIM",
    "EMBEDDING_MAX_TOKENS",
    "EMBEDDING_TIMEOUT",
    "RERANK_BY_DEFAULT",
    "MIN_RERANK_SCORE",
    "RERANK_BINDING_API_KEY",
    "COHERE_API_KEY",
    "JINA_API_KEY",
    "DASHSCOPE_API_KEY",
]
SESSION_NAMESPACE_DIR = "_web_sessions"
SESSION_INDEX_FILENAME = "sessions_index.json"
SESSION_CACHE_LIMIT = 256
SESSION_RECENT_WINDOW = 6
SESSION_PERSISTENT_TRIGGER_TOKENS = 1200
SESSION_PERSISTENT_SUMMARY_MAX_TOKENS = 320
SESSION_SUMMARY_INPUT_TOKEN_LIMIT = 4000
SESSION_SUMMARY_OUTPUT_TOKEN_LIMIT = 220
QUERY_REWRITE_SHORT_QUERY_THRESHOLD = 12
QUERY_REWRITE_OUTPUT_TOKEN_LIMIT = 128
FOLLOW_UP_PREFIXES = (
    "它",
    "他",
    "她",
    "这个",
    "那个",
    "这些",
    "那些",
    "继续",
    "然后",
    "再",
    "另外",
    "补充",
    "展开",
    "细说",
    "为什么",
    "怎么",
    "如何",
    "对比",
    "区别",
    "总结",
    "翻译",
    "举例",
    "例子",
)
_rag_runtime: dict[str, Any] = {"instance": None, "signature": None}
_query_result_cache: dict[str, dict[str, Any]] = {}


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def normalize_identifier(value: Any, field_name: str) -> str:
    text = require_string(value, field_name)
    normalized = "".join(char for char in text if char.isalnum() or char in {"-", "_"})
    if not normalized:
        raise web.HTTPBadRequest(
            text=json.dumps({"message": f"{field_name} 格式无效"}, ensure_ascii=False),
            content_type="application/json",
        )
    return normalized[:128]


def get_current_workspace_context() -> tuple[Path, str]:
    values = build_config_values()
    working_dir = Path(str(values.get("WORKING_DIR") or DEFAULT_WORKING_DIR)).resolve()
    workspace = parse_optional_string(values.get("WORKSPACE")) or "default"
    return working_dir, workspace


def get_session_workspace_dir() -> Path:
    working_dir, workspace = get_current_workspace_context()
    workspace_dir = working_dir / SESSION_NAMESPACE_DIR / workspace
    workspace_dir.mkdir(parents=True, exist_ok=True)
    return workspace_dir


def get_session_index_path() -> Path:
    return get_session_workspace_dir() / SESSION_INDEX_FILENAME


def get_session_file_path(session_id: str) -> Path:
    return get_session_workspace_dir() / f"{session_id}.json"


def read_json_file(file_path: Path, default: Any) -> Any:
    if not file_path.exists():
        return default
    try:
        return json.loads(file_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return default


def write_json_file(file_path: Path, payload: Any) -> None:
    file_path.parent.mkdir(parents=True, exist_ok=True)
    file_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def build_default_session(session_id: str, title: str = "") -> dict[str, Any]:
    now = utc_now_iso()
    normalized_title = parse_optional_string(title) or "新会话"
    return {
        "session_id": session_id,
        "title": normalized_title,
        "persistent_summary": "",
        "persistent_summary_updated_at": "",
        "summary_message_upto": 0,
        "messages": [],
        "workspace": get_current_workspace_context()[1],
        "created_at": now,
        "updated_at": now,
        "message_count": 0,
    }


def normalize_session_message(item: Any) -> dict[str, str]:
    if not isinstance(item, dict):
        raise ValueError("消息必须为对象")
    role = require_string(item.get("role"), "消息角色")
    content = require_string(item.get("content"), "消息内容")
    if role not in {"user", "assistant", "system"}:
        raise ValueError("消息角色仅支持 user、assistant、system")
    return {"role": role, "content": content}


def normalize_session_payload(payload: dict[str, Any], existing: dict[str, Any] | None = None) -> dict[str, Any]:
    base = dict(existing or {})
    if "title" in payload or existing is None:
        base["title"] = parse_optional_string(payload.get("title")) or base.get("title") or "新会话"
    if "persistent_summary" in payload:
        base["persistent_summary"] = parse_optional_string(payload.get("persistent_summary"))
    if "summary_message_upto" in payload:
        base["summary_message_upto"] = max(int(payload.get("summary_message_upto") or 0), 0)
    if "messages" in payload:
        messages = payload.get("messages")
        if not isinstance(messages, list):
            raise ValueError("messages 必须为数组")
        base["messages"] = [normalize_session_message(item) for item in messages]
    base["message_count"] = len(base.get("messages", []))
    base["workspace"] = get_current_workspace_context()[1]
    base["updated_at"] = utc_now_iso()
    if not base.get("created_at"):
        base["created_at"] = base["updated_at"]
    return base


def derive_session_title(messages: list[dict[str, str]], fallback: str = "新会话") -> str:
    for item in messages:
        if item.get("role") == "user" and parse_optional_string(item.get("content")):
            text = parse_optional_string(item["content"]).replace("\n", " ")
            return text[:40] or fallback
    return fallback


def get_session_tokenizer() -> Any:
    model_name = parse_optional_string(build_config_values().get("TIKTOKEN_MODEL_NAME")) or "gpt-4o-mini"
    try:
        return tiktoken.encoding_for_model(model_name)
    except KeyError:
        return tiktoken.get_encoding("cl100k_base")


def count_text_tokens(text: str) -> int:
    normalized = parse_optional_string(text)
    if not normalized:
        return 0
    return len(get_session_tokenizer().encode(normalized))


def render_session_messages(messages: list[dict[str, str]]) -> str:
    lines: list[str] = []
    for item in messages:
        role = item.get("role")
        prefix = "用户" if role == "user" else "助手" if role == "assistant" else "系统"
        content = parse_optional_string(item.get("content")).strip()
        if content:
            lines.append(f"{prefix}: {content}")
    return "\n\n".join(lines)


def count_message_tokens(messages: list[dict[str, str]]) -> int:
    return count_text_tokens(render_session_messages(messages))


def trim_summary_tokens(text: str, max_tokens: int = SESSION_PERSISTENT_SUMMARY_MAX_TOKENS) -> str:
    normalized = parse_optional_string(text).strip()
    if not normalized:
        return ""
    tokenizer = get_session_tokenizer()
    encoded = tokenizer.encode(normalized)
    if len(encoded) <= max_tokens:
        return normalized
    return tokenizer.decode(encoded[:max_tokens]).strip()


async def summarize_session_block(summary_kind: str, current_summary: str, messages: list[dict[str, str]]) -> str:
    message_text = render_session_messages(messages)
    if not message_text:
        return trim_summary_tokens(current_summary)
    trimmed_text = message_text
    tokenizer = get_session_tokenizer()
    encoded = tokenizer.encode(trimmed_text)
    if len(encoded) > SESSION_SUMMARY_INPUT_TOKEN_LIMIT:
        trimmed_text = tokenizer.decode(encoded[-SESSION_SUMMARY_INPUT_TOKEN_LIMIT:])
    existing_summary = trim_summary_tokens(current_summary)
    prompt_parts = [
        f"请基于已有摘要和新增对话，输出最新的{summary_kind}。",
        "要求：只保留最核心的信息，简洁、准确、可直接复用；优先保留用户目标、关键事实、明确约束、已确认结论、仍待解决问题；不要废话，不要编造。",
    ]
    if existing_summary:
        prompt_parts.append(f"已有摘要：\n{existing_summary}")
    prompt_parts.append(f"新增对话：\n{trimmed_text}")
    prompt_parts.append(f"输出不超过 {SESSION_PERSISTENT_SUMMARY_MAX_TOKENS} tokens，对重复内容合并去重，直接输出摘要正文。")
    values = build_config_values()
    summary = await openai_complete_if_cache(
        str(values["LLM_MODEL_NAME"]),
        "\n\n".join(prompt_parts),
        system_prompt="你是一个只提炼核心会话记忆的摘要助手。",
        api_key=str(values["LLM_API_KEY"]),
        base_url=str(values["LLM_BASE_URL"]),
        timeout=get_int_env("LLM_TIMEOUT", DEFAULT_LLM_TIMEOUT),
        max_tokens=SESSION_SUMMARY_OUTPUT_TOKEN_LIMIT,
    )
    return trim_summary_tokens(summary or existing_summary)


async def ensure_session_memory_up_to_date(session_data: dict[str, Any]) -> dict[str, Any]:
    messages = [normalize_session_message(item) for item in session_data.get("messages", [])]
    session_data["messages"] = messages
    session_data["message_count"] = len(messages)
    session_data["title"] = parse_optional_string(session_data.get("title")) or derive_session_title(messages)
    session_data["workspace"] = get_current_workspace_context()[1]
    session_data["updated_at"] = session_data.get("updated_at") or utc_now_iso()
    session_data["created_at"] = session_data.get("created_at") or session_data["updated_at"]
    session_data["summary_message_upto"] = max(int(session_data.get("summary_message_upto") or 0), 0)
    persistent_summary = trim_summary_tokens(session_data.get("persistent_summary"))

    summarized_upto = min(session_data["summary_message_upto"], len(messages))
    pending_messages = messages[summarized_upto:]
    pending_tokens = count_message_tokens(pending_messages)

    if pending_messages and pending_tokens >= SESSION_PERSISTENT_TRIGGER_TOKENS:
        persistent_summary = await summarize_session_block("持久摘要", persistent_summary, pending_messages)
        session_data["persistent_summary"] = persistent_summary
        session_data["persistent_summary_updated_at"] = utc_now_iso()
        session_data["summary_message_upto"] = len(messages)
        summarized_upto = len(messages)
        pending_messages = []
    else:
        session_data["persistent_summary"] = persistent_summary

    session_data.pop("recent_summary", None)
    session_data.pop("recent_summary_updated_at", None)
    session_data.pop("recent_summary_from", None)
    session_data.pop("recent_summary_to", None)
    session_data.pop("summary", None)
    session_data.pop("memory", None)
    return session_data


def rebuild_session_derived_fields(session_data: dict[str, Any]) -> dict[str, Any]:
    messages = [normalize_session_message(item) for item in session_data.get("messages", [])]
    session_data["messages"] = messages
    session_data["message_count"] = len(messages)
    session_data["title"] = parse_optional_string(session_data.get("title")) or derive_session_title(messages)
    session_data["persistent_summary"] = trim_summary_tokens(session_data.get("persistent_summary"))
    session_data["summary_message_upto"] = max(int(session_data.get("summary_message_upto") or 0), 0)
    session_data.pop("recent_summary", None)
    session_data.pop("recent_summary_updated_at", None)
    session_data.pop("recent_summary_from", None)
    session_data.pop("recent_summary_to", None)
    session_data.pop("summary", None)
    session_data.pop("memory", None)
    session_data["workspace"] = get_current_workspace_context()[1]
    session_data["updated_at"] = session_data.get("updated_at") or utc_now_iso()
    session_data["created_at"] = session_data.get("created_at") or session_data["updated_at"]
    return session_data


def session_summary_payload(session_data: dict[str, Any]) -> dict[str, Any]:
    session_id = session_data.get("session_id")
    payload = {
        "id": session_id,
        "sessionId": session_id,
        "session_id": session_id,
        "title": session_data.get("title") or "新会话",
        "persistentSummary": session_data.get("persistent_summary") or "",
        "persistentSummaryUpdatedAt": session_data.get("persistent_summary_updated_at") or "",
        "summaryMessageUpto": int(session_data.get("summary_message_upto") or 0),
        "workspace": session_data.get("workspace") or get_current_workspace_context()[1],
        "messageCount": int(session_data.get("message_count") or 0),
        "createdAt": session_data.get("created_at"),
        "updatedAt": session_data.get("updated_at"),
    }
    payload["query_options"] = {
        "mode": "mix",
        "response_type": "Multiple Paragraphs",
        "stream": False,
        "enable_rerank": True,
        "include_references": False,
        "only_need_context": False,
        "only_need_prompt": False,
        "conversation_history": [],
        "hl_keywords": [],
        "ll_keywords": [],
        "user_prompt": "",
    }
    return payload


def session_detail_payload(session_data: dict[str, Any]) -> dict[str, Any]:
    payload = session_summary_payload(session_data)
    payload["messages"] = session_data.get("messages") or []
    return payload


def refresh_session_index() -> list[dict[str, Any]]:
    workspace_dir = get_session_workspace_dir()
    items: list[dict[str, Any]] = []
    for file_path in workspace_dir.glob("*.json"):
        if file_path.name == SESSION_INDEX_FILENAME:
            continue
        data = read_json_file(file_path, None)
        if not isinstance(data, dict) or not data.get("session_id"):
            continue
        try:
            normalized = rebuild_session_derived_fields(data)
        except Exception:
            continue
        write_json_file(file_path, normalized)
        items.append(session_summary_payload(normalized))
    items.sort(key=lambda item: str(item.get("updatedAt") or ""), reverse=True)
    write_json_file(get_session_index_path(), {"items": items, "updated_at": utc_now_iso()})
    return items


def list_sessions() -> list[dict[str, Any]]:
    index = read_json_file(get_session_index_path(), None)
    if isinstance(index, dict) and isinstance(index.get("items"), list):
        items = [item for item in index["items"] if isinstance(item, dict)]
        if items:
            return items
    return refresh_session_index()


def load_session(session_id: str, create_if_missing: bool = False, title: str = "") -> dict[str, Any]:
    session_id = normalize_identifier(session_id, "session_id")
    file_path = get_session_file_path(session_id)
    data = read_json_file(file_path, None)
    if data is None:
        if not create_if_missing:
            raise web.HTTPNotFound(
                text=json.dumps({"message": f"会话 {session_id} 不存在"}, ensure_ascii=False),
                content_type="application/json",
            )
        data = build_default_session(session_id, title=title)
        write_json_file(file_path, data)
    if not isinstance(data, dict):
        raise web.HTTPInternalServerError(
            text=json.dumps({"message": f"会话 {session_id} 数据损坏"}, ensure_ascii=False),
            content_type="application/json",
        )
    data.setdefault("session_id", session_id)
    normalized = rebuild_session_derived_fields(data)
    write_json_file(file_path, normalized)
    refresh_session_index()
    return normalized


def save_session(session_data: dict[str, Any]) -> dict[str, Any]:
    session_id = normalize_identifier(session_data.get("session_id"), "session_id")
    session_data["session_id"] = session_id
    normalized = rebuild_session_derived_fields(session_data)
    write_json_file(get_session_file_path(session_id), normalized)
    refresh_session_index()
    return normalized


def delete_session(session_id: str) -> bool:
    session_id = normalize_identifier(session_id, "session_id")
    file_path = get_session_file_path(session_id)
    if not file_path.exists():
        return False
    file_path.unlink()
    refresh_session_index()
    keys_to_remove = [key for key, value in _query_result_cache.items() if value.get("session_id") == session_id]
    for key in keys_to_remove:
        _query_result_cache.pop(key, None)
    return True


def append_session_messages(session_id: str, messages: list[dict[str, str]], title: str = "") -> dict[str, Any]:
    session = load_session(session_id, create_if_missing=True, title=title)
    normalized_messages = [normalize_session_message(item) for item in messages]
    session["messages"] = [*session.get("messages", []), *normalized_messages]
    if not parse_optional_string(session.get("title")):
        session["title"] = derive_session_title(session["messages"], fallback=title or "新会话")
    return save_session(session)


def build_auto_context(session_data: dict[str, Any], payload_history: list[dict[str, str]]) -> list[dict[str, str]]:
    messages = [normalize_session_message(item) for item in session_data.get("messages", [])]
    context_messages: list[dict[str, str]] = []
    persistent_summary = trim_summary_tokens(session_data.get("persistent_summary"))
    if persistent_summary:
        context_messages.append({"role": "system", "content": f"会话持久摘要:\n{persistent_summary}"})
    summarized_upto = min(max(int(session_data.get("summary_message_upto") or 0), 0), len(messages))
    if summarized_upto < len(messages):
        context_messages.extend(messages[summarized_upto:])
    context_messages.extend(payload_history)
    return context_messages


async def maybe_rewrite_query(query: str, session_data: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    normalized_query = query.strip()
    if not normalized_query:
        return query, {"rewritten": False}
    messages = [item for item in session_data.get("messages", []) if item.get("role") == "user"]
    previous_queries = [parse_optional_string(item.get("content")) for item in messages if parse_optional_string(item.get("content"))]
    if not previous_queries:
        return normalized_query, {"rewritten": False}
    lowered = normalized_query.lower()
    should_rewrite = len(normalized_query) <= QUERY_REWRITE_SHORT_QUERY_THRESHOLD or any(
        prefix in lowered for prefix in FOLLOW_UP_PREFIXES
    )
    if not should_rewrite:
        return normalized_query, {"rewritten": False}
    anchor_queries = previous_queries[-2:]
    prompt = "\n".join(
        [
            "目标：将当前问题改写为可独立检索的完整查询。",
            "要求：保留原意与约束，补全必要指代，表达简洁清晰。",
            "仅输出改写后的查询，不要解释。",
            f"会话锚点：{'；'.join(anchor_queries)}",
            f"当前问题：{normalized_query}",
        ]
    )
    values = build_config_values()
    rewritten_text = await openai_complete_if_cache(
        str(values["LLM_MODEL_NAME"]),
        prompt,
        system_prompt="你是查询改写助手。",
        api_key=str(values["LLM_API_KEY"]),
        base_url=str(values["LLM_BASE_URL"]),
        timeout=get_int_env("LLM_TIMEOUT", DEFAULT_LLM_TIMEOUT),
        max_tokens=QUERY_REWRITE_OUTPUT_TOKEN_LIMIT,
        stream=True,
    )
    rewritten = parse_optional_string(rewritten_text).replace("\n", " ").strip() if rewritten_text else ""
    if not rewritten:
        rewritten = normalized_query
    return rewritten, {"rewritten": rewritten != normalized_query, "originalQuery": normalized_query, "rewriteAnchors": anchor_queries}


def build_context_signature(query: str, query_param: QueryParam, session_data: dict[str, Any]) -> str:
    payload = {
        "workspace": get_current_workspace_context()[1],
        "session_id": session_data.get("session_id"),
        "query": query,
        "mode": query_param.mode,
        "response_type": query_param.response_type,
        "top_k": query_param.top_k,
        "chunk_top_k": query_param.chunk_top_k,
        "history": query_param.conversation_history,
        "persistent_summary": session_data.get("persistent_summary"),
        "summary_message_upto": session_data.get("summary_message_upto"),
        "pending_messages": session_data.get("messages", [])[int(session_data.get("summary_message_upto") or 0):],
        "hl_keywords": query_param.hl_keywords,
        "ll_keywords": query_param.ll_keywords,
        "user_prompt": query_param.user_prompt,
    }
    serialized = json.dumps(payload, ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()


def build_cached_query_payload(cached_entry: dict[str, Any], session_data: dict[str, Any]) -> dict[str, Any]:
    cached_result = json.loads(json.dumps(cached_entry["result"], ensure_ascii=False))
    metadata = cached_result.setdefault("metadata", {})
    metadata["cacheHit"] = True
    metadata["cacheKey"] = cached_entry["cache_key"]
    metadata["sessionId"] = session_data.get("session_id")
    return cached_result


def store_query_cache(cache_key: str, result: dict[str, Any], session_id: str | None) -> None:
    _query_result_cache[cache_key] = {
        "cache_key": cache_key,
        "session_id": session_id,
        "result": json.loads(json.dumps(result, ensure_ascii=False)),
        "updated_at": utc_now_iso(),
    }
    while len(_query_result_cache) > SESSION_CACHE_LIMIT:
        oldest_key = min(
            _query_result_cache,
            key=lambda item: str(_query_result_cache[item].get("updated_at") or ""),
        )
        _query_result_cache.pop(oldest_key, None)


async def session_list_handler(request: web.Request) -> web.Response:
    return web.json_response({"items": list_sessions()})


async def session_create_handler(request: web.Request) -> web.Response:
    payload = await request.json()
    provided_id = parse_optional_string(payload.get("session_id"))
    session_id = normalize_identifier(provided_id or str(uuid.uuid4()), "session_id")
    title = parse_optional_string(payload.get("title"))
    if get_session_file_path(session_id).exists():
        return web.json_response({"message": f"会话 {session_id} 已存在"}, status=409)
    session = build_default_session(session_id, title=title)
    if "messages" in payload:
        session = normalize_session_payload(payload, existing=session)
    saved = save_session(session)
    return web.json_response({"message": "会话已创建", "session": session_detail_payload(saved)}, status=201)


async def session_detail_handler(request: web.Request) -> web.Response:
    session_id = normalize_identifier(request.match_info.get("session_id"), "session_id")
    session = load_session(session_id)
    return web.json_response(session_detail_payload(session))


async def session_lookup_handler(request: web.Request) -> web.Response:
    session_id = normalize_identifier(request.query.get("session_id"), "session_id")
    session = load_session(session_id)
    return web.json_response(session_detail_payload(session))


async def session_update_handler(request: web.Request) -> web.Response:
    session_id = normalize_identifier(request.match_info.get("session_id"), "session_id")
    payload = await request.json()
    existing = load_session(session_id)
    try:
        updated = normalize_session_payload(payload, existing=existing)
    except ValueError as exc:
        return web.json_response({"message": str(exc)}, status=400)
    updated["session_id"] = session_id
    if not parse_optional_string(updated.get("title")):
        updated["title"] = derive_session_title(updated.get("messages", []))
    saved = save_session(updated)
    return web.json_response({"message": "会话已更新", "session": session_detail_payload(saved)})


async def session_delete_handler(request: web.Request) -> web.Response:
    session_id = normalize_identifier(request.match_info.get("session_id"), "session_id")
    deleted = delete_session(session_id)
    if not deleted:
        return web.json_response({"message": f"会话 {session_id} 不存在"}, status=404)
    return web.json_response({"message": f"会话 {session_id} 已删除", "sessionId": session_id})



def get_int_env(name: str, default: int | None = None) -> int | None:
    value = os.getenv(name)
    if value is None or value == "":
        return default
    return int(value)


def get_float_env(name: str, default: float | None = None) -> float | None:
    value = os.getenv(name)
    if value is None or value == "":
        return default
    return float(value)


def get_str_list(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    if isinstance(value, str):
        raw_value = value.strip()
        if not raw_value:
            return []
        if raw_value.startswith("["):
            parsed = json.loads(raw_value)
            if not isinstance(parsed, list):
                raise ValueError("必须为字符串数组")
            return [str(item).strip() for item in parsed if str(item).strip()]
        return [item.strip() for item in raw_value.split(",") if item.strip()]
    raise ValueError("必须为字符串数组")


def normalize_conversation_history(value: Any) -> list[dict[str, str]]:
    if value is None:
        return []
    if isinstance(value, str):
        raw_value = value.strip()
        if not raw_value:
            return []
        value = json.loads(raw_value)
    if not isinstance(value, list):
        raise ValueError("conversation_history 必须为数组")
    normalized: list[dict[str, str]] = []
    for item in value:
        if not isinstance(item, dict):
            raise ValueError("conversation_history 的每一项必须为对象")
        role = str(item.get("role", "")).strip()
        content = str(item.get("content", "")).strip()
        if not role or not content:
            raise ValueError("conversation_history 的每一项都必须包含 role 和 content")
        normalized.append({"role": role, "content": content})
    return normalized


def build_query_metadata() -> dict[str, Any]:
    config_values = build_config_values()
    return {
        "modeOptions": QUERY_MODE_OPTIONS,
        "responseTypeOptions": QUERY_RESPONSE_TYPE_OPTIONS,
        "defaults": {
            "mode": "mix",
            "response_type": "Multiple Paragraphs",
            "stream": False,
            "top_k": config_values.get("TOP_K", DEFAULT_TOP_K),
            "chunk_top_k": config_values.get("CHUNK_TOP_K", DEFAULT_CHUNK_TOP_K),
            "max_entity_tokens": config_values.get("MAX_ENTITY_TOKENS", DEFAULT_MAX_ENTITY_TOKENS),
            "max_relation_tokens": config_values.get("MAX_RELATION_TOKENS", DEFAULT_MAX_RELATION_TOKENS),
            "max_total_tokens": config_values.get("MAX_TOTAL_TOKENS", DEFAULT_MAX_TOTAL_TOKENS),
            "enable_rerank": True,
            "include_references": False,
            "only_need_context": False,
            "only_need_prompt": False,
            "conversation_history": [],
            "hl_keywords": [],
            "ll_keywords": [],
            "user_prompt": "",
        },
        "payloadFields": QUERY_PAYLOAD_FIELDS,
    }


def get_rag_runtime_signature() -> str:
    values = build_config_values()
    payload = {key: values.get(key) for key in RAG_RUNTIME_KEYS}
    return json.dumps(payload, ensure_ascii=False, sort_keys=True)


async def create_rag_instance() -> LightRAG:
    working_dir = os.getenv("WORKING_DIR") or DEFAULT_WORKING_DIR
    llm_model_name = os.getenv("LLM_MODEL_NAME")
    llm_api_key = os.getenv("LLM_API_KEY")
    embedding_model_name = os.getenv("EMBEDDING_MODEL_NAME")
    embedding_api_key = os.getenv("EMBEDDING_API_KEY")
    tiktoken_model_name = os.getenv("TIKTOKEN_MODEL_NAME")

    missing = [
        key
        for key, value in [
            ("WORKING_DIR", working_dir),
            ("LLM_MODEL_NAME", llm_model_name),
            ("LLM_API_KEY", llm_api_key),
            ("EMBEDDING_MODEL_NAME", embedding_model_name),
            ("EMBEDDING_API_KEY", embedding_api_key),
            ("TIKTOKEN_MODEL_NAME", tiktoken_model_name),
        ]
        if not value
    ]
    if missing:
        raise ConfigurationError(f"缺少查询所需配置：{', '.join(missing)}")

    llm_base_url = os.getenv("LLM_BASE_URL") or None
    embedding_base_url = os.getenv("EMBEDDING_BASE_URL") or None
    llm_timeout = get_int_env("LLM_TIMEOUT", DEFAULT_LLM_TIMEOUT)
    embedding_dim = get_int_env("EMBEDDING_DIM", 1536)
    embedding_max_tokens = get_int_env("EMBEDDING_MAX_TOKENS", 8192)

    rag = LightRAG(
        working_dir=str(working_dir),
        tiktoken_model_name=str(tiktoken_model_name),
        llm_model_name=str(llm_model_name),
        embedding_func=EmbeddingFunc(
            embedding_dim=int(embedding_dim or 1536),
            max_token_size=int(embedding_max_tokens or 8192),
            model_name=str(embedding_model_name),
            func=lambda texts: openai_embed(
                texts,
                model=str(embedding_model_name),
                api_key=str(embedding_api_key),
                base_url=embedding_base_url,
                embedding_dim=int(embedding_dim or 1536),
                max_token_size=int(embedding_max_tokens or 8192),
            ),
        ),
        llm_model_func=lambda prompt, **kwargs: openai_complete_if_cache(
            str(llm_model_name),
            prompt,
            api_key=str(llm_api_key),
            base_url=llm_base_url,
            timeout=llm_timeout,
            **kwargs,
        ),
        workspace=os.getenv("WORKSPACE", "") or "default",
        top_k=get_int_env("TOP_K", DEFAULT_TOP_K) or DEFAULT_TOP_K,
        chunk_top_k=get_int_env("CHUNK_TOP_K", DEFAULT_CHUNK_TOP_K) or DEFAULT_CHUNK_TOP_K,
        max_entity_tokens=get_int_env("MAX_ENTITY_TOKENS", DEFAULT_MAX_ENTITY_TOKENS) or DEFAULT_MAX_ENTITY_TOKENS,
        max_relation_tokens=get_int_env("MAX_RELATION_TOKENS", DEFAULT_MAX_RELATION_TOKENS) or DEFAULT_MAX_RELATION_TOKENS,
        max_total_tokens=get_int_env("MAX_TOTAL_TOKENS", DEFAULT_MAX_TOTAL_TOKENS) or DEFAULT_MAX_TOTAL_TOKENS,
        cosine_better_than_threshold=get_float_env("COSINE_THRESHOLD", DEFAULT_COSINE_THRESHOLD) or DEFAULT_COSINE_THRESHOLD,
    )
    await rag.initialize_storages()
    return rag


async def get_rag_instance() -> LightRAG:
    signature = get_rag_runtime_signature()
    instance = _rag_runtime.get("instance")
    if instance is not None and _rag_runtime.get("signature") == signature:
        return instance

    if instance is not None:
        try:
            await instance.finalize_storages()
        except Exception:
            pass

    rag = await create_rag_instance()
    _rag_runtime["instance"] = rag
    _rag_runtime["signature"] = signature
    return rag


def build_query_param(payload: dict[str, Any]) -> tuple[QueryParam | None, list[dict[str, str]]]:
    values = build_config_values()
    normalized: dict[str, Any] = {
        "mode": payload.get("mode", "mix"),
        "only_need_context": payload.get("only_need_context", False),
        "only_need_prompt": payload.get("only_need_prompt", False),
        "response_type": payload.get("response_type", "Multiple Paragraphs"),
        "stream": payload.get("stream", False),
        "top_k": payload.get("top_k", values.get("TOP_K", DEFAULT_TOP_K)),
        "chunk_top_k": payload.get("chunk_top_k", values.get("CHUNK_TOP_K", DEFAULT_CHUNK_TOP_K)),
        "max_entity_tokens": payload.get("max_entity_tokens", values.get("MAX_ENTITY_TOKENS", DEFAULT_MAX_ENTITY_TOKENS)),
        "max_relation_tokens": payload.get("max_relation_tokens", values.get("MAX_RELATION_TOKENS", DEFAULT_MAX_RELATION_TOKENS)),
        "max_total_tokens": payload.get("max_total_tokens", values.get("MAX_TOTAL_TOKENS", DEFAULT_MAX_TOTAL_TOKENS)),
        "conversation_history": payload.get("conversation_history", []),
        "enable_rerank": payload.get("enable_rerank", True),
        "include_references": payload.get("include_references", False),
        "hl_keywords": payload.get("hl_keywords", []),
        "ll_keywords": payload.get("ll_keywords", []),
        "user_prompt": payload.get("user_prompt"),
    }
    errors: list[dict[str, str]] = []

    try:
        normalized["mode"] = coerce_field_value(
            {"key": "mode", "type": "enum", "options": QUERY_MODE_OPTIONS},
            normalized["mode"],
        )
    except (TypeError, ValueError, json.JSONDecodeError) as exc:
        errors.append({"field": "mode", "message": str(exc)})

    for key in ["only_need_context", "only_need_prompt", "stream", "enable_rerank", "include_references"]:
        try:
            normalized[key] = coerce_field_value({"key": key, "type": "bool"}, normalized[key])
        except (TypeError, ValueError) as exc:
            errors.append({"field": key, "message": str(exc)})

    try:
        normalized["response_type"] = coerce_field_value(
            {"key": "response_type", "type": "enum", "options": QUERY_RESPONSE_TYPE_OPTIONS},
            normalized["response_type"],
        )
    except (TypeError, ValueError) as exc:
        errors.append({"field": "response_type", "message": str(exc)})

    for key in ["top_k", "chunk_top_k", "max_entity_tokens", "max_relation_tokens", "max_total_tokens"]:
        try:
            normalized[key] = coerce_field_value({"key": key, "type": "int", "min": 1}, normalized[key])
            if normalized[key] < 1:
                raise ValueError("值不能小于 1")
        except (TypeError, ValueError) as exc:
            errors.append({"field": key, "message": str(exc)})

    try:
        normalized["conversation_history"] = normalize_conversation_history(normalized["conversation_history"])
    except (TypeError, ValueError, json.JSONDecodeError) as exc:
        errors.append({"field": "conversation_history", "message": str(exc)})

    for key in ["hl_keywords", "ll_keywords"]:
        try:
            normalized[key] = get_str_list(normalized[key])
        except (TypeError, ValueError, json.JSONDecodeError) as exc:
            errors.append({"field": key, "message": str(exc)})

    if normalized.get("top_k") is not None and normalized.get("chunk_top_k") is not None and normalized["chunk_top_k"] > normalized["top_k"]:
        errors.append({"field": "chunk_top_k", "message": "chunk_top_k 不能大于 top_k"})
    total_budget = (normalized.get("max_entity_tokens") or 0) + (normalized.get("max_relation_tokens") or 0)
    if normalized.get("max_total_tokens") is not None and total_budget > normalized["max_total_tokens"]:
        errors.append({"field": "max_total_tokens", "message": "max_total_tokens 必须不少于实体与关系 token 上限之和"})
    if normalized.get("only_need_context") and normalized.get("only_need_prompt"):
        errors.append({"field": "only_need_prompt", "message": "only_need_context 与 only_need_prompt 不能同时为 true"})

    if errors:
        return None, errors

    return QueryParam(
        mode=normalized["mode"],
        only_need_context=normalized["only_need_context"],
        only_need_prompt=normalized["only_need_prompt"],
        response_type=normalized["response_type"],
        stream=normalized["stream"],
        top_k=normalized["top_k"],
        chunk_top_k=normalized["chunk_top_k"],
        max_entity_tokens=normalized["max_entity_tokens"],
        max_relation_tokens=normalized["max_relation_tokens"],
        max_total_tokens=normalized["max_total_tokens"],
        conversation_history=normalized["conversation_history"],
        enable_rerank=normalized["enable_rerank"],
        include_references=normalized["include_references"],
        hl_keywords=normalized["hl_keywords"],
        ll_keywords=normalized["ll_keywords"],
        user_prompt=normalized["user_prompt"],
    ), []


def build_query_response_payload(query: str, query_param: QueryParam, result: dict[str, Any]) -> dict[str, Any]:
    llm_response = result.get("llm_response") or {}
    return {
        "status": result.get("status", "success"),
        "message": result.get("message", "查询完成"),
        "query": query,
        "params": {key: getattr(query_param, key) for key in QUERY_PAYLOAD_FIELDS if hasattr(query_param, key)},
        "data": result.get("data", {}),
        "metadata": result.get("metadata", {}),
        "llmResponse": {
            "content": llm_response.get("content"),
            "isStreaming": bool(llm_response.get("is_streaming")),
        },
    }


def format_query_init_error(exc: Exception) -> tuple[str, int]:
    if isinstance(exc, ConfigurationError):
        return str(exc), 400

    message = str(exc).strip()
    error_type = type(exc).__name__
    lowered = message.lower()

    if error_type == "TypeError" and ("LightRAG.__init__" in message or "unexpected keyword argument" in message):
        return "查询初始化失败：后端运行参数与当前 LightRAG 版本不兼容，请检查服务配置。", 500
    if error_type in {"ValueError", "TypeError"}:
        return f"查询初始化失败：配置值无效。{message or '请检查模型、Token 或数值类参数。'}", 400
    if error_type in {"ConnectionError", "TimeoutError"}:
        return f"查询初始化失败：无法连接模型服务。{message or '请检查 Base URL、网络和超时配置。'}", 502
    if error_type == "FileNotFoundError":
        return f"查询初始化失败：未找到所需工作区或文件。{message or '请检查工作目录与工作区配置。'}", 400
    if "api key" in lowered or "authentication" in lowered or "unauthorized" in lowered or "permission" in lowered:
        return f"查询初始化失败：模型服务鉴权失败。{message or '请检查 API Key 或访问权限配置。'}", 400

    return f"查询初始化失败：{message or error_type}", 500


async def query_metadata_handler(request: web.Request) -> web.Response:
    return web.json_response(build_query_metadata())


async def query_handler(request: web.Request) -> web.StreamResponse:
    try:
        payload = await request.json()
    except json.JSONDecodeError:
        return web.json_response({"message": "请求体必须为 JSON"}, status=400)

    query = str(payload.get("query", "")).strip()
    if not query:
        return web.json_response({"message": "query 不能为空", "errors": [{"field": "query", "message": "请输入查询内容"}]}, status=400)

    session_id_raw = parse_optional_string(payload.get("session_id"))
    session_title = parse_optional_string(payload.get("session_title"))
    session_data: dict[str, Any] = build_default_session("ephemeral", title=session_title or "临时会话")
    session_id: str | None = None
    if session_id_raw:
        session_id = normalize_identifier(session_id_raw, "session_id")
        session_data = load_session(session_id, create_if_missing=True, title=session_title)
        session_data = await ensure_session_memory_up_to_date(session_data)
        session_data = save_session(session_data)

    query_param, errors = build_query_param(payload)
    if errors or query_param is None:
        return web.json_response({"message": "查询参数校验失败", "errors": errors}, status=400)

    auto_context = build_auto_context(session_data, query_param.conversation_history)
    query_param.conversation_history = auto_context
    rewritten_query, rewrite_meta = await maybe_rewrite_query(query, session_data)
    cache_key = build_context_signature(rewritten_query, query_param, session_data)
    cached_entry = _query_result_cache.get(cache_key)
    if cached_entry and not query_param.stream:
        cached_payload = build_cached_query_payload(cached_entry, session_data)
        response_payload = build_query_response_payload(query, query_param, cached_payload)
        response_payload.setdefault("metadata", {})["queryRewrite"] = rewrite_meta
        response_payload["metadata"]["autoContext"] = {
            "sessionId": session_id,
            "historyCount": len(auto_context),
            "recentWindow": min(len(session_data.get("messages", [])), SESSION_RECENT_WINDOW),
            "summaryMessageUpto": int(session_data.get("summary_message_upto") or 0),
            "hasPersistentSummary": bool(parse_optional_string(session_data.get("persistent_summary"))),
        }
        if session_id:
            response_payload["session"] = session_summary_payload(session_data)
        return web.json_response(response_payload)

    try:
        rag = await get_rag_instance()
    except Exception as exc:
        message, status = format_query_init_error(exc)
        return web.json_response({"message": message}, status=status)

    try:
        result = await rag.aquery_llm(rewritten_query, param=query_param)
    except ConfigurationError as exc:
        return web.json_response({"message": f"查询执行失败：{exc}"}, status=400)
    except Exception as exc:
        return web.json_response({"message": f"查询执行失败：{exc}"}, status=500)

    if result.get("status") != "success":
        failure_message = parse_optional_string(result.get("message")) or "查询执行失败"
        return web.json_response(
            {
                "message": failure_message,
                "status": result.get("status", "failure"),
                "metadata": result.get("metadata", {}),
                "data": result.get("data", {}),
                "llmResponse": {
                    "content": result.get("llm_response", {}).get("content"),
                    "isStreaming": bool(result.get("llm_response", {}).get("is_streaming")),
                },
            },
            status=502,
        )

    result.setdefault("metadata", {})
    result["metadata"]["queryRewrite"] = rewrite_meta
    result["metadata"]["autoContext"] = {
        "sessionId": session_id,
        "historyCount": len(auto_context),
        "recentWindow": min(len(session_data.get("messages", [])), SESSION_RECENT_WINDOW),
        "summaryMessageUpto": int(session_data.get("summary_message_upto") or 0),
        "hasPersistentSummary": bool(parse_optional_string(session_data.get("persistent_summary"))),
    }
    result["metadata"]["cacheHit"] = False
    result["metadata"]["cacheKey"] = cache_key

    response_content = result.get("llm_response", {}).get("content")
    if session_id and response_content and not result.get("llm_response", {}).get("is_streaming"):
        session_data = append_session_messages(
            session_id,
            [
                {"role": "user", "content": query},
                {"role": "assistant", "content": str(response_content)},
            ],
            title=session_title,
        )
        session_data = await ensure_session_memory_up_to_date(session_data)
        session_data = save_session(session_data)
        result["metadata"]["sessionId"] = session_id
        result["metadata"]["sessionUpdatedAt"] = session_data.get("updated_at")

    if not result.get("llm_response", {}).get("is_streaming"):
        if not query_param.only_need_context and not query_param.only_need_prompt:
            store_query_cache(cache_key, result, session_id)
        response_payload = build_query_response_payload(query, query_param, result)
        if session_id:
            response_payload["session"] = session_detail_payload(session_data)
        return web.json_response(response_payload)

    response = web.StreamResponse(
        status=200,
        headers={
            "Content-Type": "application/x-ndjson; charset=utf-8",
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        },
    )
    await response.prepare(request)

    initial_payload = build_query_response_payload(query, query_param, result)
    initial_payload["event"] = "start"
    if session_id:
        initial_payload["session"] = session_detail_payload(session_data)
    await response.write((json.dumps(initial_payload, ensure_ascii=False) + "\n").encode("utf-8"))

    response_iterator = result.get("llm_response", {}).get("response_iterator")
    full_content = ""
    if response_iterator is not None:
        async for chunk in response_iterator:
            full_content += chunk
            await response.write((json.dumps({"event": "chunk", "delta": chunk}, ensure_ascii=False) + "\n").encode("utf-8"))

    if session_id and full_content:
        session_data = append_session_messages(
            session_id,
            [
                {"role": "user", "content": query},
                {"role": "assistant", "content": full_content},
            ],
            title=session_title,
        )
        session_data = await ensure_session_memory_up_to_date(session_data)
        session_data = save_session(session_data)
        result.get("llm_response", {})["content"] = full_content
        result.setdefault("metadata", {})["sessionId"] = session_id
        result["metadata"]["sessionUpdatedAt"] = session_data.get("updated_at")
        if not query_param.only_need_context and not query_param.only_need_prompt:
            store_query_cache(cache_key, result, session_id)

    done_payload = {"event": "done", "content": full_content, "sessionId": session_id}
    if session_id:
        done_payload["session"] = session_detail_payload(session_data)
    await response.write((json.dumps(done_payload, ensure_ascii=False) + "\n").encode("utf-8"))
    await response.write_eof()
    return response


async def finalize_cached_rag(_: web.Application) -> None:
    instance = _rag_runtime.get("instance")
    if instance is None:
        return
    try:
        await instance.finalize_storages()
    finally:
        _rag_runtime["instance"] = None
        _rag_runtime["signature"] = None

async def health_handler(request: web.Request) -> web.Response:
    return web.json_response({"status": "ok", "service": "lightrag-web"})


async def system_summary_handler(request: web.Request) -> web.Response:
    return web.json_response(build_system_summary())


async def config_metadata_handler(request: web.Request) -> web.Response:
    return web.json_response(build_config_metadata())


async def config_values_handler(request: web.Request) -> web.Response:
    return web.json_response(
        {
            "values": build_config_values(),
            "meta": {
                "envFilePath": str(ENV_FILE_PATH.resolve()),
                "requiredKeys": REQUIRED_LIGHRAG_ENV_KEYS,
            },
        }
    )


async def config_validate_handler(request: web.Request) -> web.Response:
    payload = await request.json()
    candidate_values = normalize_payload(payload)
    normalized, errors = validate_config_values(candidate_values)
    return web.json_response(
        {
            "valid": len(errors) == 0,
            "errors": errors,
            "normalizedValues": normalized,
        },
        status=200 if not errors else 400,
    )


async def config_save_handler(request: web.Request) -> web.Response:
    payload = await request.json()
    candidate_values = normalize_payload(payload)
    normalized, errors = validate_config_values(candidate_values)
    if errors:
        return web.json_response({"message": "配置校验失败", "errors": errors}, status=400)
    persist_env_values(normalized)
    return web.json_response(
        {
            "message": "配置已保存到 .env",
            "envFilePath": str(ENV_FILE_PATH.resolve()),
            "values": normalized,
        }
    )


async def config_apply_handler(request: web.Request) -> web.Response:
    payload = await request.json()
    candidate_values = normalize_payload(payload)
    normalized, errors = validate_config_values(candidate_values)
    if errors:
        return web.json_response({"message": "配置校验失败", "errors": errors}, status=400)
    summary = apply_runtime_env(normalized)
    return web.json_response(
        {
            "message": "配置已应用到当前服务进程",
            "summary": summary,
            "values": build_config_values(),
        }
    )


async def graph_summary_handler(request: web.Request) -> web.Response:
    async with rag_session() as rag:
        snapshot = await build_graph_snapshot(rag)
        return web.json_response(snapshot["summary"])


async def graph_dataset_handler(request: web.Request) -> web.Response:
    search = parse_optional_string(request.query.get("search")).lower()
    async with rag_session() as rag:
        snapshot = await build_graph_snapshot(rag)
        if not search:
            return web.json_response(snapshot)
        matched_nodes = [
            node
            for node in snapshot["nodes"]
            if search in node["entityName"].lower()
            or search in node["entityType"].lower()
            or search in node["description"].lower()
        ]
        matched_ids = {node["entityName"] for node in matched_nodes}
        matched_edges = [
            edge
            for edge in snapshot["edges"]
            if search in edge["source"].lower()
            or search in edge["target"].lower()
            or search in edge["description"].lower()
            or search in edge["keywords"].lower()
            or edge["source"] in matched_ids
            or edge["target"] in matched_ids
        ]
        for edge in matched_edges:
            matched_ids.add(edge["source"])
            matched_ids.add(edge["target"])
        filtered_nodes = [node for node in snapshot["nodes"] if node["entityName"] in matched_ids]
        return web.json_response(
            {
                "summary": {
                    **snapshot["summary"],
                    "filteredEntityCount": len(filtered_nodes),
                    "filteredRelationCount": len(matched_edges),
                    "search": search,
                },
                "nodes": filtered_nodes,
                "edges": matched_edges,
            }
        )


async def graph_entities_handler(request: web.Request) -> web.Response:
    search = parse_optional_string(request.query.get("search")).lower()
    async with rag_session() as rag:
        snapshot = await build_graph_snapshot(rag)
        nodes = snapshot["nodes"]
        if search:
            nodes = [
                node
                for node in nodes
                if search in node["entityName"].lower()
                or search in node["entityType"].lower()
                or search in node["description"].lower()
            ]
        return web.json_response({"items": nodes, "count": len(nodes)})


async def graph_relations_handler(request: web.Request) -> web.Response:
    search = parse_optional_string(request.query.get("search")).lower()
    async with rag_session() as rag:
        snapshot = await build_graph_snapshot(rag)
        edges = snapshot["edges"]
        if search:
            edges = [
                edge
                for edge in edges
                if search in edge["source"].lower()
                or search in edge["target"].lower()
                or search in edge["description"].lower()
                or search in edge["keywords"].lower()
            ]
        return web.json_response({"items": edges, "count": len(edges)})


async def graph_entity_detail_handler(request: web.Request) -> web.Response:
    entity_name = require_string(request.match_info.get("entity_name"), "实体名称")
    async with rag_session() as rag:
        detail = await build_entity_detail(rag, entity_name)
        if detail is None:
            raise web.HTTPNotFound(
                text=json.dumps({"message": f"实体 {entity_name} 不存在"}, ensure_ascii=False),
                content_type="application/json",
            )
        return web.json_response(detail)


async def graph_relation_detail_handler(request: web.Request) -> web.Response:
    source_entity = require_string(request.query.get("source"), "源实体")
    target_entity = require_string(request.query.get("target"), "目标实体")
    async with rag_session() as rag:
        detail = await build_relation_detail(rag, source_entity, target_entity)
        if detail is None:
            raise web.HTTPNotFound(
                text=json.dumps({"message": f"关系 {source_entity} -> {target_entity} 不存在"}, ensure_ascii=False),
                content_type="application/json",
            )
        return web.json_response(detail)


async def graph_create_entity_handler(request: web.Request) -> web.Response:
    payload = await request.json()
    entity_name = require_string(payload.get("entity_name"), "实体名称")
    entity_data = {
        "description": parse_optional_string(payload.get("description")),
        "entity_type": parse_optional_string(payload.get("entity_type")) or "unknown",
        "source_id": parse_optional_string(payload.get("source_id")),
    }
    async with rag_session() as rag:
        created = await rag.acreate_entity(entity_name, entity_data)
        await persist_graph_changes(rag)
        detail = await build_entity_detail(rag, entity_name)
        snapshot = await build_graph_snapshot(rag)
        return web.json_response(
            {
                "message": f"实体 {entity_name} 已创建",
                "entity": detail,
                "created": created,
                "summary": snapshot["summary"],
            }
        )


async def graph_update_entity_handler(request: web.Request) -> web.Response:
    entity_name = require_string(request.match_info.get("entity_name"), "实体名称")
    payload = await request.json()
    updated_data: dict[str, Any] = {}
    for key in ["entity_name", "description", "entity_type", "source_id"]:
        if key in payload:
            updated_data[key] = parse_optional_string(payload.get(key))
    if "entity_name" in updated_data and not updated_data["entity_name"]:
        updated_data["entity_name"] = entity_name
    async with rag_session() as rag:
        updated = await rag.aedit_entity(entity_name, updated_data, allow_rename=True, allow_merge=False)
        if not updated:
            raise web.HTTPNotFound(
                text=json.dumps({"message": f"实体 {entity_name} 不存在"}, ensure_ascii=False),
                content_type="application/json",
            )
        await persist_graph_changes(rag)
        next_name = parse_optional_string(updated_data.get("entity_name")) or entity_name
        detail = await build_entity_detail(rag, next_name)
        snapshot = await build_graph_snapshot(rag)
        return web.json_response(
            {
                "message": f"实体 {entity_name} 已更新",
                "entity": detail,
                "updated": updated,
                "summary": snapshot["summary"],
            }
        )


async def graph_delete_entity_handler(request: web.Request) -> web.Response:
    entity_name = require_string(request.match_info.get("entity_name"), "实体名称")
    async with rag_session() as rag:
        result = await rag.adelete_by_entity(entity_name)
        if result.status == "not_found":
            return web.json_response(deletion_result_payload(result), status=404)
        await persist_graph_changes(rag)
        snapshot = await build_graph_snapshot(rag)
        return web.json_response(
            {
                **deletion_result_payload(result),
                "summary": snapshot["summary"],
            }
        )


async def graph_merge_entities_handler(request: web.Request) -> web.Response:
    payload = await request.json()
    source_entities_raw = payload.get("source_entities")
    if not isinstance(source_entities_raw, list):
        raise web.HTTPBadRequest(
            text=json.dumps({"message": "source_entities 必须为数组"}, ensure_ascii=False),
            content_type="application/json",
        )
    source_entities = [require_string(item, "源实体") for item in source_entities_raw]
    if len(source_entities) < 2:
        raise web.HTTPBadRequest(
            text=json.dumps({"message": "至少选择两个源实体进行合并"}, ensure_ascii=False),
            content_type="application/json",
        )
    target_entity = require_string(payload.get("target_entity"), "目标实体")
    merge_strategy = payload.get("merge_strategy") if isinstance(payload.get("merge_strategy"), dict) else {}
    target_entity_data = payload.get("target_entity_data") if isinstance(payload.get("target_entity_data"), dict) else {}
    if "description" in target_entity_data:
        target_entity_data["description"] = parse_optional_string(target_entity_data.get("description"))
    if "entity_type" in target_entity_data:
        target_entity_data["entity_type"] = parse_optional_string(target_entity_data.get("entity_type"))
    if "source_id" in target_entity_data:
        target_entity_data["source_id"] = parse_optional_string(target_entity_data.get("source_id"))
    async with rag_session() as rag:
        merged = await rag.amerge_entities(
            source_entities=source_entities,
            target_entity=target_entity,
            merge_strategy=merge_strategy,
            target_entity_data=target_entity_data,
        )
        if not merged:
            raise web.HTTPBadRequest(
                text=json.dumps({"message": "合并失败，请确认源实体均存在"}, ensure_ascii=False),
                content_type="application/json",
            )
        await persist_graph_changes(rag)
        detail = await build_entity_detail(rag, target_entity)
        snapshot = await build_graph_snapshot(rag)
        return web.json_response(
            {
                "message": f"已将 {len(source_entities)} 个实体合并为 {target_entity}",
                "entity": detail,
                "merged": merged,
                "summary": snapshot["summary"],
            }
        )


async def graph_create_relation_handler(request: web.Request) -> web.Response:
    payload = await request.json()
    source_entity = require_string(payload.get("source_entity"), "源实体")
    target_entity = require_string(payload.get("target_entity"), "目标实体")
    if source_entity == target_entity:
        raise web.HTTPBadRequest(
            text=json.dumps({"message": "源实体和目标实体不能相同"}, ensure_ascii=False),
            content_type="application/json",
        )
    relation_data = {
        "description": parse_optional_string(payload.get("description")),
        "keywords": parse_optional_string(payload.get("keywords")),
        "weight": parse_optional_float(payload.get("weight"), "权重", 1.0),
        "source_id": parse_optional_string(payload.get("source_id")),
    }
    async with rag_session() as rag:
        created = await rag.acreate_relation(source_entity, target_entity, relation_data)
        if not created:
            raise web.HTTPBadRequest(
                text=json.dumps({"message": "创建关系失败，请确认源实体和目标实体均已存在"}, ensure_ascii=False),
                content_type="application/json",
            )
        await persist_graph_changes(rag)
        detail = await build_relation_detail(rag, source_entity, target_entity)
        snapshot = await build_graph_snapshot(rag)
        return web.json_response(
            {
                "message": f"关系 {source_entity} -> {target_entity} 已创建",
                "relation": detail,
                "created": created,
                "summary": snapshot["summary"],
            }
        )


async def graph_update_relation_handler(request: web.Request) -> web.Response:
    payload = await request.json()
    source_entity = require_string(payload.get("source_entity"), "源实体")
    target_entity = require_string(payload.get("target_entity"), "目标实体")
    updated_data: dict[str, Any] = {}
    if "description" in payload:
        updated_data["description"] = parse_optional_string(payload.get("description"))
    if "keywords" in payload:
        updated_data["keywords"] = parse_optional_string(payload.get("keywords"))
    if "weight" in payload:
        updated_data["weight"] = parse_optional_float(payload.get("weight"), "权重", 1.0)
    if "source_id" in payload:
        updated_data["source_id"] = parse_optional_string(payload.get("source_id"))
    async with rag_session() as rag:
        updated = await rag.aedit_relation(source_entity, target_entity, updated_data)
        if not updated:
            raise web.HTTPNotFound(
                text=json.dumps({"message": f"关系 {source_entity} -> {target_entity} 不存在"}, ensure_ascii=False),
                content_type="application/json",
            )
        await persist_graph_changes(rag)
        detail = await build_relation_detail(rag, source_entity, target_entity)
        snapshot = await build_graph_snapshot(rag)
        return web.json_response(
            {
                "message": f"关系 {source_entity} -> {target_entity} 已更新",
                "relation": detail,
                "updated": updated,
                "summary": snapshot["summary"],
            }
        )


async def graph_delete_relation_handler(request: web.Request) -> web.Response:
    payload = await request.json()
    source_entity = require_string(payload.get("source_entity"), "源实体")
    target_entity = require_string(payload.get("target_entity"), "目标实体")
    async with rag_session() as rag:
        result = await rag.adelete_by_relation(source_entity, target_entity)
        if result.status == "not_found":
            return web.json_response(deletion_result_payload(result), status=404)
        await persist_graph_changes(rag)
        snapshot = await build_graph_snapshot(rag)
        return web.json_response(
            {
                **deletion_result_payload(result),
                "summary": snapshot["summary"],
            }
        )


async def index_handler(request: web.Request) -> web.Response:
    html = f"""<!doctype html>
<html lang="zh-CN">
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <title>LightRAG Web Console</title>
    <style>
      :root {{ color-scheme: dark; }}
      * {{ box-sizing: border-box; }}
      body {{ margin: 0; font-family: 'Segoe UI', 'Microsoft YaHei', sans-serif; background: #0f172a; color: #e2e8f0; }}
      .layout {{ max-width: 1200px; margin: 0 auto; padding: 32px 24px 64px; }}
      .hero {{ display: grid; gap: 20px; padding: 28px; border-radius: 20px; background: linear-gradient(135deg, #111827, #1e293b); border: 1px solid #334155; }}
      .title {{ margin: 0; font-size: 32px; font-weight: 700; }}
      .subtitle {{ margin: 0; color: #94a3b8; line-height: 1.7; }}
      .grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 16px; margin-top: 24px; }}
      .card {{ padding: 18px; border-radius: 16px; background: #111827; border: 1px solid #334155; }}
      .card h2 {{ margin: 0 0 10px; font-size: 18px; }}
      .card p {{ margin: 0; color: #94a3b8; line-height: 1.6; }}
      .status {{ display: flex; flex-wrap: wrap; gap: 12px; margin-top: 20px; }}
      .chip {{ padding: 8px 12px; border-radius: 999px; background: #1e293b; border: 1px solid #475569; color: #cbd5e1; font-size: 14px; }}
      .links {{ margin-top: 28px; display: grid; gap: 10px; }}
      .links a {{ color: #7dd3fc; text-decoration: none; }}
      .links a:hover {{ text-decoration: underline; }}
      .muted {{ color: #94a3b8; }}
      .code {{ font-family: Consolas, monospace; color: #cbd5e1; }}
      .footer {{ margin-top: 28px; color: #64748b; font-size: 14px; }}
    </style>
  </head>
  <body>
    <main class="layout">
      <section class="hero">
        <div>
          <h1 class="title">LightRAG Web ???</h1>
          <p class="subtitle">?????????????????????????????????????? API??????? Node.js??? <span class="code">web_console</span> ???? React + Vite ?????????????????????? API ????</p>
        </div>
        <div id="status" class="status">
          <span class="chip">????????...</span>
        </div>
      </section>
      <section class="grid">
        <article class="card"><h2>????</h2><p>?? LLM?Embedding?Tokenizer?????????????????????????Source ID?????????</p></article>
        <article class="card"><h2>????</h2><p>??????????????????????????? ID ???</p></article>
        <article class="card"><h2>?????</h2><p>?? local?global?hybrid?naive?mix?bypass ?????????????????????</p></article>
        <article class="card"><h2>????</h2><p>?????????????????????????????????</p></article>
        <article class="card"><h2>?????</h2><p>???????????????????????????</p></article>
      </section>
      <section class="links">
        <a href="{API_BASE_PATH}/system/summary" target="_blank" rel="noreferrer">??????</a>
        <a href="{API_BASE_PATH}/config/meta" target="_blank" rel="noreferrer">???????</a>
        <a href="{API_BASE_PATH}/documents/meta" target="_blank" rel="noreferrer">???????</a>
        <a href="{API_BASE_PATH}/query/meta" target="_blank" rel="noreferrer">???????</a>
        <p class="muted">React + Vite ?????? <span class="code">web_console/</span>????????? <span class="code">lightrag_web/</span>?</p>
      </section>
      <p class="footer">??????<span class="code">/</span> ? API ????<span class="code">{API_BASE_PATH}</span></p>
    </main>
    <script>
      fetch('{API_BASE_PATH}/system/summary').then((response) => response.json()).then((data) => {{
        const status = document.getElementById('status')
        status.innerHTML = [
          `?????${{data.health?.status || 'unknown'}}`,
          `?????${{data.defaultWorkingDir || '-'}}`,
          `????${{data.workspace || '-'}}`,
          `???????${{data.lightRagConfigured ? '?' : '?'}}`,
        ].map((item) => `<span class="chip">${{item}}</span>`).join('')
      }}).catch(() => {{
        const status = document.getElementById('status')
        status.innerHTML = '<span class="chip">????????</span>'
      }})
    </script>
  </body>
</html>"""
    return web.Response(text=html, content_type="text/html")


def create_app() -> web.Application:
    app = web.Application()
    app.router.add_get("/", index_handler)
    app.router.add_get(f"{API_BASE_PATH}/health", health_handler)
    app.router.add_get(f"{API_BASE_PATH}/system/summary", system_summary_handler)
    app.router.add_get(f"{API_BASE_PATH}/config/meta", config_metadata_handler)
    app.router.add_get(f"{API_BASE_PATH}/config", config_values_handler)
    app.router.add_post(f"{API_BASE_PATH}/config/validate", config_validate_handler)
    app.router.add_post(f"{API_BASE_PATH}/config/save", config_save_handler)
    app.router.add_post(f"{API_BASE_PATH}/config/apply", config_apply_handler)
    app.router.add_get(f"{API_BASE_PATH}/documents/meta", document_metadata_handler)
    app.router.add_post(f"{API_BASE_PATH}/documents/file", document_file_insert_handler)
    app.router.add_get(f"{API_BASE_PATH}/documents", documents_handler)
    app.router.add_get(f"{API_BASE_PATH}/document-lookup", document_lookup_handler)
    app.router.add_get(f"{API_BASE_PATH}/documents/track/{{track_id}}", document_track_handler)
    app.router.add_get(f"{API_BASE_PATH}/documents/{{doc_id}}", document_detail_handler)
    app.router.add_delete(f"{API_BASE_PATH}/documents/{{doc_id}}", document_delete_handler)
    app.router.add_get(f"{API_BASE_PATH}/workspace", workspace_summary_handler)
    app.router.add_get(f"{API_BASE_PATH}/workspace/status", workspace_status_handler)
    app.router.add_post(f"{API_BASE_PATH}/workspace/switch", workspace_switch_handler)
    app.router.add_get(f"{API_BASE_PATH}/sessions", session_list_handler)
    app.router.add_post(f"{API_BASE_PATH}/sessions", session_create_handler)
    app.router.add_get(f"{API_BASE_PATH}/sessions/lookup", session_lookup_handler)
    app.router.add_get(f"{API_BASE_PATH}/sessions/{{session_id}}", session_detail_handler)
    app.router.add_put(f"{API_BASE_PATH}/sessions/{{session_id}}", session_update_handler)
    app.router.add_patch(f"{API_BASE_PATH}/sessions/{{session_id}}", session_update_handler)
    app.router.add_delete(f"{API_BASE_PATH}/sessions/{{session_id}}", session_delete_handler)
    app.router.add_get(f"{API_BASE_PATH}/query/sessions", session_list_handler)
    app.router.add_post(f"{API_BASE_PATH}/query/sessions", session_create_handler)
    app.router.add_get(f"{API_BASE_PATH}/query/sessions/lookup", session_lookup_handler)
    app.router.add_get(f"{API_BASE_PATH}/query/sessions/{{session_id}}", session_detail_handler)
    app.router.add_put(f"{API_BASE_PATH}/query/sessions/{{session_id}}", session_update_handler)
    app.router.add_patch(f"{API_BASE_PATH}/query/sessions/{{session_id}}", session_update_handler)
    app.router.add_delete(f"{API_BASE_PATH}/query/sessions/{{session_id}}", session_delete_handler)
    app.router.add_get(f"{API_BASE_PATH}/query/meta", query_metadata_handler)
    app.router.add_post(f"{API_BASE_PATH}/query", query_handler)
    app.router.add_get(f"{API_BASE_PATH}/graph/summary", graph_summary_handler)
    app.router.add_get(f"{API_BASE_PATH}/graph", graph_dataset_handler)
    app.router.add_get(f"{API_BASE_PATH}/graph/entities", graph_entities_handler)
    app.router.add_post(f"{API_BASE_PATH}/graph/entities", graph_create_entity_handler)
    app.router.add_get(f"{API_BASE_PATH}/graph/entities/{{entity_name}}", graph_entity_detail_handler)
    app.router.add_patch(f"{API_BASE_PATH}/graph/entities/{{entity_name}}", graph_update_entity_handler)
    app.router.add_delete(f"{API_BASE_PATH}/graph/entities/{{entity_name}}", graph_delete_entity_handler)
    app.router.add_post(f"{API_BASE_PATH}/graph/entities/merge", graph_merge_entities_handler)
    app.router.add_get(f"{API_BASE_PATH}/graph/relations", graph_relations_handler)
    app.router.add_post(f"{API_BASE_PATH}/graph/relations", graph_create_relation_handler)
    app.router.add_patch(f"{API_BASE_PATH}/graph/relations", graph_update_relation_handler)
    app.router.add_delete(f"{API_BASE_PATH}/graph/relations", graph_delete_relation_handler)
    app.router.add_get(f"{API_BASE_PATH}/graph/relation", graph_relation_detail_handler)
    app.on_cleanup.append(finalize_cached_rag)
    return app


def main() -> None:
    app = create_app()
    web.run_app(app, host=DEFAULT_HOST, port=DEFAULT_PORT)


if __name__ == "__main__":
    main()
