#!/usr/bin/env python
"""
PostgreSQL最终配置和测试脚本
"""

import os
import subprocess
import time
import django
from django.conf import settings

def run_command(command, description):
    """运行命令并显示结果"""
    print(f"🔄 {description}...")
    try:
        result = subprocess.run(command, shell=True, capture_output=True, text=True)
        if result.returncode == 0:
            print(f"✅ {description}成功")
            if result.stdout.strip():
                print(f"📋 输出: {result.stdout.strip()}")
            return True
        else:
            print(f"❌ {description}失败: {result.stderr.strip()}")
            return False
    except Exception as e:
        print(f"❌ {description}异常: {e}")
        return False

def setup_django():
    """设置Django环境"""
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'lottery_django.settings')
    django.setup()

def main():
    """主函数"""
    print("🚀 PostgreSQL最终配置开始...")
    
    # 1. 检查Docker容器状态
    print("\n📦 检查Docker容器状态...")
    if not run_command("docker ps", "检查Docker容器"):
        print("❌ Docker未运行，请先启动Docker Desktop")
        return False
    
    # 2. 启动PostgreSQL容器
    print("\n🐘 启动PostgreSQL容器...")
    run_command("docker start lottery-postgres", "启动主数据库容器")
    run_command("docker start lottery-sports-postgres", "启动体育数据库容器")
    
    # 等待容器启动
    print("⏳ 等待容器启动...")
    time.sleep(5)
    
    # 3. 检查容器状态
    print("\n🔍 检查容器状态...")
    run_command("docker ps", "查看运行中的容器")
    
    # 4. 测试数据库连接
    print("\n🔗 测试数据库连接...")
    if run_command("python -c \"import psycopg2; conn = psycopg2.connect(host='localhost', port=5432, database='lottery_db', user='postgres', password='password'); print('主数据库连接成功!'); conn.close()\"", "测试主数据库连接"):
        print("✅ 主数据库连接正常")
    else:
        print("❌ 主数据库连接失败")
        return False
    
    # 5. 设置Django环境
    print("\n⚙️ 设置Django环境...")
    setup_django()
    
    # 6. 运行Django迁移
    print("\n🔄 运行Django迁移...")
    if run_command("python manage.py migrate", "运行数据库迁移"):
        print("✅ 数据库迁移成功")
    else:
        print("❌ 数据库迁移失败")
        return False
    
    # 7. 测试Django模型
    print("\n🧪 测试Django模型...")
    try:
        from django.db import connection
        with connection.cursor() as cursor:
            cursor.execute("SELECT table_name FROM information_schema.tables WHERE table_schema = 'public'")
            tables = [row[0] for row in cursor.fetchall()]
            print(f"✅ 数据库表创建成功，共{len(tables)}个表")
            print(f"📋 表列表: {tables[:10]}...")
    except Exception as e:
        print(f"❌ 模型测试失败: {e}")
        return False
    
    # 8. 创建超级用户
    print("\n👤 创建超级用户...")
    run_command("python manage.py createsuperuser --username admin --email admin@example.com --noinput", "创建超级用户")
    
    print("\n🎉 PostgreSQL配置完成！")
    print("📊 数据库信息:")
    print("   - 主数据库: localhost:5432/lottery_db")
    print("   - 体育数据库: localhost:5433/sports_db")
    print("   - 用户名: postgres")
    print("   - 密码: password")
    print("   - 超级用户: admin")
    print("\n🚀 现在可以运行: python manage.py runserver")
    
    return True

if __name__ == '__main__':
    success = main()
    if not success:
        print("\n❌ 配置失败，请检查错误信息")
        exit(1)
