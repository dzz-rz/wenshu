from typing import Any

from agent.schema import (
    StepSchema,
    WSAgentCandidateListTableState,
    WSAgentContext,
    WSAgentState,
)
from langgraph.runtime import Runtime
from core.log import logger
from dtos.meta import ColumnInfo, MetricInfo, ValueInfo


async def merge_infos(state: WSAgentState, runtime: Runtime[WSAgentContext]):
    """把检索出来的信息进行处理的节点
    把获取到的列信息、指标信息和es值信息 汇总到一起，形成一张候选要素总表

    以指标为锚点，把列和es值挂到 指标上，
    """
    writer = runtime.stream_writer
    writer(StepSchema(node="merge_infos", status="running"))

    qdrant_column_recalled: list[ColumnInfo] = state.qdrant_column_recalled or []
    qdrant_metric_recalled: list[MetricInfo] = state.qdrant_metric_recalled or []
    es_value_recalled: list[ValueInfo] = state.es_value_recalled or []
    meta_repo = runtime.context.meta_repo
    # logger.info(f"列信息{qdrant_column_recalled}")
    # logger.info(f"指标信息{qdrant_metric_recalled}")
    # logger.info(f"es值信息{es_value_recalled}")

    try:
        columns_mapping: dict[str, ColumnInfo] = {
            column.id: column for column in qdrant_column_recalled
        }
        # 1.判断召回的指标信息的关联列是否在召回的列信息中,不在就合并在一起
        for metric_recalled in qdrant_metric_recalled:
            relevant_column_ids = metric_recalled.relevant_columns
            for _id in relevant_column_ids:
                if _id not in columns_mapping:
                    # 如果id不在召回的列信息中，就把该id获取对应的列信息合并到dict中
                    column_info = await meta_repo.get_column_info_by_id(_id)
                    if column_info:
                        columns_mapping[_id] = column_info
        # 2.判断召回的es值的列id是否在召回列信息中，不在就追加(根据列id判断)
        for es_value in es_value_recalled:
            _id = es_value.column_id
            # 2.1 先判断是否在dict中已存在
            if _id not in columns_mapping:
                # 不在，就提取添加
                column_info = await meta_repo.get_column_info_by_id(es_value.column_id)
                if column_info is not None:
                    columns_mapping[_id] = column_info
                else:
                    continue

            # 提取出来
            column_info = columns_mapping[_id]
            # 2.2 判断召回出来的es值，是否在列信息的examples中，不在就追加
            if es_value.value not in column_info.examples:
                column_info.examples.append(es_value.value)

        # 3.将列字段放到对应的表下，这样大模型就知道哪个表都有哪个字段
        table_columns_mapping: dict[str, list[ColumnInfo]] = {}  # {表名，[列信息]}
        for column in columns_mapping.values():
            _id = column.table_id
            if _id not in table_columns_mapping:
                # 表名不存在，就进行添加
                table_columns_mapping[_id] = [column]
            else:
                # 表名已存在
                table_columns_mapping[_id].append(column)

        # 4.补充每个表的主键外键，让大模型看的更明白
        for table_id in table_columns_mapping.keys():
            # 已经存在的字段的id，从表id拿到对应的列信息下的所有列的id
            column_ids = [
                column_info.id for column_info in table_columns_mapping[table_id]
            ]
            # 4.2. 获取是主外键
            column_infos = await meta_repo.get_table_pfks_by_id(table_id)
            # logger.info(column_infos)
            for column_info in column_infos:
                # 判断获取到的信息是否在已经存在的里面
                if column_info.id not in column_ids:
                    # 不在的话,就要把列添加到对应的里面
                    table_columns_mapping[table_id].append(column_info)

        # table_columns_mapping 已经拿到了表和表的描述了
        # logger.info(table_columns_mapping)
        # 5.把数据格式化为state需要的格式
        final_list: list[WSAgentCandidateListTableState] = []
        for table_id, column_infos in table_columns_mapping.items():
            table_info = await meta_repo.get_table_info_by_id(table_id)
            if table_info:
                final_list.append(
                    WSAgentCandidateListTableState(
                        id=table_id,
                        name=table_info.name,
                        role=table_info.role,
                        description=table_info.description,
                        columns=column_infos,
                    )
                )
        # logger.info(f"总{final_list}")
        # logger.info(
        #     [{info.id: [column.name for column in info.columns]} for info in final_list]
        # )
        # logger.info(f"指标信息{qdrant_metric_recalled}")
        writer(StepSchema(node="merge_infos", status="success"))
        return {"should_continue": True, "candidate_table_list": final_list}
    # 表数据
    except Exception as e:
        writer(StepSchema(node="merge_infos", status="failed", error=str(e)))
        return {"should_continue": False, "error": str(e)}
