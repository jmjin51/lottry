"""
系统相关任务
"""
from celery import shared_task
from django.utils import timezone
from django.db import transaction
import logging

logger = logging.getLogger('lottery_django.tasks')


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def cleanup_expired_data(self):
    """清理过期数据任务"""
    try:
        logger.info("开始清理过期数据")
        
        cleanup_results = {}
        
        # 清理过期的邀请记录
        from apps.agents.models import Invitation
        expired_invitations = Invitation.objects.filter(
            status='pending',
            expire_time__lt=timezone.now()
        )
        
        expired_count = expired_invitations.count()
        expired_invitations.update(status='expired')
        cleanup_results['expired_invitations'] = expired_count
        
        # 清理过期的会话数据
        from django.contrib.sessions.models import Session
        expired_sessions = Session.objects.filter(expire_date__lt=timezone.now())
        session_count = expired_sessions.count()
        expired_sessions.delete()
        cleanup_results['expired_sessions'] = session_count
        
        # 清理过期的缓存数据
        from django.core.cache import cache
        cache.clear()
        cleanup_results['cache_cleared'] = True
        
        # 清理过期的日志文件
        import os
        import glob
        from datetime import datetime, timedelta
        
        log_dir = 'logs'
        if os.path.exists(log_dir):
            # 删除7天前的日志文件
            cutoff_date = datetime.now() - timedelta(days=7)
            log_files = glob.glob(os.path.join(log_dir, '*.log.*'))
            
            deleted_files = 0
            for log_file in log_files:
                file_time = datetime.fromtimestamp(os.path.getmtime(log_file))
                if file_time < cutoff_date:
                    try:
                        os.remove(log_file)
                        deleted_files += 1
                    except OSError:
                        pass
            
            cleanup_results['deleted_log_files'] = deleted_files
        
        logger.info(f"过期数据清理完成: {cleanup_results}")
        return {
            'status': 'success',
            'message': '过期数据清理完成',
            'data': cleanup_results
        }
        
    except Exception as e:
        logger.error(f"过期数据清理任务异常: {e}")
        raise self.retry(exc=e)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def backup_database(self):
    """数据库备份任务"""
    try:
        logger.info("开始数据库备份")
        
        from django.conf import settings
        import subprocess
        import os
        from datetime import datetime
        
        # 创建备份目录
        backup_dir = 'backups'
        if not os.path.exists(backup_dir):
            os.makedirs(backup_dir)
        
        # 生成备份文件名
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        backup_file = os.path.join(backup_dir, f'db_backup_{timestamp}.sql')
        
        # 执行数据库备份
        db_config = settings.DATABASES['default']
        
        if db_config['ENGINE'] == 'django.db.backends.postgresql':
            # PostgreSQL备份
            cmd = [
                'pg_dump',
                '-h', db_config['HOST'],
                '-p', str(db_config['PORT']),
                '-U', db_config['USER'],
                '-d', db_config['NAME'],
                '-f', backup_file
            ]
            
            # 设置密码环境变量
            env = os.environ.copy()
            env['PGPASSWORD'] = db_config['PASSWORD']
            
            result = subprocess.run(cmd, env=env, capture_output=True, text=True)
            
            if result.returncode == 0:
                logger.info(f"数据库备份成功: {backup_file}")
                return {
                    'status': 'success',
                    'message': '数据库备份成功',
                    'data': {'backup_file': backup_file}
                }
            else:
                raise Exception(f"数据库备份失败: {result.stderr}")
        
        else:
            raise Exception(f"不支持的数据库类型: {db_config['ENGINE']}")
        
    except Exception as e:
        logger.error(f"数据库备份任务异常: {e}")
        raise self.retry(exc=e)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def system_health_check(self):
    """系统健康检查任务"""
    try:
        logger.info("开始系统健康检查")
        
        health_status = {
            'timestamp': timezone.now().isoformat(),
            'status': 'healthy',
            'checks': {}
        }
        
        # 检查数据库连接
        try:
            from django.db import connection
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
            health_status['checks']['database'] = 'ok'
        except Exception as e:
            health_status['checks']['database'] = f'error: {str(e)}'
            health_status['status'] = 'unhealthy'
        
        # 检查Redis连接
        try:
            from django.core.cache import cache
            cache.set('health_check', 'ok', 10)
            cache.get('health_check')
            health_status['checks']['redis'] = 'ok'
        except Exception as e:
            health_status['checks']['redis'] = f'error: {str(e)}'
            health_status['status'] = 'unhealthy'
        
        # 检查磁盘空间
        try:
            import shutil
            disk_usage = shutil.disk_usage('/')
            free_space_gb = disk_usage.free / (1024**3)
            if free_space_gb > 1:  # 至少1GB空闲空间
                health_status['checks']['disk_space'] = f'ok ({free_space_gb:.2f}GB free)'
            else:
                health_status['checks']['disk_space'] = f'warning ({free_space_gb:.2f}GB free)'
                health_status['status'] = 'warning'
        except Exception as e:
            health_status['checks']['disk_space'] = f'error: {str(e)}'
            health_status['status'] = 'unhealthy'
        
        # 检查内存使用
        try:
            import psutil
            memory = psutil.virtual_memory()
            memory_percent = memory.percent
            if memory_percent < 90:
                health_status['checks']['memory'] = f'ok ({memory_percent}% used)'
            else:
                health_status['checks']['memory'] = f'warning ({memory_percent}% used)'
                health_status['status'] = 'warning'
        except Exception as e:
            health_status['checks']['memory'] = f'error: {str(e)}'
        
        logger.info(f"系统健康检查完成: {health_status['status']}")
        return {
            'status': 'success',
            'message': '系统健康检查完成',
            'data': health_status
        }
        
    except Exception as e:
        logger.error(f"系统健康检查任务异常: {e}")
        raise self.retry(exc=e)
