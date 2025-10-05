#!/bin/bash

# Django API测试脚本

echo "🧪 Django API测试"
echo "================="

# 测试主页
echo "📄 测试主页..."
curl -s -o /dev/null -w "主页状态码: %{http_code}\n" http://localhost:8000/

# 测试API根路径
echo "🔗 测试API根路径..."
curl -s -o /dev/null -w "API状态码: %{http_code}\n" http://localhost:8000/api/

# 测试管理员页面
echo "👤 测试管理员页面..."
curl -s -o /dev/null -w "管理员页面状态码: %{http_code}\n" http://localhost:8000/admin/

# 测试健康检查
echo "💓 测试健康检查..."
curl -s -o /dev/null -w "健康检查状态码: %{http_code}\n" http://localhost:8000/api/health/

echo ""
echo "✅ API测试完成!"
echo "🌐 访问地址:"
echo "  - 主页: http://localhost:8000/"
echo "  - API: http://localhost:8000/api/"
echo "  - 管理员: http://localhost:8000/admin/"
echo "  - 健康检查: http://localhost:8000/api/health/"
