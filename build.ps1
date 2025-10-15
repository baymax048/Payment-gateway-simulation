# Windows PowerShell Build Script
Write-Host "🚀 Building Payment Gateway Docker Image..." -ForegroundColor Green

# Build Docker image
docker build -t payment-gateway-windows .

# Verify image
docker images | findstr "payment-gateway-windows"

Write-Host "✅ Build completed successfully!" -ForegroundColor Green