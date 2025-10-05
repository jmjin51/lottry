"""
后台管理系统信号处理
"""
from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver
from django.contrib.auth import get_user_model
from django.utils import timezone
from .models import AdminUser, AdminLog, SystemConfig
from .services import AdminLogService

User = get_user_model()


@receiver(post_save, sender=AdminUser)
def update_admin_user_login_info(sender, instance, created, **kwargs):
    """更新管理员登录信息"""
    if created:
        # 新创建的管理员，记录创建日志
        AdminLogService.log_action(
            admin_user=instance,
            action='create',
            module='user',
            description=f'管理员账户创建: {instance.user.username}',
            target_type='AdminUser',
            target_id=str(instance.id),
            target_name=instance.user.username
        )


@receiver(pre_save, sender=AdminUser)
def reset_daily_operations(sender, instance, **kwargs):
    """重置每日操作计数"""
    if instance.pk:
        # 检查是否需要重置每日操作计数
        try:
            old_instance = AdminUser.objects.get(pk=instance.pk)
            # 如果日期发生变化，重置操作计数
            if (old_instance.last_login_at and 
                old_instance.last_login_at.date() != timezone.now().date()):
                instance.current_daily_operations = 0
        except AdminUser.DoesNotExist:
            pass


@receiver(post_save, sender=SystemConfig)
def log_system_config_change(sender, instance, created, **kwargs):
    """记录系统配置变更"""
    if not created and instance.updated_by:
        # 记录配置更新日志
        AdminLogService.log_action(
            admin_user=instance.updated_by,
            action='update',
            module='system',
            description=f'系统配置更新: {instance.key} = {instance.value}',
            target_type='SystemConfig',
            target_id=str(instance.id),
            target_name=instance.key
        )
