from typing import Any, cast

from agent.chain import ainvoke_json
from agent.schema import StepSchema, WSAgentContext, WSAgentState
from langgraph.runtime import Runtime
from clients.embedding import embedding_client
from core.log import logger
from dtos.meta import ColumnInfo


async def qdrant_columns_search(state: WSAgentState, runtime: Runtime[WSAgentContext]):
    """qdrant检索列信息节点"""
    writer = runtime.stream_writer
    writer(StepSchema(node="qdrant_columns_search", status="running"))

    query = cast(str, state.messages[-1].content)
    keywords = state.keywords
    context = runtime.context
    qdrant_column_repo = context.qdrant_column_repo

    try:
        # 利用大模型扩展关键词
        res_ainvoke = await ainvoke_json("search_qdrant_column", query=query)

        # 进行关键词去重
        infos = list(set(res_ainvoke + (keywords or [])))

        # 利用关键词在qdrant进行搜索
        recalled_mapping: dict[str, Any] = {}

        for info in infos:
            embedding = await embedding_client.client.aembed_query(info)

            res: list[ColumnInfo] = await qdrant_column_repo.search(
                embeddings=embedding,
            )

            # 因为可能搜索到的有重复的，所以这里进行去重添加
            for r in res:
                if r.id not in recalled_mapping:
                    recalled_mapping[r.id] = r

        # 获取召回字段,只获取最终的list
        qdrant_column_recalled: list[ColumnInfo] = list(recalled_mapping.values())

        # logger.info(qdrant_column_recalled)
        writer(StepSchema(node="qdrant_columns_search", status="success"))
        return {
            "should_continue": True,
            "qdrant_column_recalled": qdrant_column_recalled,
        }
    except Exception as e:
        writer(StepSchema(node="qdrant_columns_search", status="failed", error=str(e)))
        return {"should_continue": False, "error": str(e)}
