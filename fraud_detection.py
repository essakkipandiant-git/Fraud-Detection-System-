"""
=============================================================
Real-Time Financial Fraud Detection System
Team: Neural Nexus | Hackathon: NeoFuture 2026
=============================================================

Hybrid approach combining:
  1. XGBoost ML model (pattern detection loaded from joblib)
  2. Rule-based logic (fast, explainable decisions)
  3. Context-aware risk factors (currency + website risk)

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
import pandas as pd
import joblib

# ============================================================
# 1. CONFIGURATION
# ============================================================

# Trusted websites list
TRUSTED_WEBSITES = [
    "amazon.com", "flipkart.com", "paypal.com",
    "myntra.com", "swiggy.com", "zomato.com",
    "phonepe.com", "gpay.com", "paytm.com"
]

# Untrusted / suspicious websites
SUSPICIOUS_WEBSITES = [
    "freecash.xyz", "win-prize.net", "cheap-deals.biz",
    "unknown-shop.org", "quick-money.co", "prize-winner.info"
]

# Behavior tracking: max recent transactions to store per user
BEHAVIOR_HISTORY_SIZE = 5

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

        return is_anomaly, avg_amount, {
            "history_count": len(history),
            "recent_transactions": history.copy(),
            "average_amount": round(avg_amount, 2),
            "ratio": round(ratio, 2),
            "threshold": round(3 * avg_amount, 2),
            "is_anomaly": is_anomaly
        }


# ============================================================
# 3. RULE-BASED LOGIC
# ============================================================

def apply_rule_based_adjustments(transaction, behavior_tracker=None):
    """
    Apply rule-based checks and return risk adjustments + reasons.
    This runs ON TOP of the ML model's probability.
    """
    adjustments = 0
    reasons = []

    # 1. AMOUNT ANOMALY
    if transaction.get("Amount", 0) > transaction.get("user_avg_amount", 0) * 3:
        adjustments += 20
        reasons.append("High transaction amount (>3x user average)")

    # 2. BEHAVIOR ANOMALY
    if behavior_tracker is not None:
        user_id = transaction.get("user_id", "default_user")
        amount = transaction.get("Amount", 0)
        is_anomaly, avg_amt, details = behavior_tracker.check_anomaly(user_id, amount)
        if is_anomaly:
            adjustments += 25
            reasons.append("Sudden spike in user spending behavior")

    # 3. CURRENCY RISK (India Focus)
    home_country = transaction.get("home_country", "India")
    txn_currency = transaction.get("currency", "INR")
    
    if home_country.lower() == "india" and txn_currency != "INR":
        adjustments += 15
        reasons.append(f"Foreign currency ({txn_currency}) used by India-based user")
    elif transaction.get("currency_risk", 0) == 1:
        adjustments += 15
        reasons.append("Foreign currency transaction detected")

    # 4. SUSPICIOUS WEBSITE
    if transaction.get("suspicious_website", 0) == 1:
        adjustments += 20
        reasons.append("Transaction from untrusted website")

    # 5. LOCATION RISK (Country and Inter-state tracking for India)
    txn_country = transaction.get("transaction_country", "India")
    home_state = transaction.get("home_state", "")
    txn_state = transaction.get("transaction_state", "")
    
    high_risk_locations = ["nigeria", "russia", "china", "north korea", "iran", "unknown"]
    
    # Check international cross-border anomaly
    if home_country.lower() == "india" and txn_country.lower() != "india":
        adjustments += 20
        reasons.append(f"Cross-border transaction anomaly (Origin: India, Txn: {txn_country})")
        
    if txn_country.lower() in high_risk_locations or transaction.get("is_high_risk_country", 0) == 1:
        adjustments += 15
        reasons.append("Transaction from unusually high-risk location")
        
    # Check inter-state transactions within India
    if home_country.lower() == "india" and txn_country.lower() == "india":
        if home_state and txn_state and home_state.lower() != txn_state.lower():
            adjustments += 5
            reasons.append(f"Inter-state transaction detected ({home_state} -> {txn_state})")

    # 6. HIGH FREQUENCY
    txn_frequency = transaction.get("transaction_frequency", 0)
    if txn_frequency > 10:
        adjustments += 10
        reasons.append("High transaction frequency")
    
    return adjustments, reasons


def calculate_risk(ml_probability, adjustments):
    base_score = ml_probability * 100
    total_score = base_score + adjustments
    
    # Cap at 100
    final_score = min(total_score, 100)
    
    # Stratify risk level
    if final_score <= 30:
        risk_level = "Low"
    elif final_score <= 70:
        risk_level = "Medium"
    else:
        risk_level = "High"
        
    return round(final_score, 1), risk_level


# ============================================================
# 4. PREDICTION ENGINE
# ============================================================

def load_models():
    if not XGB_MODEL_PATH.exists():
        print(f"Error: Could not find model at {XGB_MODEL_PATH}")
        sys.exit(1)
        
    print(f"Loading pre-trained XGBoost from {XGB_MODEL_PATH.name}...")
    xgb = joblib.load(XGB_MODEL_PATH)
    
    iso = None
    if ISO_MODEL_PATH.exists():
        print(f"Loading Isolation Forest from {ISO_MODEL_PATH.name}...")
        iso = joblib.load(ISO_MODEL_PATH)
        
    return xgb, iso

def predict_transaction(transaction_data, xgb_model, iso_model=None, behavior_tracker=None):
    """
    Process a single transaction through the hybrid model.
    """
    amount = transaction_data.get("Amount", 0)
    
    # --- Format DataFrame for XGBoost ---
    # The loaded dashboard joblib pipeline expects exactly 6 positional floats:
    # [log_amt, loc_new, freq, night, amt_z, cross_border]
    
    log_amt = np.log1p(float(amount))
    txn_country = transaction_data.get("transaction_country", "India")
    home_country = transaction_data.get("home_country", "India")
    loc_new = 1.0 if txn_country != home_country else 0.0
    freq = float(transaction_data.get("transaction_frequency", 1)) / 10.0
    night = 1.0 if transaction_data.get("hour", 12) > 20 else 0.0
    user_avg = float(transaction_data.get("user_avg_amount", amount))
    amt_z = min(amount / max(user_avg, 1.0), 3.0) / 3.0  # normalized spike
    cross_border = 1.0 if txn_country.lower() != "india" else 0.0
    
    df_features = np.array([[log_amt, loc_new, freq, night, amt_z, cross_border]])
    
    # ML Prediction
    ml_probability = xgb_model.predict_proba(df_features)[0][1]
    
    # Unsupervised Anomaly Isolation Check
    iso_penalty = 0
    if iso_model is not None:
        iso_pred = iso_model.predict(df_features)[0] # -1 is anomaly, 1 is normal
        if iso_pred == -1:
            iso_penalty = 15

    # Rule-based logic
    adjustments, reasons = apply_rule_based_adjustments(transaction_data, behavior_tracker)
    
    if iso_penalty > 0:
        adjustments += iso_penalty
        reasons.append("Unsupervised anomaly detection flagged transaction")

    # Output Score
    risk_score, risk_level = calculate_risk(ml_probability, adjustments)
    if ml_probability < 0.1 and adjustments == 0:
        reasons.append("No suspicious indicators detected")
        
    # Update tracker
    if behavior_tracker is not None:
        user_id = transaction_data.get("user_id", "default_user")
        behavior_tracker.add_transaction(user_id, amount)

    # Behavior metrics reporting
    behavior_info = None
    if behavior_tracker is not None:
        user_id = transaction_data.get("user_id", "default_user")
        history = behavior_tracker.get_history(user_id)
        behavior_info = {
            "recent_transactions": history,
            "average": round(sum(history) / len(history), 2) if history else 0,
            "count": len(history)
        }

    return {
        "transaction_id": transaction_data.get("transaction_id", "TX_UNKNOWN"),
        "amount": amount,
        "currency": transaction_data.get("currency", "INR"),
        "fraud_probability": round(float(ml_probability), 4),
        "rule_adjustment": adjustments,
        "risk_score": risk_score,
        "risk_level": risk_level,
        "reasons": reasons if reasons else ["Transaction appears normal"],
        "behavior": behavior_info
    }


# ============================================================
# 5. DEMO
# ============================================================

def run_demo(xgb, iso):
    print("=" * 60)
    print("Live Demo -- Pre-trained Hybrid Predictions")
    print("=" * 60)

    sample_transactions = [
        {
            "transaction_id": "TX001",
            "user_id": "USER_99",
            "Amount": 45000,
            "currency": "USD",
            "website": "quick-money.co",
            "suspicious_website": 1,
            "user_avg_amount": 5000,
            "home_country": "India",
            "transaction_country": "Nigeria",
            "home_state": "Maharashtra",
            "transaction_state": "Unknown",
            "transaction_frequency": 12,
            "hour": 22
        },
        {
            "transaction_id": "TX002",
            "user_id": "USER_99",
            "Amount": 800,
            "currency": "INR",
            "website": "amazon.in",
            "suspicious_website": 0,
            "user_avg_amount": 1200,
            "home_country": "India",
            "transaction_country": "India",
            "home_state": "Maharashtra",
            "transaction_state": "Maharashtra",
            "transaction_frequency": 2,
            "hour": 14
        },
        {
            "transaction_id": "TX003",
            "user_id": "USER_72",
            "Amount": 15000,
            "currency": "INR",
            "website": "flipkart.com",
            "suspicious_website": 0,
            "user_avg_amount": 3000,
            "home_country": "India",
            "transaction_country": "India",
            "home_state": "Maharashtra",
            "transaction_state": "Delhi",
            "transaction_frequency": 7,
            "hour": 18
        }
    ]

    for data in sample_transactions:
        res = predict_transaction(data, xgb, iso)
        
        icon = "[!!!]" if res["risk_level"] in ["High", "Medium"] else "[ OK]"
        status_text = "ALERT GENERATED" if res["risk_level"] == "High" else \
                      "REVIEW NEEDED" if res["risk_level"] == "Medium" else "APPROVED"
                      
        print(f"\n  {icon} {res['transaction_id']}")
        print(f"      Amount       : Rs.{res['amount']:,.0f} ({res['currency']})")
        print(f"      ML Prob      : {res['fraud_probability']*100:.2f}%")
        print(f"      Rule Adjust  : +{res['rule_adjustment']} pts")
        print(f"      Risk Score   : {res['risk_score']} / 100")
        print(f"      Risk Level   : {res['risk_level']}")
        print(f"      Status       : {status_text}")
        print("      Reasons      :")
        for r in res['reasons']:
            print(f"        - {r}")


# ============================================================
# 6. BEHAVIOR DEMO
# ============================================================

def demo_behavior_tracking(xgb, iso):
    print("\n" + "=" * 60)
    print("Behavior Tracking Simulation")
    print("=" * 60)
    
    tracker = UserBehaviorTracker()
    sim_amounts = [200, 300, 250, 400, 350, 5000, 25000]
    
    for i, amt in enumerate(sim_amounts):
        print(f"\n  --- Transaction {i+1}/{len(sim_amounts)} ---")
        history = tracker.get_history("USER_101")

        data = {
            "transaction_id": f"BT{i+1:02d}",
            "user_id": "USER_101",
            "Amount": amt,
            "user_avg_amount": 300,
            "currency": "USD" if amt > 10000 else "INR",
            "website": "unknown-shop.org" if amt > 10000 else "amazon.in",
            "suspicious_website": 1 if amt > 10000 else 0,
            "is_high_risk_country": 1 if amt > 10000 else 0,
            "home_country": "India",
            "transaction_country": "Russia" if amt > 10000 else "India",
            "home_state": "Maharashtra",
            "transaction_state": "Unknown" if amt > 10000 else "Maharashtra",
            "transaction_frequency": 1
        }
        res = predict_transaction(data, xgb, iso, tracker)
        
        icon = "[!!!]" if res["risk_level"] == "High" else \
               "[ ! ]" if res["risk_level"] == "Medium" else "[ OK]"
        
        print(f"  {icon} {res['transaction_id']} -> Risk: {res['risk_level']} ({res['risk_score']}/100)")
        for r in res['reasons']:
            print(f"        - {r}")


if __name__ == "__main__":
    xgb_mdl, iso_mdl = load_models()
    run_demo(xgb_mdl, iso_mdl)
    demo_behavior_tracking(xgb_mdl, iso_mdl)
    print("\n[OK] Fraud Detection Engine Online. Listening for transactions...")
