from datetime import datetime

from agent.schema import StepSchema, WSAgentContext, WSAgentState
from langgraph.runtime import Runtime
from core.log import logger


async def add_extra_context(state: WSAgentState, runtime: Runtime[WSAgentContext]):
    """增加额外信息的 节点
    比如 ：当前数据库类型，编码方式，版本号是什么 （这些都是数据库的基本信息），当前时间是什么时间
    """

    writer = runtime.stream_writer
    writer(StepSchema(node="add_extra_context", status="running"))
    dw_repo = runtime.context.dw_repo
    try:
        # 1.获取业务数据库的额外信息
        db_info = await dw_repo.get_db_info()

        # 2.获取当前时间的额外信息
        current_time = datetime.now()
        #
        # 获取当前月份
        current_month = current_time.month

        # 获取当前月份所在的季度
        # logger.info(((current_month - 1) / 3) + 1)
        current_quarter = ((current_month - 1) // 3) + 1
        # logger.info(f"{current_time},{current_month},{current_quanter}")
        date_info = {
            "time": current_time,
            "month": current_month,
            "quarter": current_quarter,
        }
        writer(StepSchema(node="add_extra_context", status="success"))
        return {"should_continue": True, "date_info": date_info, "db_info": db_info}
    except Exception as e:
        writer(StepSchema(node="add_extra_context", status="failed", error=str(e)))
        return {"should_continue": False, "error": str(e)}
