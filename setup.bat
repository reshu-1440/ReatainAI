@echo off
setlocal EnableExtensions
cd /d "%~dp0"

echo ==================================================
echo   RetainAI - First-Time Project Setup (Windows)
echo ==================================================

REM 1. Check Python and Node.js prerequisites
where python >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python is not installed or not on PATH. Install Python 3.11+ first.
    exit /b 1
)

where npm >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Node.js / npm is not installed or not on PATH. Install Node.js 20+ first.
    exit /b 1
)

REM 2. Create virtual environment if missing
if not exist ".venv\Scripts\python.exe" (
    echo [1/6] Creating Python virtual environment .venv...
    python -m venv .venv
    if errorlevel 1 exit /b 1
) else (
    echo [1/6] Virtual environment .venv already exists.
)

REM 3. Install/verify Python dependencies (skip PyPI network call if all packages already import)
echo [2/6] Checking Python dependencies...
".venv\Scripts\python.exe" -c "import fastapi, uvicorn, pydantic, dotenv, sqlalchemy, alembic, psycopg2, httpx, joblib, numpy, pandas, sklearn, xgboost, pytest, mlflow, matplotlib, kagglehub" >nul 2>&1
if errorlevel 1 (
    echo       Installing missing Python dependencies from requirements.txt...
    ".venv\Scripts\python.exe" -m pip install --upgrade pip --quiet
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt
    if errorlevel 1 exit /b 1
) else (
    echo       All Python dependencies are already installed.
)

REM 4. Install/verify Frontend npm packages
echo [3/6] Checking frontend npm packages...
if not exist "frontend\node_modules" (
    echo       Installing frontend npm packages...
    call npm install --prefix frontend
    if errorlevel 1 exit /b 1
) else (
    echo       frontend\node_modules already present.
)

REM 5. Create .env from .env.example if missing
if not exist ".env" (
    echo [4/6] Creating .env from .env.example...
    copy /Y ".env.example" ".env" >nul
    echo       [NOTE] Review .env and set DATABASE_URL and secrets before production use.
) else (
    echo [4/6] .env already exists ^(kept unchanged^).
)

REM 6. Ensure processed splits, trained model v1, and drift reference profile exist
echo [5/6] Checking ML artifacts...
if not exist "data\processed\train.csv" (
    echo       Preparing stratified train/val/test splits...
    ".venv\Scripts\python.exe" -m src.prepare_data
    if errorlevel 1 exit /b 1
)
if not exist "artifacts\retainai_model_v1.joblib" (
    echo       Training and evaluating RetainAI model v1...
    ".venv\Scripts\python.exe" -m src.train_models
    if errorlevel 1 exit /b 1
    ".venv\Scripts\python.exe" -m src.evaluate_model
    if errorlevel 1 exit /b 1
)
if not exist "artifacts\reference_profile_v1.json" (
    echo       Generating drift monitoring reference profile...
    ".venv\Scripts\python.exe" -m src.monitoring.drift
    if errorlevel 1 exit /b 1
)
if not exist "artifacts\models\registry.json" (
    echo       Packaging multi-model registry...
    ".venv\Scripts\python.exe" -m src.package_registry
    if errorlevel 1 exit /b 1
)
echo       ML artifacts verified.

REM 7. Apply database migrations (non-fatal warning if Postgres is not running yet)
echo [6/6] Running Alembic database migrations...
".venv\Scripts\alembic.exe" upgrade head
if errorlevel 1 (
    echo [WARN] Database migration did not complete. Check DATABASE_URL in .env or ensure PostgreSQL is running.
) else (
    echo       Database schema is up to date.
)

echo.
echo ==================================================
echo   Setup Complete! Run start.bat to launch RetainAI
echo ==================================================
endlocal
exit /b 0
