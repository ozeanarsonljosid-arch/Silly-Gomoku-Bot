# 从任意目录启动前端静态服务：脚本会自己跳到项目根目录
# 用法：& "D:\...\gomoku-dp\scripts\dev-frontend.ps1"

$root = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $root
Write-Host "[dev] 当前目录: $root"
Write-Host "[dev] 启动前端（5173）... 按 Ctrl+C 停止"

python -m http.server 5173 --directory web --bind 127.0.0.1
