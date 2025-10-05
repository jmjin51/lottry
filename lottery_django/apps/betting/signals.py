"""
投注方式相关的Django信号处理
"""
from django.db.models.signals import post_save
from django.dispatch import receiver
import logging

from .models import BettingMethod, BettingMethodCommission, FollowOrder

logger = logging.getLogger('lottery_django.signals')

@receiver(post_save, sender=BettingMethod)
def betting_method_post_save(sender, instance, created, **kwargs):
    """
    投注方式保存后处理
    """
    if created:
        logger.info(f"新投注方式创建: {instance.name} ({instance.method_type})")
    else:
        logger.info(f"投注方式更新: {instance.name} ({instance.method_type})")

@receiver(post_save, sender=BettingMethodCommission)
def betting_method_commission_post_save(sender, instance, created, **kwargs):
    """
    投注方式佣金记录保存后处理
    """
    if created:
        logger.info(f"新投注方式佣金记录创建: {instance.commission_id}")
        
        # 如果状态是待结算，启动结算任务
        if instance.status == 'pending':
            from .tasks import settle_betting_method_commission_task
            settle_betting_method_commission_task.delay(str(instance.commission_id))
    else:
        logger.info(f"投注方式佣金记录更新: {instance.commission_id}")

@receiver(post_save, sender=FollowOrder)
def follow_order_post_save(sender, instance, created, **kwargs):
    """
    跟单保存后处理
    """
    if created:
        logger.info(f"新跟单创建: {instance.id}")
    else:
        logger.info(f"跟单更新: {instance.id}")