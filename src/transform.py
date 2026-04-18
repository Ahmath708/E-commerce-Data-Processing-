from typing import List, Dict, Any, Optional, Callable
from datetime import datetime
import re
from loguru import logger
import os

os.chdir(os.path.dirname(os.path.dirname(__file__)))


class DataTransformer:
    def __init__(self):
        self.transformations: Dict[str, Callable] = {}

    def normalize_customer_data(self, records: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        normalized = []
        for record in records:
            normalized_record = {
                "customer_id": self._normalize_string(record.get("customer_id")),
                "email": self._normalize_email(record.get("email")),
                "name": self._normalize_name(record.get("name")),
                "phone": self._normalize_phone(record.get("phone")),
                "address": self._normalize_address(record.get("address")),
                "created_at": self._normalize_datetime(record.get("created_at")),
                "updated_at": datetime.utcnow()
            }
            normalized.append(normalized_record)
        logger.info(f"Normalized {len(normalized)} customer records")
        return normalized

    def normalize_product_data(self, records: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        normalized = []
        for record in records:
            normalized_record = {
                "product_id": self._normalize_string(record.get("product_id")),
                "sku": self._normalize_string(record.get("sku")),
                "name": self._normalize_string(record.get("name")),
                "category": self._normalize_category(record.get("category")),
                "price": self._normalize_price(record.get("price")),
                "stock": self._normalize_stock(record.get("stock")),
                "description": self._normalize_string(record.get("description")),
                "created_at": self._normalize_datetime(record.get("created_at")),
                "updated_at": datetime.utcnow()
            }
            normalized.append(normalized_record)
        logger.info(f"Normalized {len(normalized)} product records")
        return normalized

    def normalize_order_data(self, records: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        normalized = []
        for record in records:
            normalized_record = {
                "order_id": self._normalize_string(record.get("order_id")),
                "customer_id": self._normalize_string(record.get("customer_id")),
                "items": self._normalize_order_items(record.get("items", [])),
                "total_amount": self._normalize_price(record.get("total_amount")),
                "status": self._normalize_status(record.get("status")),
                "shipping_address": self._normalize_address(record.get("shipping_address")),
                "created_at": self._normalize_datetime(record.get("created_at")),
                "updated_at": datetime.utcnow()
            }
            normalized.append(normalized_record)
        logger.info(f"Normalized {len(normalized)} order records")
        return normalized

    def _normalize_string(self, value: Any) -> Optional[str]:
        if value is None:
            return None
        return str(value).strip()

    def _normalize_email(self, value: Any) -> Optional[str]:
        if value is None:
            return None
        email = str(value).lower().strip()
        return email if self._is_valid_email(email) else None

    def _normalize_name(self, value: Any) -> Optional[str]:
        if value is None:
            return None
        return str(value).strip().title()

    def _normalize_phone(self, value: Any) -> Optional[str]:
        if value is None:
            return None
        return re.sub(r'[^\d+]', '', str(value))

    def _normalize_address(self, value: Any) -> Optional[str]:
        if value is None:
            return None
        return re.sub(r'\s+', ' ', str(value).strip())

    def _normalize_category(self, value: Any) -> Optional[str]:
        if value is None:
            return None
        return str(value).lower().strip()

    def _normalize_price(self, value: Any) -> Optional[float]:
        if value is None:
            return None
        try:
            return round(float(value), 2)
        except (ValueError, TypeError):
            return None

    def _normalize_stock(self, value: Any) -> int:
        try:
            return max(0, int(value))
        except (ValueError, TypeError):
            return 0

    def _normalize_datetime(self, value: Any) -> Optional[datetime]:
        if value is None:
            return None
        if isinstance(value, datetime):
            return value
        if isinstance(value, str):
            try:
                return datetime.fromisoformat(value.replace('Z', '+00:00'))
            except ValueError:
                pass
        return None

    def _normalize_order_items(self, items: List[Dict]) -> List[Dict]:
        normalized_items = []
        for item in items:
            normalized_items.append({
                "product_id": self._normalize_string(item.get("product_id")),
                "quantity": self._normalize_stock(item.get("quantity")),
                "unit_price": self._normalize_price(item.get("unit_price")),
                "discount": self._normalize_discount(item.get("discount"))
            })
        return normalized_items

    def _normalize_status(self, value: Any) -> str:
        valid_statuses = ["pending", "processing", "shipped", "delivered", "cancelled"]
        if value is None:
            return "pending"
        status = str(value).lower().strip()
        return status if status in valid_statuses else "pending"

    def _normalize_discount(self, value: Any) -> float:
        try:
            discount = float(value)
            return max(0.0, min(1.0, discount))
        except (ValueError, TypeError):
            return 0.0

    def _is_valid_email(self, email: str) -> bool:
        pattern = r'^[\w\.-]+@[\w\.-]+\.\w+$'
        return bool(re.match(pattern, email))

    def apply_custom_transform(self, records: List[Dict[str, Any]], 
                                transform_func: Callable) -> List[Dict[str, Any]]:
        return [transform_func(record) for record in records]


transformer = DataTransformer()