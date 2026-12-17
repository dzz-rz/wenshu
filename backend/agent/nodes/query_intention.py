from typing import cast

from pydantic import BaseModel

from agent.schema import StepSchema, WSAgentContext, WSAgentState
from langgraph.runtime import Runtime
from agent.chain import ainvoke_output_schema_json


class QueryOutPut(BaseModel):
    """
    suggestions:适合提问的内容
    """

    should_continue: bool
    suggestions: list = []


async def query_intentions(state: WSAgentState, runtime: Runtime[WSAgentContext]):
    """意图分析节点"""
    writer = runtime.stream_writer
    writer(StepSchema(node="query_intentions", status="running"))

    try:
        query = cast(str, state.messages[-1].content)
        result: QueryOutPut = cast(
            QueryOutPut,
            await ainvoke_output_schema_json(
                "query_intention", query=query, output_schema=QueryOutPut
            ),
        )
        print(result)
        writer(StepSchema(node="query_intentions", status="success"))
        return {
            "should_continue": result.should_continue,
            "guide_questions": result.suggestions,
        }
    except Exception as e:
        writer(StepSchema(node="query_intentions", status="failed", error=str(e)))
        return {"should_continue": False, "error": str(e)}
