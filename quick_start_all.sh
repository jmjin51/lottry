#!/bin/bash

# 彩票系统一键启动脚本

echo "🚀 彩票系统一键启动"
echo "=================="

# 检查虚拟环境
if [ ! -d "lottery_env" ]; then
    echo "❌ 虚拟环境不存在，请先创建虚拟环境"
    echo "运行: python3 -m venv lottery_env"
    exit 1
fi

# 创建必要的目录
mkdir -p logs
mkdir -p lottery_django/staticfiles
mkdir -p lottery_django/media

# 激活虚拟环境
echo "🔧 激活虚拟环境..."
source lottery_env/bin/activate

# 检查依赖
echo "📦 检查依赖..."
if ! python -c "import django" 2>/dev/null; then
    echo "❌ Django未安装，正在安装依赖..."
    pip install -r lottery_django/requirements.txt
fi

# 设置环境变量
export DEBUG=True
export SECRET_KEY="django-insecure-change-this-in-production-key-123456789"
export ALLOWED_HOSTS="localhost,127.0.0.1,0.0.0.0"
export DJANGO_SETTINGS_MODULE="config.settings.development"

# 进入Django项目目录
cd lottery_django

# 运行数据库迁移
echo "🗄️ 执行数据库迁移..."
python manage.py migrate --run-syncdb

# 创建超级用户（如果不存在）
echo "👤 检查超级用户..."
echo "from django.contrib.auth import get_user_model; User = get_user_model(); User.objects.create_superuser('admin', 'admin@example.com', 'admin123') if not User.objects.filter(username='admin').exists() else print('超级用户已存在')" | python manage.py shell

# 收集静态文件
echo "📁 收集静态文件..."
python manage.py collectstatic --noinput

# 回到项目根目录
cd ..

# 启动服务
echo "🌐 启动服务..."
./manage_services.sh start

echo ""
echo "🎉 启动完成!"
echo "============="
echo "📱 前端应用: http://localhost:1667"
echo "🔧 后端API: http://localhost:8000"
echo "👤 管理员: http://localhost:8000/admin"
echo "   - 用户名: admin"
echo "   - 密码: admin123"
echo ""
echo "💡 管理命令:"
echo "   ./manage_services.sh status  # 查看状态"
echo "   ./manage_services.sh stop    # 停止服务"
echo "   ./manage_services.sh restart # 重启服务"
echo "   ./manage_services.sh logs    # 查看日志"
