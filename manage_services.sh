#!/bin/bash

# 彩票系统服务管理脚本

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# 打印带颜色的消息
print_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# 检查服务状态
check_service() {
    local port=$1
    local name=$2
    
    if lsof -i :$port >/dev/null 2>&1; then
        echo "✅ $name 运行中 (端口 $port)"
        return 0
    else
        echo "❌ $name 未运行 (端口 $port)"
        return 1
    fi
}

# 停止服务
stop_service() {
    local port=$1
    local name=$2
    
    local pid=$(lsof -ti :$port)
    if [ ! -z "$pid" ]; then
        print_info "停止 $name (PID: $pid)..."
        kill $pid
        sleep 2
        
        # 检查是否成功停止
        if ! lsof -i :$port >/dev/null 2>&1; then
            print_success "$name 已停止"
        else
            print_warning "$name 仍在运行，强制停止..."
            kill -9 $pid
            sleep 1
            if ! lsof -i :$port >/dev/null 2>&1; then
                print_success "$name 已强制停止"
            else
                print_error "无法停止 $name"
                return 1
            fi
        fi
    else
        print_info "$name 未运行"
    fi
}

# 启动Django服务器
start_django() {
    print_info "启动Django服务器..."
    
    if check_service 8000 "Django服务器" >/dev/null; then
        print_warning "Django服务器已在运行"
        return 0
    fi
    
    # 启动Django服务器
    nohup ./run_django_simple.sh > logs/django.log 2>&1 &
    local django_pid=$!
    
    sleep 3
    
    if check_service 8000 "Django服务器" >/dev/null; then
        print_success "Django服务器启动成功 (PID: $django_pid)"
        echo $django_pid > logs/django.pid
    else
        print_error "Django服务器启动失败"
        return 1
    fi
}

# 启动前端服务器
start_frontend() {
    print_info "启动前端服务器..."
    
    if check_service 1667 "前端服务器" >/dev/null; then
        print_warning "前端服务器已在运行"
        return 0
    fi
    
    # 启动前端服务器
    cd wap
    nohup npm run dev > ../logs/frontend.log 2>&1 &
    local frontend_pid=$!
    cd ..
    
    sleep 3
    
    if check_service 1667 "前端服务器" >/dev/null; then
        print_success "前端服务器启动成功 (PID: $frontend_pid)"
        echo $frontend_pid > logs/frontend.pid
    else
        print_error "前端服务器启动失败"
        return 1
    fi
}

# 启动Celery服务器
start_celery() {
    print_info "启动Celery服务器..."
    
    # 检查Redis是否运行
    if ! check_service 6379 "Redis" >/dev/null; then
        print_warning "Redis未运行，请先启动Redis服务"
        return 1
    fi
    
    # 启动Celery服务器
    nohup ./start_celery_venv.sh > logs/celery.log 2>&1 &
    local celery_pid=$!
    
    sleep 2
    
    print_success "Celery服务器启动成功 (PID: $celery_pid)"
    echo $celery_pid > logs/celery.pid
}

# 显示状态
show_status() {
    echo "🔍 彩票系统服务状态"
    echo "=================="
    
    echo "📱 前端服务:"
    check_service 1667 "前端服务器"
    
    echo ""
    echo "🔧 后端服务:"
    check_service 8000 "Django服务器"
    
    echo ""
    echo "🔄 异步任务:"
    if [ -f logs/celery.pid ]; then
        local celery_pid=$(cat logs/celery.pid)
        if ps -p $celery_pid > /dev/null 2>&1; then
            echo "✅ Celery Worker 运行中 (PID: $celery_pid)"
        else
            echo "❌ Celery Worker 未运行"
        fi
    else
        echo "❌ Celery Worker 未运行"
    fi
    
    echo ""
    echo "🗄️ 数据库服务:"
    check_service 6379 "Redis"
    
    echo ""
    echo "🌐 访问地址:"
    echo "  - 前端应用: http://localhost:1667"
    echo "  - 后端API: http://localhost:8000"
    echo "  - 管理员: http://localhost:8000/admin"
}

# 创建日志目录
mkdir -p logs

# 主函数
case "$1" in
    "start")
        echo "🚀 启动彩票系统服务"
        echo "=================="
        start_django
        start_frontend
        echo ""
        show_status
        ;;
    "stop")
        echo "🛑 停止彩票系统服务"
        echo "=================="
        stop_service 1667 "前端服务器"
        stop_service 8000 "Django服务器"
        if [ -f logs/celery.pid ]; then
            local celery_pid=$(cat logs/celery.pid)
            if ps -p $celery_pid > /dev/null 2>&1; then
                kill $celery_pid
                print_success "Celery Worker 已停止"
            fi
        fi
        ;;
    "restart")
        echo "🔄 重启彩票系统服务"
        echo "=================="
        $0 stop
        sleep 2
        $0 start
        ;;
    "status")
        show_status
        ;;
    "logs")
        echo "📋 查看服务日志"
        echo "==============="
        echo "选择要查看的日志:"
        echo "1) Django日志"
        echo "2) 前端日志"
        echo "3) Celery日志"
        echo "4) 所有日志"
        read -p "请选择 (1-4): " choice
        
        case $choice in
            1) tail -f logs/django.log ;;
            2) tail -f logs/frontend.log ;;
            3) tail -f logs/celery.log ;;
            4) tail -f logs/*.log ;;
            *) echo "无效选择" ;;
        esac
        ;;
    *)
        echo "彩票系统服务管理脚本"
        echo "===================="
        echo "用法: $0 {start|stop|restart|status|logs}"
        echo ""
        echo "命令说明:"
        echo "  start   - 启动所有服务"
        echo "  stop    - 停止所有服务"
        echo "  restart - 重启所有服务"
        echo "  status  - 显示服务状态"
        echo "  logs    - 查看服务日志"
        echo ""
        echo "示例:"
        echo "  $0 start    # 启动服务"
        echo "  $0 status   # 查看状态"
        echo "  $0 logs     # 查看日志"
        ;;
esac
