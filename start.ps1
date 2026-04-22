# SOLO - Multi-Omics Diagnosis System Startup Script
# PowerShell Version - No encoding issues

Write-Host "============================================" -ForegroundColor Cyan
Write-Host "  SOLO - Multi-Omics Diagnosis System" -ForegroundColor Cyan
Write-Host "============================================" -ForegroundColor Cyan
Write-Host ""

# Get the directory where this script is located
$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $scriptDir

# 1. Start Backend
Write-Host "[1/2] Starting backend service..." -ForegroundColor Yellow

$backendArgs = @(
    "/k",
    "python", "run_backend.py"
)
Start-Process -FilePath "cmd.exe" -ArgumentList $backendArgs

# Wait for backend to start
Write-Host "Waiting for backend to initialize..." -ForegroundColor Gray
Start-Sleep -Seconds 3

# 2. Start Frontend
Write-Host "[2/2] Starting frontend service..." -ForegroundColor Yellow

$frontendDir = Join-Path $scriptDir "frontend"
$frontendArgs = @(
    "/k",
    "cd", "/d", $frontendDir, "&&", "npm", "run", "dev"
)
Start-Process -FilePath "cmd.exe" -ArgumentList $frontendArgs

Write-Host ""
Write-Host "============================================" -ForegroundColor Green
Write-Host "  Services Started Successfully!" -ForegroundColor Green
Write-Host "============================================" -ForegroundColor Green
Write-Host ""
Write-Host "Backend URL:  http://localhost:5000" -ForegroundColor White
Write-Host "Frontend URL: http://localhost:3000" -ForegroundColor White
Write-Host ""
Write-Host "Default Admin Account:" -ForegroundColor Yellow
Write-Host "  Username: admin" -ForegroundColor White
Write-Host "  Password: admin123" -ForegroundColor White
Write-Host ""
Write-Host "============================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Press any key to exit this window (services will continue running)..." -ForegroundColor Gray
$null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")
