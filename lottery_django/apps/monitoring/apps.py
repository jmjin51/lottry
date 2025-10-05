"""
监控应用配置
"""
from django.apps import AppConfig


class MonitoringConfig(AppConfig):
    """监控应用配置"""
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.monitoring'
    verbose_name = '监控模块'
    
    def ready(self):
        """应用准备就绪时的初始化"""
        # 延迟启动监控，避免在应用初始化时访问数据库
        import threading
        import time
        
        def delayed_startup():
            """延迟启动监控服务"""
            time.sleep(2)  # 等待2秒确保Django完全初始化
            try:
                from .app_monitor import start_monitoring
                from .log_collector import start_log_collection
                
                start_monitoring()
                start_log_collection()
            except Exception as e:
                import logging
                logger = logging.getLogger(__name__)
                logger.error(f"启动监控失败: {e}")
        
        # 在后台线程中启动监控
        threading.Thread(target=delayed_startup, daemon=True).start()