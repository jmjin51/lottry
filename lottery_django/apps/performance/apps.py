"""
性能优化应用配置
"""
from django.apps import AppConfig


class PerformanceConfig(AppConfig):
    """性能优化应用配置"""
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.performance'
    verbose_name = '系统性能优化'
    
    def ready(self):
        """应用准备就绪时执行"""
        # 导入性能优化相关模块
        try:
            import apps.performance.optimizers
            import apps.performance.monitors
            import apps.performance.middleware
            import apps.performance.cache
            import apps.performance.database
        except Exception as e:
            # 在Django启动时可能没有事件循环，忽略错误
            pass
