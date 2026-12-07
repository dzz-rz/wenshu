from elasticsearch import AsyncElasticsearch

from conf.config import Es, config


class ESClient:
    def __init__(self, es_config: Es) -> None:
        self.es_config = es_config
        self.es_url = f"http://{self.es_config.host}:{self.es_config.port}"
        self.client = AsyncElasticsearch(self.es_url)

    async def close(self):
        await self.client.close()


es_client = ESClient(config.es)
