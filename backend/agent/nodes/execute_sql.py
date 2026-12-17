from agent.schema import StepSchema, WSAgentContext, WSAgentState
from langgraph.runtime import Runtime
from core.log import logger


async def execute_sql(state: WSAgentState, runtime: Runtime[WSAgentContext]):
    """执行sql语句节点"""

    writer = runtime.stream_writer
    writer(StepSchema(node="execute_sql", status="running"))

    dw_repo = runtime.context.dw_repo
    sql = state.sql_info or ""
    try:
        res = await dw_repo.execute_sql(sql)
        logger.info(res)
        writer(StepSchema(flush=True, node="execute_sql", status="success", data=res))
        return {"should_continue": True, "sql_result": res}
    except Exception as e:
        writer(StepSchema(node="execute_sql", status="failed", error=str(e)))
        return {"should_continue": False, "error": str(e)}
