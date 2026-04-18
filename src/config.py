import os
from dotenv import load_dotenv
from loguru import logger
import sys

load_dotenv()

logger.add(sys.stderr, level=os.getenv("LOG_LEVEL", "INFO"))

CONFIG = {
    "mongodb": {
        "host": os.getenv("MONGO_HOST", "localhost"),
        "port": int(os.getenv("MONGO_PORT", 27017)),
        "database": os.getenv("MONGO_DATABASE", "ecommerce"),
        "username": os.getenv("MONGO_USERNAME", ""),
        "password": os.getenv("MONGO_PASSWORD", "")
    },
    "api": {
        "base_url": os.getenv("API_BASE_URL", "https://api.example.com"),
        "api_key": os.getenv("API_KEY", ""),
        "timeout": int(os.getenv("API_TIMEOUT", 30))
    },
    "pipeline": {
        "batch_size": int(os.getenv("BATCH_SIZE", 1000)),
        "validation_strict": os.getenv("VALIDATION_STRICT", "true").lower() == "true",
        "log_level": os.getenv("LOG_LEVEL", "INFO")
    }
}