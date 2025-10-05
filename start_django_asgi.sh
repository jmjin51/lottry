#!/bin/bash

# Django ASGI启动脚本 (支持WebSocket)

echo "🚀 启动Django ASGI服务器 (支持WebSocket)"
echo "========================================="

# 检查虚拟环境是否存在
if [ ! -d "lottery_env" ]; then
    echo "❌ 虚拟环境不存在，请先创建虚拟环境"
    exit 1
fi

# 激活虚拟环境
source lottery_env/bin/activate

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

# 检查Django项目
if [ ! -d "lottery_django" ]; then
    echo "❌ Django项目目录不存在"
    exit 1
fi

cd lottery_django

# 检查数据库
echo "🗄️ 检查数据库..."
if [ ! -f "db.sqlite3" ]; then
    echo "📝 创建数据库迁移..."
    python manage.py makemigrations
    python manage.py migrate
    
    echo "👤 创建超级用户..."
    echo "from django.contrib.auth import get_user_model; User = get_user_model(); User.objects.create_superuser('admin', 'admin@example.com', 'admin123') if not User.objects.filter(username='admin').exists() else None" | python manage.py shell
fi

# 收集静态文件
echo "📦 收集静态文件..."
python manage.py collectstatic --noinput

echo "🌐 启动Django ASGI服务器..."
echo "访问地址:"
echo "  - HTTP: http://localhost:8000"
echo "  - WebSocket: ws://localhost:8000/ws/"
echo "  - 管理员: http://localhost:8000/admin (admin/admin123)"
echo "  - 聊天室: ws://localhost:8000/ws/chat/1/"
echo "按 Ctrl+C 停止服务器"
echo ""

# 使用uvicorn启动ASGI应用
uvicorn lottery_django.asgi:application --host 0.0.0.0 --port 8000 --reload
