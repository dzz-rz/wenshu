# 写一个脚本，把业务数据库的内容经过一系列操作放到元数据库中

import json
from typing import Any
from uuid import uuid4
import uuid


from dtos.meta import ColumnInfo, ColumnMetric, MetricInfo, TableInfo, ValueInfo
from repo.es import EsRepo
from repo.mysql import DBDWRepo, DBMetaRepo
from repo.qdrant import ColumnQdrantRepo, MetricQdrantRepo
from schema.meta_schema import MetaSchema
from clients.mysql import dw_mysql_client, meta_mysql_client
from clients.embedding import embedding_client
from dtos.qdrant import ColumnQdrantInfo, MetricQdrantInfo
from clients.qdrant import qdrant_client
from clients.es import es_client

fp = open("conf/meta_config.json", "r", encoding="utf-8")
meta_json = json.load(fp)
# meta = MetaSchema.model_validate(meta_json) #pydanticV2版本才有的，我现在用的是1xxx
meta_data = MetaSchema(**meta_json)
fp.close()


async def dw_to_meta():
    # 读json拿取对应的内容字段

    # print(meta_data.tables)
    # 元数据的内容要拼接
    # 对数据库操作，开启事务
    async with (
        dw_mysql_client.session() as dw_session,
        meta_mysql_client.session() as meta_session,
    ):
        dw_repo = DBDWRepo(dw_session)
        meta_repo = DBMetaRepo(meta_session)

        async with meta_session.begin():
            # 把元数据库的所有表都删除
            await meta_repo.clear_all()

            # 给元数据库添加对应的表和列 , 传的是 dto的类型
            table_infos: list[TableInfo] = []
            column_infos: list[ColumnInfo] = []
            for table in meta_data.tables:
                # 先生成table
                table_info = TableInfo(
                    id=table.name,
                    name=table.name,
                    role=table.role,
                    description=table.description,
                )
                table_infos.append(table_info)

                column_types: dict[str, str] = await dw_repo.get_column_types(
                    table.name
                )
                column_examples: dict[str, list[Any]] = (
                    await dw_repo.get_column_examples(
                        table.name, [column.name for column in table.columns]
                    )
                )
                for column in table.columns:
                    examples = list(set(column_examples[column.name]))
                    # 按照table里面的columns的顺序生成对应的column_info
                    column_info = ColumnInfo(
                        id=f"{table_info.id}.{column.name}",
                        name=column.name,
                        role=column.role,
                        description=column.description,
                        alias=column.alias,
                        type=column_types[column.name],
                        examples=examples,
                        table_id=table_info.id,
                    )

                    column_infos.append(column_info)
            await meta_repo.add_column_infos(column_infos)

            await meta_repo.add_table_infos(table_infos)

            # 把指标信息同步到数据库中
            metric_infos: list[MetricInfo] = []

            for metric in meta_data.metrics:
                metric_info = MetricInfo(
                    id=metric.name,
                    name=metric.name,
                    description=metric.description,
                    alias=metric.alias,
                    relevant_columns=metric.relevant_columns,
                )

                metric_infos.append(metric_info)
                metric_columns: list[ColumnMetric] = []
                for relevant_column in metric.relevant_columns:
                    metric_columns.append(
                        ColumnMetric(column_id=relevant_column, metric_id=metric.name)
                    )
                await meta_repo.add_metric_columns(metric_columns)
            await meta_repo.add_metric_infos(metric_infos)
            return column_infos, metric_infos


# 给每一个column_info里面需要进行向量索引的生成一组向量
async def column_to_vector(column_infos: list[ColumnInfo]):
    column_list: list[ColumnQdrantInfo] = []
    for column_info in column_infos:
        # name\desc\alias 可以进行向量索引
        text = [column_info.name, column_info.description] + column_info.alias
        embeddings_list = await embedding_client.client.aembed_documents(text)
        for embedding in embeddings_list:
            # 组装
            column_list.append(
                ColumnQdrantInfo(
                    id=str(uuid4()), embeddings=embedding, payload=column_info
                )
            )

        # 拿到向量数据了，调用向量的repo方法

    column_repo = ColumnQdrantRepo(qdrant_client.client)
    await column_repo.clear_all()
    await column_repo.ensure_collection()
    await column_repo.upsert(column_list)


# 给每一个metric_info里面需要进行向量索引的生成一组向量
async def metric_to_vector(metric_infos: list[MetricInfo]):
    metric_list: list[MetricQdrantInfo] = []
    for metric_info in metric_infos:
        # 要检索的拿出来
        text = [metric_info.name, metric_info.description] + metric_info.alias
        embeddings_list = await embedding_client.client.aembed_documents(text)
        for embeddings in embeddings_list:
            metric_list.append(
                MetricQdrantInfo(
                    id=str(uuid4()), embeddings=embeddings, payload=metric_info
                )
            )
    metric_repo = MetricQdrantRepo(qdrant_client.client)
    await metric_repo.clear_all()
    await metric_repo.ensure_collection()
    await metric_repo.upsert(metric_list)


# 把 sync为true的内容添加到es中
async def sync_to_es(column_infos: list[ColumnInfo]):
    es_repo = EsRepo(es_client.client)
    await es_repo.clear_all()
    await es_repo.ensure_index()

    # 拿到sync为true的内容
    es_value_lists: list[ValueInfo] = []
    async with dw_mysql_client.session() as session:
        dw_repo = DBDWRepo(session)
        index: int = 0

        for table in meta_data.tables:
            for column in table.columns:
                # column_id ：因为是按顺序生成的column_info，所以这里也可以按顺序获取到
                column_info = column_infos[index]
                if column.sync:  # sync是true的，就要拿到对应的value，组装成 ValueInfo
                    values_dict: dict[str, list[str]] = (
                        await dw_repo.get_column_examples(
                            table_name=table.name,
                            column_names=[column.name],
                            limit=100000,
                        )
                    )
                    values: list = values_dict[column.name]
                    # es要的是 每一个id对应一个value
                    the_value_infos = [
                        ValueInfo(
                            id=str(uuid4()), value=value, column_id=column_info.id
                        )
                        for value in values
                    ]
                    es_value_lists.extend(the_value_infos)
                index += 1

    await es_repo.upsert_documents(es_value_lists)


if __name__ == "__main__":
    import asyncio

    async def main():

        try:
            column_infos, metric_infos = await dw_to_meta()
            await column_to_vector(column_infos)
            await metric_to_vector(metric_infos)
            await sync_to_es(column_infos)
        finally:
            await es_client.close()
            await dw_mysql_client.close()
            await meta_mysql_client.close()
            await qdrant_client.close()

    asyncio.run(main())
