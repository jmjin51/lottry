#!/bin/bash

# 彩票系统快速停止脚本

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

# 停止Django服务
stop_django() {
    log_step "停止Django服务..."
    
    if [ -f "lottery_django/django.pid" ]; then
        DJANGO_PID=$(cat lottery_django/django.pid)
        if kill -0 $DJANGO_PID 2>/dev/null; then
            log_info "停止Django服务 (PID: $DJANGO_PID)"
            kill $DJANGO_PID
            sleep 2
            if kill -0 $DJANGO_PID 2>/dev/null; then
                log_warn "强制停止Django服务"
                kill -9 $DJANGO_PID
            fi
            log_info "Django服务已停止"
        else
            log_warn "Django服务未运行"
        fi
        rm -f lottery_django/django.pid
    else
        log_warn "Django PID文件不存在"
    fi
    
    # 额外检查：通过端口停止
    DJANGO_PID=$(lsof -ti:8000 2>/dev/null || true)
    if [ ! -z "$DJANGO_PID" ]; then
        log_info "通过端口8000停止Django服务 (PID: $DJANGO_PID)"
        kill $DJANGO_PID
    fi
}

# 停止前端服务
stop_frontend() {
    log_step "停止前端服务..."
    
    if [ -f "wap/frontend.pid" ]; then
        FRONTEND_PID=$(cat wap/frontend.pid)
        if kill -0 $FRONTEND_PID 2>/dev/null; then
            log_info "停止前端服务 (PID: $FRONTEND_PID)"
            kill $FRONTEND_PID
            sleep 2
            if kill -0 $FRONTEND_PID 2>/dev/null; then
                log_warn "强制停止前端服务"
                kill -9 $FRONTEND_PID
            fi
            log_info "前端服务已停止"
        else
            log_warn "前端服务未运行"
        fi
        rm -f wap/frontend.pid
    else
        log_warn "前端PID文件不存在"
    fi
    
    # 额外检查：通过端口停止
    FRONTEND_PID=$(lsof -ti:3000 2>/dev/null || true)
    if [ ! -z "$FRONTEND_PID" ]; then
        log_info "通过端口3000停止前端服务 (PID: $FRONTEND_PID)"
        kill $FRONTEND_PID
    fi
}

# 停止Redis服务
stop_redis() {
    log_step "停止Redis服务..."
    
    if command -v redis-cli &> /dev/null; then
        if redis-cli ping > /dev/null 2>&1; then
            log_info "停止Redis服务..."
            redis-cli shutdown
            log_info "Redis服务已停止"
        else
            log_warn "Redis服务未运行"
        fi
    else
        log_warn "Redis未安装，跳过Redis停止"
    fi
}

# 清理临时文件
cleanup() {
    log_step "清理临时文件..."
    
    # 清理日志文件
    if [ -f "lottery_django/django.log" ]; then
        rm -f lottery_django/django.log
        log_info "已清理Django日志文件"
    fi
    
    if [ -f "wap/frontend.log" ]; then
        rm -f wap/frontend.log
        log_info "已清理前端日志文件"
    fi
    
    # 清理PID文件
    rm -f lottery_django/django.pid
    rm -f wap/frontend.pid
    
    log_info "临时文件清理完成"
}

# 显示停止状态
show_status() {
    log_step "服务停止状态检查..."
    
    echo ""
    echo "🛑 彩票系统服务状态"
    echo "=================="
    
    # Django服务
    if curl -s http://localhost:8000/health/ > /dev/null 2>&1; then
        echo "❌ Django服务: 仍在运行"
    else
        echo "✅ Django服务: 已停止"
    fi
    
    # 前端服务
    if curl -s http://localhost:3000/ > /dev/null 2>&1; then
        echo "❌ 前端服务: 仍在运行"
    else
        echo "✅ 前端服务: 已停止"
    fi
    
    # Redis服务
    if command -v redis-cli &> /dev/null && redis-cli ping > /dev/null 2>&1; then
        echo "❌ Redis服务: 仍在运行"
    else
        echo "✅ Redis服务: 已停止"
    fi
    
    echo ""
}

# 主函数
main() {
    echo "🛑 彩票系统快速停止"
    echo "=================="
    
    # 停止服务
    stop_django
    stop_frontend
    stop_redis
    
    # 清理临时文件
    cleanup
    
    # 显示状态
    show_status
    
    log_info "🎉 系统停止完成！"
}

# 执行主函数
main "$@"
