# Just Monika 24/7 AI Assistant - One-Command Setup
# Run this in PowerShell as Administrator

$ErrorActionPreference = "Stop"

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  Just Monika 24/7 AI Setup" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# 1. Check Docker
Write-Host "[1/5] Checking Docker..." -ForegroundColor Yellow
if (-not (docker info 2>$null)) {
    Write-Host "ERROR: Docker is not running. Please start Docker Desktop first." -ForegroundColor Red
    exit 1
}
Write-Host "  Docker is running" -ForegroundColor Green

# 2. Navigate to project
$ProjectDir = "C:\Users\Seth\just-monika\just-monika\deploy\docker"
Set-Location $ProjectDir
Write-Host "[2/5] Working directory: $ProjectDir" -ForegroundColor Yellow

# 3. Stop any existing containers
Write-Host "[3/5] Stopping existing containers..." -ForegroundColor Yellow
docker compose down 2>$null

# 4. Pull models directly (faster than waiting)
Write-Host "[4/5] Pulling AI models (llama3.1:8b ~5GB, phi3:mini ~2GB)..." -ForegroundColor Yellow
Write-Host "  This may take a few minutes..." -ForegroundColor Gray
docker run --rm -v docker-ollama-data:/root/.ollama ollama/ollama:latest ollama pull llama3.1:8b
docker run --rm -v docker-ollama-data:/root/.ollama ollama/ollama:latest ollama pull phi3:mini

# 5. Build and start everything
Write-Host "[5/5] Building and starting containers..." -ForegroundColor Yellow
docker compose up -d --build

# Wait for services
Start-Sleep -Seconds 5

# Check status
Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  Setup Complete!" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Services:" -ForegroundColor White
docker compose ps
Write-Host ""
Write-Host "To watch the AI working:" -ForegroundColor Yellow
Write-Host "  docker logs -f docker-monika-1" -ForegroundColor White
Write-Host ""
Write-Host "To stop:" -ForegroundColor Yellow
Write-Host "  docker compose down" -ForegroundColor White
