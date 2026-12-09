# 元数据


from typing import Any, Literal

from pydantic import BaseModel, ConfigDict

# 按用途定形状
# 1.最后给谁用
# 2.下家要拿它干嘛
# 3.干那件事情需要哪些字段


class ColumnInfo(BaseModel):
    """列信息，所有表中的列的描述、类型、编号、所属表编号等要向量化，要被检索"""

    id: str
    name: str
    description: str
    alias: list[str]
    role: Literal["primary_key", "foreign_key", "dimension", "measure"]
    type: str  # 列的类型 , 得去业务数据拿
    examples: list[Any]  # 示例值，帮大模型理解这列存什么、也喂 ES, 比如 性别['男','女']
    table_id: str  # 是哪个表下的
    model_config = ConfigDict(from_attributes=True)


class MetricInfo(BaseModel):
    """指标信息"""

    id: str
    name: str
    description: str
    relevant_columns: list[str]
    alias: list[str]
    model_config = ConfigDict(from_attributes=True)


class ColumnMetric(BaseModel):
    column_id: str
    metric_id: str
    model_config = ConfigDict(from_attributes=True)


class TableInfo(BaseModel):
    id: str
    name: str
    role: Literal["dim", "fact"]
    description: str
    model_config = ConfigDict(from_attributes=True)


class ValueInfo(BaseModel):
    """专门给es全文检索的，"""

    id: str
    value: str
    column_id: str
    model_config = ConfigDict(from_attributes=True)
