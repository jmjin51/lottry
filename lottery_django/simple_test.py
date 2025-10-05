#!/usr/bin/env python
"""
简化的认证测试
"""
import os
import sys
import django
from django.conf import settings

# 设置Django环境
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'lottery_django.settings')
django.setup()

from django.contrib.auth import get_user_model
from django.contrib.auth import authenticate

User = get_user_model()

def test_basic_auth():
    """测试基本认证功能"""
    print("开始测试基本认证功能...")
    
    # 检查用户是否存在
    try:
        user = User.objects.get(username='testuser001')
        print(f"✅ 用户存在: {user.username}")
        
        # 测试密码验证
        if user.check_password('testpass123'):
            print("✅ 密码验证成功")
        else:
            print("❌ 密码验证失败")
            
        # 测试Django认证
        auth_user = authenticate(username='testuser001', password='testpass123')
        if auth_user:
            print("✅ Django认证成功")
            return True
        else:
            print("❌ Django认证失败")
            return False
            
    except User.DoesNotExist:
        print("❌ 用户不存在")
        return False

def test_postgresql_connection():
    """测试PostgreSQL连接"""
    print("\n开始测试PostgreSQL连接...")
    
    try:
        from django.db import connection
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            result = cursor.fetchone()
            if result:
                print("✅ PostgreSQL连接成功")
                return True
            else:
                print("❌ PostgreSQL连接失败")
                return False
    except Exception as e:
        print(f"❌ PostgreSQL连接错误: {e}")
        return False

if __name__ == '__main__':
    print("🚀 开始简化测试...")
    
    # 测试PostgreSQL连接
    db_ok = test_postgresql_connection()
    
    # 测试基本认证
    auth_ok = test_basic_auth()
    
    if db_ok and auth_ok:
        print("\n🎉 所有测试通过！")
    else:
        print("\n❌ 部分测试失败！")
