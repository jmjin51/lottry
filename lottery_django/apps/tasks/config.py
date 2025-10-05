"""
任务配置
"""
from celery.schedules import crontab
from kombu import Queue

# 任务队列配置
CELERY_TASK_ROUTES = {
    'apps.tasks.sports.*': {'queue': 'sports'},
    'apps.tasks.betting.*': {'queue': 'betting'},
    'apps.tasks.payments.*': {'queue': 'payments'},
    'apps.tasks.agents.*': {'queue': 'agents'},
    'apps.tasks.notifications.*': {'queue': 'notifications'},
}

# 队列定义
CELERY_TASK_QUEUES = (
    Queue('default', routing_key='default'),
    Queue('sports', routing_key='sports'),
    Queue('betting', routing_key='betting'),
    Queue('payments', routing_key='payments'),
    Queue('agents', routing_key='agents'),
    Queue('notifications', routing_key='notifications'),
)

# 定时任务配置
CELERY_BEAT_SCHEDULE = {
    # 体育数据同步任务
    'sync-sports-data': {
        'task': 'apps.tasks.sports.sync_sports_data',
        'schedule': crontab(minute='*/5'),  # 每5分钟执行一次
        'options': {'queue': 'sports'}
    },
    
    # 赔率更新任务
    'update-odds': {
        'task': 'apps.tasks.sports.update_odds',
        'schedule': crontab(minute='*/2'),  # 每2分钟执行一次
        'options': {'queue': 'sports'}
    },
    
    # 开奖任务
    'lottery-draw': {
        'task': 'apps.tasks.lottery_tasks.process_lottery_draw',
        'schedule': crontab(hour=21, minute=0),  # 每天21:00执行
        'options': {'queue': 'betting'}
    },
    
    # 开奖监控任务
    'lottery-monitor': {
        'task': 'apps.tasks.lottery_monitor.monitor_lottery_tasks',
        'schedule': crontab(minute='*/30'),  # 每30分钟执行一次
        'options': {'queue': 'betting'}
    },
    
    # 开奖异常告警任务
    'lottery-alert': {
        'task': 'apps.tasks.lottery_monitor.alert_lottery_anomalies',
        'schedule': crontab(minute='*/15'),  # 每15分钟执行一次
        'options': {'queue': 'betting'}
    },
    
    # 开奖数据清理任务
    'lottery-cleanup': {
        'task': 'apps.tasks.lottery_monitor.cleanup_lottery_data',
        'schedule': crontab(hour=3, minute=0),  # 每天03:00执行
        'options': {'queue': 'betting'}
    },
    
    # 佣金结算任务
    'commission-settlement': {
        'task': 'apps.tasks.commission_tasks.settle_commissions_task',
        'schedule': crontab(hour=0, minute=30),  # 每天00:30执行
        'options': {'queue': 'agents'}
    },
    
    # 佣金计算任务
    'commission-calculation': {
        'task': 'apps.tasks.commission_tasks.calculate_commission_task',
        'schedule': crontab(minute='*/10'),  # 每10分钟执行一次
        'options': {'queue': 'agents'}
    },
    
    # 佣金发放任务
    'commission-distribution': {
        'task': 'apps.tasks.commission_tasks.batch_distribute_commissions_task',
        'schedule': crontab(hour=1, minute=0),  # 每天01:00执行
        'options': {'queue': 'agents'}
    },
    
    # 佣金统计任务
    'commission-statistics': {
        'task': 'apps.tasks.commission_tasks.calculate_commission_statistics_task',
        'schedule': crontab(hour=2, minute=0),  # 每天02:00执行
        'options': {'queue': 'agents'}
    },
    
    # 佣金监控任务
    'commission-monitor': {
        'task': 'apps.tasks.commission_monitor.monitor_commission_tasks',
        'schedule': crontab(minute='*/15'),  # 每15分钟执行一次
        'options': {'queue': 'agents'}
    },
    
    # 佣金异常告警任务
    'commission-alert': {
        'task': 'apps.tasks.commission_monitor.alert_commission_anomalies',
        'schedule': crontab(minute='*/30'),  # 每30分钟执行一次
        'options': {'queue': 'agents'}
    },
    
    # 代理商业绩监控任务
    'agent-performance-monitor': {
        'task': 'apps.tasks.commission_monitor.monitor_agent_performance',
        'schedule': crontab(hour=3, minute=0),  # 每天03:00执行
        'options': {'queue': 'agents'}
    },
    
    # 佣金数据清理任务
    'commission-cleanup': {
        'task': 'apps.tasks.commission_monitor.cleanup_commission_data',
        'schedule': crontab(hour=4, minute=0),  # 每天04:00执行
        'options': {'queue': 'agents'}
    },
    
    # 机器人投注任务
    'robot-betting': {
        'task': 'apps.tasks.robot_tasks.robot_betting_task',
        'schedule': crontab(minute='*/5'),  # 每5分钟执行一次
        'options': {'queue': 'robots'}
    },
    
    # 机器人跟单任务
    'robot-follow': {
        'task': 'apps.tasks.robot_tasks.robot_follow_task',
        'schedule': crontab(minute='*/10'),  # 每10分钟执行一次
        'options': {'queue': 'robots'}
    },
    
    # 机器人分析任务
    'robot-analysis': {
        'task': 'apps.tasks.robot_tasks.robot_analysis_task',
        'schedule': crontab(hour=5, minute=0),  # 每天05:00执行
        'options': {'queue': 'robots'}
    },
    
    # 机器人策略任务
    'robot-strategy': {
        'task': 'apps.tasks.robot_tasks.robot_strategy_task',
        'schedule': crontab(minute='*/15'),  # 每15分钟执行一次
        'options': {'queue': 'robots'}
    },
    
    # 机器人统计任务
    'robot-statistics': {
        'task': 'apps.tasks.robot_tasks.robot_statistics_task',
        'schedule': crontab(hour=6, minute=0),  # 每天06:00执行
        'options': {'queue': 'robots'}
    },
    
    # 机器人工作流任务
    'robot-workflow': {
        'task': 'apps.tasks.robot_tasks.robot_workflow_task',
        'schedule': crontab(minute='*/30'),  # 每30分钟执行一次
        'options': {'queue': 'robots'}
    },
    
    # 机器人监控任务
    'robot-monitor': {
        'task': 'apps.tasks.robot_monitor.monitor_robot_tasks',
        'schedule': crontab(minute='*/20'),  # 每20分钟执行一次
        'options': {'queue': 'robots'}
    },
    
    # 机器人异常告警任务
    'robot-alert': {
        'task': 'apps.tasks.robot_monitor.alert_robot_anomalies',
        'schedule': crontab(minute='*/25'),  # 每25分钟执行一次
        'options': {'queue': 'robots'}
    },
    
    # 机器人性能监控任务
    'robot-performance-monitor': {
        'task': 'apps.tasks.robot_monitor.monitor_robot_performance',
        'schedule': crontab(hour=7, minute=0),  # 每天07:00执行
        'options': {'queue': 'robots'}
    },
    
    # 机器人数据清理任务
    'robot-cleanup': {
        'task': 'apps.tasks.robot_monitor.cleanup_robot_data',
        'schedule': crontab(hour=8, minute=0),  # 每天08:00执行
        'options': {'queue': 'robots'}
    },
    
    # 支付状态检查任务
    'payment-status-check': {
        'task': 'apps.tasks.payments.check_payment_status',
        'schedule': crontab(minute='*/10'),  # 每10分钟执行一次
        'options': {'queue': 'payments'}
    },
    
    # 系统清理任务
    'system-cleanup': {
        'task': 'apps.tasks.system.cleanup_expired_data',
        'schedule': crontab(hour=2, minute=0),  # 每天02:00执行
        'options': {'queue': 'default'}
    },
}

# 任务重试配置
CELERY_TASK_RETRY_CONFIG = {
    'max_retries': 3,
    'countdown': 60,  # 重试间隔60秒
    'max_countdown': 300,  # 最大重试间隔5分钟
}

# 任务监控配置
CELERY_MONITORING_CONFIG = {
    'enable_events': True,
    'enable_monitoring': True,
    'monitoring_interval': 30,  # 监控间隔30秒
}

# 任务日志配置
CELERY_LOG_CONFIG = {
    'log_level': 'INFO',
    'log_format': '[%(asctime)s: %(levelname)s/%(processName)s] %(message)s',
    'log_file': 'logs/celery.log',
    'max_log_size': 10 * 1024 * 1024,  # 10MB
    'backup_count': 5,
}
