#!/usr/bin/env python
"""
测试认证API脚本
"""
import os
import sys
import django
import requests
import json

def test_auth_api():
    """测试认证API"""
    try:
        # 测试数据
        auth_data = {
            'username': 'testuser001',
            'password': 'test123456'
        }
        
        # 发送请求
        url = 'http://localhost:8000/api/auth/token/'
        response = requests.post(url, json=auth_data)
        
        print(f"状态码: {response.status_code}")
        print(f"响应头: {dict(response.headers)}")
        print(f"响应内容: {response.text}")
        
        if response.status_code == 200:
            data = response.json()
            print(f"成功响应: {json.dumps(data, indent=2, ensure_ascii=False)}")
        else:
            print(f"错误响应: {response.text}")
            
    except Exception as e:
        print(f"测试失败: {e}")

if __name__ == '__main__':
    test_auth_api()
