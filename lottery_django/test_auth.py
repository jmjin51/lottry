#!/usr/bin/env python
"""
测试认证功能
"""
import os
import sys
import django
from django.conf import settings

# 设置Django环境
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'lottery_django.settings')
django.setup()

from django.test import Client
from django.contrib.auth import get_user_model
import json

User = get_user_model()

def test_authentication():
    """测试认证功能"""
    print("开始测试认证功能...")
    
    # 创建测试客户端
    client = Client()
    
    # 测试用户登录
    login_data = {
        'username': 'testuser001',
        'password': 'testpass123'
    }
    
    print(f"测试登录数据: {login_data}")
    
    # 发送登录请求
    response = client.post(
        '/api/auth/token/',
        json.dumps(login_data),
        content_type='application/json'
    )
    
    print(f"响应状态码: {response.status_code}")
    print(f"响应内容: {response.content.decode()}")
    
    if response.status_code == 200:
        data = json.loads(response.content.decode())
        if 'access' in data:
            print("✅ 登录成功！")
            print(f"Access Token: {data['access'][:50]}...")
            print(f"Refresh Token: {data['refresh'][:50]}...")
            
            # 测试使用token访问受保护的端点
            headers = {
                'Authorization': f'Bearer {data["access"]}'
            }
            
            user_info_response = client.get(
                '/api/auth/user-info/',
                **headers
            )
            
            print(f"用户信息响应状态: {user_info_response.status_code}")
            print(f"用户信息响应内容: {user_info_response.content.decode()}")
            
            return True
        else:
            print("❌ 登录失败：响应中没有access token")
            return False
    else:
        print(f"❌ 登录失败：HTTP {response.status_code}")
        return False

def test_user_creation():
    """测试用户创建"""
    print("\n开始测试用户创建...")
    
    # 创建新用户
    user, created = User.objects.get_or_create(
        username='testuser_new',
        defaults={
            'email': 'test_new@example.com',
            'status': 'active'
        }
    )
    
    if created:
        user.set_password('testpass123')
        user.save()
        print("✅ 新用户创建成功")
    else:
        print("ℹ️ 用户已存在")
    
    return user

if __name__ == '__main__':
    # 测试用户创建
    user = test_user_creation()
    
    # 测试认证
    success = test_authentication()
    
    if success:
        print("\n🎉 认证测试通过！")
    else:
        print("\n❌ 认证测试失败！")
