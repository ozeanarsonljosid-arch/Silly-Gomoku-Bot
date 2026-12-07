# 从任意目录启动后端：脚本会自己跳到项目根目录
# 用法：& "D:\...\gomoku-dp\scripts\dev-backend.ps1"

$root = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $root
Write-Host "[dev] 当前目录: $root"
Write-Host "[dev] 启动后端（8000）... 按 Ctrl+C 停止"

python src\gomoku_dp\server.py
