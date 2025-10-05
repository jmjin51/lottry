#!/bin/bash

echo "🚀 启动浏览器测试环境"
echo "========================"

# 检查服务状态
echo "📋 检查服务状态..."

# 检查前端服务
if lsof -i :1667 > /dev/null; then
    echo "✅ 前端服务运行中 (端口1667)"
else
    echo "❌ 前端服务未运行，正在启动..."
    cd wap && npm run dev &
    sleep 3
fi

# 检查后端服务
if lsof -i :8000 > /dev/null; then
    echo "✅ 后端服务运行中 (端口8000)"
else
    echo "❌ 后端服务未运行，正在启动..."
    cd lottery_django && source ../lottery_env/bin/activate && daphne -b 0.0.0.0 -p 8000 lottery_django.asgi:application &
    sleep 5
fi

# 运行自动化测试
echo ""
echo "🧪 运行自动化测试..."
python test_all_functions.py

echo ""
echo "🌐 浏览器测试地址:"
echo "=================="
echo "📱 前端应用: http://localhost:1667"
echo "🎯 彩票页面: http://localhost:1667/lottery"
echo "💬 聊天页面: http://localhost:1667/chat"
echo "👤 个人中心: http://localhost:1667/profile"
echo "⚙️  管理后台: http://localhost:8000/admin"
echo "📚 API文档: http://localhost:8000/api/"
echo ""
echo "🔑 测试账号: admin / admin123"
echo ""
echo "📋 测试清单:"
echo "1. 打开 http://localhost:1667 检查首页"
echo "2. 点击'彩票'标签页，验证11种彩票类型"
echo "3. 确认竞彩足球和竞彩篮球排序靠前"
echo "4. 测试彩票类型切换功能"
echo "5. 访问 http://localhost:8000/admin 测试管理后台"
echo "6. 使用 admin/admin123 登录管理后台"
echo ""
echo "✅ 系统已准备就绪，可以开始浏览器测试！"
