"""
安全应用配置
"""
from django.apps import AppConfig


class SecurityConfig(AppConfig):
    """安全应用配置"""
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.security'
    verbose_name = '安全模块'
    
    def ready(self):
        """应用准备就绪时的初始化"""
        # 导入信号处理器
        try:
            from . import signals
        except ImportError:
            pass