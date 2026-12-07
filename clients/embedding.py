from conf.config import Embedding


class EmbeddingClient:

    def __init__(self, embedding_config: Embedding) -> None:
        self.embedding_config = embedding_config
        self.embedding_url = f"http://{embedding_config.host}:{embedding_config.port}"
