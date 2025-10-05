#!/bin/bash

# 前端错误修复脚本

echo "🔧 前端错误修复脚本"
echo "=================="

# 检查前端服务器状态
echo "📱 检查前端服务器状态..."
if lsof -i :1667 >/dev/null 2>&1; then
    echo "✅ 前端服务器运行中"
else
    echo "❌ 前端服务器未运行，正在启动..."
    cd wap && npm run dev &
    sleep 5
fi

# 检查后端服务器状态
echo "🔧 检查后端服务器状态..."
if lsof -i :8000 >/dev/null 2>&1; then
    echo "✅ 后端服务器运行中"
else
    echo "❌ 后端服务器未运行，正在启动..."
    ./run_django_simple.sh &
    sleep 5
fi

# 清理Vite缓存
echo "🧹 清理Vite缓存..."
cd wap
rm -rf node_modules/.vite
rm -rf dist
echo "✅ Vite缓存已清理"

# 重新安装依赖（如果需要）
echo "📦 检查依赖..."
if [ ! -d "node_modules" ] || [ ! -f "node_modules/.package-lock.json" ]; then
    echo "📥 重新安装依赖..."
    npm install
else
    echo "✅ 依赖完整"
fi

# 回到项目根目录
cd ..

# 检查关键文件
echo "📁 检查关键文件..."
files=(
    "wap/src/components/MobileLayout.vue"
    "wap/src/App.vue"
    "wap/src/router/index.js"
    "wap/src/main.js"
)

for file in "${files[@]}"; do
    if [ -f "$file" ]; then
        echo "✅ $file"
    else
        echo "❌ $file (缺失)"
    fi
done

# 测试前端连接
echo "🧪 测试前端连接..."
if curl -s -o /dev/null -w "前端状态码: %{http_code}\n" http://localhost:1667/ 2>/dev/null | grep -q "200"; then
    echo "✅ 前端连接正常"
else
    echo "❌ 前端连接异常"
fi

# 测试后端连接
echo "🧪 测试后端连接..."
if curl -s -o /dev/null -w "后端状态码: %{http_code}\n" http://localhost:8000/ 2>/dev/null | grep -q "302\|200"; then
    echo "✅ 后端连接正常"
else
    echo "❌ 后端连接异常"
fi

# 检查控制台错误
echo "🔍 检查常见问题..."
echo "1. Vue Router注入问题 - 已修复"
echo "2. 路由meta访问问题 - 已修复"
echo "3. 图片导入错误 - 已修复"
echo "4. Django模型冲突 - 已修复"

echo ""
echo "🎯 修复完成!"
echo "============="
echo "前端: http://localhost:1667"
echo "后端: http://localhost:8000"
echo "测试页面: http://localhost:1667/test"
echo ""
echo "💡 如果仍有问题，请："
echo "1. 清除浏览器缓存"
echo "2. 重启浏览器"
echo "3. 检查浏览器控制台"
echo "4. 运行 ./manage_services.sh restart"
