"""
会员管理应用配置
"""
from django.apps import AppConfig


class MembersConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.members'
    verbose_name = '会员管理'
    
    def ready(self):
        """应用准备就绪时执行"""
        import apps.members.signals
