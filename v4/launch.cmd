@echo off
chcp 65001 >nul
setlocal EnableExtensions

rem Ozean-v4 launcher
rem 用法：
rem   launch.cmd          -> http://127.0.0.1:8000/
rem   launch.cmd 8123     -> http://127.0.0.1:8123/

cd /d "%~dp0"

rem 让 python -m ozean_v4 找到 src/ 下的包
set "PYTHONPATH=%~dp0src"

rem 端口：第一个参数，默认 8000
set "OZEAN_PORT=%~1"
if not defined OZEAN_PORT set "OZEAN_PORT=8000"

rem 避免 uv 缓存目录权限问题
if not defined UV_CACHE_DIR set "UV_CACHE_DIR=%~dp0.uv-cache"

echo ============================================
echo  Ozean-v4  五子棋（小 CNN + MCTS）
echo  打开：http://127.0.0.1:%OZEAN_PORT%/
echo  关闭窗口或按 Ctrl+C 停止服务器
echo ============================================
echo.

rem 2 秒后自动打开浏览器（设置 OZEAN_NO_BROWSER=1 可禁用）
if not defined OZEAN_NO_BROWSER (
  start "" powershell -NoProfile -WindowStyle Hidden -Command "Start-Sleep -Seconds 2; Start-Process 'http://127.0.0.1:%OZEAN_PORT%/'"
)

rem 优先使用系统 Python（若它已经有 torch）
python -c "import torch" >nul 2>nul
if not errorlevel 1 (
    python -m ozean_v4.api.server
    goto done
)

rem 系统 Python 没有 torch，再尝试 uv 环境
where uv >nul 2>nul
if errorlevel 1 (
    echo [错误] 找不到可用的 Python/torch，也没有 uv。
    echo 请先安装 Python 3.12+ 和 torch，或运行：uv sync
    pause
    exit /b 1
)

uv run python -m ozean_v4.api.server

:done
if errorlevel 1 pause
endlocal
