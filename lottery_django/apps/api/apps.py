"""
API接口兼容性应用配置
"""
from django.apps import AppConfig


class ApiConfig(AppConfig):
    """API接口兼容性应用配置"""
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.api'
    verbose_name = 'API接口兼容性'
    
    def ready(self):
        """应用准备就绪时执行"""
        # 导入API兼容性模块
        import apps.api.compatibility
        import apps.api.middleware
