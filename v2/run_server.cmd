@echo off
cd /d "%~dp0"
set PYTHONPATH=%~dp0src
echo [gomoku v2] backend starting...
echo Open in browser: http://127.0.0.1:8000/games/demo
echo Press Ctrl+C to stop.
python -m gomoku_v2.server
pause