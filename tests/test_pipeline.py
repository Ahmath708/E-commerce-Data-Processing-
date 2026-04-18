import pytest
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from src.validator import DataValidator, ValidationResult
from src.transform import DataTransformer
from src.models import CustomerSchema, ProductSchema, OrderSchema


class TestValidator:
    def setup_method(self):
        self.validator = DataValidator()
    
    def test_validate_customer_valid(self):
        data = {
            "customer_id": "CUST001",
            "email": "test@example.com",
            "name": "John Doe"
        }
        result = self.validator.validate_customer(data)
        assert result.is_valid
    
    def test_validate_customer_missing_email(self):
        data = {"customer_id": "CUST001", "name": "John Doe"}
        result = self.validator.validate_customer(data)
        assert not result.is_valid
        assert any("email" in e["field"] for e in result.errors)
    
    def test_validate_customer_invalid_email(self):
        data = {"customer_id": "CUST001", "email": "invalid-email", "name": "John Doe"}
        result = self.validator.validate_customer(data)
        assert not result.is_valid
    
    def test_validate_product_valid(self):
        data = {
            "product_id": "PROD001",
            "sku": "SKU001",
            "name": "Test Product",
            "price": 99.99
        }
        result = self.validator.validate_product(data)
        assert result.is_valid
    
    def test_validate_product_negative_price(self):
        data = {"product_id": "PROD001", "sku": "SKU001", "name": "Test", "price": -10}
        result = self.validator.validate_product(data)
        assert not result.is_valid
    
    def test_validate_order_valid(self):
        data = {
            "order_id": "ORD001",
            "customer_id": "CUST001",
            "items": [{"product_id": "PROD001", "quantity": 2, "unit_price": 50.0}],
            "total_amount": 100.0
        }
        result = self.validator.validate_order(data)
        assert result.is_valid
    
    def test_validate_order_empty_items(self):
        data = {"order_id": "ORD001", "customer_id": "CUST001", "items": [], "total_amount": 100}
        result = self.validator.validate_order(data)
        assert not result.is_valid
    
    def test_validate_batch(self):
        records = [
            {"customer_id": "CUST001", "email": "test1@example.com", "name": "Test 1"},
            {"customer_id": "CUST002", "email": "invalid", "name": "Test 2"}
        ]
        result = self.validator.validate_batch("customer", records)
        assert result["total_records"] == 2
        assert result["valid_records"] == 1
        assert result["invalid_records"] == 1


class TestTransformer:
    def setup_method(self):
        self.transformer = DataTransformer()
    
    def test_normalize_customer_data(self):
        records = [
            {"customer_id": "  CUST001  ", "email": "TEST@EXAMPLE.COM", "name": "  john doe  "}
        ]
        result = self.transformer.normalize_customer_data(records)
        assert result[0]["customer_id"] == "CUST001"
        assert result[0]["email"] == "test@example.com"
        assert result[0]["name"] == "John Doe"
    
    def test_normalize_product_data(self):
        records = [
            {"product_id": "PROD001", "sku": "sku001", "name": "  Test Product  ", "price": "99.99", "stock": "10"}
        ]
        result = self.transformer.normalize_product_data(records)
        assert result[0]["price"] == 99.99
        assert result[0]["stock"] == 10
    
    def test_normalize_order_status(self):
        records = [{"order_id": "ORD001", "customer_id": "CUST001", "items": [], "total_amount": 100, "status": "SHIPPED"}]
        result = self.transformer.normalize_order_data(records)
        assert result[0]["status"] == "shipped"


class TestModels:
    def test_customer_schema(self):
        customer = CustomerSchema(customer_id="C001", email="test@example.com", name="John Doe")
        assert customer.email == "test@example.com"
    
    def test_product_schema(self):
        product = ProductSchema(product_id="P001", sku="S001", name="Product", price=50.0)
        assert product.price == 50.0
    
    def test_order_schema(self):
        order = OrderSchema(
            order_id="O001",
            customer_id="C001",
            items=[],
            total_amount=100.0
        )
        assert order.status.value == "pending"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])