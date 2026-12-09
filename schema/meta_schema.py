# 把 conf中的meta_config.json 类型 的schema ，长啥样由表决定，和数据库绑死

# 货架
from typing import Literal

from pydantic import BaseModel, ConfigDict


class ColumnSchema(BaseModel):
    """列信息，所有表中的列的描述、类型、编号、所属表编号等"""

    name: str  # 名称
    role: Literal["primary_key", "dimension", "foreign_key", "measure"]  # 角色
    description: str  # 描述
    alias: list[str]  # 别名
    sync: bool  # 是否可全文索引
    model_config = ConfigDict(from_attributes=True)


class TableSchema(BaseModel):
    name: str
    role: Literal["dim", "fact"]
    description: str
    columns: list[ColumnSchema]
    model_config = ConfigDict(from_attributes=True)


class MetricSchema(BaseModel):
    name: str
    description: str
    relevant_columns: list[str]  # 涉及的字段
    alias: list[str]
    model_config = ConfigDict(from_attributes=True)


class MetaSchema(BaseModel):
    """元数据结构"""

    tables: list[TableSchema]
    metrics: list[MetricSchema]
    model_config = ConfigDict(from_attributes=True)
