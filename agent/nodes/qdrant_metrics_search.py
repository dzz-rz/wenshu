from typing import Any, cast

from agent.chain import ainvoke_json
from agent.schema import StepSchema, WSAgentContext, WSAgentState
from langgraph.runtime import Runtime
from clients.embedding import embedding_client
from dtos.meta import MetricInfo
from core.log import logger


async def qdrant_metrics_search(state: WSAgentState, runtime: Runtime[WSAgentContext]):
    """qdrant检索指标信息节点"""
    writer = runtime.stream_writer
    writer(StepSchema(node="qdrant_metrics_search", status="running"))
    query = cast(str, state.messages[-1].content)
    keywords = state.keywords
    qdrant_metric_repo = runtime.context.qdrant_metric_repo

    try:
        # 1.大模型提取关键字
        res_keywords = await ainvoke_json("search_qdrant_metric", query=query)

        # logger.info(f"关键字：{res_keywords}")
        keywords = list(set(res_keywords + (keywords or [])))

        # 2.向量化去qdrant搜索metric
        for keyword in keywords:
            embeddings = await embedding_client.client.aembed_query(keyword)

            res = await qdrant_metric_repo.search(embeddings)
            # print(res)
            recalled_metric_mapping: dict[str, Any] = {}
            for r in res:
                if r.id not in recalled_metric_mapping:
                    recalled_metric_mapping[r.id] = r

        qdrant_metric_recalled: list[MetricInfo] = list(
            recalled_metric_mapping.values()
        )

        # logger.info(qdrant_metric_recalled)
        writer(StepSchema(node="qdrant_metrics_search", status="success"))
        return {
            "should_continue": True,
            "qdrant_metric_recalled": qdrant_metric_recalled,
        }
    except Exception as e:
        writer(StepSchema(node="qdrant_metrics_search", status="failed", error=str(e)))
        return {"should_continue": False, "error": str(e)}
