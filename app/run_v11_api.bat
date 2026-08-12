@echo off

title Forex Trading Pro v11.0.1

echo ============================================
echo FOREX TRADING PRO v11.0.1
echo Live Market API
echo ============================================
echo.
echo Keep MetaTrader 5 Desktop open and logged in.
echo.
echo Dashboard/API:
echo http://127.0.0.1:8099
echo.
echo API Docs:
echo http://127.0.0.1:8099/docs
echo.
echo Press CTRL+C to stop.
echo.

python -m uvicorn app.main:app --host 127.0.0.1 --port 8099 --reload

pause