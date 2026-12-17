from typing import cast

from agent.chain import ainvoke_json
from agent.schema import StepSchema, WSAgentContext, WSAgentState
from langgraph.runtime import Runtime

from dtos.meta import MetricInfo
from core.log import logger


async def filter_metrics(state: WSAgentState, runtime: Runtime[WSAgentContext]):
    """把合并后的信息给大模型进行过滤，过滤出metric条件满足的节点"""

    writer = runtime.stream_writer
    writer(StepSchema(node="filter_metrics", status="running"))

    try:
        query = cast(str, state.messages[-1].content)
        metric_infos: list[MetricInfo] = state.qdrant_metric_recalled or []
        # logger.info(f"过滤之前：")
        # logger.info([metric_info.name for metric_info in metric_infos])
        res_llm = await ainvoke_json(
            "filter_correct_metric",
            query,
            metric_infos=[metric_info.model_dump() for metric_info in metric_infos],
        )
        # logger.info(res_llm)
        for metric_info in metric_infos[:]:
            if metric_info.name not in res_llm:
                metric_infos.remove(metric_info)

        # logger.info(f"过滤之后：")
        # logger.info([metric_info.name for metric_info in metric_infos])
        # 拿大模型返回的指标信息 和 state里面的指标信息进行比对

        writer(StepSchema(node="filter_metrics", status="success"))
        return {"should_continue": True, "metric_infos": metric_infos}

    except Exception as e:
        writer(StepSchema(node="filter_metrics", status="failed", error=str(e)))
        return {"should_continue": False, "error": str(e)}
