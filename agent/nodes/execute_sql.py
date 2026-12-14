from agent.schema import StepSchema, WSAgentContext, WSAgentState
from langgraph.runtime import Runtime


async def execute_sql(state: WSAgentState, runtime: Runtime[WSAgentContext]):
    """执行sql语句节点"""

    writer = runtime.stream_writer
    writer(StepSchema(node="execute_sql", status="running"))
