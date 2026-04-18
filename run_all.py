import os
import sys

os.chdir(os.path.dirname(os.path.dirname(__file__)))

from loguru import logger
import logging
logging.getLogger("werkzeug").setLevel(logging.WARNING)

from src.config import CONFIG
from src.database import db as mock_db
from src.pipeline import create_pipeline

print("=== ETL Pipeline ===")
pipeline = create_pipeline("main")
pipeline.run_full_pipeline("api", "customer")
pipeline.run_full_pipeline("api", "product")
pipeline.run_full_pipeline("api", "order")

print("\n=== API Server ===")
print(f"URL: http://localhost:5000")
print("====================\n")

from flask import Flask, request, jsonify
from datetime import datetime

app = Flask(__name__)


@app.route("/health")
def health_check():
    return jsonify({
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "database": "mock"
    })


@app.route("/api/customers")
def get_customers():
    limit = int(request.args.get("limit", 100))
    return jsonify({
        "customers": mock_db._mock_data.get("customers", [])[:limit],
        "count": len(mock_db._mock_data.get("customers", []))
    })


@app.route("/api/products")
def get_products():
    limit = int(request.args.get("limit", 100))
    return jsonify({
        "products": mock_db._mock_data.get("products", [])[:limit],
        "count": len(mock_db._mock_data.get("products", []))
    })


@app.route("/api/orders")
def get_orders():
    limit = int(request.args.get("limit", 100))
    return jsonify({
        "orders": mock_db._mock_data.get("orders", [])[:limit],
        "count": len(mock_db._mock_data.get("orders", []))
    })


@app.route("/api/stats")
def get_stats():
    return jsonify({
        "customers": len(mock_db._mock_data.get("customers", [])),
        "products": len(mock_db._mock_data.get("products", [])),
        "orders": len(mock_db._mock_data.get("orders", []))
    })


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False, use_reloader=False)