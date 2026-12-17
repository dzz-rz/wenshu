from typing import Any, cast

from agent.chain import ainvoke_str
from agent.schema import (
    StepSchema,
    WSAgentCandidateListTableState,
    WSAgentContext,
    WSAgentState,
)
from langgraph.runtime import Runtime
from core.log import logger
from dtos.meta import MetricInfo


async def generate_sql(state: WSAgentState, runtime: Runtime[WSAgentContext]):
    """生成sql语句节点"""

    writer = runtime.stream_writer
    writer(StepSchema(node="generate_sql", status="running"))

    try:
        query = cast(str, state.messages[-1].content)
        table_infos: list[WSAgentCandidateListTableState] = state.table_infos or []
        metric_infos: list[MetricInfo] = state.metric_infos or []
        db_info: dict[str, Any] = state.db_info
        date_info: dict[str, Any] = state.date_info

        res_str = await ainvoke_str(
            "generate_sql_prompt",
            query,
            table_infos=[table_info.model_dump() for table_info in table_infos],
            metric_infos=[metric_info.model_dump() for metric_info in metric_infos],
            db_info=db_info,
            date_info=date_info,
        )
        writer(StepSchema(node="generate_sql", status="success"))
        return {"should_continue": True, "sql_info": res_str}

    except Exception as e:
        writer(StepSchema(node="generate_sql", status="failed", error=str(e)))
        return {"should_continue": False, "error": str(e)}
