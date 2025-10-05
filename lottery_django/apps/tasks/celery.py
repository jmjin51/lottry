"""
Celery配置
"""
import os
from celery import Celery
from django.conf import settings

# 设置Django环境
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'lottery_django.settings')

# 创建Celery应用
app = Celery('lottery_django')

# 使用Django的配置
app.config_from_object('django.conf:settings', namespace='CELERY')

# 自动发现任务
app.autodiscover_tasks()

# Celery配置
app.conf.update(
    # 任务序列化
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    timezone='Asia/Shanghai',
    enable_utc=True,
    
    # 任务路由
    task_routes={
        'apps.tasks.sports.*': {'queue': 'sports'},
        'apps.tasks.betting.*': {'queue': 'betting'},
        'apps.tasks.payments.*': {'queue': 'payments'},
        'apps.tasks.agents.*': {'queue': 'agents'},
        'apps.tasks.notifications.*': {'queue': 'notifications'},
    },
    
    # 任务优先级
    task_default_priority=5,
    task_priority_steps=list(range(10)),
    
    # 任务超时
    task_soft_time_limit=300,  # 5分钟
    task_time_limit=600,       # 10分钟
    
    # 任务重试
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    
    # 结果后端
    result_backend='redis://localhost:6379/1',
    result_expires=3600,  # 1小时
    
    # 任务监控
    worker_send_task_events=True,
    task_send_sent_event=True,
    
    # 任务压缩
    task_compression='gzip',
    result_compression='gzip',
    
    # 任务追踪
    task_track_started=True,
    task_reject_on_worker_lost=True,
)

@app.task(bind=True)
def debug_task(self):
    """调试任务"""
    print(f'Request: {self.request!r}')
