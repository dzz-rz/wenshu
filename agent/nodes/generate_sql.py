from agent.schema import StepSchema, WSAgentContext, WSAgentState
from langgraph.runtime import Runtime


async def generate_sql(state: WSAgentState, runtime: Runtime[WSAgentContext]):
    """生成sql语句节点"""

    writer = runtime.stream_writer
    writer(StepSchema(node="generate_sql", status="running"))
