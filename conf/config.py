from pathlib import Path

import aiofiles
import aiohttp
from dotenv import load_dotenv
from omegaconf import OmegaConf
from pydantic import BaseModel, ConfigDict


class File(BaseModel):
    enable: bool
    level: str
    path: str
    rotation: str
    retention: str
    model_config = ConfigDict(from_attributes=True)


class Console(BaseModel):
    enable: bool
    level: str
    model_config = ConfigDict(from_attributes=True)


class Log(BaseModel):
    file: File
    console: Console
    model_config = ConfigDict(from_attributes=True)


class DBConfig(BaseModel):
    host: str
    port: str
    user: str
    password: str
    database: str
    model_config = ConfigDict(from_attributes=True)


class Qdrant(BaseModel):
    host: str
    port: int
    embedding_size: int
    model_config = ConfigDict(from_attributes=True)


class Es(BaseModel):
    host: str
    port: int
    index_name: str
    model_config = ConfigDict(from_attributes=True)


class LLM(BaseModel):
    model_name: str
    api_key: str
    base_url: str
    model_config = ConfigDict(from_attributes=True)


# class Embedding(LLM):
#     pass


class Config(BaseModel):
    log: Log
    qdrant: Qdrant
    es: Es
    llm: LLM
    db_meta: DBConfig
    # embedding: Embedding
    model_config = ConfigDict(from_attributes=True)


BASE_DIR = Path(__file__).resolve().parent.parent
ENV_PATH = BASE_DIR / "docker" / ".env"
YAML_PATH = BASE_DIR / "conf" / "app_config.yaml"
load_dotenv(dotenv_path=ENV_PATH)


def load_config_async():
    with open(YAML_PATH, "r", encoding="utf-8") as f:
        yaml_content = f.read()

    # 创建OmegaConf对象，OmegaConf 自动解析 ${oc.env:...} 占位符
    cfg = OmegaConf.create(yaml_content)
    # 强制解析所有的 ${} 插值
    OmegaConf.resolve(cfg)
    # resolve=True 在转换时把所有插值展开成实际值
    val: Config = Config.model_validate(OmegaConf.to_container(cfg, resolve=True))
    return val


config = load_config_async()
