"""
简化的ASGI应用用于测试
"""
from channels.routing import ProtocolTypeRouter, URLRouter
from channels.generic.websocket import AsyncWebsocketConsumer
from django.urls import path
import logging

logger = logging.getLogger(__name__)

class SimpleConsumer(AsyncWebsocketConsumer):
    """简单的WebSocket消费者"""
    
    async def connect(self):
        """连接WebSocket"""
        await self.accept()
        await self.send(text_data='{"type": "connection", "message": "Simple WebSocket connected"}')
        logger.info("Simple WebSocket connected")
    
    async def disconnect(self, close_code):
        """断开WebSocket连接"""
        logger.info(f"Simple WebSocket disconnected: {close_code}")
    
    async def receive(self, text_data):
        """接收消息"""
        logger.info(f"Simple WebSocket received: {text_data}")
        await self.send(text_data=f'{{"type": "echo", "message": "Echo: {text_data}"}}')

# 简单的WebSocket路由
websocket_urlpatterns = [
    path('ws/simple/', SimpleConsumer.as_asgi()),
]

# 简化的ASGI应用
application = ProtocolTypeRouter({
    "websocket": URLRouter(websocket_urlpatterns),
})
