from agent.schema import StepSchema, WSAgentContext, WSAgentState
from langgraph.runtime import Runtime


async def correct_sql(state: WSAgentState, runtime: Runtime[WSAgentContext]):
    """校正sql语句"""

    writer = runtime.stream_writer
    writer(StepSchema(node="correct_sql", status="running"))
