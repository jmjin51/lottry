"""
ASGI配置
"""
import os
import django
from django.core.asgi import get_asgi_application

# 设置Django设置模块
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.development')

# 初始化Django
django.setup()

# 获取Django应用
django_asgi_app = get_asgi_application()

# 导入WebSocket相关模块
from channels.routing import ProtocolTypeRouter, URLRouter
from channels.auth import AuthMiddlewareStack
from channels.security.websocket import AllowedHostsOriginValidator
from apps.websocket.routing import websocket_urlpatterns
from apps.websocket.simple_middleware import WebSocketMiddlewareStack

# ASGI应用配置
application = ProtocolTypeRouter({
    # HTTP协议路由到Django应用
    "http": django_asgi_app,
    
    # WebSocket协议路由
    "websocket": WebSocketMiddlewareStack(
        URLRouter(
            websocket_urlpatterns
        )
    ),
})