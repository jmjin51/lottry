#!/usr/bin/env python3
"""
聊天认证修复脚本
"""
import asyncio
import websockets
import json
import requests

async def test_chat_websocket_with_auth():
    """使用认证测试聊天WebSocket"""
    
    # 首先获取JWT token
    print("🔑 获取JWT认证token...")
    
    try:
        # 登录获取token
        login_data = {
            "username": "admin",
            "password": "admin123"
        }
        
        response = requests.post("http://localhost:8000/api/auth/token/", json=login_data)
        
        if response.status_code == 200:
            token_data = response.json()
            access_token = token_data.get('access')
            print(f"✅ 获取token成功: {access_token[:20]}...")
            
            # 测试WebSocket连接
            ws_url = f"ws://localhost:8000/ws/chat/1/?token={access_token}"
            print(f"🔗 尝试连接聊天WebSocket: {ws_url}")
            
            async with websockets.connect(ws_url) as websocket:
                print("✅ 聊天WebSocket连接成功!")
                
                # 发送测试消息
                test_message = {
                    "type": "chat_message",
                    "message": "Hello from authenticated user!",
                    "room_id": 1
                }
                
                await websocket.send(json.dumps(test_message))
                print(f"📤 发送聊天消息: {test_message}")
                
                # 接收响应
                try:
                    response = await asyncio.wait_for(websocket.recv(), timeout=5.0)
                    print(f"📥 接收响应: {response}")
                except asyncio.TimeoutError:
                    print("⏰ 接收响应超时")
                
        else:
            print(f"❌ 登录失败: {response.status_code} - {response.text}")
            
    except requests.exceptions.ConnectionError:
        print("❌ 无法连接到Django API服务器")
    except Exception as e:
        print(f"❌ 测试失败: {e}")

async def check_chat_room_access():
    """检查聊天室访问权限"""
    print("\n🔍 检查聊天室访问权限...")
    
    try:
        # 获取用户信息
        response = requests.get("http://localhost:8000/api/auth/user-info/")
        
        if response.status_code == 200:
            user_info = response.json()
            print(f"✅ 用户信息: {user_info}")
            
            # 检查聊天室列表
            chat_response = requests.get("http://localhost:8000/api/chat/rooms/")
            
            if chat_response.status_code == 200:
                rooms = chat_response.json()
                print(f"✅ 聊天室列表: {rooms}")
            else:
                print(f"❌ 获取聊天室列表失败: {chat_response.status_code}")
                
        else:
            print(f"❌ 获取用户信息失败: {response.status_code}")
            
    except Exception as e:
        print(f"❌ 检查聊天室权限失败: {e}")

if __name__ == "__main__":
    print("🚀 聊天认证修复测试")
    print("=" * 40)
    
    # 运行测试
    asyncio.run(test_chat_websocket_with_auth())
    asyncio.run(check_chat_room_access())
