# 写一个脚本，把业务数据库的内容经过一系列操作放到元数据库中

import json
from typing import Any

from dtos.meta import ColumnInfo, ColumnMetric, MetricInfo, TableInfo
from repo.mysql import DBDWRepo, DBMetaRepo
from schema.meta_schema import MetaSchema
from clients.mysql import dw_mysql_client, meta_mysql_client


async def dw_to_meta():
    # 读json拿取对应的内容字段
    fp = open("conf/meta_config.json", "r", encoding="utf-8")
    meta_json = json.load(fp)
    # meta = MetaSchema.model_validate(meta_json) #python2版本才有的，我现在用的是1xxx
    meta_data = MetaSchema(**meta_json)
    fp.close()
    print(meta_data.tables)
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
            for table in meta_data.tables:
                table_info = TableInfo(
                    id=table.name,
                    name=table.name,
                    role=table.role,
                    description=table.description,
                )
                table_infos.append(table_info)
                column_infos: list[ColumnInfo] = []
                column_types: dict[str, str] = await dw_repo.get_column_types(
                    table.name
                )
                column_examples: dict[str, list[Any]] = (
                    await dw_repo.get_column_examples(
                        table.name, [column.name for column in table.columns]
                    )
                )
                for column in table.columns:
                    column_infos.append(
                        ColumnInfo(
                            id=f"{table_info.id}.{column.name}",
                            name=column.name,
                            role=column.role,
                            description=column.description,
                            alias=column.alias,
                            type=column_types[column.name],
                            examples=column_examples[column.name],
                            table_id=table_info.id,
                        )
                    )
                await meta_repo.add_column_infos(column_infos)

            await meta_repo.add_table_infos(table_infos)

            # 把指标信息同步到数据库中
            metric_infos: list[MetricInfo] = []

            for metric in meta_data.metrics:
                metric_infos.append(
                    MetricInfo(
                        id=metric.name,
                        name=metric.name,
                        description=metric.description,
                        alias=metric.alias,
                        relevant_columns=metric.relevant_columns,
                    )
                )
                metric_columns: list[ColumnMetric] = []
                for relevant_column in metric.relevant_columns:
                    metric_columns.append(
                        ColumnMetric(column_id=relevant_column, metric_id=metric.name)
                    )
                await meta_repo.add_metric_columns(metric_columns)
            await meta_repo.add_metric_infos(metric_infos)


if __name__ == "__main__":
    import asyncio

    async def main():
        await dw_to_meta()

    asyncio.run(main())
