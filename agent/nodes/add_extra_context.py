from agent.schema import StepSchema, WSAgentContext, WSAgentState
from langgraph.runtime import Runtime


async def add_extra_context(state: WSAgentState, runtime: Runtime[WSAgentContext]):
    """增加额外上下文节点"""

    writer = runtime.stream_writer
    writer(StepSchema(node="add_extra_context", status="running"))
