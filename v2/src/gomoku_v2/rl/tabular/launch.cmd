@echo off
cd /d "%~dp0"
REM PYTHONPATH: three levels up = v2/src
set PYTHONPATH=%~dp0..\..\..
REM 3x3 tabular RL sandbox. Part five. Port 8100.
echo [lab/tabular] starting on http://127.0.0.1:8100/
python -m gomoku_v2.rl.tabular.server
pause
