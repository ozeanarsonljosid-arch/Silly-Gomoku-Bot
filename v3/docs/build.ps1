# 编译 02-model.tex 并清理所有中间文件
# 用法（在 v3 目录下）：
#   powershell -ExecutionPolicy Bypass -File docs\build.ps1
# 只提交 .tex 和 .pdf；预览图与中间文件都不入库。

$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

for ($i = 1; $i -le 2; $i++) {
    & xelatex -interaction=nonstopmode -halt-on-error 02-model.tex | Out-Null
    if ($LASTEXITCODE -ne 0) {
        Write-Host "[docs] xelatex failed" -ForegroundColor Red
        exit 1
    }
}

Remove-Item -ErrorAction SilentlyContinue *.aux, *.log, *.out, *.toc
Write-Host "[docs] built 02-model.pdf (intermediates removed)" -ForegroundColor Green
