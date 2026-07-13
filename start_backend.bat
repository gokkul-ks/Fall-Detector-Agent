@echo off
title CareGuard AI Backend Server
echo ==============================================
echo   Starting CareGuard AI FastAPI Backend Server
echo   Running on http://127.0.0.1:8000
echo ==============================================
cd backend
.venv\Scripts\python.exe -m uvicorn main:app --reload --host 127.0.0.1 --port 8000
pause
