#!/usr/bin/env python
"""
创建测试用户脚本
"""
import os
import sys
import django

# 设置Django环境
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.development')
django.setup()

from apps.users.models import User

def create_test_user():
    """创建测试用户"""
    try:
        # 检查用户是否已存在
        if User.objects.filter(username='testuser001').exists():
            print("用户 testuser001 已存在")
            user = User.objects.get(username='testuser001')
            print(f"用户信息: {user.username}, 邮箱: {user.email}, 是否激活: {user.is_active}")
        else:
            # 创建新用户
            user = User.objects.create_user(
                username='testuser001',
                email='test@example.com',
                password='test123456',
                is_active=True
            )
            print(f"创建用户成功: {user.username}")
        
        # 设置用户密码
        user.set_password('test123456')
        user.is_active = True
        user.save()
        
        print(f"用户 {user.username} 密码已设置为: test123456")
        print(f"用户是否激活: {user.is_active}")
        
        # 验证密码
        if user.check_password('test123456'):
            print("密码验证成功")
        else:
            print("密码验证失败")
            
    except Exception as e:
        print(f"创建用户失败: {e}")

if __name__ == '__main__':
    create_test_user()
