"""
=============================================================
Neural Nexus — Database Manager (SQLite)
=============================================================
Zero-dependency persistent storage for users, transactions,
and behavioral learning data.
=============================================================
"""

import sqlite3
import os
import json
import hashlib
import secrets
from datetime import datetime
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "neural_nexus.db"


def get_connection():
    """Get a database connection with row factory."""
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_db():
    """Initialize database tables."""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            home_country TEXT DEFAULT 'India',
            home_state TEXT DEFAULT 'Maharashtra',
            created_at TEXT DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            txn_id TEXT NOT NULL,
            amount REAL NOT NULL,
            currency TEXT DEFAULT 'INR',
            website TEXT DEFAULT '',
            product_rating REAL DEFAULT 0,
            product_reviews INTEGER DEFAULT 0,
            transaction_country TEXT DEFAULT 'India',
            transaction_state TEXT DEFAULT '',
            risk_score REAL DEFAULT 0,
            risk_level TEXT DEFAULT 'Low',
            fraud_probability REAL DEFAULT 0,
            reasons TEXT DEFAULT '[]',
            created_at TEXT DEFAULT (datetime('now')),
            FOREIGN KEY (user_id) REFERENCES users(id)
        );

        CREATE INDEX IF NOT EXISTS idx_transactions_user
            ON transactions(user_id);
        CREATE INDEX IF NOT EXISTS idx_transactions_created
            ON transactions(created_at);
    """)

    conn.commit()
    conn.close()


# ============================================================
# USER MANAGEMENT
# ============================================================

def hash_password(password):
    """Hash password with salt using SHA-256."""
    salt = secrets.token_hex(16)
    hashed = hashlib.sha256((salt + password).encode()).hexdigest()
    return f"{salt}${hashed}"


def verify_password(stored_hash, password):
    """Verify a password against stored hash."""
    try:
        salt, hashed = stored_hash.split("$")
        return hashlib.sha256((salt + password).encode()).hexdigest() == hashed
    except (ValueError, AttributeError):
        return False


def create_user(username, email, password):
    """Create a new user. Returns user dict or None if exists."""
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO users (username, email, password_hash) VALUES (?, ?, ?)",
            (username.strip(), email.strip().lower(), hash_password(password))
        )
        conn.commit()
        user_id = cursor.lastrowid
        return {
            "id": user_id,
            "username": username.strip(),
            "email": email.strip().lower()
        }
    except sqlite3.IntegrityError:
        return None
    finally:
        conn.close()


def authenticate_user(username, password):
    """Authenticate user. Returns user dict or None."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, username, email, password_hash FROM users WHERE username = ?",
        (username.strip(),)
    )
    row = cursor.fetchone()
    conn.close()

    if row and verify_password(row["password_hash"], password):
        return {
            "id": row["id"],
            "username": row["username"],
            "email": row["email"]
        }
    return None


def get_user_by_id(user_id):
    """Get user by ID."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, username, email, home_country, home_state, created_at FROM users WHERE id = ?",
        (user_id,)
    )
    row = cursor.fetchone()
    conn.close()
    if row:
        return dict(row)
    return None


# ============================================================
# TRANSACTION STORAGE
# ============================================================

def save_transaction(user_id, result):
    """Save a transaction result to the database."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO transactions
            (user_id, txn_id, amount, currency, website,
             product_rating, product_reviews,
             transaction_country, transaction_state,
             risk_score, risk_level, fraud_probability, reasons)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        user_id,
        result.get("transaction_id", ""),
        result.get("amount", 0),
        result.get("currency", "INR"),
        result.get("website", ""),
        result.get("product_rating", 0),
        result.get("product_reviews", 0),
        result.get("transaction_country", "India"),
        result.get("transaction_state", ""),
        result.get("risk_score", 0),
        result.get("risk_level", "Low"),
        result.get("fraud_probability", 0),
        json.dumps(result.get("reasons", []))
    ))
    conn.commit()
    conn.close()


def get_user_transactions(user_id, limit=50):
    """Get recent transactions for a user."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT * FROM transactions
        WHERE user_id = ?
        ORDER BY created_at DESC
        LIMIT ?
    """, (user_id, limit))
    rows = cursor.fetchall()
    conn.close()

    results = []
    for row in rows:
        d = dict(row)
        d["reasons"] = json.loads(d.get("reasons", "[]"))
        results.append(d)
    return results


def get_user_avg_amount(user_id):
    """Get the user's average transaction amount."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT AVG(amount) as avg_amount, COUNT(*) as count FROM transactions WHERE user_id = ?",
        (user_id,)
    )
    row = cursor.fetchone()
    conn.close()
    if row and row["avg_amount"]:
        return round(row["avg_amount"], 2)
    return 0


def get_recent_amounts(user_id, limit=5):
    """Get the last N transaction amounts for behavior tracking."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT amount FROM transactions
        WHERE user_id = ?
        ORDER BY created_at DESC
        LIMIT ?
    """, (user_id, limit))
    rows = cursor.fetchall()
    conn.close()
    return [row["amount"] for row in reversed(rows)]


def get_dashboard_stats(user_id):
    """Get dashboard statistics for a user."""
    conn = get_connection()
    cursor = conn.cursor()

    # Total transactions
    cursor.execute(
        "SELECT COUNT(*) as total FROM transactions WHERE user_id = ?",
        (user_id,)
    )
    total = cursor.fetchone()["total"]

    # Risk distribution
    cursor.execute("""
        SELECT risk_level, COUNT(*) as count FROM transactions
        WHERE user_id = ?
        GROUP BY risk_level
    """, (user_id,))
    risk_dist = {row["risk_level"]: row["count"] for row in cursor.fetchall()}

    # Average risk score
    cursor.execute(
        "SELECT AVG(risk_score) as avg_risk FROM transactions WHERE user_id = ?",
        (user_id,)
    )
    avg_risk_row = cursor.fetchone()
    avg_risk = round(avg_risk_row["avg_risk"], 1) if avg_risk_row["avg_risk"] else 0

    # Average amount
    cursor.execute(
        "SELECT AVG(amount) as avg_amount FROM transactions WHERE user_id = ?",
        (user_id,)
    )
    avg_amount_row = cursor.fetchone()
    avg_amount = round(avg_amount_row["avg_amount"], 2) if avg_amount_row["avg_amount"] else 0

    # Recent alerts (high risk)
    cursor.execute("""
        SELECT txn_id, amount, currency, risk_score, risk_level, reasons, created_at
        FROM transactions
        WHERE user_id = ? AND risk_level IN ('High', 'Medium')
        ORDER BY created_at DESC
        LIMIT 5
    """, (user_id,))
    alerts = []
    for row in cursor.fetchall():
        d = dict(row)
        d["reasons"] = json.loads(d.get("reasons", "[]"))
        alerts.append(d)

    # Last 10 risk scores for trend chart
    cursor.execute("""
        SELECT risk_score, created_at FROM transactions
        WHERE user_id = ?
        ORDER BY created_at DESC
        LIMIT 10
    """, (user_id,))
    trend = [{"score": row["risk_score"], "date": row["created_at"]} for row in reversed(cursor.fetchall())]

    conn.close()

    return {
        "total_transactions": total,
        "risk_distribution": {
            "Low": risk_dist.get("Low", 0),
            "Medium": risk_dist.get("Medium", 0),
            "High": risk_dist.get("High", 0)
        },
        "avg_risk_score": avg_risk,
        "avg_amount": avg_amount,
        "recent_alerts": alerts,
        "risk_trend": trend
    }


# Initialize on import
init_db()
