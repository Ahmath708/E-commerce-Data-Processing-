import os

os.chdir(os.path.dirname(os.path.dirname(__file__)))

from flask import Flask, request, jsonify
from functools import wraps
from loguru import logger
from datetime import datetime
import logging
import urllib.request
import json

logging.getLogger("werkzeug").setLevel(logging.WARNING)

try:
    from src.database import db
    from src.validator import validator
    from src.transform import transformer
except ModuleNotFoundError:
    from database import db
    from validator import validator
    from transform import transformer

app = Flask(__name__)

API_KEY = os.getenv("API_KEY", "test_api_key")


def require_auth(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if API_KEY and request.headers.get("X-API-Key") != API_KEY:
            return jsonify({"error": "Unauthorized"}), 401
        return f(*args, **kwargs)
    return decorated


@app.route("/health", methods=["GET"])
def health_check():
    return jsonify({"status": "healthy", "timestamp": datetime.utcnow().isoformat()})


@app.route("/api/customers", methods=["GET"])
@require_auth
def get_customers():
    try:
        limit = int(request.args.get("limit", 100))
        customers = db.find("customers", limit=limit, sort=[("created_at", -1)])
        return jsonify({"customers": customers, "count": len(customers)})
    except Exception as e:
        logger.error(f"Error fetching customers: {e}")
        return jsonify({"error": str(e)}), 500


@app.route("/api/products", methods=["GET"])
@require_auth
def get_products():
    try:
        limit = int(request.args.get("limit", 100))
        products = db.find("products", limit=limit, sort=[("created_at", -1)])
        return jsonify({"products": products, "count": len(products)})
    except Exception as e:
        logger.error(f"Error fetching products: {e}")
        return jsonify({"error": str(e)}), 500


@app.route("/api/orders", methods=["GET"])
@require_auth
def get_orders():
    try:
        limit = int(request.args.get("limit", 100))
        status = request.args.get("status")
        query = {"status": status} if status else {}
        orders = db.find("orders", query, limit=limit, sort=[("created_at", -1)])
        return jsonify({"orders": orders, "count": len(orders)})
    except Exception as e:
        logger.error(f"Error fetching orders: {e}")
        return jsonify({"error": str(e)}), 500


@app.route("/api/stats", methods=["GET"])
@require_auth
def get_stats():
    try:
        stats = db.get_collection_stats("customers")
        return jsonify({
            "customers": stats.get("count", 0),
            "products": db.get_collection_stats("products").get("count", 0),
            "orders": db.get_collection_stats("orders").get("count", 0)
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    port = int(os.getenv("PORT", 5000))
    print(f"\n=== API Server Running ===")
    print(f"URL: http://localhost:{port}")
    print(f"Health: http://localhost:{port}/health")
    print(f"Customers: http://localhost:{port}/api/customers")
    print(f"Products: http://localhost:{port}/api/products")
    print(f"Orders: http://localhost:{port}/api/orders")
    print(f"Stats: http://localhost:{port}/api/stats")
    print(f"API Key: {API_KEY}")
    print("==========================\n")
    app.run(host="0.0.0.0", port=port, debug=False, use_reloader=False)