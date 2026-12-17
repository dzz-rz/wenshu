from typing import Any, cast

from agent.chain import ainvoke_str
from agent.schema import (
    StepSchema,
    WSAgentCandidateListTableState,
    WSAgentContext,
    WSAgentState,
)
from langgraph.runtime import Runtime
from agent.chain import ainvoke_str
from dtos.meta import MetricInfo
from core.log import logger


async def correct_sql(state: WSAgentState, runtime: Runtime[WSAgentContext]):
    """校正sql语句(重新生成sql)"""

    writer = runtime.stream_writer
    writer(StepSchema(node="correct_sql", status="running"))

    query = cast(str, state.messages[-1].content)
    table_infos: list[WSAgentCandidateListTableState] = state.table_infos or []
    metric_infos: list[MetricInfo] = state.metric_infos or []
    db_info: dict[str, Any] = state.db_info
    date_info: dict[str, Any] = state.date_info
    error: str = state.error or ""
    sql_info: str = state.sql_info or ""

    try:
        res = await ainvoke_str(
            "correct_sql_prompt",
            query=query,
            table_infos=[table_info.model_dump() for table_info in table_infos],
            metric_infos=[metric_info.model_dump() for metric_info in metric_infos],
            db_info=db_info,
            date_info=date_info,
            error=error,
            sql_info=sql_info,
        )
        logger.info(res)
        writer(StepSchema(node="correct_sql", status="success"))
        return {"should_continue": True, "sql_info": res}
    except Exception as e:
        writer(StepSchema(node="correct_sql", status="failed", error=str(e)))
        return {"should_continue": False, "error": str(e)}
