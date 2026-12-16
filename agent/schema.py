import operator
from typing import Annotated, Any, Literal, Optional

from langchain.messages import AnyMessage
from langgraph.graph import add_messages
from pydantic import BaseModel, ConfigDict
from clients.embedding import embedding_client as ec
from dtos.meta import ValueInfo
from dtos.meta import ColumnInfo, MetricInfo
from repo.es import EsRepo
from repo.mysql import DBDWRepo, DBMetaRepo
from repo.qdrant import ColumnQdrantRepo, MetricQdrantRepo


class WSAgentCandidateListTableState(BaseModel):
    """候选表信息"""

    id: str
    name: str
    role: Literal["dim", "fact"]
    description: str
    columns: list[ColumnInfo]


class WSAgentState(BaseModel):
    """State
    qdrant_column_recalled:召回列表
    qdrant_metric_recalled:召回指标
    es_value_recalled:召回es
    candidate_table_list:把上述召回的信息组装成 [{元数据表信息:表中的元数据列信息}]
    table_infos:过滤后的表信息
    metric_infos:过滤后的指标信息
    db_info:额外信息：数据库
    date_info:额外信息：日期
    sql_info:生成的sql语句
    sql_result:运行sql语句后的结果

    """

    messages: Annotated[list[AnyMessage], add_messages]
    guide_questions: list[str] | None = None
    keywords: list[str] | None = None
    qdrant_column_recalled: list[ColumnInfo] | None = None
    qdrant_metric_recalled: list[MetricInfo] | None = None
    es_value_recalled: list[ValueInfo] | None = None
    candidate_table_list: list[WSAgentCandidateListTableState] | None = None

    table_infos: list[WSAgentCandidateListTableState] | None = None
    metric_infos: list[MetricInfo] | None = None

    db_info: dict[str, Any] = {}
    date_info: dict[str, Any] = {}

    sql_info: str | None = None

    sql_result: str | None = None

    # or_ 任意节点返回true就执行，and_ 全部返回才执行
    should_continue: Annotated[bool, operator.or_] = True
    error: Optional[str] = None


class WSAgentContext(BaseModel):
    qdrant_column_repo: ColumnQdrantRepo
    qdrant_metric_repo: MetricQdrantRepo
    es_repo: EsRepo
    meta_repo: DBMetaRepo
    dw_repo: DBDWRepo
    model_config = ConfigDict(arbitrary_types_allowed=True)


class StepSchema(BaseModel):
    """每个节点每次输出的内容
    flush:是否可以拿结果了
    data:获取的最终结果
    """

    node: str
    status: Literal["success", "failed", "running"]
    error: Optional[str] = None
    flush: bool = False
    data: list[dict[str, Any]] | None = None
