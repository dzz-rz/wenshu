# 要把业务数据库的描述存到元数据库中，在这里操作

from typing import Any

from sqlalchemy import and_, delete, select, text
from sqlalchemy.ext.asyncio import AsyncSession
from dtos.meta import ColumnInfo, MetricInfo, TableInfo, ColumnMetric
from models.meta import (
    ColumnMetricMySQL,
    MetricInfoMySQL,
    ColumnInfoMySQL,
    TableInfoMySQL,
)
from clients.mysql import dw_mysql_client
from core.log import logger


class DBMetaRepo:

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def clear_all(self):
        """删除元数据库的所有表,orm
        按顺序删除，先把中间表删除
        """
        await self.session.execute(delete(ColumnMetricMySQL))
        await self.session.execute(delete(MetricInfoMySQL))
        await self.session.execute(delete(ColumnInfoMySQL))
        await self.session.execute(delete(TableInfoMySQL))

    async def add_column_infos(self, column_infos: list[ColumnInfo]):
        """给元数据库的表添加对应的数据，数据就是dto来的，转为orm入库
        这里用了 ** 是因为dto的字段和orm的字段一一对应上了
        """
        self.session.add_all(
            [
                ColumnInfoMySQL(**column_info.model_dump())
                for column_info in column_infos
            ]
        )

    async def add_table_infos(self, table_infos: list[TableInfo]):
        self.session.add_all(
            [TableInfoMySQL(**table_info.model_dump()) for table_info in table_infos]
        )

    async def add_metric_infos(self, metric_infos: list[MetricInfo]):
        self.session.add_all(
            [
                MetricInfoMySQL(**metric_info.model_dump())
                for metric_info in metric_infos
            ]
        )

    async def add_metric_columns(self, metric_columns: list[ColumnMetric]):
        self.session.add_all(
            [
                ColumnMetricMySQL(**metric_column.model_dump())
                for metric_column in metric_columns
            ]
        )

    async def get_table_info_by_id(self, table_id: str) -> TableInfo | None:
        """通过table的id获取元数据库中对应的表信息"""
        stmt = select(TableInfoMySQL).where(TableInfoMySQL.id == table_id)
        table_info_mysql = await self.session.scalar(stmt)
        if table_info_mysql:
            return TableInfo.model_validate(table_info_mysql)
        return None

    async def get_table_pfks_by_id(self, table_id: str) -> list[ColumnInfo]:
        """通过table的id获取满足表的列的对应的主外键都是什么"""
        stmt = select(ColumnInfoMySQL).where(
            and_(
                ColumnInfoMySQL.table_id == table_id,
                ColumnInfoMySQL.role.in_(["primary_key", "foreign_key"]),
            )
        )
        column_info_mysqls = await self.session.scalars(stmt)
        return [
            ColumnInfo.model_validate(column_info_mysql)
            for column_info_mysql in column_info_mysqls
        ]

    async def get_column_info_by_id(self, column_id: str) -> ColumnInfo | None:
        """通过column_id 获取对应的column信息"""
        stmt = select(ColumnInfoMySQL).where(ColumnInfoMySQL.id == column_id)
        column_info_mysql = await self.session.scalar(stmt)
        if column_info_mysql:
            return ColumnInfo.model_validate(column_info_mysql)
        return None


class DBDWRepo:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_column_types(self, table_name: str):
        """获取某个表格下的所有列的类型，因为元数据库中要用到这个type"""
        sql = f"show columns from {table_name}"
        result = await self.session.execute(text(sql))
        rows = result.fetchall()
        column_types = {row[0]: row[1] for row in rows}
        return column_types

    async def get_column_examples(
        self, table_name: str, column_names: list[str], limit: int = 10, offset: int = 0
    ):
        """获取哪个表格下的哪些列的例子，元数据库要用到"""
        sql = f"select {','.join(column_names)} from {table_name} limit {limit} offset {offset}"
        result = await self.session.execute(text(sql))
        rows = result.fetchall()
        # 列名称：[列类型]
        column_examples: dict[str, list[Any]] = {}
        for index, column_name in enumerate(column_names):
            column_examples[column_name] = [row[index] for row in rows]

        return column_examples

    async def get_db_info(self):
        """获取业务数据库的额外信息"""
        # 1. 版本号
        version = await self.session.execute(text("select version()"))
        # 2. 编码方式
        charset = await self.session.scalar(
            text(
                "SELECT DEFAULT_CHARACTER_SET_NAME FROM INFORMATION_SCHEMA.SCHEMATA WHERE SCHEMA_NAME = DATABASE()"
            )
        )
        # 3. 用的是 mysql还是postgresql等的数据库名称
        dialect = self.session.get_bind().dialect.name
        return {"version": version, "charset": charset, "dialect": dialect}

    async def validate_sql(self, sql: str):
        """校验sql"""
        await self.session.execute(text(f"explain {sql}"))

    async def execute_sql(self, sql: str):
        """执行sql语句"""
        res = await self.session.execute(text(sql))
        # logger.info(res.fetchall())
        rows = res.mappings().fetchall()
        return [dict(r) for r in rows]


if __name__ == "__main__":

    async def main():
        async with dw_mysql_client.session() as session:
            dw = DBDWRepo(session)
            result = await dw.get_column_examples(
                "table_customer", ["customer_name", "gender"]
            )
            print(result)

    import asyncio

    asyncio.run(main())
