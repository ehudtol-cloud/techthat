# Starts the backend (FastAPI/uvicorn) and frontend (Next.js) dev servers,
# each in its own PowerShell window. Run from anywhere:
#   powershell -ExecutionPolicy Bypass -File .\dev.ps1

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path

# --- Backend: uvicorn from the backend venv ---
$backendDir = Join-Path $root "backend"
$backendCmd = "Set-Location '$backendDir'; .\.venv\Scripts\python.exe -m uvicorn app.main:app --reload"
Start-Process powershell -ArgumentList "-NoExit", "-Command", $backendCmd

# --- Frontend: Next.js dev server ---
$frontendDir = Join-Path $root "frontend"
$frontendCmd = "Set-Location '$frontendDir'; npm run dev"
Start-Process powershell -ArgumentList "-NoExit", "-Command", $frontendCmd

Write-Host "Started backend  -> http://localhost:8000  (docs: /docs)"
Write-Host "Started frontend -> http://localhost:3000"
Write-Host "Close each server window (or Ctrl+C inside it) to stop."
