#!/usr/bin/env python
"""
完整的PostgreSQL迁移脚本
"""

import os
import sys
import django
from django.core.management import execute_from_command_line

def setup_django():
    """设置Django环境"""
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'lottery_django.settings')
    django.setup()

def test_database_connection():
    """测试数据库连接"""
    print("🔍 测试数据库连接...")
    
    try:
        from django.db import connection
        with connection.cursor() as cursor:
            cursor.execute("SELECT version()")
            result = cursor.fetchone()
            print(f"✅ 数据库连接成功: {result[0][:50]}...")
        return True
    except Exception as e:
        print(f"❌ 数据库连接失败: {e}")
        return False

def migrate_to_postgresql():
    """迁移到PostgreSQL"""
    print("🚀 开始迁移到PostgreSQL...")
    
    # 1. 测试连接
    if not test_database_connection():
        print("❌ 数据库连接失败，请检查PostgreSQL是否运行")
        return False
    
    # 2. 创建迁移文件
    print("📝 创建迁移文件...")
    try:
        execute_from_command_line(['manage.py', 'makemigrations'])
        print("✅ 迁移文件创建成功")
    except Exception as e:
        print(f"❌ 创建迁移文件失败: {e}")
        return False
    
    # 3. 应用迁移
    print("🔄 应用迁移...")
    try:
        execute_from_command_line(['manage.py', 'migrate'])
        print("✅ 迁移应用成功")
    except Exception as e:
        print(f"❌ 应用迁移失败: {e}")
        return False
    
    # 4. 创建超级用户（可选）
    print("👤 创建超级用户...")
    try:
        execute_from_command_line(['manage.py', 'createsuperuser', '--noinput'])
        print("✅ 超级用户创建成功")
    except:
        print("⚠️  超级用户可能已存在，跳过创建")
    
    print("✅ PostgreSQL迁移完成！")
    return True

if __name__ == '__main__':
    setup_django()
    success = migrate_to_postgresql()
    
    if success:
        print("\n🎉 恭喜！PostgreSQL配置完成！")
        print("📊 数据库: lottery_db")
        print("🏈 体育数据库: sports_db")
        print("🔑 用户名: postgres")
        print("🔑 密码: password")
        print("\n🚀 现在可以运行: python manage.py runserver")
    else:
        print("\n❌ 迁移失败，请检查PostgreSQL配置")
        sys.exit(1)
