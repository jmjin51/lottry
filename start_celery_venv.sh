#!/bin/bash

# Celery虚拟环境启动脚本

echo "🚀 启动Celery Worker (虚拟环境)"
echo "==============================="

# 检查虚拟环境是否存在
if [ ! -d "lottery_env" ]; then
    echo "❌ 虚拟环境不存在，请先创建虚拟环境"
    exit 1
fi

# 激活虚拟环境
echo "🔧 激活虚拟环境..."
source lottery_env/bin/activate

# 设置环境变量
export DEBUG=True
export SECRET_KEY="django-insecure-change-this-in-production-key-123456789"
export ALLOWED_HOSTS="localhost,127.0.0.1,0.0.0.0"
export DATABASE_URL="sqlite:///db.sqlite3"
export REDIS_URL="redis://localhost:6379/0"
export CELERY_BROKER_URL="redis://localhost:6379/0"
export CELERY_RESULT_BACKEND="redis://localhost:6379/0"

echo "✅ 环境变量已设置"

# 进入Django项目目录
cd lottery_django

echo "🔄 启动Celery Worker..."
echo "按 Ctrl+C 停止Worker"
echo ""

celery -A lottery_django worker --loglevel=info
