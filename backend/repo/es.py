# 对es进行封装类,对业务数据库中sync为true的进行检索


from elasticsearch import AsyncElasticsearch
from core.log import logger

from dtos.meta import ValueInfo


class EsRepo:
    index_name = "value_info"
    index_mapping = {
        "properties": {
            # type是keyword的话，不会分词
            "id": {"type": "keyword"},
            "value": {"type": "text", "analyzer": "ik_max_word"},
            "column_id": {"type": "keyword"},
        }
    }

    def __init__(self, es_client: AsyncElasticsearch) -> None:
        self.client = es_client

    async def clear_all(self):
        """删除es中所有内容"""
        if await self.client.indices.exists(index=self.index_name):
            await self.client.indices.delete(index=self.index_name)

    async def ensure_index(self):
        if not (await self.client.indices.exists(index=self.index_name)):
            await self.client.indices.create(
                index=self.index_name, mappings=self.index_mapping
            )

    async def upsert_documents(self, value_infos: list[ValueInfo]):
        # 添加
        batch_size: int = 20
        for index in range(0, len(value_infos), batch_size):
            batch_infos = value_infos[index : batch_size + index]
            # 批量添加
            operations = []
            for info in batch_infos:
                # index:每个顶层的key只能是下面几个 ： index（存在就覆盖）、create、delete、update
                operations.append(
                    {"index": {"_index": self.index_name, "_id": info.id}}
                )
                operations.append(info.model_dump())
            await self.client.bulk(operations=operations)

    async def search(
        self, keyword: str, limit: int = 5, min_score: float = 0.6
    ) -> list[ValueInfo]:
        res = await self.client.search(
            index=self.index_name,
            query={"match": {"value": keyword}},
            size=limit,
            min_score=min_score,
        )
        return [ValueInfo.model_validate(r["_source"]) for r in res["hits"]["hits"]]
