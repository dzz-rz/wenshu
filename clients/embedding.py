from langchain_openai import OpenAIEmbeddings
from pydantic import SecretStr

from conf.config import Config, Embedding, config


class EmbeddingClient:

    def __init__(self, config: Config) -> None:
        embedding_config = config.embedding
        self.embedding_config = embedding_config
        if self.embedding_config.enable:
            self.embedding_url = (
                f"http://{embedding_config.host}:{embedding_config.port}"
            )
            self.client = OpenAIEmbeddings(
                base_url=self.embedding_url, api_key=SecretStr("..."), model="..."
            )
        else:
            embedding_fallback_config = config.embedding_llm
            self.client = OpenAIEmbeddings(  # 把文本转为向量
                base_url=embedding_fallback_config.base_url,
                model=embedding_fallback_config.model_name,
                api_key=SecretStr(embedding_fallback_config.api_key),
                tiktoken_enabled=False,  # 默认true，使用openai官方的库进行分词，如果用别的库的话，就把这个关闭
                check_embedding_ctx_length=False,  # 发给api前先用tiktoken转为token，设为false：跳过token步骤直接把原始文本给api
            )


embedding_client = EmbeddingClient(config)
