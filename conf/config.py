from pathlib import Path

from dotenv import load_dotenv
from omegaconf import OmegaConf
from pydantic import BaseModel, ConfigDict, computed_field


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
    port: int
    user: str
    password: str
    database: str

    @computed_field
    @property
    def url(self) -> str:
        return f"mysql+asyncmy://{self.user}:{self.password}@{self.host}:{self.port}/{self.database}?charset=utf8mb4"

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


class Embedding_LLM(LLM):
    pass


class Embedding(BaseModel):
    host: str
    port: int
    enable: bool


class Config(BaseModel):
    logging: Log
    qdrant: Qdrant
    es: Es
    llm: LLM
    embedding: Embedding
    embedding_llm: Embedding_LLM
    db_meta: DBConfig  # 元数据库
    db_dw: DBConfig  # 业务数据库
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
