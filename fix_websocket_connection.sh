#!/bin/bash

echo "🔧 WebSocket连接修复脚本"
echo "========================"

# 停止所有相关进程
echo "🛑 停止所有服务器..."
pkill -f "uvicorn.*asgi"
pkill -f "daphne.*asgi"
pkill -f "manage.py runserver"
pkill -f "test_simple_websocket"
sleep 2

# 检查Redis
echo "🔍 检查Redis服务器..."
if lsof -i :6379 >/dev/null 2>&1; then
    echo "✅ Redis服务器运行中"
else
    echo "❌ Redis服务器未运行，请先启动Redis"
    exit 1
fi

# 启动Django ASGI服务器
echo "🚀 启动Django ASGI服务器..."
cd lottery_django
source ../lottery_env/bin/activate

# 设置环境变量
export DEBUG=True
export SECRET_KEY="django-insecure-change-this-in-production-key-123456789"
export ALLOWED_HOSTS="localhost,127.0.0.1,0.0.0.0"
export DATABASE_URL="sqlite:///db.sqlite3"
export REDIS_URL="redis://localhost:6379/0"
export CELERY_BROKER_URL="redis://localhost:6379/0"
export CELERY_RESULT_BACKEND="redis://localhost:6379/0"
export CORS_ALLOWED_ORIGINS="http://localhost:1667,http://127.0.0.1:1667"
export CORS_ALLOW_CREDENTIALS=True
export DJANGO_SETTINGS_MODULE="config.settings.development"

echo "✅ 环境变量已设置"

# 使用daphne启动ASGI服务器
echo "🌐 启动Daphne ASGI服务器..."
echo "WebSocket端点: ws://localhost:8000/ws/chat/1/"
echo "按 Ctrl+C 停止服务器"
echo ""

# 启动daphne服务器
daphne -b 0.0.0.0 -p 8000 lottery_django.asgi:application
