from pathlib import Path
from loguru import logger

Path("logs").mkdir(exist_ok=True)

logger.add(
    "logs/ink_trader.log",
    rotation="5 MB",
    retention="10 days",
    level="INFO",
)

app_logger = logger