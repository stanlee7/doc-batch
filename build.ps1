# LocalDoc AI - 단일 실행파일 빌드 (PyInstaller)
# 사용: powershell -ExecutionPolicy Bypass -File build.ps1
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

python -m PyInstaller --noconfirm --clean `
  --onefile --windowed `
  --name "DocBatch" `
  --collect-all pypdfium2 `
  --collect-all pypdfium2_raw `
  --collect-all pyhwpx `
  --collect-submodules win32com `
  --hidden-import win32timezone `
  --hidden-import pythoncom `
  --hidden-import pywintypes `
  --exclude-module numba `
  --exclude-module scipy `
  --exclude-module matplotlib `
  --exclude-module IPython `
  --exclude-module notebook `
  --exclude-module PyQt5 `
  --exclude-module PySide2 `
  app.py
# 주의: pyhwpx가 pandas/numpy를 import하므로 pandas는 제외하면 안 됨(HWP 추출 깨짐).

Write-Host "`n빌드 완료 -> dist\DocBatch.exe"
