#!/usr/bin/env python
"""
重置数据库脚本
"""

import os
import sys
import shutil
from pathlib import Path

def reset_database():
    """重置数据库"""
    print("🔄 重置数据库...")
    
    # 删除所有SQLite文件
    sqlite_files = [
        'db.sqlite3',
        'lottery_db.sqlite3', 
        'sports_db.sqlite3',
        'lottery_data_db.sqlite3'
    ]
    
    for file in sqlite_files:
        if os.path.exists(file):
            try:
                os.remove(file)
                print(f"✅ 删除 {file}")
            except Exception as e:
                print(f"❌ 删除 {file} 失败: {e}")
    
    # 删除迁移文件（保留__init__.py）
    for app in ['betting', 'users', 'sms_management', 'system_management']:
        migrations_dir = f'apps/{app}/migrations'
        if os.path.exists(migrations_dir):
            for file in os.listdir(migrations_dir):
                if file.endswith('.py') and file != '__init__.py':
                    try:
                        os.remove(os.path.join(migrations_dir, file))
                        print(f"✅ 删除迁移文件: {file}")
                    except Exception as e:
                        print(f"❌ 删除迁移文件失败: {e}")
    
    print("✅ 数据库重置完成！")
    print("📝 现在可以运行: python manage.py makemigrations")
    print("📝 然后运行: python manage.py migrate")

if __name__ == '__main__':
    reset_database()
