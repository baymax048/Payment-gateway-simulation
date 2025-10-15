# Windows PowerShell Deploy Script
Write-Host "🚀 Deploying Payment Gateway..." -ForegroundColor Green

# Stop existing container
docker stop payment-gateway-windows 2>$null
docker rm payment-gateway-windows 2>$null

# Run new container
docker run -d `
  --name payment-gateway-windows `
  -p 5000:5000 `
  -v ${PWD}\data:/app/data `
  -v ${PWD}\logs:/app/logs `
  payment-gateway-windows

Write-Host "✅ Deployment completed! Access at http://localhost:5000" -ForegroundColor Green