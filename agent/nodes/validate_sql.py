from agent.schema import StepSchema, WSAgentContext, WSAgentState
from langgraph.runtime import Runtime


async def validate_sql(state: WSAgentState, runtime: Runtime[WSAgentContext]):
    """校验sql语句的合法性"""

    writer = runtime.stream_writer
    writer(StepSchema(node="validate_sql", status="running"))
