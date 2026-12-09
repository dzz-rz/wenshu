# 数据库
from conf.config import DBConfig, config
from sqlalchemy.ext.asyncio import create_async_engine, AsyncEngine, async_sessionmaker


class MySQLClient:

    def __init__(self, db_config: DBConfig) -> None:
        self.db_config = db_config
        self.db_uri = f"mysql+asyncmy://{self.db_config.user}:{self.db_config.password}@{self.db_config.host}:{self.db_config.port}/{self.db_config.database}?charset=utf8mb4"
        self.engine: AsyncEngine = create_async_engine(
            self.db_uri,
            # 将输出所有执行SQL的日志（默认是关闭的）
            echo=True,
            # 连接池大小（默认是5个）
            pool_size=5,
            # 允许连接池最大的连接数（默认是10个）
            max_overflow=20,
            # 获得连接超时时间（默认是30s）
            pool_timeout=10,
            # 连接回收时间（默认是-1，代表永不回收）
            pool_recycle=300,
            # 连接前是否预检查（默认为False）
            pool_pre_ping=True,
        )
        self._AsyncSessionFactory = async_sessionmaker(
            bind=self.engine, autoflush=True, expire_on_commit=False
        )

    def session(self):
        return self._AsyncSessionFactory()

    async def close(self):
        await self.engine.dispose()


meta_mysql_client = MySQLClient(config.db_meta)
dw_mysql_client = MySQLClient(config.db_dw)
