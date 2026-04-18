from typing import List, Dict, Any, Optional
from abc import ABC, abstractmethod
import requests
from loguru import logger
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

try:
    from src.config import CONFIG
except ModuleNotFoundError:
    from config import CONFIG

SAMPLE_CUSTOMERS = [
    {"customer_id": "CUST001", "email": "john.doe@example.com", "name": "John Doe", "phone": "+1234567890", "address": "123 Main St, New York, NY"},
    {"customer_id": "CUST002", "email": "jane.smith@example.com", "name": "Jane Smith", "phone": "+0987654321", "address": "456 Oak Ave, Los Angeles, CA"},
    {"customer_id": "CUST003", "email": "bob.wilson@example.com", "name": "Bob Wilson", "phone": "+1122334455", "address": "789 Pine Rd, Chicago, IL"}
]

SAMPLE_PRODUCTS = [
    {"product_id": "PROD001", "sku": "SKU001", "name": "Laptop Computer", "category": "electronics", "price": 999.99, "stock": 50, "description": "High-performance laptop"},
    {"product_id": "PROD002", "sku": "SKU002", "name": "Wireless Mouse", "category": "electronics", "price": 29.99, "stock": 200, "description": "Ergonomic wireless mouse"},
    {"product_id": "PROD003", "sku": "SKU003", "name": "Office Chair", "category": "furniture", "price": 249.99, "stock": 30, "description": "Comfortable office chair"}
]

SAMPLE_ORDERS = [
    {"order_id": "ORD001", "customer_id": "CUST001", "items": [{"product_id": "PROD001", "quantity": 1, "unit_price": 999.99, "discount": 0}], "total_amount": 999.99, "status": "pending"},
    {"order_id": "ORD002", "customer_id": "CUST002", "items": [{"product_id": "PROD002", "quantity": 2, "unit_price": 29.99, "discount": 0}], "total_amount": 59.98, "status": "processing"},
    {"order_id": "ORD003", "customer_id": "CUST001", "items": [{"product_id": "PROD003", "quantity": 1, "unit_price": 249.99, "discount": 0.1}], "total_amount": 224.99, "status": "shipped"}
]


class DataSource(ABC):
    @abstractmethod
    def extract(self, params: Optional[Dict] = None) -> List[Dict[str, Any]]:
        pass


class APISource(DataSource):
    def __init__(self):
        self.base_url = CONFIG["api"]["base_url"]
        self.api_key = CONFIG["api"]["api_key"]
        self.timeout = CONFIG["api"]["timeout"]

    def extract(self, params: Optional[Dict] = None) -> List[Dict[str, Any]]:
        data_type = params.get("data_type", "customer") if params else "customer"
        
        try:
            headers = {"X-API-Key": self.api_key} if self.api_key else {}
            response = requests.get(
                f"{self.base_url}/data",
                headers=headers,
                params=params or {},
                timeout=self.timeout
            )
            response.raise_for_status()
            data = response.json()
            logger.info(f"Extracted {len(data)} records from API")
            return data
        except Exception as e:
            logger.warning(f"API not available: {e}. Using sample data.")
            if data_type == "customer":
                return SAMPLE_CUSTOMERS
            elif data_type == "product":
                return SAMPLE_PRODUCTS
            elif data_type == "order":
                return SAMPLE_ORDERS
            return []

    def sync_realtime(self, last_sync: Optional[str] = None) -> List[Dict[str, Any]]:
        return self.extract({"data_type": "customer"})


class DatabaseSource(DataSource):
    def extract(self, params: Optional[Dict] = None) -> List[Dict[str, Any]]:
        pass


class FileSource(DataSource):
    def __init__(self, file_path: str, file_type: str = "csv"):
        self.file_path = file_path
        self.file_type = file_type

    def extract(self, params: Optional[Dict] = None) -> List[Dict[str, Any]]:
        try:
            if self.file_type == "csv":
                return self._extract_csv()
            elif self.file_type == "json":
                return self._extract_json()
            else:
                logger.error(f"Unsupported file type: {self.file_type}")
                return []
        except Exception as e:
            logger.error(f"File extraction failed: {e}")
            return []

    def _extract_csv(self) -> List[Dict[str, Any]]:
        import pandas as pd
        df = pd.read_csv(self.file_path)
        return df.to_dict('records')

    def _extract_json(self) -> List[Dict[str, Any]]:
        import json
        with open(self.file_path, 'r') as f:
            data = json.load(f)
        return data if isinstance(data, list) else [data]


class Extractor:
    def __init__(self):
        self.sources: Dict[str, DataSource] = {}

    def register_source(self, name: str, source: DataSource):
        self.sources[name] = source

    def extract_from(self, source_name: str, params: Optional[Dict] = None) -> List[Dict[str, Any]]:
        if source_name not in self.sources:
            logger.error(f"Source '{source_name}' not registered")
            return []
        return self.sources[source_name].extract(params)

    def extract_all(self, params: Optional[Dict] = None) -> Dict[str, List[Dict[str, Any]]]:
        results = {}
        for name, source in self.sources.items():
            results[name] = source.extract(params)
        return results