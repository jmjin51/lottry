"""
短信管理应用配置
"""
from django.apps import AppConfig


class SmsManagementConfig(AppConfig):
    """短信管理应用配置"""
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.sms_management'
    verbose_name = '短信管理'
    
    def ready(self):
        """应用准备就绪时的处理"""
        # 可以在这里注册信号处理器等
        pass