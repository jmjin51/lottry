# Docker部署脚本 (PowerShell版本)
# 用于部署Django彩票投注系统

param(
    [Parameter(Position=0)]
    [string]$Action = "deploy"
)

# 颜色定义
$Red = "Red"
$Green = "Green"
$Yellow = "Yellow"

# 日志函数
function Write-LogInfo {
    param([string]$Message)
    Write-Host "[INFO] $Message" -ForegroundColor $Green
}

function Write-LogWarn {
    param([string]$Message)
    Write-Host "[WARN] $Message" -ForegroundColor $Yellow
}

function Write-LogError {
    param([string]$Message)
    Write-Host "[ERROR] $Message" -ForegroundColor $Red
}

# 检查Docker是否安装
function Test-Docker {
    try {
        docker --version | Out-Null
        docker-compose --version | Out-Null
        Write-LogInfo "Docker环境检查通过"
    }
    catch {
        Write-LogError "Docker未安装或未正确配置，请先安装Docker Desktop"
        exit 1
    }
}

# 检查环境变量文件
function Test-EnvFile {
    $envFile = "docker\.env"
    if (-not (Test-Path $envFile)) {
        Write-LogWarn "环境变量文件不存在，正在创建..."
        Copy-Item "docker\env.example" $envFile
        Write-LogWarn "请编辑 $envFile 文件配置环境变量"
        exit 1
    }
    Write-LogInfo "环境变量文件检查通过"
}

# 构建镜像
function Build-Images {
    Write-LogInfo "开始构建Docker镜像..."
    docker-compose -f docker\docker-compose.yml build
    Write-LogInfo "Docker镜像构建完成"
}

# 启动服务
function Start-Services {
    Write-LogInfo "启动Docker服务..."
    docker-compose -f docker\docker-compose.yml up -d
    Write-LogInfo "Docker服务启动完成"
}

# 等待数据库就绪
function Wait-ForDatabase {
    Write-LogInfo "等待数据库就绪..."
    Start-Sleep -Seconds 10
    
    # 检查数据库连接
    do {
        Write-LogInfo "等待数据库连接..."
        Start-Sleep -Seconds 2
        $result = docker-compose -f docker\docker-compose.yml exec -T db pg_isready -U postgres 2>$null
    } while ($LASTEXITCODE -ne 0)
    
    Write-LogInfo "数据库已就绪"
}

# 运行数据库迁移
function Invoke-Migrations {
    Write-LogInfo "运行数据库迁移..."
    docker-compose -f docker\docker-compose.yml exec web python manage.py migrate
    Write-LogInfo "数据库迁移完成"
}

# 创建超级用户
function New-SuperUser {
    Write-LogInfo "创建超级用户..."
    docker-compose -f docker\docker-compose.yml exec web python manage.py createsuperuser --noinput --username admin --email admin@example.com 2>$null
    Write-LogInfo "超级用户创建完成"
}

# 收集静态文件
function Invoke-CollectStatic {
    Write-LogInfo "收集静态文件..."
    docker-compose -f docker\docker-compose.yml exec web python manage.py collectstatic --noinput
    Write-LogInfo "静态文件收集完成"
}

# 检查服务状态
function Get-ServiceStatus {
    Write-LogInfo "检查服务状态..."
    docker-compose -f docker\docker-compose.yml ps
}

# 显示日志
function Show-Logs {
    Write-LogInfo "显示服务日志..."
    docker-compose -f docker\docker-compose.yml logs -f
}

# 停止服务
function Stop-Services {
    Write-LogInfo "停止Docker服务..."
    docker-compose -f docker\docker-compose.yml down
    Write-LogInfo "Docker服务已停止"
}

# 清理资源
function Remove-Resources {
    Write-LogInfo "清理Docker资源..."
    docker-compose -f docker\docker-compose.yml down -v
    docker system prune -f
    Write-LogInfo "Docker资源清理完成"
}

# 生产环境部署
function Deploy-Production {
    Write-LogInfo "开始生产环境部署..."
    
    # 检查生产环境变量
    if (-not (Test-Path "docker\.env.prod")) {
        Write-LogError "生产环境变量文件不存在，请创建 docker\.env.prod"
        exit 1
    }
    
    # 构建生产镜像
    docker-compose -f docker\docker-compose.prod.yml build
    
    # 启动生产服务
    docker-compose -f docker\docker-compose.prod.yml up -d
    
    # 等待服务就绪
    Start-Sleep -Seconds 15
    
    # 运行迁移
    docker-compose -f docker\docker-compose.prod.yml exec web python manage.py migrate
    
    # 收集静态文件
    docker-compose -f docker\docker-compose.prod.yml exec web python manage.py collectstatic --noinput
    
    Write-LogInfo "生产环境部署完成"
}

# 主函数
function Main {
    switch ($Action.ToLower()) {
        "deploy" {
            Test-Docker
            Test-EnvFile
            Build-Images
            Start-Services
            Wait-ForDatabase
            Invoke-Migrations
            New-SuperUser
            Invoke-CollectStatic
            Get-ServiceStatus
            Write-LogInfo "部署完成！访问 http://localhost:8000"
        }
        "prod" {
            Deploy-Production
        }
        "stop" {
            Stop-Services
        }
        "restart" {
            Stop-Services
            Start-Sleep -Seconds 5
            Start-Services
        }
        "logs" {
            Show-Logs
        }
        "cleanup" {
            Remove-Resources
        }
        "status" {
            Get-ServiceStatus
        }
        default {
            Write-Host "用法: .\deploy.ps1 {deploy|prod|stop|restart|logs|cleanup|status}"
            Write-Host ""
            Write-Host "命令说明:"
            Write-Host "  deploy   - 开发环境部署"
            Write-Host "  prod     - 生产环境部署"
            Write-Host "  stop     - 停止服务"
            Write-Host "  restart  - 重启服务"
            Write-Host "  logs     - 查看日志"
            Write-Host "  cleanup  - 清理资源"
            Write-Host "  status   - 查看状态"
            exit 1
        }
    }
}

# 执行主函数
Main
