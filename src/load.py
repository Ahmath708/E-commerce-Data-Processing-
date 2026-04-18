from typing import List, Dict, Any, Optional
from datetime import datetime
from loguru import logger
import sys
import os

os.chdir(os.path.dirname(os.path.dirname(__file__)))

try:
    from src.database import db
    from src.validator import validator
except ModuleNotFoundError:
    from database import db
    from validator import validator


class DataLoader:
    def __init__(self):
        self.collections = {
            "customers": "customers",
            "products": "products",
            "orders": "orders"
        }

    def load_customers(self, records: List[Dict[str, Any]], 
                       validate: bool = True) -> Dict[str, Any]:
        if validate:
            validation_result = validator.validate_batch("customer", records)
            if not validation_result["is_valid"]:
                logger.warning(f"Customer validation failed: {len(validation_result['errors'])} errors")
                return {"success": False, "errors": validation_result["errors"]}
            records = validation_result["valid_records_data"]
        
        if not records:
            return {"success": True, "inserted": 0}
            
        for record in records:
            record["created_at"] = datetime.utcnow()
            record["updated_at"] = datetime.utcnow()
            
        inserted_ids = db.insert_many(self.collections["customers"], records)
        logger.info(f"Loaded {len(inserted_ids)} customer records")
        return {"success": True, "inserted": len(inserted_ids)}

    def load_products(self, records: List[Dict[str, Any]], 
                      validate: bool = True) -> Dict[str, Any]:
        if validate:
            validation_result = validator.validate_batch("product", records)
            if not validation_result["is_valid"]:
                logger.warning(f"Product validation failed: {len(validation_result['errors'])} errors")
                return {"success": False, "errors": validation_result["errors"]}
            records = validation_result["valid_records_data"]
        
        if not records:
            return {"success": True, "inserted": 0}
            
        for record in records:
            record["created_at"] = datetime.utcnow()
            record["updated_at"] = datetime.utcnow()
            
        inserted_ids = db.insert_many(self.collections["products"], records)
        logger.info(f"Loaded {len(inserted_ids)} product records")
        return {"success": True, "inserted": len(inserted_ids)}

    def load_orders(self, records: List[Dict[str, Any]], 
                    validate: bool = True) -> Dict[str, Any]:
        if validate:
            validation_result = validator.validate_batch("order", records)
            if not validation_result["is_valid"]:
                logger.warning(f"Order validation failed: {len(validation_result['errors'])} errors")
                return {"success": False, "errors": validation_result["errors"]}
            records = validation_result["valid_records_data"]
        
        if not records:
            return {"success": True, "inserted": 0}
            
        for record in records:
            record["created_at"] = datetime.utcnow()
            record["updated_at"] = datetime.utcnow()
            
        inserted_ids = db.insert_many(self.collections["orders"], records)
        logger.info(f"Loaded {len(inserted_ids)} order records")
        return {"success": True, "inserted": len(inserted_ids)}

    def upsert_customer(self, record: Dict[str, Any]) -> bool:
        try:
            db.update_one(
                self.collections["customers"],
                {"customer_id": record["customer_id"]},
                {**record, "updated_at": datetime.utcnow()},
                upsert=True
            )
            return True
        except Exception as e:
            logger.error(f"Customer upsert failed: {e}")
            return False

    def upsert_product(self, record: Dict[str, Any]) -> bool:
        try:
            db.update_one(
                self.collections["products"],
                {"product_id": record["product_id"]},
                {**record, "updated_at": datetime.utcnow()},
                upsert=True
            )
            return True
        except Exception as e:
            logger.error(f"Product upsert failed: {e}")
            return False

    def update_order_status(self, order_id: str, status: str) -> bool:
        try:
            db.update_one(
                self.collections["orders"],
                {"order_id": order_id},
                {"status": status, "updated_at": datetime.utcnow()}
            )
            return True
        except Exception as e:
            logger.error(f"Order status update failed: {e}")
            return False

    def get_collection_stats(self) -> Dict[str, Any]:
        return {
            "customers": db.get_collection_stats(self.collections["customers"]),
            "products": db.get_collection_stats(self.collections["products"]),
            "orders": db.get_collection_stats(self.collections["orders"])
        }


loader = DataLoader()