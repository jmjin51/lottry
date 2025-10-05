#!/usr/bin/env python3
"""
简单的WebSocket服务器用于测试
"""
import asyncio
import websockets
import json
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def handle_websocket(websocket, path):
    """处理WebSocket连接"""
    logger.info(f"WebSocket连接: {path}")
    
    try:
        await websocket.send(json.dumps({
            'type': 'connection',
            'message': 'Simple WebSocket server connected'
        }))
        
        async for message in websocket:
            logger.info(f"收到消息: {message}")
            await websocket.send(json.dumps({
                'type': 'echo',
                'message': f'Echo: {message}'
            }))
            
    except websockets.exceptions.ConnectionClosed:
        logger.info("WebSocket连接已关闭")
    except Exception as e:
        logger.error(f"WebSocket错误: {e}")

async def main():
    """启动WebSocket服务器"""
    logger.info("启动简单WebSocket服务器...")
    async with websockets.serve(handle_websocket, "localhost", 8001):
        logger.info("WebSocket服务器运行在 ws://localhost:8001")
        await asyncio.Future()  # 永远运行

if __name__ == "__main__":
    asyncio.run(main())
