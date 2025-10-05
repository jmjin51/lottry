"""
后台管理应用配置
"""
from django.apps import AppConfig


class AdminConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.admin'
    label = 'lottery_admin'  # 避免与Django内置admin冲突
    verbose_name = '后台管理系统'
    
    def ready(self):
        """应用准备就绪时执行"""
        import apps.admin.signals
