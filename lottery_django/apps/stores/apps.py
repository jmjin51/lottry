"""
店铺管理应用配置
"""
from django.apps import AppConfig


class StoresConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.stores'
    verbose_name = '店铺管理'
    
    def ready(self):
        """应用准备就绪时执行"""
        import apps.stores.signals
