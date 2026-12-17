from langchain_openai import ChatOpenAI
from pydantic import SecretStr
from conf.config import config

llm = ChatOpenAI(
    base_url=config.llm.base_url,
    api_key=SecretStr(config.llm.api_key),
    model=config.llm.model_name,
)
