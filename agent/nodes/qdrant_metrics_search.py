from agent.schema import StepSchema, WSAgentContext, WSAgentState
from langgraph.runtime import Runtime


async def qdrant_metrics_search(state: WSAgentState, runtime: Runtime[WSAgentContext]):
    """qdrant检索指标信息节点"""
    writer = runtime.stream_writer
    writer(StepSchema(node="qdrant_metrics", status="running"))
