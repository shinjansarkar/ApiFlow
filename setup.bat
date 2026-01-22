@echo off
REM Quick Start Script for API Documentation Guard (Windows)

echo ========================================
echo API Documentation Guard Setup
echo ========================================
echo.

echo [1/5] Checking Python version...
python --version
if errorlevel 1 (
    echo ERROR: Python not found. Please install Python 3.10+
    exit /b 1
)
echo.

echo [2/5] Creating virtual environment...
python -m venv venv
echo.

echo [3/5] Activating virtual environment...
call venv\Scripts\activate.bat
echo.

echo [4/5] Installing Python dependencies...
pip install -r requirements.txt
echo.

echo [5/5] Installing Node.js dependencies...
npm install
echo.

echo Setting up environment file...
if not exist .env (
    copy .env.example .env
    echo Created .env file - please configure your webhooks
) else (
    echo .env file already exists, skipping...
)
echo.

echo ========================================
echo Setup Complete!
echo ========================================
echo.
echo Next steps:
echo 1. Edit .env file with your webhook URLs (optional)
echo 2. Run the API: python -m api.index
echo 3. Open browser: http://localhost:8000/
echo 4. Test drift: http://localhost:8000/api/users/broken
echo.
echo Happy coding!
echo.
pause
