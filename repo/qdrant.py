# 向量数据库的repo
# 向量搜索的 就是列信息和指标信息
# 都是进行 向量库新增的
from abc import ABC
from typing import Sequence

from qdrant_client import AsyncQdrantClient
from qdrant_client.models import Distance, PointStruct, VectorParams

from dtos.qdrant import BaseQdrantInfo, ColumnQdrantInfo, MetricQdrantInfo


class BaseQdrantRepo(ABC):
    """ABC 抽象类，不会被实例化"""

    collection_name: str

    def __init__(self, client: AsyncQdrantClient) -> None:
        self.client = client

    async def clear_all(self):
        """删除向量库"""
        if await self.client.collection_exists(collection_name=self.collection_name):
            await self.client.delete_collection(collection_name=self.collection_name)

    async def ensure_collection(self):
        if not await self.client.collection_exists(
            collection_name=self.collection_name
        ):
            await self.client.create_collection(
                self.collection_name,
                vectors_config=VectorParams(size=1024, distance=Distance.COSINE),
            )

    async def upsert(self, qdrant_points: Sequence[BaseQdrantInfo]):
        """给向量库中插入内容
        Sequence有序的排列的，这个upsert中要求传的这个格式

        很多内容，批量传递，一次性传递太多会卡住
        """
        batch_size: int = 20
        for index in range(0, len(qdrant_points), batch_size):
            """(start,end,step)"""
            batch_infos = qdrant_points[index : index + batch_size]
            points = [
                PointStruct(
                    id=point.id,
                    vector=point.embeddings,
                    payload=point.payload.model_dump(),
                )
                for point in batch_infos
            ]
            await self.client.upsert(
                collection_name=self.collection_name, points=points
            )


class ColumnQdrantRepo(BaseQdrantRepo):
    """列信息的向量"""

    collection_name = "column_info"

    async def upsert(self, qdrant_points: Sequence[ColumnQdrantInfo]):
        await super().upsert(qdrant_points)


class MetricQdrantRepo(BaseQdrantRepo):
    """指标信息的向量"""

    collection_name = "metric_info"

    async def upsert(self, qdrant_points: Sequence[MetricQdrantInfo]):
        await super().upsert(qdrant_points)
