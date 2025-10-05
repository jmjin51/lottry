"""
支付通知服务
"""
import json
import logging
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Dict, List, Optional, Any
from django.utils import timezone
from django.db import transaction, models
from django.contrib.auth import get_user_model
from channels.layers import get_channel_layer
from asgiref.sync import async_to_sync

from .notification_models import (
    PaymentNotification, 
    NotificationTemplate, 
    NotificationSettings
)

User = get_user_model()
logger = logging.getLogger(__name__)


class PaymentNotificationService:
    """支付通知服务"""
    
    def __init__(self):
        self.channel_layer = get_channel_layer()
    
    def create_notification(
        self,
        user: User,
        notification_type: str,
        title: str,
        content: str,
        channel: str = 'websocket',
        priority: str = 'normal',
        payment_id: Optional[str] = None,
        withdraw_id: Optional[str] = None,
        amount: Optional[Decimal] = None,
        extra_data: Optional[Dict] = None,
        expires_in_hours: Optional[int] = None
    ) -> PaymentNotification:
        """创建通知"""
        
        # 检查用户通知设置
        if not self._should_send_notification(user, notification_type):
            logger.info(f"用户 {user.username} 禁用了 {notification_type} 通知")
            return None
        
        # 检查免打扰时间
        if self._is_quiet_time(user):
            logger.info(f"用户 {user.username} 在免打扰时间，跳过通知")
            return None
        
        # 计算过期时间
        expires_at = None
        if expires_in_hours:
            expires_at = timezone.now() + timedelta(hours=expires_in_hours)
        
        # 创建通知
        notification = PaymentNotification.objects.create(
            user=user,
            notification_type=notification_type,
            title=title,
            content=content,
            channel=channel,
            priority=priority,
            payment_id=payment_id,
            withdraw_id=withdraw_id,
            amount=amount,
            extra_data=extra_data or {},
            expires_at=expires_at
        )
        
        # 发送通知
        self._send_notification(notification)
        
        return notification
    
    def create_payment_success_notification(
        self,
        user: User,
        payment_id: str,
        amount: Decimal,
        payment_method: str,
        extra_data: Optional[Dict] = None
    ) -> PaymentNotification:
        """创建支付成功通知"""
        
        title = "支付成功"
        content = f"您的{payment_method}支付{amount}元已成功到账，请查收。"
        
        return self.create_notification(
            user=user,
            notification_type='payment_success',
            title=title,
            content=content,
            payment_id=payment_id,
            amount=amount,
            extra_data=extra_data,
            priority='high'
        )
    
    def create_payment_failed_notification(
        self,
        user: User,
        payment_id: str,
        amount: Decimal,
        payment_method: str,
        failure_reason: str,
        extra_data: Optional[Dict] = None
    ) -> PaymentNotification:
        """创建支付失败通知"""
        
        title = "支付失败"
        content = f"您的{payment_method}支付{amount}元失败，原因：{failure_reason}。请重试或联系客服。"
        
        return self.create_notification(
            user=user,
            notification_type='payment_failed',
            title=title,
            content=content,
            payment_id=payment_id,
            amount=amount,
            extra_data=extra_data,
            priority='high'
        )
    
    def create_withdraw_success_notification(
        self,
        user: User,
        withdraw_id: str,
        amount: Decimal,
        bank_name: str,
        extra_data: Optional[Dict] = None
    ) -> PaymentNotification:
        """创建提现成功通知"""
        
        title = "提现成功"
        content = f"您的提现申请{amount}元已成功处理，资金已转入{bank_name}账户，请注意查收。"
        
        return self.create_notification(
            user=user,
            notification_type='withdraw_success',
            title=title,
            content=content,
            withdraw_id=withdraw_id,
            amount=amount,
            extra_data=extra_data,
            priority='high'
        )
    
    def create_withdraw_failed_notification(
        self,
        user: User,
        withdraw_id: str,
        amount: Decimal,
        failure_reason: str,
        extra_data: Optional[Dict] = None
    ) -> PaymentNotification:
        """创建提现失败通知"""
        
        title = "提现失败"
        content = f"您的提现申请{amount}元处理失败，原因：{failure_reason}。如有疑问请联系客服。"
        
        return self.create_notification(
            user=user,
            notification_type='withdraw_failed',
            title=title,
            content=content,
            withdraw_id=withdraw_id,
            amount=amount,
            extra_data=extra_data,
            priority='high'
        )
    
    def create_balance_change_notification(
        self,
        user: User,
        change_type: str,
        amount: Decimal,
        balance_after: Decimal,
        extra_data: Optional[Dict] = None
    ) -> PaymentNotification:
        """创建余额变动通知"""
        
        title = "余额变动"
        content = f"您的账户余额发生变动，{change_type}{amount}元，当前余额：{balance_after}元。"
        
        return self.create_notification(
            user=user,
            notification_type='balance_change',
            title=title,
            content=content,
            amount=amount,
            extra_data=extra_data,
            priority='normal'
        )
    
    def create_system_announcement(
        self,
        title: str,
        content: str,
        priority: str = 'normal',
        target_users: Optional[List[User]] = None,
        extra_data: Optional[Dict] = None
    ) -> List[PaymentNotification]:
        """创建系统公告"""
        
        notifications = []
        
        if target_users:
            users = target_users
        else:
            # 发送给所有启用系统公告的用户
            users = User.objects.filter(
                notification_settings__system_announcement_notify=True
            )
        
        for user in users:
            notification = self.create_notification(
                user=user,
                notification_type='system_announcement',
                title=title,
                content=content,
                priority=priority,
                extra_data=extra_data,
                expires_in_hours=24 * 7  # 7天过期
            )
            if notification:
                notifications.append(notification)
        
        return notifications
    
    def _should_send_notification(self, user: User, notification_type: str) -> bool:
        """检查是否应该发送通知"""
        try:
            settings = user.notification_settings
        except NotificationSettings.DoesNotExist:
            # 如果没有设置，创建默认设置
            settings = NotificationSettings.objects.create(user=user)
        
        # 检查特定类型的通知设置
        if notification_type == 'payment_success':
            return settings.payment_success_notify
        elif notification_type == 'payment_failed':
            return settings.payment_failed_notify
        elif notification_type == 'payment_pending':
            return settings.payment_pending_notify
        elif notification_type == 'withdraw_success':
            return settings.withdraw_success_notify
        elif notification_type == 'withdraw_failed':
            return settings.withdraw_failed_notify
        elif notification_type == 'withdraw_pending':
            return settings.withdraw_pending_notify
        elif notification_type == 'balance_change':
            return settings.balance_change_notify
        elif notification_type == 'system_announcement':
            return settings.system_announcement_notify
        
        return True
    
    def _is_quiet_time(self, user: User) -> bool:
        """检查是否在免打扰时间"""
        try:
            settings = user.notification_settings
            return settings.is_quiet_time()
        except NotificationSettings.DoesNotExist:
            return False
    
    def _send_notification(self, notification: PaymentNotification):
        """发送通知"""
        try:
            settings = notification.user.notification_settings
        except NotificationSettings.DoesNotExist:
            settings = NotificationSettings.objects.create(user=notification.user)
        
        # WebSocket实时通知
        if settings.websocket_enabled and notification.channel == 'websocket':
            self._send_websocket_notification(notification)
        
        # 邮件通知
        if settings.email_enabled and notification.channel == 'email':
            self._send_email_notification(notification)
        
        # 短信通知
        if settings.sms_enabled and notification.channel == 'sms':
            self._send_sms_notification(notification)
        
        # 推送通知
        if settings.push_enabled and notification.channel == 'push':
            self._send_push_notification(notification)
        
        # 标记为已发送
        notification.mark_as_sent()
    
    def _send_websocket_notification(self, notification: PaymentNotification):
        """发送WebSocket通知"""
        try:
            if self.channel_layer:
                async_to_sync(self.channel_layer.group_send)(
                    f"user_{notification.user.id}",
                    {
                        'type': 'payment_notification',
                        'notification': {
                            'id': str(notification.id),
                            'type': notification.notification_type,
                            'title': notification.title,
                            'content': notification.content,
                            'priority': notification.priority,
                            'amount': float(notification.amount) if notification.amount else None,
                            'created_at': notification.created_at.isoformat(),
                            'extra_data': notification.extra_data
                        }
                    }
                )
                logger.info(f"WebSocket通知已发送给用户 {notification.user.username}")
        except Exception as e:
            logger.error(f"发送WebSocket通知失败: {e}")
    
    def _send_email_notification(self, notification: PaymentNotification):
        """发送邮件通知"""
        # TODO: 实现邮件发送逻辑
        logger.info(f"邮件通知已发送给用户 {notification.user.username}")
    
    def _send_sms_notification(self, notification: PaymentNotification):
        """发送短信通知"""
        # TODO: 实现短信发送逻辑
        logger.info(f"短信通知已发送给用户 {notification.user.username}")
    
    def _send_push_notification(self, notification: PaymentNotification):
        """发送推送通知"""
        # TODO: 实现推送通知逻辑
        logger.info(f"推送通知已发送给用户 {notification.user.username}")
    
    def get_user_notifications(
        self,
        user: User,
        notification_type: Optional[str] = None,
        is_read: Optional[bool] = None,
        limit: int = 20,
        offset: int = 0
    ) -> List[PaymentNotification]:
        """获取用户通知"""
        
        queryset = PaymentNotification.objects.filter(user=user)
        
        if notification_type:
            queryset = queryset.filter(notification_type=notification_type)
        
        if is_read is not None:
            queryset = queryset.filter(is_read=is_read)
        
        # 过滤过期通知
        queryset = queryset.filter(
            models.Q(expires_at__isnull=True) | models.Q(expires_at__gt=timezone.now())
        )
        
        return queryset.order_by('-created_at')[offset:offset + limit]
    
    def mark_notifications_as_read(
        self,
        user: User,
        notification_ids: List[str]
    ) -> int:
        """标记通知为已读"""
        
        count = PaymentNotification.objects.filter(
            user=user,
            id__in=notification_ids,
            is_read=False
        ).update(
            is_read=True,
            read_at=timezone.now()
        )
        
        return count
    
    def get_unread_count(self, user: User) -> int:
        """获取未读通知数量"""
        
        return PaymentNotification.objects.filter(
            user=user,
            is_read=False
        ).filter(
            models.Q(expires_at__isnull=True) | models.Q(expires_at__gt=timezone.now())
        ).count()
    
    def cleanup_expired_notifications(self) -> int:
        """清理过期通知"""
        
        count = PaymentNotification.objects.filter(
            expires_at__lt=timezone.now()
        ).delete()[0]
        
        logger.info(f"清理了 {count} 个过期通知")
        return count
    
    def archive_old_notifications(self, days: int = 30) -> int:
        """归档旧通知"""
        
        cutoff_date = timezone.now() - timedelta(days=days)
        count = PaymentNotification.objects.filter(
            created_at__lt=cutoff_date,
            is_archived=False
        ).update(is_archived=True)
        
        logger.info(f"归档了 {count} 个旧通知")
        return count


# 全局通知服务实例
notification_service = PaymentNotificationService()
