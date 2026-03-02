# start_all.ps1 - Start Char Siu Project
param()

$root = Split-Path -Parent $MyInvocation.MyCommand.Definition

# Clean ports
Write-Host "Cleaning ports..."
$conn8000 = Get-NetTCPConnection -LocalPort 8000 -ErrorAction SilentlyContinue
if ($conn8000 -ne $null) {
    Stop-Process -Id $conn8000.OwningProcess -Force -ErrorAction SilentlyContinue
}
$conn5173 = Get-NetTCPConnection -LocalPort 5173 -ErrorAction SilentlyContinue
if ($conn5173 -ne $null) {
    Stop-Process -Id $conn5173.OwningProcess -Force -ErrorAction SilentlyContinue
}

Start-Sleep -Seconds 1

# Start backend
$backendDir = Join-Path $root 'backend'
$venvPython = Join-Path $backendDir '.venv\Scripts\python.exe'

$backendExists = Test-Path $venvPython
if ($backendExists -eq $true) {
    $pythonExe = Join-Path $root 'backend\.venv\Scripts\python.exe'
    $cmd = "& `"$pythonExe`" -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload"
    Start-Process powershell -ArgumentList "-NoProfile","-NoExit","-Command","$cmd" -WorkingDirectory $backendDir
    Write-Host "Backend started: http://localhost:8000" -ForegroundColor Green
}
if ($backendExists -eq $false) {
    Write-Host ".venv not found in $backendDir. Please create venv and install dependencies." -ForegroundColor Yellow
}

# Start frontend
$webDir = Join-Path $root 'web'
$webExists = Test-Path $webDir
if ($webExists -eq $true) {
    Start-Process powershell -ArgumentList "-NoProfile","-NoExit","-Command","npm run dev" -WorkingDirectory $webDir
    Write-Host "Frontend started: http://localhost:5173" -ForegroundColor Green
}
if ($webExists -eq $false) {
    Write-Host "Web directory not found: $webDir" -ForegroundColor Yellow
}

Write-Host "Services started!" -ForegroundColor Green