# Neural Nexus — Real-Time Financial Fraud Detection System

**LIVE DEMO** : - https://fraud-detection-system-5yd0.onrender.com/

**Neural Nexus** is a premium, production-ready hybrid fraud detection platform built for the NeoFuture 2026 Hackathon. It evaluates real-time financial transactions, providing instantaneous risk scoring, behavioral anomaly detection, and cross-border threat monitoring.

![Neural Nexus Application Overview](https://img.shields.io/badge/Status-Active-success) ![Python](https://img.shields.io/badge/Python-3.8+-blue.svg) ![Flask](https://img.shields.io/badge/Framework-Flask%20%7C%20JS-lightgrey.svg)

## 🚀 Features

*   **Hybrid Machine Learning Engine:** Uses XGBoost for supervised pattern classification and Isolation Forest for unsupervised anomaly detection. 
*   **Intelligent Heuristics & Rules:** Analyzes factors such as currency mismatches, late-night transactions, and inter-state cross-border behaviors to catch nuanced fraud attempts.
*   **Zero-Shot Fallback:** Ensures the system remains highly available even if large ML model weights are unavailable, automatically switching to a mathematical scoring mechanism.
*   **Dynamic Website Trust Validation:** Verifies merchant reliability against known safe platforms and suspicious storefronts.
*   **Behavioral Tracking Engine:** Continuously tracks user spending habits to instantly identify dangerous account velocity variations or account takeovers.
*   **High-Performance Backend:** A fast Flask/REST API protected by JWT Authentication and coupled with SQLite for robust transaction logging.
*   **Premium Interactive Dashboard:** Features a stunning "Glassmorphism" light & dark UI, complete with trend charts, risk distributions, and alerts.

## 🛠 Tech Stack

*   **Frontend:** Vanilla HTML5, CSS3 (Custom Design System), JavaScript (ES6+ SPA routing).
*   **Backend:** Python, Flask, PyJWT.
*   **Database:** SQLite.
*   **Machine Learning:** Scikit-Learn, XGBoost, Numpy, Pandas.

## 💻 Local Installation & Setup

1.  **Clone the repository:**
    ```bash
    git clone https://github.com/essakkipandiant-git/Fraud-Detection-System-.git
    cd Fraud-Detection-System-
    ```

2.  **Create a virtual environment (Optional but Recommended):**
    ```bash
    python -m venv venv
    # Windows:
    .\venv\Scripts\activate
    # macOS/Linux:
    source venv/bin/activate
    ```

3.  **Install exactly required dependencies:**
    ```bash
    pip install -r requirements.txt
    ```

4.  **Run the application locally:**
    Includes a convenient Windows Batch file for one-click launch:
    ```cmd
    start.bat
    ```
    *Or manually launch the API:*
    ```bash
    python app.py
    ```

5.  **Access the application:**
    Open your web browser and navigate to `http://localhost:5000`

## ☁️ Cloud Deployment (Render)

The platform is strictly optimized for simple, single-click deployment on platforms like Render.

1. Create a New **Web Service** on Render.
2. Link your GitHub fork/repository.
3. Use the following configuration:
    *   **Environment:** `Python 3`
    *   **Build Command:** `pip install -r requirements.txt`
    *   **Start Command:** `gunicorn app:app`
4. Deploy! The app will serve both your API endpoints and Frontend Static Files natively.

## 🤝 Contribution Guidelines

Contributions, issues, and feature requests are welcome. Feel free to check the [issues page](https://github.com/essakkipandiant-git/Fraud-Detection-System-/issues).

---
*Created by the Neural Nexus Team.*
