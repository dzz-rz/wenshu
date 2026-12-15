from agent.schema import StepSchema, WSAgentContext, WSAgentState
from langgraph.runtime import Runtime


async def filter_metrics(state: WSAgentState, runtime: Runtime[WSAgentContext]):
    """把合并后的信息进行过滤 出表 的节点"""

    writer = runtime.stream_writer
    writer(StepSchema(node="filter_metrics", status="running"))
