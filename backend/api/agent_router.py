import json

from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from langchain.messages import HumanMessage
from agent.schema import WSAgentContext, WSAgentState
from clients.qdrant import qdrant_client
from clients.es import es_client
from clients.mysql import meta_mysql_client, dw_mysql_client
from agent.graph import graph_build
from api.schema import ApiSqlSchema
from repo.es import EsRepo
from repo.mysql import DBDWRepo, DBMetaRepo
from repo.qdrant import ColumnQdrantRepo, MetricQdrantRepo
from core.log import logger

router = APIRouter(prefix="/agent")


async def query_graph(query: str):
    graph = await graph_build()
    qdrant_column_repo = ColumnQdrantRepo(qdrant_client.client)
    qdrant_metric_repo = MetricQdrantRepo(qdrant_client.client)
    es_repo = EsRepo(es_client.client)
    async with (
        meta_mysql_client.session() as meta_session,
        dw_mysql_client.session() as dw_session,
    ):
        meta_repo = DBMetaRepo(meta_session)
        dw_repo = DBDWRepo(dw_session)
        context = WSAgentContext(
            qdrant_column_repo=qdrant_column_repo,
            qdrant_metric_repo=qdrant_metric_repo,
            es_repo=es_repo,
            meta_repo=meta_repo,
            dw_repo=dw_repo,
        )
        async for chunk in graph.astream(
            WSAgentState(messages=[HumanMessage(query)]),
            context=context,
            stream_mode="custom",
            config={"recursion_limit": 20},
        ):
            # yield f"data: {json.dumps(chunk,ensure_ascii=False)}\n\n"
            yield f"data: {chunk.model_dump_json()}\n\n"


@router.post("/query")
async def get_sql_res(data: ApiSqlSchema):
    query = data.query
    logger.info(query)
    return StreamingResponse(query_graph(query), media_type="text/event-stream")
