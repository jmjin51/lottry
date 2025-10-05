#!/bin/bash

# 彩票系统负载均衡部署脚本

set -e

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# 日志函数
log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# 检查Docker和Docker Compose
check_dependencies() {
    log_info "检查依赖..."
    
    if ! command -v docker &> /dev/null; then
        log_error "Docker未安装，请先安装Docker"
        exit 1
    fi
    
    if ! command -v docker-compose &> /dev/null; then
        log_error "Docker Compose未安装，请先安装Docker Compose"
        exit 1
    fi
    
    log_info "依赖检查完成"
}

# 创建必要的目录
create_directories() {
    log_info "创建必要的目录..."
    
    mkdir -p nginx/conf.d
    mkdir -p ssl
    mkdir -p monitoring/grafana/dashboards
    mkdir -p monitoring/grafana/provisioning/datasources
    mkdir -p monitoring/grafana/provisioning/dashboards
    mkdir -p logs/nginx
    mkdir -p logs/django
    mkdir -p logs/vue
    
    log_info "目录创建完成"
}

# 生成SSL证书（自签名，生产环境请使用正式证书）
generate_ssl_cert() {
    log_info "生成SSL证书..."
    
    if [ ! -f ssl/lottery.crt ] || [ ! -f ssl/lottery.key ]; then
        openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
            -keyout ssl/lottery.key \
            -out ssl/lottery.crt \
            -subj "/C=CN/ST=Beijing/L=Beijing/O=Lottery/OU=IT/CN=lottery.example.com"
        
        log_info "SSL证书生成完成"
    else
        log_info "SSL证书已存在，跳过生成"
    fi
}

# 构建Docker镜像
build_images() {
    log_info "构建Docker镜像..."
    
    # 构建Django镜像
    log_info "构建Django应用镜像..."
    docker build -t lottery-django:latest ./lottery_django/
    
    # 构建Vue镜像
    log_info "构建Vue前端镜像..."
    docker build -t lottery-vue:latest ./wap/
    
    log_info "Docker镜像构建完成"
}

# 启动服务
start_services() {
    log_info "启动服务..."
    
    # 启动数据库和缓存
    log_info "启动数据库和缓存服务..."
    docker-compose up -d postgres redis
    
    # 等待数据库启动
    log_info "等待数据库启动..."
    sleep 30
    
    # 运行数据库迁移
    log_info "运行数据库迁移..."
    docker-compose exec -T django1 python manage.py migrate
    
    # 启动应用服务
    log_info "启动应用服务..."
    docker-compose up -d django1 django2 django3 vue1 vue2
    
    # 等待应用启动
    log_info "等待应用启动..."
    sleep 30
    
    # 启动负载均衡器
    log_info "启动负载均衡器..."
    docker-compose up -d nginx
    
    # 启动监控服务
    log_info "启动监控服务..."
    docker-compose up -d prometheus grafana elasticsearch kibana filebeat
    
    log_info "所有服务启动完成"
}

# 健康检查
health_check() {
    log_info "执行健康检查..."
    
    # 检查Nginx
    if curl -f http://localhost/health > /dev/null 2>&1; then
        log_info "Nginx健康检查通过"
    else
        log_error "Nginx健康检查失败"
        return 1
    fi
    
    # 检查Django应用
    for port in 8000 8001 8002; do
        if curl -f http://localhost:$port/health/ > /dev/null 2>&1; then
            log_info "Django应用端口$port健康检查通过"
        else
            log_warn "Django应用端口$port健康检查失败"
        fi
    done
    
    # 检查Vue应用
    for port in 3000 3001; do
        if curl -f http://localhost:$port/ > /dev/null 2>&1; then
            log_info "Vue应用端口$port健康检查通过"
        else
            log_warn "Vue应用端口$port健康检查失败"
        fi
    done
    
    log_info "健康检查完成"
}

# 显示服务状态
show_status() {
    log_info "服务状态："
    docker-compose ps
    
    echo ""
    log_info "访问地址："
    echo "  主应用: http://localhost"
    echo "  API文档: http://localhost/api/docs/"
    echo "  监控面板: http://localhost:9090 (Prometheus)"
    echo "  仪表板: http://localhost:3001 (Grafana)"
    echo "  日志分析: http://localhost:5601 (Kibana)"
    echo ""
    log_info "默认凭据："
    echo "  Grafana: admin/admin123"
    echo "  Kibana: 无需登录"
}

# 停止服务
stop_services() {
    log_info "停止所有服务..."
    docker-compose down
    log_info "服务已停止"
}

# 清理资源
cleanup() {
    log_info "清理Docker资源..."
    docker-compose down -v
    docker system prune -f
    log_info "清理完成"
}

# 滚动更新
rolling_update() {
    log_info "执行滚动更新..."
    
    # 更新Django应用
    docker-compose up -d --no-deps django1
    sleep 10
    docker-compose up -d --no-deps django2
    sleep 10
    docker-compose up -d --no-deps django3
    
    # 更新Vue应用
    docker-compose up -d --no-deps vue1
    sleep 10
    docker-compose up -d --no-deps vue2
    
    log_info "滚动更新完成"
}

# 主函数
main() {
    case "${1:-deploy}" in
        "deploy")
            check_dependencies
            create_directories
            generate_ssl_cert
            build_images
            start_services
            health_check
            show_status
            ;;
        "start")
            docker-compose up -d
            health_check
            show_status
            ;;
        "stop")
            stop_services
            ;;
        "restart")
            stop_services
            start_services
            health_check
            show_status
            ;;
        "update")
            build_images
            rolling_update
            health_check
            ;;
        "cleanup")
            cleanup
            ;;
        "status")
            show_status
            ;;
        "logs")
            docker-compose logs -f ${2:-}
            ;;
        *)
            echo "用法: $0 {deploy|start|stop|restart|update|cleanup|status|logs}"
            echo ""
            echo "命令说明："
            echo "  deploy  - 完整部署（默认）"
            echo "  start   - 启动服务"
            echo "  stop    - 停止服务"
            echo "  restart - 重启服务"
            echo "  update  - 滚动更新"
            echo "  cleanup - 清理资源"
            echo "  status  - 显示状态"
            echo "  logs    - 查看日志"
            exit 1
            ;;
    esac
}

# 执行主函数
main "$@"
