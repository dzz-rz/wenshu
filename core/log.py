import sys
from pathlib import Path

from loguru import logger

from conf.config import config

log_format = (
    "<green>{time:YYYY-MM-DD HH:mm:ss.SSS}</green> | "
    "<level>{level: <8}</level> | "
    "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - "
    "<level>{message}</level>"
)

logger.remove()
if config.log.console.enable:
    logger.add(sink=sys.stdout, level=config.log.console.level, format=log_format)
if config.log.file.enable:
    path = Path(config.log.file.path)
    path.mkdir(parents=True, exist_ok=True)
    logger.add(
        sink=path / "app.log",
        level=config.log.file.level,
        format=log_format,
        rotation=config.log.file.rotation,
        retention=config.log.file.retention,
        encoding="utf-8",
    )
