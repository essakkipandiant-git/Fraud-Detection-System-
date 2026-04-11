"""
=============================================================
Neural Nexus — Flask API Server
=============================================================
REST API with JWT authentication, serving both the frontend
and the fraud detection engine.
=============================================================
"""

import os
import sys
import json
import secrets
import datetime
from pathlib import Path
from functools import wraps

from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS

try:
    import jwt
except ImportError:
    import subprocess
    subprocess.check_call([sys.executable, "-m", "pip", "install", "PyJWT"])
    import jwt

import database as db
from fraud_detection import (
    predict_transaction, load_models,
    UserBehaviorTracker, get_website_trust
)

# ============================================================
# APP CONFIGURATION
# ============================================================

app = Flask(__name__, static_folder=".", static_url_path="")
CORS(app)

SECRET_KEY = os.environ.get("JWT_SECRET", secrets.token_hex(32))
app.config["SECRET_KEY"] = SECRET_KEY

# Load ML models once at startup
print("[Server] Loading ML models...")
xgb_model, iso_model = load_models()

# Global behavior tracker (in-memory, augmented by DB)
behavior_tracker = UserBehaviorTracker()

print("[Server] Neural Nexus API ready.")


# ============================================================
# AUTH MIDDLEWARE
# ============================================================

def token_required(f):
    """JWT authentication decorator."""
    @wraps(f)
    def decorated(*args, **kwargs):
        token = None
        auth_header = request.headers.get("Authorization", "")

        if auth_header.startswith("Bearer "):
            token = auth_header.split(" ")[1]

        if not token:
            return jsonify({"error": "Authentication required"}), 401

        try:
            payload = jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
            current_user = db.get_user_by_id(payload["user_id"])
            if not current_user:
                return jsonify({"error": "User not found"}), 401
        except jwt.ExpiredSignatureError:
            return jsonify({"error": "Token expired"}), 401
        except jwt.InvalidTokenError:
            return jsonify({"error": "Invalid token"}), 401

        return f(current_user, *args, **kwargs)
    return decorated


def generate_token(user_id):
    """Generate a JWT token."""
    payload = {
        "user_id": user_id,
        "exp": datetime.datetime.utcnow() + datetime.timedelta(days=7),
        "iat": datetime.datetime.utcnow()
    }
    return jwt.encode(payload, SECRET_KEY, algorithm="HS256")


# ============================================================
# AUTH ENDPOINTS
# ============================================================

@app.route("/api/auth/signup", methods=["POST"])
def signup():
    data = request.get_json()
    if not data:
        return jsonify({"error": "Request body required"}), 400

    username = data.get("username", "").strip()
    email = data.get("email", "").strip()
    password = data.get("password", "")

    if not username or not email or not password:
        return jsonify({"error": "Username, email, and password are required"}), 400

    if len(username) < 3:
        return jsonify({"error": "Username must be at least 3 characters"}), 400

    if len(password) < 6:
        return jsonify({"error": "Password must be at least 6 characters"}), 400

    if "@" not in email:
        return jsonify({"error": "Invalid email address"}), 400

    user = db.create_user(username, email, password)
    if not user:
        return jsonify({"error": "Username or email already exists"}), 409

    token = generate_token(user["id"])
    return jsonify({
        "message": "Account created successfully",
        "token": token,
        "user": user
    }), 201


@app.route("/api/auth/login", methods=["POST"])
def login():
    data = request.get_json()
    if not data:
        return jsonify({"error": "Request body required"}), 400

    username = data.get("username", "").strip()
    password = data.get("password", "")

    if not username or not password:
        return jsonify({"error": "Username and password are required"}), 400

    user = db.authenticate_user(username, password)
    if not user:
        return jsonify({"error": "Invalid username or password"}), 401

    token = generate_token(user["id"])
    return jsonify({
        "message": "Login successful",
        "token": token,
        "user": user
    })


@app.route("/api/auth/me", methods=["GET"])
@token_required
def get_me(current_user):
    return jsonify({"user": current_user})


# ============================================================
# FRAUD DETECTION ENDPOINTS
# ============================================================

@app.route("/api/predict", methods=["POST"])
@token_required
def predict(current_user):
    data = request.get_json()
    if not data:
        return jsonify({"error": "Transaction data required"}), 400

    amount = data.get("amount", 0)
    if not amount or amount <= 0:
        return jsonify({"error": "Valid amount is required"}), 400

    user_id = current_user["id"]

    # Get user's behavioral data from database
    user_avg = db.get_user_avg_amount(user_id)
    recent_amounts = db.get_recent_amounts(user_id)

    # Load history into behavior tracker
    behavior_tracker.load_history(str(user_id), recent_amounts)

    # Build transaction object
    import uuid
    txn_id = f"TX{datetime.datetime.now().strftime('%H%M%S')}{secrets.token_hex(2).upper()}"

    transaction_data = {
        "transaction_id": txn_id,
        "user_id": str(user_id),
        "Amount": float(amount),
        "currency": data.get("currency", "INR"),
        "website": data.get("website", ""),
        "product_rating": float(data.get("product_rating", 0)),
        "product_reviews": int(data.get("product_reviews", 0)),
        "user_avg_amount": user_avg if user_avg > 0 else float(amount),
        "home_country": current_user.get("home_country", "India"),
        "home_state": current_user.get("home_state", "Maharashtra"),
        "transaction_country": data.get("transaction_country", "India"),
        "transaction_state": data.get("transaction_state", ""),
        "transaction_frequency": len(recent_amounts),
        "hour": datetime.datetime.now().hour
    }

    # Run hybrid prediction
    result = predict_transaction(
        transaction_data, xgb_model, iso_model, behavior_tracker
    )

    # Save to database
    db.save_transaction(user_id, result)

    return jsonify(result)


@app.route("/api/simulate-fraud", methods=["POST"])
@token_required
def simulate_fraud(current_user):
    """Generate a simulated high-risk transaction."""
    import random

    user_id = current_user["id"]
    user_avg = db.get_user_avg_amount(user_id)
    base_avg = user_avg if user_avg > 0 else 2000
    recent_amounts = db.get_recent_amounts(user_id)
    behavior_tracker.load_history(str(user_id), recent_amounts)

    # Randomly choose a fraud scenario
    scenarios = [
        {
            "name": "Foreign Currency Spike",
            "Amount": base_avg * random.uniform(8, 15),
            "currency": random.choice(["USD", "EUR", "GBP"]),
            "website": random.choice(["unknown-shop.org", "cheap-deals.biz", "crypto-doubler.io"]),
            "transaction_country": random.choice(["Nigeria", "Russia", "Unknown"]),
            "transaction_state": "Unknown",
            "product_rating": round(random.uniform(1.0, 2.5), 1),
            "product_reviews": random.randint(5, 30),
        },
        {
            "name": "Trusted Site Large Purchase",
            "Amount": base_avg * random.uniform(4, 8),
            "currency": "INR",
            "website": random.choice(["flipkart.com", "amazon.in"]),
            "transaction_country": "India",
            "transaction_state": random.choice(["Delhi", "Karnataka", "Tamil Nadu"]),
            "product_rating": round(random.uniform(3.0, 4.5), 1),
            "product_reviews": random.randint(100, 500),
        },
        {
            "name": "Night-Time Cross-Border",
            "Amount": base_avg * random.uniform(6, 12),
            "currency": "USD",
            "website": "win-prize.net",
            "transaction_country": random.choice(["China", "Iran", "North Korea"]),
            "transaction_state": "Unknown",
            "product_rating": 0,
            "product_reviews": 0,
        }
    ]

    scenario = random.choice(scenarios)
    txn_id = f"SIM{datetime.datetime.now().strftime('%H%M%S')}{secrets.token_hex(2).upper()}"

    transaction_data = {
        "transaction_id": txn_id,
        "user_id": str(user_id),
        "Amount": round(scenario["Amount"], 2),
        "currency": scenario["currency"],
        "website": scenario["website"],
        "product_rating": scenario.get("product_rating", 0),
        "product_reviews": scenario.get("product_reviews", 0),
        "user_avg_amount": base_avg,
        "home_country": "India",
        "home_state": "Maharashtra",
        "transaction_country": scenario["transaction_country"],
        "transaction_state": scenario.get("transaction_state", ""),
        "transaction_frequency": len(recent_amounts) + 5,
        "hour": 23  # simulate night time
    }

    result = predict_transaction(
        transaction_data, xgb_model, iso_model, behavior_tracker
    )
    result["scenario"] = scenario["name"]

    db.save_transaction(user_id, result)

    return jsonify(result)


# ============================================================
# DATA ENDPOINTS
# ============================================================

@app.route("/api/transactions", methods=["GET"])
@token_required
def get_transactions(current_user):
    limit = request.args.get("limit", 50, type=int)
    transactions = db.get_user_transactions(current_user["id"], limit)
    return jsonify({"transactions": transactions})


@app.route("/api/dashboard", methods=["GET"])
@token_required
def get_dashboard(current_user):
    stats = db.get_dashboard_stats(current_user["id"])
    return jsonify(stats)


@app.route("/api/website-trust", methods=["GET"])
def check_website_trust():
    website = request.args.get("website", "")
    trust = get_website_trust(website)
    return jsonify(trust)


# ============================================================
# FRONTEND SERVING
# ============================================================

@app.route("/")
def serve_index():
    return send_from_directory(".", "index.html")


@app.route("/<path:path>")
def serve_static(path):
    return send_from_directory(".", path)


# ============================================================
# STARTUP
# ============================================================

if __name__ == "__main__":
    print("\n" + "=" * 55)
    print("  Neural Nexus — Fraud Detection API")
    print("  http://localhost:5000")
    print("=" * 55 + "\n")
    app.run(host="0.0.0.0", port=5000, debug=True)
