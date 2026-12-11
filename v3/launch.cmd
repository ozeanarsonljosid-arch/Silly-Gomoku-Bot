@echo off
REM gomoku v3 一键启动（Windows）
REM 用法：双击，或在 cmd 里运行 launch.cmd [端口]
cd /d "%~dp0"
set "PYTHONPATH=%~dp0src"
REM uv 缓存默认放在项目内，避免写用户目录（也可由环境变量覆盖）
if "%UV_CACHE_DIR%"=="" set "UV_CACHE_DIR=%~dp0.uv-cache"
if not "%~1"=="" set "GOMOKU_PORT=%~1"
if "%GOMOKU_PORT%"=="" set "GOMOKU_PORT=8000"
echo [gomoku v3] open in browser: http://127.0.0.1:%GOMOKU_PORT%/
echo Press Ctrl+C in this window to stop.
where uv >nul 2>nul
if %ERRORLEVEL%==0 (
    uv run python -m gomoku3.api.server
) else (
    python -m gomoku3.api.server
)
REM 服务异常退出时保留窗口，方便看报错
pause
