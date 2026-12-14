from agent.schema import StepSchema, WSAgentContext, WSAgentState
from langgraph.runtime import Runtime


async def es_fultext_search(state: WSAgentState, runtime: Runtime[WSAgentContext]):
    """es全文检索节点"""
    writer = runtime.stream_writer
    writer(StepSchema(node="es_fultext_search", status="running"))
