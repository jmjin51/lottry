"""
支付应用配置
"""
from django.apps import AppConfig


class PaymentsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.payments'
    verbose_name = '支付管理'
    
    def ready(self):
        # 导入信号或执行其他初始化操作
        pass
