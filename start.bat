@echo off
REM ===== Belagavi CityPulse - one-click launcher (Windows) =====
REM Run from the project root (the folder that contains "backend" and "frontend").
setlocal
cd /d "%~dp0"

where python >nul 2>nul || (echo [ERROR] Python not found. Install Python 3.12 from python.org and tick "Add to PATH". & pause & exit /b 1)
where npm    >nul 2>nul || (echo [ERROR] Node.js not found. Install it from nodejs.org. & pause & exit /b 1)

if not exist backend\.venv\Scripts\python.exe (
  echo [1/3] Creating backend environment - first run only, a few minutes...
  python -m venv backend\.venv || (pause & exit /b 1)
  REM ultralytics (camera vehicle detection) is optional and multi-GB - skipped. See README to enable.
  findstr /v /i "ultralytics" backend\requirements.txt > backend\req_tmp.txt
  backend\.venv\Scripts\python -m pip install -r backend\req_tmp.txt || (pause & exit /b 1)
  del backend\req_tmp.txt
)
if not exist backend\.env copy backend\.env.example backend\.env >nul
if not exist frontend\.env.local copy frontend\.env.example frontend\.env.local >nul
if not exist frontend\node_modules\gsap (
  echo [2/3] Installing frontend packages - first run only, can take ~5 minutes...
  pushd frontend
  call npm install --no-audit --no-fund || (popd & pause & exit /b 1)
  popd
)

echo [3/3] Starting servers...
start "CityPulse BACKEND :4010" cmd /k "cd /d %~dp0backend && .venv\Scripts\python -m uvicorn app.main:app --port 4010"
start "CityPulse FRONTEND :3010" cmd /k "cd /d %~dp0frontend && npm run dev"
echo.
echo   Backend API docs : http://localhost:4010/docs
echo   App              : http://localhost:3010   (first page load takes ~30s while it compiles)
timeout /t 20 >nul
start http://localhost:3010
