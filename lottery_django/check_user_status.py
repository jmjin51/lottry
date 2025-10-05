#!/usr/bin/env python
"""
检查用户状态脚本
"""
import os
import sys
import django

# 设置Django环境
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.development')
django.setup()

from apps.users.models import User

def check_user_status():
    """检查用户状态"""
    try:
        user = User.objects.get(username='testuser001')
        print(f"用户信息:")
        print(f"  用户名: {user.username}")
        print(f"  邮箱: {user.email}")
        print(f"  状态: {user.status}")
        print(f"  是否激活: {user.is_active}")
        print(f"  是否锁定: {user.is_locked()}")
        print(f"  登录失败次数: {user.login_failure}")
        
        # 检查密码
        if user.check_password('test123456'):
            print("  密码验证: 成功")
        else:
            print("  密码验证: 失败")
            
        # 设置用户状态为active
        user.status = 'active'
        user.is_active = True
        user.save()
        print(f"  用户状态已设置为: {user.status}")
        
    except User.DoesNotExist:
        print("用户不存在")
    except Exception as e:
        print(f"检查用户状态失败: {e}")

if __name__ == '__main__':
    check_user_status()
