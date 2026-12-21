@echo off
title SwasthyaSahayak - Healthcare Navigator
chcp 65001 >nul
cd /d "%~dp0"

echo ==========================================================
echo   SwasthyaSahayak - Healthcare Navigator
echo   Backend: http://localhost:8000   Frontend: http://localhost:5173
echo ==========================================================

REM ---------- 1. Check Node ----------
where node >nul 2>nul
if errorlevel 1 (
    echo [ERROR] Node.js not found. Install Node.js 22+ from https://nodejs.org
    pause
    exit /b 1
)

REM ---------- 2. Check Python venv ----------
if not exist ".venv\Scripts\python.exe" (
    echo [SETUP] Creating Python virtual environment...
    python -m venv .venv
    if errorlevel 1 (
        echo [ERROR] Could not create venv. Install Python 3.12+ from https://python.org
        pause
        exit /b 1
    )
    echo [SETUP] Installing backend dependencies...
    .venv\Scripts\pip.exe install -r backend\requirements-dev.txt
)

REM ---------- 3. Check frontend deps ----------
if not exist "frontend\node_modules" (
    echo [SETUP] Installing frontend dependencies...
    pushd frontend
    call npm install
    popd
)

REM ---------- 4. Check database ----------
if not exist "backend\healthcare.db" (
    echo [SETUP] First run: seeding database with real Bhopal data...
    .venv\Scripts\python.exe scripts\reset.py
    .venv\Scripts\python.exe scripts\import_all.py --force-snapshot
    .venv\Scripts\python.exe scripts\train_all.py
    .venv\Scripts\python.exe scripts\create_admin.py --email admin@navigator.local --password "AdminSecurePass2026!" --name "Lead Administrator"
    .venv\Scripts\python.exe scripts\seed_demo.py
)

echo.
echo [1/2] Starting Backend (FastAPI) on port 8000 ...
start "SwasthyaSahayak - Backend :8000" cmd /k "cd /d %~dp0backend && ..\.venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload"

timeout /t 3 /nobreak >nul

echo [2/2] Starting Frontend (Vite) on port 5173 ...
start "SwasthyaSahayak - Frontend :5173" cmd /k "cd /d %~dp0frontend && npm run dev"

timeout /t 4 /nobreak >nul

echo.
echo ==========================================================
echo   READY!  Open in browser:  http://localhost:5173
echo   Hindi is the default language. Emergency: 112 / 108 / 104
echo   Close these two black windows to stop the app.
echo ==========================================================
start "" http://localhost:5173
pause
