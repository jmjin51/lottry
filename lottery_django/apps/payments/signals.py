"""
支付信号处理
"""
from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver
from django.utils import timezone
from .models import Payment, PaymentRecord, Transaction, PaymentLimit
import logging

logger = logging.getLogger('lottery_django.payments')


@receiver(post_save, sender=Payment)
def create_payment_record(sender, instance, created, **kwargs):
    """创建支付记录"""
    try:
        if created:
            # 创建支付记录
            PaymentRecord.objects.create(
                payment=instance,
                user=instance.user,
                record_type='create',
                old_status='',
                new_status=instance.status,
                amount=instance.amount,
                balance=instance.user.money,
                remark='支付创建'
            )
            
            logger.info(f"支付记录创建成功: {instance.payment_id}")
        
    except Exception as e:
        logger.error(f"创建支付记录失败: {e}")


@receiver(pre_save, sender=Payment)
def update_payment_status(sender, instance, **kwargs):
    """更新支付状态"""
    try:
        if instance.pk:
            # 获取原始实例
            original = Payment.objects.get(pk=instance.pk)
            
            # 检查状态是否发生变化
            if original.status != instance.status:
                # 更新相关时间字段
                if instance.status == 'success':
                    instance.success_time = timezone.now()
                elif instance.status == 'failed':
                    instance.failure_time = timezone.now()
                elif instance.status == 'cancelled':
                    instance.cancel_time = timezone.now()
                
                # 创建状态变更记录
                PaymentRecord.objects.create(
                    payment=instance,
                    user=instance.user,
                    record_type='status_change',
                    old_status=original.status,
                    new_status=instance.status,
                    amount=instance.amount,
                    balance=instance.user.money,
                    remark=f'状态变更: {original.status} -> {instance.status}'
                )
                
                logger.info(f"支付状态更新成功: {instance.payment_id}, {original.status} -> {instance.status}")
        
    except Exception as e:
        logger.error(f"更新支付状态失败: {e}")


@receiver(post_save, sender=Transaction)
def create_transaction_record(sender, instance, created, **kwargs):
    """创建交易记录"""
    try:
        if created:
            # 更新用户余额
            if instance.status == 'success':
                instance.user.money = instance.balance_after
                instance.user.save(update_fields=['money'])
                
                logger.info(f"用户余额更新成功: {instance.user.username}, {instance.balance_before} -> {instance.balance_after}")
        
    except Exception as e:
        logger.error(f"创建交易记录失败: {e}")


@receiver(pre_save, sender=Transaction)
def update_transaction_status(sender, instance, **kwargs):
    """更新交易状态"""
    try:
        if instance.pk:
            # 获取原始实例
            original = Transaction.objects.get(pk=instance.pk)
            
            # 检查状态是否发生变化
            if original.status != instance.status:
                # 更新相关时间字段
                if instance.status == 'success':
                    instance.success_time = timezone.now()
                elif instance.status == 'failed':
                    instance.failure_time = timezone.now()
                
                logger.info(f"交易状态更新成功: {instance.transaction_id}, {original.status} -> {instance.status}")
        
    except Exception as e:
        logger.error(f"更新交易状态失败: {e}")


@receiver(post_save, sender=Payment)
def update_payment_limit(sender, instance, created, **kwargs):
    """更新支付限制"""
    try:
        if created and instance.status == 'success':
            # 获取当前时间
            now = timezone.now()
            
            # 更新每日金额限制
            try:
                daily_limit = PaymentLimit.objects.get(
                    user=instance.user,
                    payment_method=instance.payment_method,
                    limit_type='daily_amount',
                    period_start__lte=now,
                    period_end__gte=now,
                    status='active'
                )
                
                daily_limit.add_current_value(instance.amount)
                
                logger.info(f"每日金额限制更新成功: {instance.user.username}, {instance.amount}")
                
            except PaymentLimit.DoesNotExist:
                pass
            
            # 更新每月金额限制
            try:
                monthly_limit = PaymentLimit.objects.get(
                    user=instance.user,
                    payment_method=instance.payment_method,
                    limit_type='monthly_amount',
                    period_start__lte=now,
                    period_end__gte=now,
                    status='active'
                )
                
                monthly_limit.add_current_value(instance.amount)
                
                logger.info(f"每月金额限制更新成功: {instance.user.username}, {instance.amount}")
                
            except PaymentLimit.DoesNotExist:
                pass
        
    except Exception as e:
        logger.error(f"更新支付限制失败: {e}")


@receiver(post_save, sender=PaymentMethod)
def set_default_payment_method(sender, instance, created, **kwargs):
    """设置默认支付方式"""
    try:
        if instance.is_default:
            # 取消其他支付方式的默认状态
            PaymentMethod.objects.filter(
                payment_type=instance.payment_type,
                is_default=True
            ).exclude(pk=instance.pk).update(is_default=False)
            
            logger.info(f"默认支付方式设置成功: {instance.name}")
        
    except Exception as e:
        logger.error(f"设置默认支付方式失败: {e}")
