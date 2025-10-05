#!/usr/bin/env python3
"""
WebSocket连接测试脚本
"""
import asyncio
import websockets
import json

async def test_websocket():
    """测试WebSocket连接"""
    uri = "ws://localhost:8000/ws/minimal/"
    
    try:
        print(f"🔗 尝试连接到: {uri}")
        async with websockets.connect(uri) as websocket:
            print("✅ WebSocket连接成功!")
            
            # 发送测试消息
            message = {"type": "test", "message": "Hello WebSocket"}
            await websocket.send(json.dumps(message))
            print(f"📤 发送消息: {message}")
            
            # 接收响应
            response = await websocket.recv()
            print(f"📥 接收响应: {response}")
            
    except websockets.exceptions.InvalidStatus as e:
        print(f"❌ WebSocket连接失败 - HTTP状态码: {e.response.status_code}")
        print(f"   响应内容: {e.response.reason}")
    except Exception as e:
        print(f"❌ WebSocket连接错误: {e}")

if __name__ == "__main__":
    asyncio.run(test_websocket())
