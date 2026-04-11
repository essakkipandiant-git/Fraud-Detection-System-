"""
=============================================================
Real-Time Financial Fraud Detection System
Team: Neural Nexus | Hackathon: NeoFuture 2026
=============================================================

Hybrid approach combining:
  1. XGBoost ML model (pattern detection loaded from joblib)
  2. Rule-based logic (fast, explainable decisions)
  3. Context-aware risk factors (currency + website + product trust)
  4. Behavioral analysis (user spending pattern tracking)

=============================================================
"""

import warnings
warnings.filterwarnings("ignore")
import sys
import io
import os
import hashlib
from pathlib import Path
import json

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

import numpy as np

# ============================================================
# 1. CONFIGURATION
# ============================================================

# Trusted websites database with trust scores
TRUSTED_WEBSITES = {
    "amazon.com":    {"trust_score": 0.95, "name": "Amazon"},
    "amazon.in":     {"trust_score": 0.95, "name": "Amazon India"},
    "flipkart.com":  {"trust_score": 0.93, "name": "Flipkart"},
    "myntra.com":    {"trust_score": 0.90, "name": "Myntra"},
    "paypal.com":    {"trust_score": 0.92, "name": "PayPal"},
    "apple.com":     {"trust_score": 0.94, "name": "Apple"},
    "swiggy.com":    {"trust_score": 0.88, "name": "Swiggy"},
    "zomato.com":    {"trust_score": 0.88, "name": "Zomato"},
    "phonepe.com":   {"trust_score": 0.91, "name": "PhonePe"},
    "gpay.com":      {"trust_score": 0.91, "name": "Google Pay"},
    "paytm.com":     {"trust_score": 0.89, "name": "Paytm"},
    "ajio.com":      {"trust_score": 0.87, "name": "AJIO"},
    "nykaa.com":     {"trust_score": 0.86, "name": "Nykaa"},
    "meesho.com":    {"trust_score": 0.82, "name": "Meesho"},
    "snapdeal.com":  {"trust_score": 0.80, "name": "Snapdeal"},
    "bigbasket.com": {"trust_score": 0.88, "name": "BigBasket"},
    "jiomart.com":   {"trust_score": 0.87, "name": "JioMart"},
    "ebay.com":      {"trust_score": 0.85, "name": "eBay"},
    "walmart.com":   {"trust_score": 0.90, "name": "Walmart"},
    "shopify.com":   {"trust_score": 0.84, "name": "Shopify"},
}

# Suspicious websites
SUSPICIOUS_WEBSITES = [
    "freecash.xyz", "win-prize.net", "cheap-deals.biz",
    "unknown-shop.org", "quick-money.co", "prize-winner.info",
    "lottowins.net", "free-iphone.xyz", "crypto-doubler.io"
]

# High-risk countries
HIGH_RISK_COUNTRIES = [
    "nigeria", "russia", "north korea", "iran", "unknown",
    "somalia", "syria", "libya", "yemen"
]

# Indian states for inter-state detection
INDIAN_STATES = [
    "Maharashtra", "Delhi", "Karnataka", "Tamil Nadu", "Telangana",
    "Gujarat", "Rajasthan", "Uttar Pradesh", "West Bengal", "Kerala",
    "Madhya Pradesh", "Punjab", "Haryana", "Bihar", "Odisha",
    "Andhra Pradesh", "Jharkhand", "Assam", "Chhattisgarh", "Goa"
]

# Behavior tracking config
BEHAVIOR_HISTORY_SIZE = 5

# Model paths
ROOT = Path(__file__).resolve().parent
ARTIFACTS_DIR = ROOT / "model" / "artifacts"
XGB_MODEL_PATH = ARTIFACTS_DIR / "xgb_model.joblib"
ISO_MODEL_PATH = ARTIFACTS_DIR / "isolation_forest.joblib"


# ============================================================
# 2. USER BEHAVIOR TRACKER
# ============================================================

class UserBehaviorTracker:
    """
    Tracks recent transaction history per user for anomaly detection.
    Stores the last N transactions and computes behavioral metrics.
    """
    def __init__(self, max_history=BEHAVIOR_HISTORY_SIZE):
        self.max_history = max_history
        self.user_history = {}

    def add_transaction(self, user_id, amount):
        if user_id not in self.user_history:
            self.user_history[user_id] = []
        self.user_history[user_id].append(amount)
        if len(self.user_history[user_id]) > self.max_history:
            self.user_history[user_id] = self.user_history[user_id][-self.max_history:]

    def load_history(self, user_id, amounts):
        """Load history from database for a user."""
        self.user_history[user_id] = amounts[-self.max_history:]

    def get_history(self, user_id):
        return self.user_history.get(user_id, [])

    def check_anomaly(self, user_id, new_amount):
        history = self.get_history(user_id)
        if len(history) < 2:
            return False, 0, {
                "history_count": len(history),
                "message": "Insufficient history for behavior analysis"
            }

        avg_amount = sum(history) / len(history)
        ratio = new_amount / avg_amount if avg_amount > 0 else 0
        is_anomaly = new_amount > (3 * avg_amount)

        # Classify spending pattern
        if avg_amount < 1000:
            spender_type = "Low Spender"
        elif avg_amount < 10000:
            spender_type = "Medium Spender"
        else:
            spender_type = "High Spender"

        return is_anomaly, avg_amount, {
            "history_count": len(history),
            "recent_transactions": history.copy(),
            "average_amount": round(avg_amount, 2),
            "ratio": round(ratio, 2),
            "threshold": round(3 * avg_amount, 2),
            "is_anomaly": is_anomaly,
            "spender_type": spender_type
        }


# ============================================================
# 3. WEBSITE & PRODUCT TRUST SYSTEM
# ============================================================

def get_website_trust(website):
    """
    Look up website trust information.
    Returns trust_score and trust_level.
    """
    if not website:
        return {"trust_score": 0.5, "trust_level": "unknown", "name": "Unknown"}

    # Normalize website
    website_clean = website.lower().strip()
    website_clean = website_clean.replace("http://", "").replace("https://", "").replace("www.", "")
    # Strip path
    website_clean = website_clean.split("/")[0]

    # Check trusted list
    if website_clean in TRUSTED_WEBSITES:
        info = TRUSTED_WEBSITES[website_clean]
        return {
            "trust_score": info["trust_score"],
            "trust_level": "trusted",
            "name": info["name"]
        }

    # Check suspicious list
    for sus in SUSPICIOUS_WEBSITES:
        if sus in website_clean:
            return {"trust_score": 0.1, "trust_level": "suspicious", "name": website_clean}

    # Unknown website
    return {"trust_score": 0.5, "trust_level": "unverified", "name": website_clean}


def assess_product_trust(rating, review_count):
    """
    Assess product credibility based on rating and reviews.
    Returns risk adjustment and reason.
    """
    adjustments = 0
    reasons = []

    if rating > 0:
        if rating < 2.5:
            adjustments += 15
            reasons.append(f"Poor product reviews (rating: {rating}/5)")
        elif rating > 4.2 and review_count > 500:
            adjustments -= 10
            reasons.append(f"Highly rated trusted product ({rating}/5, {review_count} reviews)")

    if review_count > 0 and review_count < 50:
        adjustments += 10
        reasons.append(f"Low product credibility ({review_count} reviews)")

    return adjustments, reasons


# ============================================================
# 4. RULE-BASED LOGIC
# ============================================================

def apply_rule_based_adjustments(transaction, behavior_tracker=None):
    """
    Apply rule-based checks and return risk adjustments + reasons.
    This runs ON TOP of the ML model's probability.
    """
    adjustments = 0
    reasons = []

    amount = transaction.get("Amount", 0)
    user_avg = transaction.get("user_avg_amount", 0)

    # 1. AMOUNT ANOMALY (3x average)
    if user_avg > 0 and amount > user_avg * 3:
        adjustments += 20
        reasons.append(f"High transaction amount (>{3}x user average of ₹{user_avg:,.0f})")

    # 2. EXTREME AMOUNT ANOMALY (5x average) — FORCE HIGH RISK
    if user_avg > 0 and amount > user_avg * 5:
        adjustments += 30
        reasons.append(f"Extreme spending spike ({amount/user_avg:.1f}x normal — forced high risk)")

    # 3. BEHAVIOR ANOMALY
    if behavior_tracker is not None:
        user_id = transaction.get("user_id", "default_user")
        is_anomaly, avg_amt, details = behavior_tracker.check_anomaly(user_id, amount)
        if is_anomaly:
            adjustments += 25
            reasons.append(f"Sudden spike in spending behavior ({details.get('ratio', 0)}x recent avg ₹{avg_amt:,.0f})")
            # Extra penalty for extreme spikes
            if details.get("ratio", 0) > 10:
                adjustments += 15
                reasons.append(f"Extremely unusual velocity ({details['ratio']}x normal)")

    # 4. CURRENCY RISK (India Focus)
    home_country = transaction.get("home_country", "India")
    txn_currency = transaction.get("currency", "INR")

    if home_country.lower() == "india" and txn_currency != "INR":
        adjustments += 15
        reasons.append(f"Foreign currency ({txn_currency}) used by India-based user")
        # Extra penalty if behavioral spike + foreign currency
        if behavior_tracker is not None:
            user_id = transaction.get("user_id", "default_user")
            is_anomaly, _, _ = behavior_tracker.check_anomaly(user_id, amount)
            if is_anomaly:
                adjustments += 10
                reasons.append("Foreign currency combined with spending anomaly")

    # 5. WEBSITE TRUST
    website = transaction.get("website", "")
    if website:
        trust_info = get_website_trust(website)
        if trust_info["trust_level"] == "trusted":
            trust_reduction = int((trust_info["trust_score"] - 0.8) * 100)
            trust_reduction = max(5, min(trust_reduction, 20))
            adjustments -= trust_reduction
            reasons.append(f"Transaction on trusted platform ({trust_info['name']})")
        elif trust_info["trust_level"] == "suspicious":
            adjustments += 20
            reasons.append(f"Transaction from untrusted website ({trust_info['name']})")
        elif trust_info["trust_level"] == "unverified":
            adjustments += 10
            reasons.append(f"Unverified website ({trust_info['name']})")

    # 6. PRODUCT REVIEW ANALYSIS
    product_rating = transaction.get("product_rating", 0)
    product_reviews = transaction.get("product_reviews", 0)
    if product_rating > 0 or product_reviews > 0:
        prod_adj, prod_reasons = assess_product_trust(product_rating, product_reviews)
        adjustments += prod_adj
        reasons.extend(prod_reasons)

    # 7. LOCATION RISK
    txn_country = transaction.get("transaction_country", "India")
    home_state = transaction.get("home_state", "")
    txn_state = transaction.get("transaction_state", "")

    # Cross-border anomaly
    if home_country.lower() == "india" and txn_country.lower() != "india":
        adjustments += 20
        reasons.append(f"Cross-border transaction (India → {txn_country})")

    # High-risk country
    if txn_country.lower() in HIGH_RISK_COUNTRIES:
        adjustments += 15
        reasons.append(f"Transaction from high-risk location ({txn_country})")

    # Inter-state tracking within India
    if home_country.lower() == "india" and txn_country.lower() == "india":
        if home_state and txn_state and home_state.lower() != txn_state.lower():
            adjustments += 5
            reasons.append(f"Inter-state transaction ({home_state} → {txn_state})")

    # 8. HIGH FREQUENCY
    txn_frequency = transaction.get("transaction_frequency", 0)
    if txn_frequency > 10:
        adjustments += 10
        reasons.append(f"High transaction frequency ({txn_frequency} txns/session)")

    # 9. NIGHT-TIME TRANSACTION
    hour = transaction.get("hour", 12)
    if hour >= 23 or hour <= 4:
        adjustments += 5
        reasons.append("Late night transaction (unusual hours)")

    return adjustments, reasons


def calculate_risk(ml_probability, adjustments, force_high=False):
    """Calculate final risk score from ML probability + rule adjustments."""
    base_score = ml_probability * 100
    total_score = base_score + adjustments

    # Force high risk floor
    if force_high:
        total_score = max(total_score, 75)

    # Clamp between 0 and 100
    final_score = max(0, min(total_score, 100))

    # Stratify risk level
    if final_score <= 30:
        risk_level = "Low"
    elif final_score <= 70:
        risk_level = "Medium"
    else:
        risk_level = "High"

    return round(final_score, 1), risk_level


# ============================================================
# 5. PREDICTION ENGINE
# ============================================================

def load_models():
    """Load pre-trained models if available, else return None."""
    xgb = None
    iso = None

    try:
        import joblib
        if XGB_MODEL_PATH.exists():
            print(f"[ML] Loading XGBoost from {XGB_MODEL_PATH.name}...")
            xgb = joblib.load(XGB_MODEL_PATH)
        else:
            print("[ML] No XGBoost model found — using statistical scoring")

        if ISO_MODEL_PATH.exists():
            print(f"[ML] Loading Isolation Forest from {ISO_MODEL_PATH.name}...")
            iso = joblib.load(ISO_MODEL_PATH)
    except Exception as e:
        print(f"[ML] Model loading skipped: {e}")

    return xgb, iso


def statistical_fraud_score(transaction):
    """
    Statistical fraud scoring when ML model is not available.
    Uses feature engineering to produce a base probability.
    """
    amount = transaction.get("Amount", 0)
    user_avg = transaction.get("user_avg_amount", 1)
    currency = transaction.get("currency", "INR")
    txn_country = transaction.get("transaction_country", "India")
    home_country = transaction.get("home_country", "India")

    score = 0.05  # base

    # Amount deviation
    if user_avg > 0:
        deviation = amount / user_avg
        if deviation > 10:
            score += 0.35
        elif deviation > 5:
            score += 0.25
        elif deviation > 3:
            score += 0.15
        elif deviation > 2:
            score += 0.08

    # Large absolute amount
    if amount > 50000:
        score += 0.10
    elif amount > 20000:
        score += 0.05

    # Foreign currency
    if home_country.lower() == "india" and currency != "INR":
        score += 0.08

    # Cross-border
    if home_country.lower() != txn_country.lower():
        score += 0.10

    # High-risk country
    if txn_country.lower() in HIGH_RISK_COUNTRIES:
        score += 0.15

    return min(score, 0.95)


def predict_transaction(transaction_data, xgb_model=None, iso_model=None, behavior_tracker=None):
    """
    Process a single transaction through the hybrid engine.
    Returns complete risk analysis result.
    """
    amount = transaction_data.get("Amount", 0)
    user_avg = transaction_data.get("user_avg_amount", amount)

    # --- ML PREDICTION ---
    if xgb_model is not None:
        try:
            log_amt = np.log1p(float(amount))
            txn_country = transaction_data.get("transaction_country", "India")
            home_country = transaction_data.get("home_country", "India")
            loc_new = 1.0 if txn_country != home_country else 0.0
            freq = float(transaction_data.get("transaction_frequency", 1)) / 10.0
            night = 1.0 if transaction_data.get("hour", 12) > 20 else 0.0
            amt_z = min(amount / max(user_avg, 1.0), 3.0) / 3.0
            cross_border = 1.0 if txn_country.lower() != "india" else 0.0

            df_features = np.array([[log_amt, loc_new, freq, night, amt_z, cross_border]])
            ml_probability = float(xgb_model.predict_proba(df_features)[0][1])
        except Exception:
            ml_probability = statistical_fraud_score(transaction_data)
    else:
        ml_probability = statistical_fraud_score(transaction_data)

    # --- ISOLATION FOREST ANOMALY ---
    iso_penalty = 0
    if iso_model is not None:
        try:
            log_amt = np.log1p(float(amount))
            txn_country = transaction_data.get("transaction_country", "India")
            home_country = transaction_data.get("home_country", "India")
            loc_new = 1.0 if txn_country != home_country else 0.0
            freq = float(transaction_data.get("transaction_frequency", 1)) / 10.0
            night = 1.0 if transaction_data.get("hour", 12) > 20 else 0.0
            amt_z = min(amount / max(user_avg, 1.0), 3.0) / 3.0
            cross_border = 1.0 if txn_country.lower() != "india" else 0.0

            df_features = np.array([[log_amt, loc_new, freq, night, amt_z, cross_border]])
            iso_pred = iso_model.predict(df_features)[0]
            if iso_pred == -1:
                iso_penalty = 15
        except Exception:
            pass

    # --- RULE-BASED ADJUSTMENTS ---
    adjustments, reasons = apply_rule_based_adjustments(transaction_data, behavior_tracker)

    if iso_penalty > 0:
        adjustments += iso_penalty
        reasons.append("Unsupervised anomaly detection flagged transaction")

    # --- FORCE HIGH RISK CHECK ---
    force_high = False
    if user_avg > 0 and amount > user_avg * 5:
        force_high = True

    # --- FINAL SCORE ---
    risk_score, risk_level = calculate_risk(ml_probability, adjustments, force_high)

    if ml_probability < 0.1 and adjustments <= 0:
        if not reasons:
            reasons.append("No suspicious indicators detected")

    # --- TRUST ADJUSTMENTS CANNOT OVERRIDE STRONG FRAUD SIGNALS ---
    # If risk_score was reduced below 0 by trust, floor at 0
    # (already handled by calculate_risk clamping)

    # --- UPDATE BEHAVIOR TRACKER ---
    if behavior_tracker is not None:
        user_id = transaction_data.get("user_id", "default_user")
        behavior_tracker.add_transaction(user_id, amount)

    # --- BEHAVIOR METRICS ---
    behavior_info = None
    if behavior_tracker is not None:
        user_id = transaction_data.get("user_id", "default_user")
        history = behavior_tracker.get_history(user_id)
        behavior_info = {
            "recent_transactions": history,
            "average": round(sum(history) / len(history), 2) if history else 0,
            "count": len(history)
        }

    # --- WEBSITE TRUST INFO ---
    website = transaction_data.get("website", "")
    website_trust = get_website_trust(website)

    return {
        "transaction_id": transaction_data.get("transaction_id", "TX_UNKNOWN"),
        "amount": amount,
        "currency": transaction_data.get("currency", "INR"),
        "website": website,
        "product_rating": transaction_data.get("product_rating", 0),
        "product_reviews": transaction_data.get("product_reviews", 0),
        "transaction_country": transaction_data.get("transaction_country", "India"),
        "transaction_state": transaction_data.get("transaction_state", ""),
        "fraud_probability": round(float(ml_probability), 4),
        "rule_adjustment": adjustments,
        "risk_score": risk_score,
        "risk_level": risk_level,
        "reasons": reasons if reasons else ["Transaction appears normal"],
        "behavior": behavior_info,
        "website_trust": website_trust
    }


# ============================================================
# 6. DEMO (standalone mode)
# ============================================================

def run_demo(xgb, iso):
    print("=" * 60)
    print("Live Demo -- Hybrid Predictions")
    print("=" * 60)

    tracker = UserBehaviorTracker()

    sample_transactions = [
        {
            "transaction_id": "TX001",
            "user_id": "USER_99",
            "Amount": 45000,
            "currency": "USD",
            "website": "quick-money.co",
            "user_avg_amount": 5000,
            "home_country": "India",
            "transaction_country": "Nigeria",
            "home_state": "Maharashtra",
            "transaction_state": "Unknown",
            "transaction_frequency": 12,
            "hour": 22,
            "product_rating": 1.5,
            "product_reviews": 12
        },
        {
            "transaction_id": "TX002",
            "user_id": "USER_99",
            "Amount": 800,
            "currency": "INR",
            "website": "amazon.in",
            "user_avg_amount": 1200,
            "home_country": "India",
            "transaction_country": "India",
            "home_state": "Maharashtra",
            "transaction_state": "Maharashtra",
            "transaction_frequency": 2,
            "hour": 14,
            "product_rating": 4.5,
            "product_reviews": 1200
        },
        {
            "transaction_id": "TX003",
            "user_id": "USER_72",
            "Amount": 15000,
            "currency": "INR",
            "website": "flipkart.com",
            "user_avg_amount": 3000,
            "home_country": "India",
            "transaction_country": "India",
            "home_state": "Maharashtra",
            "transaction_state": "Delhi",
            "transaction_frequency": 7,
            "hour": 18,
            "product_rating": 3.8,
            "product_reviews": 340
        }
    ]

    for data in sample_transactions:
        res = predict_transaction(data, xgb, iso, tracker)

        icon = "[!!!]" if res["risk_level"] in ["High", "Medium"] else "[ OK]"
        status_text = "ALERT GENERATED" if res["risk_level"] == "High" else \
                      "REVIEW NEEDED" if res["risk_level"] == "Medium" else "APPROVED"

        print(f"\n  {icon} {res['transaction_id']}")
        print(f"      Amount       : Rs.{res['amount']:,.0f} ({res['currency']})")
        print(f"      ML Prob      : {res['fraud_probability']*100:.2f}%")
        print(f"      Rule Adjust  : {res['rule_adjustment']:+d} pts")
        print(f"      Risk Score   : {res['risk_score']} / 100")
        print(f"      Risk Level   : {res['risk_level']}")
        print(f"      Website Trust: {res['website_trust']['trust_level']}")
        print(f"      Status       : {status_text}")
        print("      Reasons      :")
        for r in res['reasons']:
            print(f"        - {r}")


if __name__ == "__main__":
    xgb_mdl, iso_mdl = load_models()
    run_demo(xgb_mdl, iso_mdl)
    print("\n[OK] Fraud Detection Engine Online.")
