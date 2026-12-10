# 编译 C++ 内核（Windows + MinGW/UCRT64 的 g++）。
#
#   powershell -ExecutionPolicy Bypass -File native\build.ps1
#
# 产物：native\gomoku_kernel.dll（不提交，.gitignore 已排除）

$ErrorActionPreference = "Stop"
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$source = Join-Path $here "score.cpp"
$target = Join-Path $here "gomoku_kernel.dll"

if (-not (Get-Command g++ -ErrorAction SilentlyContinue)) {
    Write-Host "[native] g++ not found; the Python fallback will be used." -ForegroundColor Yellow
    exit 1
}

& g++ -O2 -shared -static -static-libgcc -static-libstdc++ -o $target $source
if ($LASTEXITCODE -ne 0) {
    Write-Host "[native] build failed" -ForegroundColor Red
    exit 1
}

$size = (Get-Item $target).Length
Write-Host "[native] built $target ($size bytes)" -ForegroundColor Green
