from langchain.messages import HumanMessage
from langgraph.graph import StateGraph, START, END


from agent.schema import WSAgentContext, WSAgentState
from agent.nodes.add_extra_context import add_extra_context
from agent.nodes.correct_sql import correct_sql
from agent.nodes.es_fultext_search import es_fultext_search
from agent.nodes.execute_sql import execute_sql
from agent.nodes.filter_tables import filter_tables
from agent.nodes.filter_metrics import filter_metrics
from agent.nodes.generate_sql import generate_sql
from agent.nodes.keywords_injest import keywords_injest
from agent.nodes.merge_infos import merge_infos
from agent.nodes.qdrant_columns_search import qdrant_columns_search
from agent.nodes.qdrant_metrics_search import qdrant_metrics_search
from agent.nodes.query_intention import query_intentions
from agent.nodes.validate_sql import validate_sql
from repo.es import EsRepo
from repo.mysql import DBDWRepo, DBMetaRepo
from repo.qdrant import ColumnQdrantRepo, MetricQdrantRepo
from clients.qdrant import qdrant_client
from clients.es import es_client
from clients.mysql import meta_mysql_client, dw_mysql_client


async def graph_build():
    graph_builder = StateGraph(state_schema=WSAgentState, context_schema=WSAgentContext)
    graph_builder.add_node(query_intentions)
    graph_builder.add_node(keywords_injest)
    graph_builder.add_node(qdrant_columns_search)
    graph_builder.add_node(qdrant_metrics_search)
    graph_builder.add_node(es_fultext_search)
    graph_builder.add_node(merge_infos)
    graph_builder.add_node(filter_tables)
    graph_builder.add_node(filter_metrics)
    graph_builder.add_node(add_extra_context)
    graph_builder.add_node(generate_sql)
    graph_builder.add_node(validate_sql)
    graph_builder.add_node(correct_sql)
    graph_builder.add_node(execute_sql)

    graph_builder.add_edge(START, "query_intentions")
    graph_builder.add_conditional_edges(
        "query_intentions",
        lambda state: "keywords_injest" if state.should_continue else END,
    )
    graph_builder.add_edge("keywords_injest", "qdrant_columns_search")
    graph_builder.add_edge("keywords_injest", "qdrant_metrics_search")
    graph_builder.add_edge("keywords_injest", "es_fultext_search")

    graph_builder.add_edge("qdrant_columns_search", "merge_infos")
    graph_builder.add_edge("qdrant_metrics_search", "merge_infos")
    graph_builder.add_edge("es_fultext_search", "merge_infos")

    graph_builder.add_edge("merge_infos", "filter_tables")
    graph_builder.add_edge("merge_infos", "filter_metrics")

    graph_builder.add_edge("filter_tables", "add_extra_context")
    graph_builder.add_edge("filter_metrics", "add_extra_context")

    graph_builder.add_edge("add_extra_context", "generate_sql")
    graph_builder.add_edge("generate_sql", "validate_sql")

    graph_builder.add_conditional_edges(
        "validate_sql",
        lambda state: "correct_sql" if state.error else "execute_sql",
    )
    # 矫正完毕后 重新再校验
    graph_builder.add_edge("correct_sql", "validate_sql")

    graph_builder.add_edge("execute_sql", END)

    graph = graph_builder.compile()
    return graph


if __name__ == "__main__":
    import asyncio

    async def main():
        # query = HumanMessage(input("请输入你的问题："))
        try:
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
                async for chunk in graph.astream(
                    WSAgentState(
                        messages=[
                            HumanMessage(
                                "帮我统计一下华东地区上个季度销售额排名前三的产品"
                            )
                        ]
                    ),
                    context=WSAgentContext(
                        qdrant_column_repo=qdrant_column_repo,
                        qdrant_metric_repo=qdrant_metric_repo,
                        es_repo=es_repo,
                        meta_repo=meta_repo,
                        dw_repo=dw_repo,
                    ),
                    stream_mode="custom",
                    config={"recursion_limit": 20},
                ):
                    print(chunk)
        finally:
            await qdrant_client.close()
            await es_client.close()
            await meta_mysql_client.close()
            await dw_mysql_client.close()

    asyncio.run(main())
