from celery.schedules import crontab

# Celery Beat 调度配置
CELERY_BEAT_SCHEDULE = {
    'check-lottery-results': {
        'task': 'lottery.tasks.check_lottery_results',
        'schedule': crontab(minute='*/5'),  # 每5分钟检查一次
    },
    'process-winning-payouts': {
        'task': 'lottery.tasks.process_winning_payouts',
        'schedule': crontab(minute='*/10'),  # 每10分钟处理一次
    },
    'generate-next-period': {
        'task': 'lottery.tasks.generate_next_period',
        'schedule': crontab(hour='*/1'),  # 每小时生成一次
    },
}

# Celery 路由配置
CELERY_TASK_ROUTES = {
    'lottery.tasks.*': {'queue': 'lottery'},
}

# Celery 任务序列化配置
CELERY_TASK_SERIALIZER = 'json'
CELERY_RESULT_SERIALIZER = 'json'
CELERY_ACCEPT_CONTENT = ['json']
CELERY_TIMEZONE = 'Asia/Shanghai'
CELERY_ENABLE_UTC = True

# Celery 结果配置
CELERY_RESULT_BACKEND = 'redis://localhost:6379/2'
CELERY_TASK_RESULT_EXPIRES = 3600  # 结果过期时间：1小时

# Celery Worker 配置
CELERY_WORKER_MAX_TASKS_PER_CHILD = 100  # 每个worker执行100个任务后重启
CELERY_WORKER_PREFETCH_MULTIPLIER = 4  # 每个worker预取4个任务
CELERY_WORKER_CONCURRENCY = 4  # worker并发数

# Celery Beat 配置
CELERY_BEAT_MAX_LOOP_INTERVAL = 300  # beat最大循环间隔：5分钟

# Celery Broker 配置
CELERY_BROKER_URL = 'redis://localhost:6379/1'
CELERY_BROKER_CONNECTION_RETRY = True
CELERY_BROKER_CONNECTION_RETRY_ON_STARTUP = True
CELERY_BROKER_CONNECTION_MAX_RETRIES = 10
CELERY_BROKER_HEARTBEAT = 10

# Celery 监控配置
CELERY_SEND_TASK_SENT_EVENT = True
CELERY_TASK_SEND_SENT_EVENT = True
CELERY_TASK_TRACK_STARTED = True
