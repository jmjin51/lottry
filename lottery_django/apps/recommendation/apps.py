"""
智能推荐系统应用配置
"""
from django.apps import AppConfig


class RecommendationConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.recommendation'
    verbose_name = '智能推荐'
