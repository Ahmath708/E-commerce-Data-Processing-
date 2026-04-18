from flask import Flask, request, jsonify
from functools import wraps
from loguru import logger
import os
import sys
from functools import wraps
from loguru import logger
from datetime import datetime

os.chdir(os.path.dirname(os.path.dirname(__file__)))

try:
    from src.database import db
    from src.pipeline import create_pipeline
    from src.validator import validator
    from src.transform import transformer
except ModuleNotFoundError:
    from database import db
    from pipeline import create_pipeline
    from validator import validator
    from transform import transformer

app = Flask(__name__)

API_KEY = os.getenv("API_KEY", "")


def require_auth(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if API_KEY and request.headers.get("X-API-Key") != API:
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


@app.route("/api/customers/<customer_id>", methods=["GET"])
@require_auth
def get_customer(customer_id):
    try:
        customer = db.find_one("customers", {"customer_id": customer_id})
        if not customer:
            return jsonify({"error": "Customer not found"}), 404
        return jsonify(customer)
    except Exception as e:
        logger.error(f"Error fetching customer: {e}")
        return jsonify({"error": str(e)}), 500


@app.route("/api/customers", methods=["POST"])
@require_auth
def create_customer():
    try:
        data = request.json
        validation = validator.validate_customer(data)
        if not validation.is_valid:
            return jsonify({"errors": validation.errors}), 400
            
        normalized = transformer.normalize_customer_data([data])
        customer_id = db.insert_one("customers", normalized[0])
        return jsonify({"customer_id": customer_id, "status": "created"}), 201
    except Exception as e:
        logger.error(f"Error creating customer: {e}")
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


@app.route("/api/products/<product_id>", methods=["GET"])
@require_auth
def get_product(product_id):
    try:
        product = db.find_one("products", {"product_id": product_id})
        if not product:
            return jsonify({"error": "Product not found"}), 404
        return jsonify(product)
    except Exception as e:
        logger.error(f"Error fetching product: {e}")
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


@app.route("/api/orders/<order_id>", methods=["GET"])
@require_auth
def get_order(order_id):
    try:
        order = db.find_one("orders", {"order_id": order_id})
        if not order:
            return jsonify({"error": "Order not found"}), 404
        return jsonify(order)
    except Exception as e:
        logger.error(f"Error fetching order: {e}")
        return jsonify({"error": str(e)}), 500


@app.route("/api/orders/<order_id>/status", methods=["PUT"])
@require_auth
def update_order_status(order_id):
    try:
        data = request.json
        if "status" not in data:
            return jsonify({"error": "Status is required"}), 400
        from src.load import loader
        success = loader.update_order_status(order_id, data["status"])
        if success:
            return jsonify({"order_id": order_id, "status": data["status"]})
        return jsonify({"error": "Update failed"}), 500
    except Exception as e:
        logger.error(f"Error updating order: {e}")
        return jsonify({"error": str(e)}), 500


@app.route("/api/sync", methods=["POST"])
@require_auth
def trigger_sync():
    try:
        data_type = request.json.get("data_type", "customer")
        pipeline = create_pipeline("api_triggered")
        result = pipeline.run_full_pipeline("api", data_type)
        return jsonify(result)
    except Exception as e:
        logger.error(f"Error triggering sync: {e}")
        return jsonify({"error": str(e)}), 500


@app.route("/api/analytics/orders", methods=["GET"])
@require_auth
def order_analytics():
    try:
        pipeline = [
            {"$group": {
                "_id": "$status",
                "count": {"$sum": 1},
                "total_revenue": {"$sum": "$total_amount"}
            }}
        ]
        results = db.aggregate("orders", pipeline)
        return jsonify({"analytics": results})
    except Exception as e:
        logger.error(f"Error fetching analytics: {e}")
        return jsonify({"error": str(e)}), 500


from datetime import datetime
import sys

if __name__ == "__main__":
    port = int(os.getenv("PORT", 5000))
    print(f"Starting API server on http://localhost:{port}")
    print("Press Ctrl+C to stop")
    app.run(host="0.0.0.0", port=port, debug=False, use_reloader=False)