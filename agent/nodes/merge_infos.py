from agent.schema import StepSchema, WSAgentContext, WSAgentState
from langgraph.runtime import Runtime


async def merge_infos(state: WSAgentState, runtime: Runtime[WSAgentContext]):
    """把检索出来的信息进行合并的节点"""
    writer = runtime.stream_writer
    writer(StepSchema(node="qdrant_columns", status="running"))
