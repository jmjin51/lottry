"""
用户信号处理器 - 整合用户和会员功能
"""
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.conf import settings
from .models import User, UserGroup, UserBalance, UserDetail


@receiver(post_save, sender=User)
def create_user_related_objects(sender, instance, created, **kwargs):
    """创建用户时自动创建相关对象"""
    if created:
        # 创建默认余额
        UserBalance.objects.create(
            user=instance,
            balance_type='main',
            amount=0.00
        )
        
        # 创建用户详情
        UserDetail.objects.create(user=instance)
        
        # 如果没有分组，设置为默认分组
        if not instance.group:
            default_group = UserGroup.objects.filter(level='bronze', status='active').first()
            if default_group:
                instance.group = default_group
                instance.level = default_group.level
                instance.save(update_fields=['group', 'level'])


@receiver(post_save, sender=User)
def save_user_config(sender, instance, **kwargs):
    """用户保存时更新配置"""
    if hasattr(instance, 'config'):
        instance.config.save()
