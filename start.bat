@echo off
echo ======================================
echo   Neural Nexus - Fraud Detection System
echo   Starting server...
echo ======================================
echo.

REM Install dependencies
pip install flask flask-cors PyJWT numpy pandas xgboost scikit-learn joblib 2>nul

echo.
echo Starting Neural Nexus API on http://localhost:5000
echo.

python app.py

pause
