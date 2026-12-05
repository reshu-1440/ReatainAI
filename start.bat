@echo off
setlocal EnableExtensions
cd /d "%~dp0"

echo ==================================================
echo   RetainAI - Preflight Check ^& Launcher
echo ==================================================

set "NEEDS_SETUP=0"

if not exist ".venv\Scripts\python.exe" set "NEEDS_SETUP=1"
if not exist ".venv\Scripts\uvicorn.exe" set "NEEDS_SETUP=1"
if not exist "frontend\node_modules" set "NEEDS_SETUP=1"
if not exist ".env" set "NEEDS_SETUP=1"
if not exist "artifacts\retainai_model_v1.joblib" set "NEEDS_SETUP=1"
if not exist "artifacts\reference_profile_v1.json" set "NEEDS_SETUP=1"

if "%NEEDS_SETUP%"=="1" (
    echo [INFO] Missing prerequisites or artifacts detected. Running setup.bat...
    call "%~dp0setup.bat"
    if errorlevel 1 (
        echo [ERROR] Setup failed. Fix the error above and re-run start.bat.
        exit /b 1
    )
) else (
    REM Verify core Python imports are present even if .venv exists
    ".venv\Scripts\python.exe" -c "import fastapi, uvicorn, sqlalchemy, alembic, xgboost, sklearn, httpx" >nul 2>&1
    if errorlevel 1 (
        echo [INFO] Some Python packages are missing. Running setup.bat...
        call "%~dp0setup.bat"
        if errorlevel 1 exit /b 1
    )
)

echo [INFO] Ensuring database schema is migrated...
".venv\Scripts\alembic.exe" upgrade head
if errorlevel 1 (
    echo [ERROR] Cannot connect to DATABASE_URL from .env.
    echo         Start PostgreSQL or switch DATABASE_URL to sqlite:///artifacts/retainai_local.db in .env.
    exit /b 1
)

echo [INFO] Launching RetainAI services...
start "RetainAI FastAPI (:8000)" /D "%~dp0" cmd /k ".venv\Scripts\python.exe -m uvicorn src.api.main:app --host 127.0.0.1 --port 8000"
start "RetainAI BFF (:8001)" /D "%~dp0" cmd /k ".venv\Scripts\python.exe -m uvicorn src.bff.main:app --host 127.0.0.1 --port 8001"
start "RetainAI Frontend (:5173)" /D "%~dp0frontend" cmd /k "npm run dev"

timeout /t 3 /nobreak >nul
start "" "http://localhost:5173"

echo.
echo RetainAI is starting:
echo   - Frontend UI : http://localhost:5173
echo   - BFF Proxy   : http://localhost:8001/bff/health
echo   - FastAPI Docs: http://localhost:8000/docs
endlocal
exit /b 0
