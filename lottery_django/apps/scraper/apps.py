from django.apps import AppConfig


class ScraperConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.scraper'
    verbose_name = '爬虫管理'
    
    def ready(self):
        """应用准备就绪时的初始化"""
        # 可以在这里添加信号处理器等初始化代码
        pass
