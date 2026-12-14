from typing import Annotated, Literal, Optional

from langchain.messages import AnyMessage
from langgraph.graph import add_messages
from pydantic import BaseModel, ConfigDict
from clients.embedding import embedding_client as ec
from repo.qdrant import ColumnQdrantRepo


class WSAgentState(BaseModel):
    """State"""

    messages: Annotated[list[AnyMessage], add_messages]
    guide_questions: list[str] | None = None
    keywords: list[str] | None = None
    should_continue: bool = True
    error: Optional[str] = None


class WSAgentContext(BaseModel):
    qdrant_column_repo: ColumnQdrantRepo

    model_config = ConfigDict(arbitrary_types_allowed=True)


class StepSchema(BaseModel):
    """每个节点每次输出的内容"""

    node: str
    status: Literal["success", "failed", "running"]
    error: Optional[str] = None
