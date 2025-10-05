"""
合买系统信号处理
"""
from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from django.contrib.auth import get_user_model
from .models import GroupBuying, GroupBuyingMember, GroupBuyingStatistics

User = get_user_model()


@receiver(post_save, sender=GroupBuying)
def update_group_buying_statistics(sender, instance, created, **kwargs):
    """更新合买统计"""
    if created:
        # 创建合买时更新发起人统计
        stats, created = GroupBuyingStatistics.objects.get_or_create(user=instance.creator)
        stats.created_count += 1
        stats.created_amount += instance.total_amount
        stats.total_count = stats.created_count + stats.participated_count
        stats.total_amount = stats.created_amount + stats.participated_amount
        stats.save()


@receiver(post_save, sender=GroupBuyingMember)
def update_member_statistics(sender, instance, created, **kwargs):
    """更新参与人统计"""
    if created and instance.status == 'confirmed':
        # 确认参与时更新统计
        stats, created = GroupBuyingStatistics.objects.get_or_create(user=instance.user)
        stats.participated_count += 1
        stats.participated_amount += instance.amount
        stats.total_count = stats.created_count + stats.participated_count
        stats.total_amount = stats.created_amount + stats.participated_amount
        stats.save()


@receiver(post_delete, sender=GroupBuyingMember)
def update_member_statistics_on_delete(sender, instance, **kwargs):
    """删除参与人时更新统计"""
    if instance.status == 'confirmed':
        # 删除已确认的参与人时更新统计
        try:
            stats = GroupBuyingStatistics.objects.get(user=instance.user)
            stats.participated_count = max(0, stats.participated_count - 1)
            stats.participated_amount = max(0, stats.participated_amount - instance.amount)
            stats.total_count = stats.created_count + stats.participated_count
            stats.total_amount = stats.created_amount + stats.participated_amount
            stats.save()
        except GroupBuyingStatistics.DoesNotExist:
            pass
