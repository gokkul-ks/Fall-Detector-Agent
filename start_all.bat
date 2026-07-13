@echo off
title CareGuard AI Suite Launcher
echo ===================================================
echo   Starting CareGuard AI Suite (Backend + Frontend)
echo ===================================================
start cmd /k "title CareGuard AI Backend && echo Starting Backend... && cd backend && .venv\Scripts\python.exe -m uvicorn main:app --reload --host 127.0.0.1 --port 8000"
start cmd /k "title CareGuard AI Frontend && echo Starting Frontend... && cd frontend && npm start"
