# 编译 C++ 内核：native\score.cpp -> native\gomoku_kernel.dll
#
# 用法（在 v2 目录下）：
#     powershell -ExecutionPolicy Bypass -File native\build.ps1
#
# 需要：g++（MinGW / MSYS2 UCRT64 均可）
# 产物：native\gomoku_kernel.dll（不入库，.gitignore 已排除）
#
# 几个编译参数的含义：
#   -O2                       优化级别 2：循环密集，优化收益明显
#   -shared                   产出动态库（.dll），不是可执行文件
#   -static -static-libgcc
#   -static-libstdc++         把 C/C++ 运行库静态链进 dll，
#                             否则 Python 加载时会找不到 libstdc++ 等依赖
#   -o <目标> <源文件>        输出路径与输入

$ErrorActionPreference = "Stop"

# 脚本所在目录（即 v2\native）
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$source = Join-Path $here "score.cpp"
$target = Join-Path $here "gomoku_kernel.dll"

# 没有编译器时不报错退出：Python 侧会自动退回纯 Python 实现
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
