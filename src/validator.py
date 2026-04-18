from pydantic import ValidationError
from typing import List, Dict, Any, Optional, Callable
from loguru import logger
import sys
import os
import re
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

try:
    from src.config import CONFIG
except ModuleNotFoundError:
    from config import CONFIG


class ValidationResult:
    def __init__(self):
        self.is_valid = True
        self.errors: List[Dict[str, Any]] = []
        self.warnings: List[Dict[str, Any]] = []

    def add_error(self, field: str, message: str, value: Any = None):
        self.is_valid = False
        self.errors.append({
            "field": field,
            "message": message,
            "value": value
        })

    def add_warning(self, field: str, message: str, value: Any = None):
        self.warnings.append({
            "field": field,
            "message": message,
            "value": value
        })

    def to_dict(self) -> Dict:
        return {
            "is_valid": self.is_valid,
            "errors": self.errors,
            "warnings": self.warnings
        }


class DataValidator:
    def __init__(self):
        self.strict = CONFIG["pipeline"]["validation_strict"]

    def validate_customer(self, data: Dict[str, Any]) -> ValidationResult:
        result = ValidationResult()
        
        if not data.get("customer_id"):
            result.add_error("customer_id", "Customer ID is required")
            
        if not data.get("email"):
            result.add_error("email", "Email is required")
        elif not self._validate_email(data["email"]):
            result.add_error("email", "Invalid email format", data["email"])
            
        if not data.get("name"):
            result.add_error("name", "Name is required")
            
        if data.get("phone") and not self._validate_phone(data["phone"]):
            result.add_warning("phone", "Phone format may be invalid", data["phone"])
            
        return result

    def validate_product(self, data: Dict[str, Any]) -> ValidationResult:
        result = ValidationResult()
        
        if not data.get("product_id"):
            result.add_error("product_id", "Product ID is required")
            
        if not data.get("sku"):
            result.add_error("sku", "SKU is required")
            
        if not data.get("name"):
            result.add_error("name", "Product name is required")
            
        if "price" not in data:
            result.add_error("price", "Price is required")
        elif not isinstance(data["price"], (int, float)) or data["price"] <= 0:
            result.add_error("price", "Price must be a positive number", data.get("price"))
            
        if "stock" in data and data["stock"] < 0:
            result.add_error("stock", "Stock cannot be negative")
            
        return result

    def validate_order(self, data: Dict[str, Any]) -> ValidationResult:
        result = ValidationResult()
        
        if not data.get("order_id"):
            result.add_error("order_id", "Order ID is required")
            
        if not data.get("customer_id"):
            result.add_error("customer_id", "Customer ID is required")
            
        if not data.get("items"):
            result.add_error("items", "Order must have at least one item")
        else:
            for idx, item in enumerate(data["items"]):
                if not item.get("product_id"):
                    result.add_error(f"items[{idx}].product_id", "Product ID is required")
                if not item.get("quantity") or item["quantity"] <= 0:
                    result.add_error(f"items[{idx}].quantity", "Quantity must be positive")
                if not item.get("unit_price") or item["unit_price"] <= 0:
                    result.add_error(f"items[{idx}].unit_price", "Unit price must be positive")
                    
        if "total_amount" not in data:
            result.add_error("total_amount", "Total amount is required")
        elif not isinstance(data["total_amount"], (int, float)) or data["total_amount"] <= 0:
            result.add_error("total_amount", "Total amount must be a positive number")
            
        return result

    def validate_batch(self, data_type: str, records: List[Dict[str, Any]]) -> Dict[str, Any]:
        validator_map = {
            "customer": self.validate_customer,
            "product": self.validate_product,
            "order": self.validate_order
        }
        
        validator = validator_map.get(data_type)
        if not validator:
            return {"is_valid": False, "errors": [{"error": f"Unknown data type: {data_type}"}], "warnings": []}
            
        results = {
            "is_valid": True,
            "total_records": len(records),
            "valid_records": 0,
            "invalid_records": 0,
            "errors": [],
            "warnings": [],
            "valid_records_data": [],
            "invalid_records_data": []
        }
        
        for idx, record in enumerate(records):
            validation_result = validator(record)
            
            if validation_result.is_valid:
                results["valid_records"] += 1
                results["valid_records_data"].append(record)
            else:
                results["invalid_records"] += 1
                results["is_valid"] = False
                results["errors"].append({
                    "record_index": idx,
                    "record_data": record,
                    "validation_errors": validation_result.errors
                })
                
            results["warnings"].extend(validation_result.warnings)
            
        logger.info(f"Validation complete: {results['valid_records']}/{results['total_records']} valid records")
        return results

    def _validate_email(self, email: str) -> bool:
        pattern = r'^[\w\.-]+@[\w\.-]+\.\w+$'
        return bool(re.match(pattern, str(email)))

    def _validate_phone(self, phone: str) -> bool:
        pattern = r'^\+?[\d\s\-\(\)]+$'
        return bool(re.match(pattern, str(phone)))

    def check_data_quality(self, collection: str, data: List[Dict[str, Any]]) -> Dict[str, Any]:
        quality_report = {
            "collection": collection,
            "total_records": len(data),
            "completeness": {},
            "uniqueness": {},
            "consistency": {}
        }
        
        if not data:
            return quality_report
            
        first_record = data[0]
        for field in first_record.keys():
            null_count = sum(1 for record in data if record.get(field) is None or record.get(field) == "")
            quality_report["completeness"][field] = {
                "null_count": null_count,
                "completeness_rate": 1 - (null_count / len(data))
            }
            
        return quality_report


validator = DataValidator()