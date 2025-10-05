"""
投注应用配置
"""
from django.apps import AppConfig


class BettingConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.betting'
    verbose_name = '投注管理'
