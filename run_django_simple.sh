#!/bin/bash

# 简化的Django启动脚本

echo "🚀 启动Django项目 (简化版)"
echo "=========================="

# 激活虚拟环境
source lottery_env/bin/activate

# 设置环境变量
export DEBUG=True
export SECRET_KEY="django-insecure-change-this-in-production-key-123456789"
export ALLOWED_HOSTS="localhost,127.0.0.1,0.0.0.0"
export DJANGO_SETTINGS_MODULE="config.settings.development"

echo "✅ 环境已配置"

# 进入Django项目目录
cd lottery_django

# 运行数据库迁移（如果需要）
echo "🗄️ 检查数据库..."
python manage.py migrate --run-syncdb

# 创建超级用户（如果不存在）
echo "👤 检查超级用户..."
echo "from django.contrib.auth import get_user_model; User = get_user_model(); User.objects.create_superuser('admin', 'admin@example.com', 'admin123') if not User.objects.filter(username='admin').exists() else print('超级用户已存在')" | python manage.py shell

echo "🌐 启动Django开发服务器..."
echo "访问地址: http://localhost:8000"
echo "管理员: http://localhost:8000/admin (用户名: admin, 密码: admin123)"
echo "API文档: http://localhost:8000/api/"
echo "按 Ctrl+C 停止服务器"
echo ""

# 启动Django服务器
python manage.py runserver 0.0.0.0:8000
