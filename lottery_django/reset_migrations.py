#!/usr/bin/env python
"""
重置所有迁移文件
"""

import os
import shutil
import django
from django.core.management import call_command

def setup_django():
    """设置Django环境"""
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'lottery_django.settings')
    django.setup()

def reset_all_migrations():
    """重置所有迁移文件"""
    print("🔄 重置所有迁移文件...")
    
    # 获取所有应用
    from django.conf import settings
    apps = [app for app in settings.INSTALLED_APPS if not app.startswith('django.')]
    
    print(f"📋 找到 {len(apps)} 个应用: {apps}")
    
    # 删除所有迁移文件（除了__init__.py）
    for app in apps:
        app_path = app.replace('.', os.sep)
        migrations_dir = os.path.join(settings.BASE_DIR, app_path, 'migrations')
        
        if os.path.exists(migrations_dir):
            print(f"🗑️  清理 {app} 的迁移文件...")
            for filename in os.listdir(migrations_dir):
                if filename.endswith('.py') and filename != '__init__.py':
                    file_path = os.path.join(migrations_dir, filename)
                    try:
                        os.remove(file_path)
                        print(f"  ✅ 删除: {filename}")
                    except OSError as e:
                        print(f"  ❌ 删除失败: {filename} - {e}")
    
    print("✅ 迁移文件清理完成")
    
    # 重新创建迁移文件
    print("📝 重新创建迁移文件...")
    try:
        call_command('makemigrations')
        print("✅ 迁移文件创建成功")
    except Exception as e:
        print(f"❌ 创建迁移文件失败: {e}")
        return False
    
    return True

if __name__ == '__main__':
    setup_django()
    success = reset_all_migrations()
    
    if success:
        print("\n🎉 迁移重置完成！")
        print("🚀 现在可以运行: python manage.py migrate")
    else:
        print("\n❌ 迁移重置失败")
