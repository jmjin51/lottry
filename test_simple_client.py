#!/usr/bin/env python3
"""
简单的WebSocket客户端测试
"""
import asyncio
import websockets
import json

async def test_simple_websocket():
    """测试简单WebSocket服务器"""
    uri = "ws://localhost:8001/"
    
    try:
        print(f"🔗 尝试连接到: {uri}")
        async with websockets.connect(uri) as websocket:
            print("✅ WebSocket连接成功!")
            
            # 发送测试消息
            message = {"type": "test", "message": "Hello Simple WebSocket"}
            await websocket.send(json.dumps(message))
            print(f"📤 发送消息: {message}")
            
            # 接收响应
            response = await websocket.recv()
            print(f"📥 接收响应: {response}")
            
            # 发送另一个消息
            await websocket.send("Hello again")
            response2 = await websocket.recv()
            print(f"📥 接收响应2: {response2}")
            
    except Exception as e:
        print(f"❌ WebSocket连接错误: {e}")

if __name__ == "__main__":
    asyncio.run(test_simple_websocket())
