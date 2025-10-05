"""
缓存应用配置
"""
from django.apps import AppConfig


class CacheConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.cache'
    verbose_name = '缓存管理'
