from qdrant_client import AsyncQdrantClient, models

from conf.config import Qdrant, config


class QDrantClient:
    def __init__(self, qdrant_config: Qdrant) -> None:
        self.qdrant_config = qdrant_config
        self.qdrant_url = f"http://{self.qdrant_config.host}:{self.qdrant_config.port}"
        self.client = AsyncQdrantClient(url=self.qdrant_url)

    async def ensure_collection(self, collection_name: str):
        if not await self.client.collection_exists(collection_name):
            # 没有就创建
            await self.client.create_collection(
                collection_name=collection_name,
                vectors_config=models.VectorParams(
                    size=self.qdrant_config.embedding_size,
                    distance=models.Distance.COSINE,
                ),
            )

    async def close(self):
        await self.client.close()


qdrant_client = QDrantClient(config.qdrant)
