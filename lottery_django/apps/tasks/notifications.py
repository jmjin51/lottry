"""
通知相关任务
"""
from celery import shared_task
from django.utils import timezone
import logging

logger = logging.getLogger('lottery_django.tasks')


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def send_notification(self, user_id, notification_type, content, data=None):
    """发送通知任务"""
    try:
        logger.info(f"开始发送通知: {user_id}, {notification_type}")
        
        # 这里可以集成各种通知方式
        # 1. 站内消息
        # 2. 邮件通知
        # 3. 短信通知
        # 4. 推送通知
        
        # 模拟通知发送
        notification_data = {
            'user_id': user_id,
            'type': notification_type,
            'content': content,
            'data': data or {},
            'send_time': timezone.now().isoformat(),
            'status': 'sent'
        }
        
        logger.info(f"通知发送成功: {notification_data}")
        return {
            'status': 'success',
            'message': '通知发送成功',
            'data': notification_data
        }
        
    except Exception as e:
        logger.error(f"通知发送任务异常: {e}")
        raise self.retry(exc=e)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def send_batch_notifications(self, notifications):
    """批量发送通知任务"""
    try:
        logger.info(f"开始批量发送通知: {len(notifications)}条")
        
        success_count = 0
        failed_count = 0
        
        for notification in notifications:
            try:
                result = send_notification.delay(
                    notification['user_id'],
                    notification['type'],
                    notification['content'],
                    notification.get('data')
                )
                success_count += 1
            except Exception as e:
                logger.error(f"通知发送失败: {e}")
                failed_count += 1
        
        logger.info(f"批量通知发送完成: 成功{success_count}条, 失败{failed_count}条")
        return {
            'status': 'success',
            'message': '批量通知发送完成',
            'data': {
                'total': len(notifications),
                'success': success_count,
                'failed': failed_count
            }
        }
        
    except Exception as e:
        logger.error(f"批量通知发送任务异常: {e}")
        raise self.retry(exc=e)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def send_system_announcement(self, title, content, target_users=None):
    """发送系统公告任务"""
    try:
        logger.info(f"开始发送系统公告: {title}")
        
        # 获取目标用户
        if target_users is None:
            from apps.users.models import User
            target_users = User.objects.filter(is_active=True).values_list('id', flat=True)
        
        # 构建通知内容
        notification_content = {
            'title': title,
            'content': content,
            'type': 'system_announcement',
            'send_time': timezone.now().isoformat()
        }
        
        # 发送给所有目标用户
        notifications = []
        for user_id in target_users:
            notifications.append({
                'user_id': user_id,
                'type': 'system_announcement',
                'content': notification_content,
                'data': {'title': title}
            })
        
        # 批量发送
        result = send_batch_notifications.delay(notifications)
        
        logger.info(f"系统公告发送成功: {len(notifications)}条")
        return {
            'status': 'success',
            'message': '系统公告发送成功',
            'data': {
                'title': title,
                'target_count': len(notifications)
            }
        }
        
    except Exception as e:
        logger.error(f"系统公告发送任务异常: {e}")
        raise self.retry(exc=e)
