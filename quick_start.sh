#!/bin/bash

# 彩票系统快速启动脚本

set -e

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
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

log_step() {
    echo -e "${BLUE}[STEP]${NC} $1"
}

# 检查依赖
check_dependencies() {
    log_step "检查系统依赖..."
    
    # 检查Python
    if ! command -v python3 &> /dev/null; then
        log_error "Python3未安装"
        exit 1
    fi
    log_info "Python3: $(python3 --version)"
    
    # 检查Node.js
    if ! command -v node &> /dev/null; then
        log_error "Node.js未安装"
        exit 1
    fi
    log_info "Node.js: $(node --version)"
    
    # 检查npm
    if ! command -v npm &> /dev/null; then
        log_error "npm未安装"
        exit 1
    fi
    log_info "npm: $(npm --version)"
    
    # 检查Redis
    if ! command -v redis-server &> /dev/null; then
        log_warn "Redis未安装，将跳过Redis检查"
    else
        log_info "Redis: $(redis-server --version | head -n1)"
    fi
    
    # 检查PostgreSQL
    if ! command -v psql &> /dev/null; then
        log_warn "PostgreSQL未安装，将跳过数据库检查"
    else
        log_info "PostgreSQL: $(psql --version)"
    fi
}

# 启动Redis
start_redis() {
    log_step "启动Redis服务..."
    
    if command -v redis-server &> /dev/null; then
        if pgrep -x "redis-server" > /dev/null; then
            log_info "Redis已在运行"
        else
            log_info "启动Redis..."
            redis-server --daemonize yes --port 6379
            sleep 2
            if pgrep -x "redis-server" > /dev/null; then
                log_info "Redis启动成功"
            else
                log_error "Redis启动失败"
                exit 1
            fi
        fi
    else
        log_warn "Redis未安装，跳过Redis启动"
    fi
}

# 启动PostgreSQL
start_postgresql() {
    log_step "启动PostgreSQL服务..."
    
    if command -v psql &> /dev/null; then
        # 检查PostgreSQL是否运行
        if pgrep -x "postgres" > /dev/null; then
            log_info "PostgreSQL已在运行"
        else
            log_info "启动PostgreSQL..."
            # 这里需要根据系统配置PostgreSQL启动命令
            # 例如: brew services start postgresql
            log_warn "请手动启动PostgreSQL服务"
        fi
    else
        log_warn "PostgreSQL未安装，跳过数据库启动"
    fi
}

# 安装Python依赖
install_python_deps() {
    log_step "安装Python依赖..."
    
    cd lottery_django
    
    if [ -f "requirements.txt" ]; then
        log_info "安装Python包..."
        pip3 install -r requirements.txt
        log_info "Python依赖安装完成"
    else
        log_warn "requirements.txt不存在，跳过Python依赖安装"
    fi
    
    cd ..
}

# 安装前端依赖
install_frontend_deps() {
    log_step "安装前端依赖..."
    
    cd wap
    
    if [ -f "package.json" ]; then
        log_info "安装Node.js包..."
        npm install
        log_info "前端依赖安装完成"
    else
        log_warn "package.json不存在，跳过前端依赖安装"
    fi
    
    cd ..
}

# 运行数据库迁移
run_migrations() {
    log_step "运行数据库迁移..."
    
    cd lottery_django
    
    if [ -f "manage.py" ]; then
        log_info "运行Django迁移..."
        python3 manage.py migrate
        log_info "数据库迁移完成"
    else
        log_warn "manage.py不存在，跳过数据库迁移"
    fi
    
    cd ..
}

# 收集静态文件
collect_static() {
    log_step "收集静态文件..."
    
    cd lottery_django
    
    if [ -f "manage.py" ]; then
        log_info "收集Django静态文件..."
        python3 manage.py collectstatic --noinput
        log_info "静态文件收集完成"
    else
        log_warn "manage.py不存在，跳过静态文件收集"
    fi
    
    cd ..
}

# 启动Django服务
start_django() {
    log_step "启动Django服务..."
    
    cd lottery_django
    
    if [ -f "manage.py" ]; then
        log_info "启动Django开发服务器..."
        nohup python3 manage.py runserver 0.0.0.0:8000 > django.log 2>&1 &
        DJANGO_PID=$!
        echo $DJANGO_PID > django.pid
        log_info "Django服务已启动 (PID: $DJANGO_PID)"
    else
        log_error "manage.py不存在，无法启动Django服务"
        exit 1
    fi
    
    cd ..
}

# 启动前端服务
start_frontend() {
    log_step "启动前端服务..."
    
    cd wap
    
    if [ -f "package.json" ]; then
        log_info "启动Vue开发服务器..."
        nohup npm run dev > frontend.log 2>&1 &
        FRONTEND_PID=$!
        echo $FRONTEND_PID > frontend.pid
        log_info "前端服务已启动 (PID: $FRONTEND_PID)"
    else
        log_warn "package.json不存在，跳过前端服务启动"
    fi
    
    cd ..
}

# 等待服务启动
wait_for_services() {
    log_step "等待服务启动..."
    
    # 等待Django服务
    log_info "等待Django服务启动..."
    for i in {1..30}; do
        if curl -s http://localhost:8000/health/ > /dev/null 2>&1; then
            log_info "Django服务启动成功"
            break
        fi
        if [ $i -eq 30 ]; then
            log_warn "Django服务启动超时"
        fi
        sleep 1
    done
    
    # 等待前端服务
    log_info "等待前端服务启动..."
    for i in {1..30}; do
        if curl -s http://localhost:3000/ > /dev/null 2>&1; then
            log_info "前端服务启动成功"
            break
        fi
        if [ $i -eq 30 ]; then
            log_warn "前端服务启动超时"
        fi
        sleep 1
    done
}

# 显示服务状态
show_status() {
    log_step "服务状态检查..."
    
    echo ""
    echo "🎯 彩票系统服务状态"
    echo "===================="
    
    # Django服务
    if curl -s http://localhost:8000/health/ > /dev/null 2>&1; then
        echo "✅ Django服务: http://localhost:8000"
    else
        echo "❌ Django服务: 未运行"
    fi
    
    # 前端服务
    if curl -s http://localhost:3000/ > /dev/null 2>&1; then
        echo "✅ 前端服务: http://localhost:3000"
    else
        echo "❌ 前端服务: 未运行"
    fi
    
    # Redis服务
    if command -v redis-cli &> /dev/null && redis-cli ping > /dev/null 2>&1; then
        echo "✅ Redis服务: 运行中"
    else
        echo "❌ Redis服务: 未运行"
    fi
    
    echo ""
    echo "📊 访问地址:"
    echo "   主应用: http://localhost:3000"
    echo "   API接口: http://localhost:8000/api/"
    echo "   管理后台: http://localhost:8000/admin/"
    echo ""
    echo "📝 日志文件:"
    echo "   Django: lottery_django/django.log"
    echo "   前端: wap/frontend.log"
    echo ""
    echo "🛑 停止服务: ./quick_stop.sh"
}

# 主函数
main() {
    echo "🚀 彩票系统快速启动"
    echo "=================="
    
    # 检查依赖
    check_dependencies
    
    # 启动服务
    start_redis
    start_postgresql
    
    # 安装依赖
    install_python_deps
    install_frontend_deps
    
    # 数据库操作
    run_migrations
    collect_static
    
    # 启动应用服务
    start_django
    start_frontend
    
    # 等待服务启动
    wait_for_services
    
    # 显示状态
    show_status
    
    log_info "🎉 系统启动完成！"
}

# 错误处理
trap 'log_error "启动过程中发生错误，请检查日志"; exit 1' ERR

# 执行主函数
main "$@"
