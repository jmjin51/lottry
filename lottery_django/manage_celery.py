#!/usr/bin/env python
"""
Celery任务管理脚本
"""
import os
import sys
import django
from django.conf import settings

# 设置Django环境
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'lottery_django.settings')
django.setup()

from celery import Celery
from celery.result import AsyncResult

# 创建Celery应用
app = Celery('lottery_django')

# 配置Celery
app.config_from_object('django.conf:settings', namespace='CELERY')

# 自动发现任务
app.autodiscover_tasks()

def list_tasks():
    """列出所有任务"""
    print("可用的任务:")
    for task_name in sorted(app.tasks.keys()):
        if not task_name.startswith('celery.'):
            print(f"  - {task_name}")

def get_task_info(task_name):
    """获取任务信息"""
    if task_name in app.tasks:
        task = app.tasks[task_name]
        print(f"任务: {task_name}")
        print(f"  名称: {task.name}")
        print(f"  绑定: {task.bind}")
        print(f"  最大重试: {task.max_retries}")
        print(f"  默认重试延迟: {task.default_retry_delay}")
    else:
        print(f"任务 {task_name} 不存在")

def execute_task(task_name, *args, **kwargs):
    """执行任务"""
    if task_name in app.tasks:
        result = app.send_task(task_name, args=args, kwargs=kwargs)
        print(f"任务已提交: {task_name}")
        print(f"任务ID: {result.id}")
        return result.id
    else:
        print(f"任务 {task_name} 不存在")
        return None

def get_task_result(task_id):
    """获取任务结果"""
    result = AsyncResult(task_id, app=app)
    print(f"任务ID: {task_id}")
    print(f"状态: {result.status}")
    print(f"结果: {result.result}")
    if result.failed():
        print(f"错误: {result.traceback}")

def main():
    """主函数"""
    if len(sys.argv) < 2:
        print("用法: python manage_celery.py <command> [args...]")
        print("命令:")
        print("  list                    - 列出所有任务")
        print("  info <task_name>        - 获取任务信息")
        print("  execute <task_name>      - 执行任务")
        print("  result <task_id>        - 获取任务结果")
        return
    
    command = sys.argv[1]
    
    if command == 'list':
        list_tasks()
    elif command == 'info':
        if len(sys.argv) < 3:
            print("请提供任务名称")
            return
        task_name = sys.argv[2]
        get_task_info(task_name)
    elif command == 'execute':
        if len(sys.argv) < 3:
            print("请提供任务名称")
            return
        task_name = sys.argv[2]
        args = sys.argv[3:] if len(sys.argv) > 3 else []
        execute_task(task_name, *args)
    elif command == 'result':
        if len(sys.argv) < 3:
            print("请提供任务ID")
            return
        task_id = sys.argv[2]
        get_task_result(task_id)
    else:
        print(f"未知命令: {command}")

if __name__ == '__main__':
    main()
