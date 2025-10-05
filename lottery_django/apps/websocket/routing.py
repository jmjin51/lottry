"""
WebSocket路由配置
"""
import logging
from django.urls import path
from .consumers import (
    LotteryConsumer,
    BettingConsumer,
    SportsConsumer,
    NotificationConsumer,
    SystemConsumer
)
from apps.chat.consumers import ChatConsumer

logger = logging.getLogger('lottery_django.websocket')

# WebSocket URL模式
websocket_urlpatterns = [
    # 彩票相关WebSocket
    path('ws/lottery/', LotteryConsumer.as_asgi()),
    path('ws/lottery/<str:lottery_type>/', LotteryConsumer.as_asgi()),
    
    # 投注相关WebSocket
    path('ws/betting/', BettingConsumer.as_asgi()),
    path('ws/betting/<str:user_id>/', BettingConsumer.as_asgi()),
    
    # 体育数据相关WebSocket
    path('ws/sports/', SportsConsumer.as_asgi()),
    path('ws/sports/<str:league_id>/', SportsConsumer.as_asgi()),
    path('ws/sports/match/<str:match_id>/', SportsConsumer.as_asgi()),
    
    # 通知相关WebSocket
    path('ws/notifications/', NotificationConsumer.as_asgi()),
    path('ws/notifications/<str:user_id>/', NotificationConsumer.as_asgi()),
    
    # 系统相关WebSocket
    path('ws/system/', SystemConsumer.as_asgi()),
    path('ws/system/status/', SystemConsumer.as_asgi()),
    
    # 聊天室相关WebSocket
    path('ws/chat/<int:room_id>/', ChatConsumer.as_asgi()),
]

logger.info(f"WebSocket URL patterns loaded: {len(websocket_urlpatterns)} patterns")
for pattern in websocket_urlpatterns:
    logger.info(f"  - {pattern.pattern}")
