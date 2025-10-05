"""
最小化的ASGI应用用于测试
"""
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.routing import ProtocolTypeRouter, URLRouter
from django.urls import path
import json

class MinimalConsumer(AsyncWebsocketConsumer):
    """最小化WebSocket消费者"""
    
    async def connect(self):
        """连接WebSocket"""
        await self.accept()
        await self.send(text_data=json.dumps({
            'type': 'connection',
            'message': 'Minimal WebSocket connected'
        }))
        print("Minimal WebSocket connected")
    
    async def disconnect(self, close_code):
        """断开WebSocket连接"""
        print(f"Minimal WebSocket disconnected: {close_code}")
    
    async def receive(self, text_data):
        """接收消息"""
        print(f"Minimal WebSocket received: {text_data}")
        await self.send(text_data=json.dumps({
            'type': 'echo',
            'message': f'Echo: {text_data}'
        }))

# WebSocket路由
websocket_urlpatterns = [
    path('ws/minimal/', MinimalConsumer.as_asgi()),
]

# ASGI应用
application = ProtocolTypeRouter({
    "websocket": URLRouter(websocket_urlpatterns),
})
