#!/bin/bash

# 系统状态检查脚本

echo "🔍 彩票系统状态检查"
echo "=================="

# 检查前端服务器
echo "📱 前端服务器状态:"
if lsof -i :1667 >/dev/null 2>&1; then
    echo "✅ 前端服务器运行中 (端口 1667)"
    echo "🌐 访问地址: http://localhost:1667"
else
    echo "❌ 前端服务器未运行"
fi

# 检查后端服务器
echo ""
echo "🔧 后端服务器状态:"
if lsof -i :8000 >/dev/null 2>&1; then
    echo "✅ 后端服务器运行中 (端口 8000)"
    echo "🌐 访问地址: http://localhost:8000"
else
    echo "❌ 后端服务器未运行"
fi

# 测试API连接
echo ""
echo "🧪 API连接测试:"
if curl -s -o /dev/null -w "主页状态码: %{http_code}\n" http://localhost:8000/ 2>/dev/null; then
    echo "✅ Django API响应正常"
else
    echo "❌ Django API无响应"
fi

# 测试前端连接
echo ""
echo "🧪 前端连接测试:"
if curl -s -o /dev/null -w "前端状态码: %{http_code}\n" http://localhost:1667/ 2>/dev/null; then
    echo "✅ 前端应用响应正常"
else
    echo "❌ 前端应用无响应"
fi

# 检查虚拟环境
echo ""
echo "🐍 Python虚拟环境状态:"
if [ -d "lottery_env" ]; then
    echo "✅ 虚拟环境存在"
    if source lottery_env/bin/activate 2>/dev/null && python --version 2>/dev/null; then
        echo "✅ 虚拟环境可激活"
    else
        echo "❌ 虚拟环境激活失败"
    fi
else
    echo "❌ 虚拟环境不存在"
fi

# 检查关键文件
echo ""
echo "📁 关键文件检查:"
files=(
    "lottery_django/manage.py"
    "wap/package.json"
    "wap/src/App.vue"
    "run_django_simple.sh"
    "start_django_venv.sh"
)

for file in "${files[@]}"; do
    if [ -f "$file" ]; then
        echo "✅ $file"
    else
        echo "❌ $file (缺失)"
    fi
done

echo ""
echo "🎯 系统状态总结:"
echo "=================="
echo "前端: http://localhost:1667"
echo "后端: http://localhost:8000"
echo "管理员: http://localhost:8000/admin (admin/admin123)"
echo ""
echo "💡 如果遇到问题，请检查:"
echo "1. 端口是否被占用"
echo "2. 虚拟环境是否正确激活"
echo "3. 依赖包是否完整安装"
echo "4. 数据库迁移是否完成"
