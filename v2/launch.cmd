@echo off
REM ===== gomoku v2 launcher =====
REM 1) Jump to the folder containing this file (works even if started elsewhere).
cd /d "%~dp0"

REM 2) Tell Python where our package lives: <this folder>\src
set PYTHONPATH=%~dp0src

REM 3) Show the address to open in a browser.
echo [gomoku v2] backend running at: http://127.0.0.1:8000/games/demo
REM 4) How to stop it.
echo Press Ctrl+C in this window to stop.

REM 5) Start the HTTP server (module gomoku_v2.server). This blocks until stopped.
python -m gomoku_v2.server

REM 6) If the server exits with an error, keep the window open so you can read it.
pause
