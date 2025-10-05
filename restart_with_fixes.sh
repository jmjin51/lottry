#!/bin/bash

echo "🚀 重启服务器应用console警告修复"
echo "=================================="

# 停止所有服务器
echo "🛑 停止所有服务器..."
kill $(lsof -t -i:1667) 2>/dev/null
kill $(lsof -t -i:8000) 2>/dev/null
sleep 2

# 清理前端缓存
echo "🧹 清理前端缓存..."
cd wap
rm -rf node_modules/.vite
echo "✅ 前端缓存已清理"

# 启动前端服务器
echo "📱 启动前端服务器..."
npm run dev &
FRONTEND_PID=$!
echo "✅ 前端服务器已启动 (PID: $FRONTEND_PID)"

# 等待前端启动
sleep 3

# 启动后端服务器
echo "🔧 启动后端服务器..."
cd ../lottery_django
source ../lottery_env/bin/activate
daphne -b 0.0.0.0 -p 8000 lottery_django.asgi:application &
BACKEND_PID=$!
echo "✅ 后端服务器已启动 (PID: $BACKEND_PID)"

# 等待后端启动
sleep 5

# 测试修复效果
echo ""
echo "🧪 测试修复效果..."
cd ..
python3 test_console_fixes.py

echo ""
echo "🎉 服务器重启完成！"
echo "===================="
echo "📱 前端地址: http://localhost:1667"
echo "🔧 后端地址: http://localhost:8000"
echo "⚙️  管理后台: http://localhost:8000/admin"
echo ""
echo "📋 验证清单:"
echo "1. 打开浏览器访问 http://localhost:1667"
echo "2. 按F12打开开发者工具"
echo "3. 查看Console标签页"
echo "4. 确认没有红色警告或错误"
echo "5. 测试聊天功能是否正常"
echo ""
echo "💡 如果还有问题，请检查:"
echo "- 浏览器缓存是否已清除"
echo "- 网络连接是否正常"
echo "- 服务器日志是否有新错误"
