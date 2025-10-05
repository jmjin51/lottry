"""
测试WebSocket路由配置
"""
from django.urls import path
from channels.generic.websocket import AsyncWebsocketConsumer
import logging

logger = logging.getLogger(__name__)

class TestConsumer(AsyncWebsocketConsumer):
    """测试WebSocket消费者"""
    
    async def connect(self):
        """连接WebSocket"""
        await self.accept()
        await self.send(text_data='{"type": "connection", "message": "Test WebSocket connected"}')
        logger.info("Test WebSocket connected")
    
    async def disconnect(self, close_code):
        """断开WebSocket连接"""
        logger.info(f"Test WebSocket disconnected: {close_code}")
    
    async def receive(self, text_data):
        """接收消息"""
        logger.info(f"Test WebSocket received: {text_data}")
        await self.send(text_data=f'{{"type": "echo", "message": "Echo: {text_data}"}}')

# 测试路由
test_websocket_urlpatterns = [
    path('ws/test/', TestConsumer.as_asgi()),
]
