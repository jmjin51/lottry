"""
体育数据应用配置
"""
from django.apps import AppConfig


class SportsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.sports'
    verbose_name = '体育数据'
