from typing import Annotated, Literal, Optional

from langchain.messages import AnyMessage
from langgraph.graph import add_messages
from pydantic import BaseModel, ConfigDict
from clients.embedding import embedding_client as ec
from dtos.es import ValueInfo
from dtos.meta import ColumnInfo, MetricInfo
from repo.es import EsRepo
from repo.qdrant import ColumnQdrantRepo, MetricQdrantRepo


class WSAgentState(BaseModel):
    """State
    qdrant_column_recalled:召回列表
    qdrant_metric_recalled:召回指标
    es_value_recalled:召回es
    """

    messages: Annotated[list[AnyMessage], add_messages]
    guide_questions: list[str] | None = None
    keywords: list[str] | None = None
    qdrant_column_recalled: list[ColumnInfo] | None = None
    qdrant_metric_recalled: list[MetricInfo] | None = None
    es_value_recalled: list[ValueInfo] | None = None
    should_continue: bool = True
    error: Optional[str] = None


class WSAgentContext(BaseModel):
    qdrant_column_repo: ColumnQdrantRepo
    qdrant_metric_repo: MetricQdrantRepo
    es_repo: EsRepo
    model_config = ConfigDict(arbitrary_types_allowed=True)


class StepSchema(BaseModel):
    """每个节点每次输出的内容"""

    node: str
    status: Literal["success", "failed", "running"]
    error: Optional[str] = None
