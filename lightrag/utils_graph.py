"""
LightRAG Lite - 知识图谱管理工具函数
"""

from typing import Any, Dict, List, Optional
from lightrag.base import (
    BaseGraphStorage,
    BaseVectorStorage,
    BaseKVStorage,
    DeletionResult,
)
from lightrag.utils import logger, compute_mdhash_id
from lightrag.constants import GRAPH_FIELD_SEP


async def acreate_entity(
    graph_storage: BaseGraphStorage,
    entities_vdb: BaseVectorStorage,
    relationships_vdb: BaseVectorStorage,
    entity_name: str,
    entity_data: dict[str, Any],
) -> dict[str, Any]:
    """创建新实体

    Args:
        graph_storage: 图存储实例
        entities_vdb: 实体向量数据库
        relationships_vdb: 关系向量数据库
        entity_name: 实体名称
        entity_data: 实体数据字典

    Returns:
        创建的实体信息
    """
    if await graph_storage.has_node(entity_name):
        logger.warning(f"Entity '{entity_name}' already exists")
        existing_node = await graph_storage.get_node(entity_name)
        return existing_node if existing_node else {}

    description = entity_data.get("description", "")
    entity_type = entity_data.get("entity_type", "unknown")

    node_data = {
        "entity_name": entity_name,
        "description": description,
        "entity_type": entity_type,
        "source_id": entity_data.get("source_id", ""),
    }

    await graph_storage.upsert_node(entity_name, node_data)

    if description:
        entity_id = compute_mdhash_id(entity_name, prefix="ent-")
        entity_content = f"{entity_name}\n{description}"
        await entities_vdb.upsert({
            entity_id: {
                "content": entity_content,
                "entity_name": entity_name,
                "description": description,
                "entity_type": entity_type,
                "source_id": node_data.get("source_id", ""),
            }
        })

    logger.info(f"Created entity: {entity_name}")
    return node_data


async def acreate_relation(
    graph_storage: BaseGraphStorage,
    entities_vdb: BaseVectorStorage,
    relationships_vdb: BaseVectorStorage,
    source_entity: str,
    target_entity: str,
    relation_data: dict[str, Any],
) -> dict[str, Any]:
    """创建实体间的关系

    Args:
        graph_storage: 图存储实例
        entities_vdb: 实体向量数据库
        relationships_vdb: 关系向量数据库
        source_entity: 源实体名称
        target_entity: 目标实体名称
        relation_data: 关系数据字典

    Returns:
        创建的关系信息
    """
    if not await graph_storage.has_node(source_entity):
        logger.warning(f"Source entity '{source_entity}' does not exist")
        return {}

    if not await graph_storage.has_node(target_entity):
        logger.warning(f"Target entity '{target_entity}' does not exist")
        return {}

    description = relation_data.get("description", "")
    keywords = relation_data.get("keywords", "")
    weight = relation_data.get("weight", 1.0)

    edge_data = {
        "src_id": source_entity,
        "tgt_id": target_entity,
        "description": description,
        "keywords": keywords,
        "weight": weight,
        "source_id": relation_data.get("source_id", ""),
    }

    await graph_storage.upsert_edge(source_entity, target_entity, edge_data)

    if description:
        relation_key = f"{source_entity}_{target_entity}"
        relation_id = compute_mdhash_id(relation_key, prefix="rel-")
        relation_content = f"{source_entity}\n{target_entity}\n{description}"
        await relationships_vdb.upsert({
            relation_id: {
                "content": relation_content,
                "src_id": source_entity,
                "tgt_id": target_entity,
                "description": description,
                "keywords": keywords,
                "weight": weight,
                "source_id": edge_data.get("source_id", ""),
            }
        })

    logger.info(f"Created relation: {source_entity} -> {target_entity}")
    return edge_data


async def aedit_entity(
    graph_storage: BaseGraphStorage,
    entities_vdb: BaseVectorStorage,
    relationships_vdb: BaseVectorStorage,
    entity_name: str,
    updated_data: dict[str, str],
    allow_rename: bool = True,
    allow_merge: bool = False,
    entity_chunks_storage: Optional[BaseKVStorage] = None,
    relation_chunks_storage: Optional[BaseKVStorage] = None,
) -> dict[str, Any]:
    """编辑实体信息

    Args:
        graph_storage: 图存储实例
        entities_vdb: 实体向量数据库
        relationships_vdb: 关系向量数据库
        entity_name: 实体名称
        updated_data: 更新的数据字典
        allow_rename: 是否允许重命名
        allow_merge: 是否允许合并
        entity_chunks_storage: 实体块存储（可选）
        relation_chunks_storage: 关系块存储（可选）

    Returns:
        更新后的实体信息
    """
    if not await graph_storage.has_node(entity_name):
        logger.warning(f"Entity '{entity_name}' does not exist")
        return {}

    existing_node = await graph_storage.get_node(entity_name)
    if not existing_node:
        existing_node = {}

    new_entity_name = updated_data.get("entity_name", entity_name)

    if new_entity_name != entity_name:
        if not allow_rename:
            logger.warning(f"Rename not allowed for entity '{entity_name}'")
            return existing_node

        if await graph_storage.has_node(new_entity_name):
            if not allow_merge:
                logger.warning(f"Entity '{new_entity_name}' already exists and merge not allowed")
                return existing_node

    updated_node = existing_node.copy()
    for key, value in updated_data.items():
        if key != "entity_name":
            updated_node[key] = value

    if new_entity_name != entity_name:
        await graph_storage.delete_node(entity_name)
        await graph_storage.upsert_node(new_entity_name, updated_node)

        edges = await graph_storage.get_node_edges(entity_name)
        if edges:
            for src, tgt in edges:
                edge_data = await graph_storage.get_edge(src, tgt)
                if edge_data:
                    if src == entity_name:
                        await graph_storage.upsert_edge(new_entity_name, tgt, edge_data)
                    elif tgt == entity_name:
                        await graph_storage.upsert_edge(src, new_entity_name, edge_data)
    else:
        await graph_storage.upsert_node(entity_name, updated_node)

    description = updated_node.get("description", "")
    if description:
        entity_id = compute_mdhash_id(entity_name, prefix="ent-")
        entity_content = f"{new_entity_name}\n{description}"
        await entities_vdb.upsert({
            entity_id: {
                "content": entity_content,
                "entity_name": new_entity_name,
                "description": description,
                "entity_type": updated_node.get("entity_type", "unknown"),
                "source_id": updated_node.get("source_id", ""),
            }
        })

    logger.info(f"Updated entity: {entity_name} -> {new_entity_name}")
    return updated_node


async def aedit_relation(
    graph_storage: BaseGraphStorage,
    entities_vdb: BaseVectorStorage,
    relationships_vdb: BaseVectorStorage,
    source_entity: str,
    target_entity: str,
    updated_data: dict[str, Any],
    relation_chunks_storage: Optional[BaseKVStorage] = None,
) -> dict[str, Any]:
    """编辑关系信息

    Args:
        graph_storage: 图存储实例
        entities_vdb: 实体向量数据库
        relationships_vdb: 关系向量数据库
        source_entity: 源实体名称
        target_entity: 目标实体名称
        updated_data: 更新的数据字典
        relation_chunks_storage: 关系块存储（可选）

    Returns:
        更新后的关系信息
    """
    if not await graph_storage.has_edge(source_entity, target_entity):
        logger.warning(f"Relation '{source_entity}' -> '{target_entity}' does not exist")
        return {}

    existing_edge = await graph_storage.get_edge(source_entity, target_entity)
    if not existing_edge:
        existing_edge = {}

    updated_edge = existing_edge.copy()
    for key, value in updated_data.items():
        updated_edge[key] = value

    await graph_storage.upsert_edge(source_entity, target_entity, updated_edge)

    description = updated_edge.get("description", "")
    if description:
        relation_key = f"{source_entity}_{target_entity}"
        relation_id = compute_mdhash_id(relation_key, prefix="rel-")
        relation_content = f"{source_entity}\n{target_entity}\n{description}"
        await relationships_vdb.upsert({
            relation_id: {
                "content": relation_content,
                "src_id": source_entity,
                "tgt_id": target_entity,
                "description": description,
                "keywords": updated_edge.get("keywords", ""),
                "weight": updated_edge.get("weight", 1.0),
                "source_id": updated_edge.get("source_id", ""),
            }
        })

    logger.info(f"Updated relation: {source_entity} -> {target_entity}")
    return updated_edge


async def adelete_by_entity(
    graph_storage: BaseGraphStorage,
    entities_vdb: BaseVectorStorage,
    relationships_vdb: BaseVectorStorage,
    entity_name: str,
) -> DeletionResult:
    """删除实体及其所有关系

    Args:
        graph_storage: 图存储实例
        entities_vdb: 实体向量数据库
        relationships_vdb: 关系向量数据库
        entity_name: 实体名称

    Returns:
        删除结果
    """
    if not await graph_storage.has_node(entity_name):
        return DeletionResult(
            status="not_found",
            doc_id=entity_name,
            message=f"Entity '{entity_name}' not found"
        )

    try:
        edges = await graph_storage.get_node_edges(entity_name)
        if edges:
            for src, tgt in edges:
                await graph_storage.remove_edges([(src, tgt)])
                relation_key = f"{src}_{tgt}"
                relation_id = compute_mdhash_id(relation_key, prefix="rel-")
                await relationships_vdb.delete([relation_id])

        await graph_storage.delete_node(entity_name)

        entity_id = compute_mdhash_id(entity_name, prefix="ent-")
        await entities_vdb.delete([entity_id])

        logger.info(f"Deleted entity: {entity_name}")
        return DeletionResult(
            status="success",
            doc_id=entity_name,
            message=f"Entity '{entity_name}' deleted successfully"
        )
    except Exception as e:
        logger.error(f"Failed to delete entity '{entity_name}': {e}")
        return DeletionResult(
            status="fail",
            doc_id=entity_name,
            message=f"Failed to delete entity: {str(e)}"
        )


async def adelete_by_relation(
    graph_storage: BaseGraphStorage,
    relationships_vdb: BaseVectorStorage,
    source_entity: str,
    target_entity: str,
) -> DeletionResult:
    """删除关系

    Args:
        graph_storage: 图存储实例
        relationships_vdb: 关系向量数据库
        source_entity: 源实体名称
        target_entity: 目标实体名称

    Returns:
        删除结果
    """
    if not await graph_storage.has_edge(source_entity, target_entity):
        return DeletionResult(
            status="not_found",
            doc_id=f"{source_entity}_{target_entity}",
            message=f"Relation '{source_entity}' -> '{target_entity}' not found"
        )

    try:
        await graph_storage.remove_edges([(source_entity, target_entity)])

        relation_key = f"{source_entity}_{target_entity}"
        relation_id = compute_mdhash_id(relation_key, prefix="rel-")
        await relationships_vdb.delete([relation_id])

        logger.info(f"Deleted relation: {source_entity} -> {target_entity}")
        return DeletionResult(
            status="success",
            doc_id=f"{source_entity}_{target_entity}",
            message=f"Relation '{source_entity}' -> '{target_entity}' deleted successfully"
        )
    except Exception as e:
        logger.error(f"Failed to delete relation '{source_entity}' -> '{target_entity}': {e}")
        return DeletionResult(
            status="fail",
            doc_id=f"{source_entity}_{target_entity}",
            message=f"Failed to delete relation: {str(e)}"
        )


async def get_entity_info(
    graph_storage: BaseGraphStorage,
    entities_vdb: BaseVectorStorage,
    entity_name: str,
    include_vector_data: bool = False,
) -> dict[str, str | None | dict[str, str]]:
    """获取实体详细信息

    Args:
        graph_storage: 图存储实例
        entities_vdb: 实体向量数据库
        entity_name: 实体名称
        include_vector_data: 是否包含向量数据

    Returns:
        实体信息字典
    """
    if not await graph_storage.has_node(entity_name):
        return {
            "entity_name": entity_name,
            "node_data": None,
            "vector_data": None,
        }

    node_data = await graph_storage.get_node(entity_name)

    vector_data = None
    if include_vector_data:
        entity_id = compute_mdhash_id(entity_name, prefix="ent-")
        vector_results = await entities_vdb.get_by_ids([entity_id])
        if vector_results:
            vector_data = vector_results[0]

    return {
        "entity_name": entity_name,
        "node_data": node_data,
        "vector_data": vector_data,
    }


async def get_relation_info(
    graph_storage: BaseGraphStorage,
    relationships_vdb: BaseVectorStorage,
    src_entity: str,
    tgt_entity: str,
    include_vector_data: bool = False,
) -> dict[str, str | None | dict[str, str]]:
    """获取关系详细信息

    Args:
        graph_storage: 图存储实例
        relationships_vdb: 关系向量数据库
        src_entity: 源实体名称
        tgt_entity: 目标实体名称
        include_vector_data: 是否包含向量数据

    Returns:
        关系信息字典
    """
    if not await graph_storage.has_edge(src_entity, tgt_entity):
        return {
            "src_id": src_entity,
            "tgt_id": tgt_entity,
            "edge_data": None,
            "vector_data": None,
        }

    edge_data = await graph_storage.get_edge(src_entity, tgt_entity)

    vector_data = None
    if include_vector_data:
        relation_key = f"{src_entity}_{tgt_entity}"
        relation_id = compute_mdhash_id(relation_key, prefix="rel-")
        vector_results = await relationships_vdb.get_by_ids([relation_id])
        if vector_results:
            vector_data = vector_results[0]

    return {
        "src_id": src_entity,
        "tgt_id": tgt_entity,
        "edge_data": edge_data,
        "vector_data": vector_data,
    }


async def amerge_entities(
    graph_storage: BaseGraphStorage,
    entities_vdb: BaseVectorStorage,
    relationships_vdb: BaseVectorStorage,
    source_entities: list[str],
    target_entity: str,
    merge_strategy: dict[str, str] = None,
    target_entity_data: dict[str, Any] = None,
    entity_chunks_storage: Optional[BaseKVStorage] = None,
    relation_chunks_storage: Optional[BaseKVStorage] = None,
) -> dict[str, Any]:
    """合并多个实体为一个实体

    Args:
        graph_storage: 图存储实例
        entities_vdb: 实体向量数据库
        relationships_vdb: 关系向量数据库
        source_entities: 源实体名称列表
        target_entity: 目标实体名称
        merge_strategy: 合并策略配置
        target_entity_data: 目标实体的特定数据
        entity_chunks_storage: 实体块存储（可选）
        relation_chunks_storage: 关系块存储（可选）

    Returns:
        合并后的实体信息
    """
    if not source_entities:
        logger.warning("No source entities provided for merge")
        return {}

    for entity_name in source_entities:
        if not await graph_storage.has_node(entity_name):
            logger.warning(f"Source entity '{entity_name}' does not exist")
            return {}

    if merge_strategy is None:
        merge_strategy = {}

    if target_entity_data is None:
        target_entity_data = {}

    merged_data = {
        "entity_name": target_entity,
        "description": "",
        "entity_type": "",
        "source_id": "",
    }

    descriptions = []
    entity_types = []
    source_ids = []

    for entity_name in source_entities:
        node_data = await graph_storage.get_node(entity_name)
        if node_data:
            if node_data.get("description"):
                descriptions.append(node_data["description"])
            if node_data.get("entity_type"):
                entity_types.append(node_data["entity_type"])
            if node_data.get("source_id"):
                source_ids.append(node_data["source_id"])

    desc_strategy = merge_strategy.get("description", "concatenate")
    if desc_strategy == "concatenate":
        merged_data["description"] = GRAPH_FIELD_SEP.join(descriptions)
    elif desc_strategy == "keep_first" and descriptions:
        merged_data["description"] = descriptions[0]
    elif desc_strategy == "keep_last" and descriptions:
        merged_data["description"] = descriptions[-1]

    type_strategy = merge_strategy.get("entity_type", "keep_first")
    if type_strategy == "keep_first" and entity_types:
        merged_data["entity_type"] = entity_types[0]
    elif type_strategy == "keep_last" and entity_types:
        merged_data["entity_type"] = entity_types[-1]

    merged_data["source_id"] = GRAPH_FIELD_SEP.join(source_ids)

    for key, value in target_entity_data.items():
        merged_data[key] = value

    if await graph_storage.has_node(target_entity):
        await graph_storage.delete_node(target_entity)

    await graph_storage.upsert_node(target_entity, merged_data)

    for entity_name in source_entities:
        edges = await graph_storage.get_node_edges(entity_name)
        if edges:
            for src, tgt in edges:
                edge_data = await graph_storage.get_edge(src, tgt)
                if edge_data:
                    if src == entity_name:
                        await graph_storage.upsert_edge(target_entity, tgt, edge_data)
                    elif tgt == entity_name:
                        await graph_storage.upsert_edge(src, target_entity, edge_data)

    for entity_name in source_entities:
        await graph_storage.delete_node(entity_name)
        entity_id = compute_mdhash_id(entity_name, prefix="ent-")
        await entities_vdb.delete([entity_id])

    if merged_data.get("description"):
        entity_id = compute_mdhash_id(target_entity, prefix="ent-")
        entity_content = f"{target_entity}\n{merged_data['description']}"
        await entities_vdb.upsert({
            entity_id: {
                "content": entity_content,
                "entity_name": target_entity,
                "description": merged_data["description"],
                "entity_type": merged_data.get("entity_type", "unknown"),
                "source_id": merged_data.get("source_id", ""),
            }
        })

    logger.info(f"Merged entities {source_entities} into '{target_entity}'")
    return merged_data
