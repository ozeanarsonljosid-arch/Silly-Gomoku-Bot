@echo off
setlocal
cd /d "%~dp0"

echo ============================================
echo   Gomoku DP  -  start everything
echo ============================================
echo.

echo [1/3] backend   http://127.0.0.1:8000
start "gomoku-backend" cmd /k python "src\gomoku_dp\server.py"
timeout /t 2 /nobreak >nul

echo [2/3] frontend  http://127.0.0.1:5173
start "gomoku-frontend" cmd /k python -m http.server 5173 --directory web --bind 127.0.0.1
timeout /t 2 /nobreak >nul

echo [3/3] opening browser...
start "" http://127.0.0.1:5173

echo.
echo Two windows opened. To stop everything: close those two windows.
timeout /t 6 /nobreak >nul
endlocal
