@echo off
cd /d "%~dp0"
set PYTHONPATH=%~dp0src
REM Separate little app for the 3x3 tabular RL sandbox. Port 8100.
echo [lab] starting on http://127.0.0.1:8100/
python -m gomoku_v2.rl.tabular.server
pause