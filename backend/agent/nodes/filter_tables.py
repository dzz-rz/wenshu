from typing import cast

from agent.chain import ainvoke_json
from agent.schema import StepSchema, WSAgentContext, WSAgentState
from langgraph.runtime import Runtime
from core.log import logger


async def filter_tables(state: WSAgentState, runtime: Runtime[WSAgentContext]):
    """把合并后的信息通过大模型进行过滤出满足条件的列信息的节点"""
    writer = runtime.stream_writer
    writer(StepSchema(node="filter_tables", status="running"))
    query = cast(str, state.messages[-1].content)
    table_infos = state.candidate_table_list or []
    # logger.info(f"过滤之前：")
    # logger.info(
    #     [
    #         {table_info.name: [column.name for column in table_info.columns]}
    #         for table_info in table_infos
    #     ]
    # )
    try:
        #     # 1.通过大模型，让大模型拿到满足条件的字段
        res_ainvoke: dict[str, list[str]] = await ainvoke_json(
            "filter_correct_columns", query, table_infos=table_infos
        )
        # logger.info(res_ainvoke)
        # {'table_order': ['order_amount', 'region_id'],
        # 'table_region': ['province', 'region_id']}
        for table_info in table_infos[:]:
            if table_info.name not in res_ainvoke:
                # 不在大模型筛选出来的字段后，直接删除该表
                table_infos.remove(table_info)
                continue
            # 表在，就判断列在不在
            for column_info in table_info.columns[:]:
                if column_info.name not in res_ainvoke[table_info.name]:
                    table_info.columns.remove(column_info)

        # logger.info(f"过滤之后：")
        # logger.info(
        #     [
        #         {table_info.name: [column.name for column in table_info.columns]}
        #         for table_info in table_infos
        #     ]
        # )
        writer(StepSchema(node="filter_tables", status="success"))
        return {"should_continue": True, "table_infos": table_infos}
    except Exception as e:
        writer(StepSchema(node="filter_tables", status="failed", error=str(e)))
        return {"should_continue": False, "error": str(e)}
