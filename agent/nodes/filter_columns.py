from agent.schema import StepSchema, WSAgentContext, WSAgentState
from langgraph.runtime import Runtime


async def filter_columns(state: WSAgentState, runtime: Runtime[WSAgentContext]):
    """把合并后的信息进行过滤 出指标的节点"""
    writer = runtime.stream_writer
    writer(StepSchema(node="filter_columns", status="running"))
