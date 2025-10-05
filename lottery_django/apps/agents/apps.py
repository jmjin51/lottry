"""
代理商应用配置
"""
from django.apps import AppConfig


class AgentsConfig(AppConfig):
    """代理商应用配置"""
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.agents'
    verbose_name = '代理商管理'
    
    def ready(self):
        """应用准备就绪时执行"""
        # 导入信号处理器
        try:
            import apps.agents.signals
        except ImportError:
            pass
