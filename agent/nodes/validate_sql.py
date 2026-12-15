from agent.schema import StepSchema, WSAgentContext, WSAgentState
from langgraph.runtime import Runtime
from core.log import logger


async def validate_sql(state: WSAgentState, runtime: Runtime[WSAgentContext]):
    """校验sql语句的合法性"""

    writer = runtime.stream_writer
    writer(StepSchema(node="validate_sql", status="running"))
    # 就是去执行sql语句，看看执行的有没有错误报出
    dw_repo = runtime.context.dw_repo
    sql = state.sql_info
    try:
        if sql:
            await dw_repo.validate_sql(sql)
            logger.info("sql校验成功")
            writer(StepSchema(node="validate_sql", status="success"))
            return {"error": None, "should_continue": True}
    except Exception as e:
        writer(StepSchema(node="validate_sql", status="failed", error=str(e)))
        return {"should_continue": False, "error": str(e)}
