from typing import Any, cast

from agent.chain import ainvoke_json
from agent.schema import StepSchema, WSAgentContext, WSAgentState
from langgraph.runtime import Runtime
from core.log import logger
from dtos.meta import ValueInfo


async def es_fultext_search(state: WSAgentState, runtime: Runtime[WSAgentContext]):
    """es全文检索节点"""
    # 不需要向量，直接检索
    writer = runtime.stream_writer
    writer(StepSchema(node="es_fultext_search", status="running"))

    query = cast(str, state.messages[-1].content)
    context = runtime.context
    keywords = state.keywords
    es_repo = context.es_repo
    try:
        keywords_res = await ainvoke_json("search_es_value", query=query)
        keywords = list(set(keywords_res + (keywords or [])))
        # logger.info(f"关键字：{keywords}")
        # 关键字直接去es查
        recalled_es_mapping: dict[str, Any] = {}
        for keyword in keywords:
            res = await es_repo.search(keyword)
            for r in res:
                if r.id not in recalled_es_mapping:
                    recalled_es_mapping[r.id] = r
        es_value_recalled: list[ValueInfo] = list(recalled_es_mapping.values())
        # logger.info(f"es检索{es_value_recalled}")

        writer(StepSchema(node="es_fultext_search", status="success"))
        return {
            "should_continue": True,
            "es_value_recalled": es_value_recalled,
        }
    except Exception as e:
        writer(StepSchema(node="es_fultext_search", status="failed", error=str(e)))
        return {"should_continue": False, "error": str(e)}
