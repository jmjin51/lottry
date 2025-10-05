"""
合买应用配置
"""
from django.apps import AppConfig


class GroupBuyingConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.group_buying'
    verbose_name = '合买系统'
    
    def ready(self):
        """应用准备就绪时执行"""
        import apps.group_buying.signals
