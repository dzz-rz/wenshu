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
if config.logging.console.enable:
    logger.add(sink=sys.stdout, level=config.logging.console.level, format=log_format)
if config.logging.file.enable:
    path = Path(config.logging.file.path)
    path.mkdir(parents=True, exist_ok=True)
    logger.add(
        sink=path / "app.log",
        level=config.logging.file.level,
        format=log_format,
        rotation=config.logging.file.rotation,
        retention=config.logging.file.retention,
        encoding="utf-8",
    )
