#!/usr/bin/env python
"""
Celery Beat启动脚本
"""
import os
import sys
import django
from django.conf import settings

# 设置Django环境
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'lottery_django.settings')
django.setup()

from celery import Celery
from celery.beat import ScheduleEntry

# 创建Celery应用
app = Celery('lottery_django')

# 配置Celery
app.config_from_object('django.conf:settings', namespace='CELERY')

# 自动发现任务
app.autodiscover_tasks()

if __name__ == '__main__':
    # 启动Celery Beat
    app.start()
