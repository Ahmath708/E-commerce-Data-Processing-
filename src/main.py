import os
import sys
from loguru import logger
import time
from datetime import datetime

os.chdir(os.path.dirname(os.path.dirname(__file__)))

try:
    from src.config import CONFIG
    from src.pipeline import create_pipeline
except ModuleNotFoundError:
    from config import CONFIG
    from pipeline import create_pipeline


logger.add("logs/pipeline_{time}.log", rotation="500 MB", retention="10 days")


def run_etl_job():
    logger.info("Starting scheduled ETL job")
    pipeline = create_pipeline("scheduled_pipeline")
    
    pipeline.run_full_pipeline("api", "customer")
    pipeline.run_full_pipeline("api", "product")
    pipeline.run_full_pipeline("api", "order")
    
    logger.info("Scheduled ETL job completed")


def main():
    logger.info("E-commerce Data Pipeline Starting...")
    
    run_etl_job()
    
    logger.info("Pipeline run completed")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        logger.info("Pipeline stopped by user")
    except Exception as e:
        logger.error(f"Pipeline error: {e}")
        sys.exit(1)