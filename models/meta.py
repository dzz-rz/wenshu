# 元数据库的orm
from sqlalchemy import JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from models import Base

#  商品登记本，不记具体商品，只记哪里有哪些东西，分类！


class TableInfoMySQL(Base):
    """表信息，所有表的描述、名称、类型、编号"""

    __tablename__ = "table_info"
    id: Mapped[str] = mapped_column(String(64), primary_key=True, comment="表编号")
    name: Mapped[str | None] = mapped_column(String(128), comment="表名称")
    role: Mapped[str | None] = mapped_column(
        String(32), comment="表类型(fact/dim),fact：事实表；dim：维度表"
    )
    description: Mapped[str | None] = mapped_column(Text, comment="表描述")


class ColumnInfoMySQL(Base):
    """列信息，所有表中的列的描述、类型、编号、所属表编号等"""

    __tablename__ = "column_info"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, comment="列编号")
    name: Mapped[str | None] = mapped_column(String(128), comment="列名称")
    type: Mapped[str | None] = mapped_column(String(64), comment="数据类型")
    role: Mapped[str | None] = mapped_column(
        String(32), comment="列类型(primary_key,foreign_key,measure,dimension)"
    )
    examples: Mapped[dict | list | None] = mapped_column(JSON, comment="数据示例")
    description: Mapped[str | None] = mapped_column(Text, comment="列描述")
    alias: Mapped[dict | list | None] = mapped_column(JSON, comment="列别名")
    table_id: Mapped[str | None] = mapped_column(String(64), comment="所属表编号")


class MetricInfoMySQL(Base):
    """指标信息，把业务上定义的指标（比如客单价）这种的计算口径、来源字段等元数据持久化下来，
    供向量索引向量化
    比如我想知道薯片归哪类，只需要翻开这个看那一页就行，只负责读本子，什么都不干
    """

    __tablename__ = "metric_info"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, comment="指标编码")
    name: Mapped[str | None] = mapped_column(String(128), comment="指标名称")
    description: Mapped[str | None] = mapped_column(Text, comment="指标描述")
    relevant_columns: Mapped[dict | list | None] = mapped_column(
        JSON, comment="关联字段"
    )
    alias: Mapped[dict | list | None] = mapped_column(JSON, comment="指标别名")


class ColumnMetricMySQL(Base):
    """中间表"""

    __tablename__ = "column_metric"

    column_id: Mapped[str] = mapped_column(
        String(64), primary_key=True, comment="列编号"
    )
    metric_id: Mapped[str] = mapped_column(
        String(64), primary_key=True, comment="指标编号"
    )
