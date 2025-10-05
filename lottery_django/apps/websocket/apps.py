"""
WebSocket应用配置
"""
from django.apps import AppConfig


class WebsocketConfig(AppConfig):
    """WebSocket应用配置"""
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.websocket'
    verbose_name = 'WebSocket实时通信'
    
    def ready(self):
        """应用准备就绪时执行"""
        # 导入WebSocket相关模块
        try:
            import apps.websocket.consumers
            import apps.websocket.routing
            import apps.websocket.middleware
            import apps.websocket.connection_manager
            import apps.websocket.pushers
            import apps.websocket.services
            import apps.websocket.monitoring
            import apps.websocket.tasks
        except Exception as e:
            # 在Django启动时可能没有事件循环，忽略错误
            pass
