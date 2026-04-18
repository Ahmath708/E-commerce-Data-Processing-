from typing import List, Dict, Any, Optional
from datetime import datetime
from loguru import logger
import sys
import os
import traceback

os.chdir(os.path.dirname(os.path.dirname(__file__)))

try:
    from src.config import CONFIG
    from src.extract import Extractor, APISource, FileSource
    from src.transform import transformer
    from src.load import loader
    from src.validator import validator
except ModuleNotFoundError:
    from config import CONFIG
    from extract import Extractor, APISource, FileSource
    from transform import transformer
    from load import loader
    from validator import validator


class ETLPipeline:
    def __init__(self, name: str = "default"):
        self.name = name
        self.extractor = Extractor()
        self.last_run = None
        self.status = "idle"
        
        self.extractor.register_source("api", APISource())
        
    def run_full_pipeline(self, source_name: str, data_type: str) -> Dict[str, Any]:
        self.status = "running"
        start_time = datetime.utcnow()
        result = {
            "pipeline": self.name,
            "status": "success",
            "start_time": start_time.isoformat(),
            "end_time": None,
            "extract": {},
            "transform": {},
            "load": {},
            "errors": []
        }
        
        try:
            logger.info(f"Starting ETL pipeline: {self.name}")
            
            raw_data = self.extractor.extract_from(source_name, {"data_type": data_type})
            result["extract"] = {"records": len(raw_data), "success": True}
            
            if not raw_data:
                logger.warning("No data extracted from source")
                result["load"] = {"inserted": 0}
                result["status"] = "warning"
                return result
                
            normalized_data = self._transform_data(data_type, raw_data)
            result["transform"] = {"records": len(normalized_data), "success": True}
            
            load_result = self._load_data(data_type, normalized_data)
            result["load"] = load_result
            
            self.last_run = datetime.utcnow()
            result["end_time"] = self.last_run.isoformat()
            logger.info(f"Pipeline completed: {self.name}")
            
        except Exception as e:
            logger.error(f"Pipeline failed: {e}")
            result["status"] = "failed"
            result["errors"].append({"error": str(e), "traceback": traceback.format_exc()})
            result["end_time"] = datetime.utcnow().isoformat()
            
        self.status = "completed"
        return result

    def run_incremental(self, data_type: str, last_sync: Optional[str] = None) -> Dict[str, Any]:
        self.status = "running"
        start_time = datetime.utcnow()
        result = {
            "pipeline": self.name,
            "type": "incremental",
            "status": "success",
            "start_time": start_time.isoformat(),
            "end_time": None,
            "records_updated": 0,
            "records_inserted": 0,
            "errors": []
        }
        
        try:
            logger.info(f"Starting incremental sync: {self.name}")
            
            api_source = self.extractor.sources.get("api")
            if not api_source:
                raise ValueError("API source not available")
                
            new_data = api_source.sync_realtime(last_sync)
            result["extract"] = {"records": len(new_data), "success": True}
            
            if new_data:
                normalized = self._transform_data(data_type, new_data)
                for record in normalized:
                    if data_type == "customer":
                        success = loader.upsert_customer(record)
                    elif data_type == "product":
                        success = loader.upsert_product(record)
                    else:
                        success = False
                    if success:
                        result["records_updated"] += 1
                        
            self.last_run = datetime.utcnow()
            result["end_time"] = self.last_run.isoformat()
            
        except Exception as e:
            logger.error(f"Incremental sync failed: {e}")
            result["status"] = "failed"
            result["errors"].append({"error": str(e)})
            result["end_time"] = datetime.utcnow().isoformat()
            
        self.status = "completed"
        return result

    def _transform_data(self, data_type: str, data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        if data_type == "customer":
            return transformer.normalize_customer_data(data)
        elif data_type == "product":
            return transformer.normalize_product_data(data)
        elif data_type == "order":
            return transformer.normalize_order_data(data)
        return data

    def _load_data(self, data_type: str, data: List[Dict[str, Any]]) -> Dict[str, Any]:
        if data_type == "customer":
            return loader.load_customers(data)
        elif data_type == "product":
            return loader.load_products(data)
        elif data_type == "order":
            return loader.load_orders(data)
        return {"success": False, "error": "Unknown data type"}

    def get_status(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "status": self.status,
            "last_run": self.last_run.isoformat() if self.last_run else None,
            "collections": loader.get_collection_stats()
        }


def create_pipeline(name: str = "ecommerce_pipeline") -> ETLPipeline:
    return ETLPipeline(name)


def run_scheduled_pipeline():
    pipeline = create_pipeline()
    pipeline.run_full_pipeline("api", "customer")
    pipeline.run_full_pipeline("api", "product")
    pipeline.run_full_pipeline("api", "order")


if __name__ == "__main__":
    logger.info("Starting E-commerce ETL Pipeline")
    pipeline = create_pipeline("main_pipeline")
    result = pipeline.run_full_pipeline("api", "customer")
    logger.info(f"Pipeline result: {result}")