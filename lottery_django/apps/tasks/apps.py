"""
任务应用配置
"""
from django.apps import AppConfig


class TasksConfig(AppConfig):
    """任务应用配置"""
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.tasks'
    verbose_name = '异步任务管理'
    
    def ready(self):
        """应用准备就绪时执行"""
        # 导入任务模块
        import apps.tasks.sports
        import apps.tasks.betting
        import apps.tasks.payments
        import apps.tasks.agents
        import apps.tasks.notifications
        import apps.tasks.system
        import apps.tasks.lottery_tasks
        import apps.tasks.lottery_monitor
        import apps.tasks.commission_tasks
        import apps.tasks.commission_monitor
        import apps.tasks.robot_tasks
        import apps.tasks.robot_monitor
