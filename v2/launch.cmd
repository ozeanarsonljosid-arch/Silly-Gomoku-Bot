@echo off
cd /d "%~dp0"
set PYTHONPATH=%~dp0src
REM 1) Show the address. Open it in a browser to play.
echo [gomoku v2] open in browser: http://127.0.0.1:8000/
REM 2) How to stop the server.
echo Press Ctrl+C in this window to stop.
REM 3) Start the HTTP server (module gomoku_v2.server). Blocks until stopped.
python -m gomoku_v2.server
REM 4) Keep the window open if the server crashed, so the error stays readable.
pause