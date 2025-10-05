# 启动彩票投注系统前端服务
Write-Host "启动彩票投注系统前端服务" -ForegroundColor Green
Write-Host "================================" -ForegroundColor Green

# 检查Node.js环境
Write-Host "检查Node.js环境..." -ForegroundColor Yellow
try {
    $nodeVersion = node --version
    Write-Host "Node.js版本: $nodeVersion" -ForegroundColor Green
} catch {
    Write-Host "错误: 未找到Node.js，请先安装Node.js" -ForegroundColor Red
    Read-Host "按任意键退出"
    exit 1
}

# 检查npm环境
Write-Host "检查npm环境..." -ForegroundColor Yellow
try {
    $npmVersion = npm --version
    Write-Host "npm版本: $npmVersion" -ForegroundColor Green
} catch {
    Write-Host "错误: 未找到npm，请先安装npm" -ForegroundColor Red
    Read-Host "按任意键退出"
    exit 1
}

# 进入前端目录
Write-Host "进入前端目录..." -ForegroundColor Yellow
Set-Location frontend

# 安装依赖包
Write-Host "安装依赖包..." -ForegroundColor Yellow
try {
    npm install
    Write-Host "依赖包安装成功" -ForegroundColor Green
} catch {
    Write-Host "错误: 依赖包安装失败" -ForegroundColor Red
    Read-Host "按任意键退出"
    exit 1
}

Write-Host ""
Write-Host "================================" -ForegroundColor Green
Write-Host "服务启动信息:" -ForegroundColor Cyan
Write-Host "- 首页: http://localhost:5173" -ForegroundColor White
Write-Host "- 手机App: http://localhost:5173/mobile" -ForegroundColor White
Write-Host "- 管理后台: http://localhost:5173/admin/dashboard" -ForegroundColor White
Write-Host "- 聊天室: http://localhost:5173/chat" -ForegroundColor White
Write-Host "================================" -ForegroundColor Green
Write-Host ""
Write-Host "启动开发服务器..." -ForegroundColor Yellow
Write-Host "按 Ctrl+C 停止服务" -ForegroundColor Cyan
Write-Host ""

# 启动开发服务器
npm run dev
