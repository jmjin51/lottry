#!/usr/bin/env python3
"""
WebSocket连接状态检查脚本
"""
import asyncio
import websockets
import json
import sys

async def check_websocket_endpoints():
    """检查WebSocket端点状态"""
    endpoints = [
        "ws://localhost:8000/ws/chat/1/",
        "ws://localhost:8000/ws/test/",
        "ws://localhost:8000/ws/minimal/",
        "ws://localhost:8000/ws/simple/"
    ]
    
    print("🔍 检查WebSocket端点状态...")
    print("=" * 50)
    
    for endpoint in endpoints:
        try:
            print(f"🔗 测试端点: {endpoint}")
            
            # 尝试连接WebSocket
            async with websockets.connect(endpoint) as websocket:
                print(f"✅ 连接成功: {endpoint}")
                
                # 发送测试消息
                test_message = {"type": "test", "message": "Hello WebSocket"}
                await websocket.send(json.dumps(test_message))
                print(f"📤 发送消息成功")
                
                # 尝试接收响应（设置超时）
                try:
                    response = await asyncio.wait_for(websocket.recv(), timeout=5.0)
                    print(f"📥 接收响应: {response}")
                except asyncio.TimeoutError:
                    print("⏰ 接收响应超时")
                
        except websockets.exceptions.InvalidStatus as e:
            print(f"❌ HTTP错误 {e.response.status_code}: {endpoint}")
        except websockets.exceptions.ConnectionRefused:
            print(f"❌ 连接被拒绝: {endpoint}")
        except Exception as e:
            print(f"❌ 其他错误: {e}")
        
        print("-" * 30)

if __name__ == "__main__":
    asyncio.run(check_websocket_endpoints())
