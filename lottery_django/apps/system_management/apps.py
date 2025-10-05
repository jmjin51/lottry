"""
系统管理应用配置
"""
from django.apps import AppConfig


class SystemManagementConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.system_management'
    verbose_name = '系统管理'
    
    def ready(self):
        """应用准备就绪时的初始化"""
        # 可以在这里添加信号处理器等初始化代码
        pass