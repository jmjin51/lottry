"""
用户应用配置
"""
from django.apps import AppConfig


class UsersConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.users'
    verbose_name = '用户管理'
    
    def ready(self):
        """应用准备就绪时的回调"""
        # 导入信号处理器
        try:
            import apps.users.signals
        except ImportError:
            pass
