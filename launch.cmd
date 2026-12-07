@echo off
setlocal
cd /d "%~dp0"

echo ============================================
echo   Gomoku DP  -  start everything
echo ============================================
echo.

echo [0/3] 清理占用 8000 / 5173 的旧进程...
for /f "tokens=5" %%a in ('netstat -ano ^| findstr ":8000" ^| findstr "LISTENING"') do taskkill /PID %%a /F >nul 2>&1
for /f "tokens=5" %%a in ('netstat -ano ^| findstr ":5173" ^| findstr "LISTENING"') do taskkill /PID %%a /F >nul 2>&1
echo       done.
echo.

echo [1/3] backend   http://127.0.0.1:8000
start "gomoku-backend" cmd /k python "src\gomoku_dp\server.py"
timeout /t 2 /nobreak >nul

echo [2/3] frontend  http://127.0.0.1:5173  (no-cache)
start "gomoku-frontend" cmd /k python "scripts\serve_web.py"
timeout /t 2 /nobreak >nul

echo [3/3] opening browser...
start "" http://127.0.0.1:5173

echo.
echo 两个窗口已打开。要停止：关掉那两个窗口。
echo 如果页面还是旧的：Ctrl + Shift + R 强制刷新一次。
timeout /t 6 /nobreak >nul
endlocal
