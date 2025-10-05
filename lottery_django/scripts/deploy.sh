#!/bin/bash

# Docker部署脚本
# 用于部署Django彩票投注系统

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

# 检查Docker是否安装
check_docker() {
    if ! command -v docker &> /dev/null; then
        log_error "Docker未安装，请先安装Docker"
        exit 1
    fi
    
    if ! command -v docker-compose &> /dev/null; then
        log_error "Docker Compose未安装，请先安装Docker Compose"
        exit 1
    fi
    
    log_info "Docker环境检查通过"
}

# 检查环境变量文件
check_env() {
    if [ ! -f "docker/.env" ]; then
        log_warn "环境变量文件不存在，正在创建..."
        cp docker/env.example docker/.env
        log_warn "请编辑 docker/.env 文件配置环境变量"
        exit 1
    fi
    log_info "环境变量文件检查通过"
}

# 构建镜像
build_images() {
    log_info "开始构建Docker镜像..."
    docker-compose -f docker/docker-compose.yml build
    log_info "Docker镜像构建完成"
}

# 启动服务
start_services() {
    log_info "启动Docker服务..."
    docker-compose -f docker/docker-compose.yml up -d
    log_info "Docker服务启动完成"
}

# 等待数据库就绪
wait_for_db() {
    log_info "等待数据库就绪..."
    sleep 10
    
    # 检查数据库连接
    until docker-compose -f docker/docker-compose.yml exec db pg_isready -U postgres; do
        log_info "等待数据库连接..."
        sleep 2
    done
    log_info "数据库已就绪"
}

# 运行数据库迁移
run_migrations() {
    log_info "运行数据库迁移..."
    docker-compose -f docker/docker-compose.yml exec web python manage.py migrate
    log_info "数据库迁移完成"
}

# 创建超级用户
create_superuser() {
    log_info "创建超级用户..."
    docker-compose -f docker/docker-compose.yml exec web python manage.py createsuperuser --noinput --username admin --email admin@example.com || true
    log_info "超级用户创建完成"
}

# 收集静态文件
collect_static() {
    log_info "收集静态文件..."
    docker-compose -f docker/docker-compose.yml exec web python manage.py collectstatic --noinput
    log_info "静态文件收集完成"
}

# 检查服务状态
check_services() {
    log_info "检查服务状态..."
    docker-compose -f docker/docker-compose.yml ps
}

# 显示日志
show_logs() {
    log_info "显示服务日志..."
    docker-compose -f docker/docker-compose.yml logs -f
}

# 停止服务
stop_services() {
    log_info "停止Docker服务..."
    docker-compose -f docker/docker-compose.yml down
    log_info "Docker服务已停止"
}

# 清理资源
cleanup() {
    log_info "清理Docker资源..."
    docker-compose -f docker/docker-compose.yml down -v
    docker system prune -f
    log_info "Docker资源清理完成"
}

# 生产环境部署
deploy_prod() {
    log_info "开始生产环境部署..."
    
    # 检查生产环境变量
    if [ ! -f "docker/.env.prod" ]; then
        log_error "生产环境变量文件不存在，请创建 docker/.env.prod"
        exit 1
    fi
    
    # 构建生产镜像
    docker-compose -f docker/docker-compose.prod.yml build
    
    # 启动生产服务
    docker-compose -f docker/docker-compose.prod.yml up -d
    
    # 等待服务就绪
    sleep 15
    
    # 运行迁移
    docker-compose -f docker/docker-compose.prod.yml exec web python manage.py migrate
    
    # 收集静态文件
    docker-compose -f docker/docker-compose.prod.yml exec web python manage.py collectstatic --noinput
    
    log_info "生产环境部署完成"
}

# 主函数
main() {
    case "${1:-deploy}" in
        "deploy")
            check_docker
            check_env
            build_images
            start_services
            wait_for_db
            run_migrations
            create_superuser
            collect_static
            check_services
            log_info "部署完成！访问 http://localhost:8000"
            ;;
        "prod")
            deploy_prod
            ;;
        "stop")
            stop_services
            ;;
        "restart")
            stop_services
            sleep 5
            start_services
            ;;
        "logs")
            show_logs
            ;;
        "cleanup")
            cleanup
            ;;
        "status")
            check_services
            ;;
        *)
            echo "用法: $0 {deploy|prod|stop|restart|logs|cleanup|status}"
            echo ""
            echo "命令说明:"
            echo "  deploy   - 开发环境部署"
            echo "  prod     - 生产环境部署"
            echo "  stop     - 停止服务"
            echo "  restart  - 重启服务"
            echo "  logs     - 查看日志"
            echo "  cleanup  - 清理资源"
            echo "  status   - 查看状态"
            exit 1
            ;;
    esac
}

# 执行主函数
main "$@"
