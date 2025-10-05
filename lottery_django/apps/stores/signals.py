"""
店铺管理信号处理
"""

from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver
from django.utils import timezone
from .models import Store, StoreStaff, StoreTransaction


@receiver(post_save, sender=Store)
def store_post_save(sender, instance, created, **kwargs):
    """店铺保存后处理"""
    if created:
        # 新店铺创建时的处理
        instance.last_active_at = timezone.now()
        instance.save(update_fields=['last_active_at'])


@receiver(post_save, sender=StoreStaff)
def store_staff_post_save(sender, instance, created, **kwargs):
    """店铺员工保存后处理"""
    if created:
        # 新员工加入时的处理
        pass


@receiver(pre_save, sender=StoreTransaction)
def store_transaction_pre_save(sender, instance, **kwargs):
    """店铺交易保存前处理"""
    if instance.status == 'completed' and not instance.completed_at:
        instance.completed_at = timezone.now()
