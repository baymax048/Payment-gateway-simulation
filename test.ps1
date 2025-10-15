# Windows PowerShell Test Script
Write-Host "🧪 Testing Payment Gateway..." -ForegroundColor Yellow

# Test health endpoint
$health = Invoke-RestMethod "http://localhost:5000/health" -ErrorAction SilentlyContinue
if ($health.status -eq "healthy") {
    Write-Host "✅ Health check PASSED" -ForegroundColor Green
} else {
    Write-Host "❌ Health check FAILED" -ForegroundColor Red
}

# Test application endpoint
try {
    $response = Invoke-WebRequest "http://localhost:5000" -UseBasicParsing
    Write-Host "✅ Application is running" -ForegroundColor Green
} catch {
    Write-Host "❌ Application is not accessible" -ForegroundColor Red
}

Write-Host "📊 Container status:" -ForegroundColor Cyan
docker ps --filter "name=payment-gateway-windows"