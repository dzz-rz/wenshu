from agent.schema import StepSchema, WSAgentContext, WSAgentState
from langgraph.runtime import Runtime


async def add_extra_context(state: WSAgentState, runtime: Runtime[WSAgentContext]):
    """增加额外信息的 节点
    比如 ：当前数据库类型，编码方式，版本号是什么 （这些都是数据库的基本信息），当前时间是什么时间
    """

    writer = runtime.stream_writer
    writer(StepSchema(node="add_extra_context", status="running"))
