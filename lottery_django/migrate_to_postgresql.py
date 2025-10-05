#!/usr/bin/env python
"""
数据库迁移脚本：从SQLite迁移到PostgreSQL
"""

import os
import sys
import django
from django.core.management import execute_from_command_line

def setup_django():
    """设置Django环境"""
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'lottery_django.settings')
    django.setup()

def migrate_to_postgresql():
    """迁移到PostgreSQL"""
    print("🚀 开始迁移到PostgreSQL...")
    
    # 1. 创建迁移文件
    print("📝 创建迁移文件...")
    execute_from_command_line(['manage.py', 'makemigrations'])
    
    # 2. 应用迁移
    print("🔄 应用迁移...")
    execute_from_command_line(['manage.py', 'migrate'])
    
    # 3. 创建超级用户（可选）
    print("👤 创建超级用户...")
    try:
        execute_from_command_line(['manage.py', 'createsuperuser', '--noinput'])
    except:
        print("⚠️  超级用户可能已存在，跳过创建")
    
    print("✅ 迁移完成！")

if __name__ == '__main__':
    setup_django()
    migrate_to_postgresql()
