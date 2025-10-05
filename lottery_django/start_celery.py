#!/usr/bin/env python
"""
Celery启动脚本
"""
import os
import sys
import django
from django.conf import settings

# 设置Django环境
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'lottery_django.settings')
django.setup()

from celery import Celery
from celery.signals import worker_ready, worker_shutdown

# 创建Celery应用
app = Celery('lottery_django')

# 配置Celery
app.config_from_object('django.conf:settings', namespace='CELERY')

# 自动发现任务
app.autodiscover_tasks()

# 信号处理
@worker_ready.connect
def worker_ready_handler(sender=None, **kwargs):
    """Worker准备就绪时的处理"""
    print("Celery Worker已准备就绪")

@worker_shutdown.connect
def worker_shutdown_handler(sender=None, **kwargs):
    """Worker关闭时的处理"""
    print("Celery Worker正在关闭")

if __name__ == '__main__':
    # 启动Celery Worker
    app.start()
