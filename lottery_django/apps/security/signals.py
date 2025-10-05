"""
安全信号处理器
"""
from django.db.models.signals import post_save, post_delete, pre_save
from django.dispatch import receiver
from django.contrib.auth.models import User
from .audit import security_monitor, log_security_audit
import logging

logger = logging.getLogger('lottery_django.security')


@receiver(post_save, sender=User)
def log_user_creation(sender, instance, created, **kwargs):
    """记录用户创建"""
    if created:
        log_security_audit(
            action='create',
            resource_type='user',
            user=instance,
            new_values={'username': instance.username, 'email': instance.email}
        )
        logger.info(f"New user created: {instance.username}")


@receiver(pre_save, sender=User)
def log_user_update(sender, instance, **kwargs):
    """记录用户更新"""
    if instance.pk:
        try:
            old_instance = User.objects.get(pk=instance.pk)
            old_values = {
                'username': old_instance.username,
                'email': old_instance.email,
                'is_active': old_instance.is_active,
                'is_staff': old_instance.is_staff,
                'is_superuser': old_instance.is_superuser
            }
            new_values = {
                'username': instance.username,
                'email': instance.email,
                'is_active': instance.is_active,
                'is_staff': instance.is_staff,
                'is_superuser': instance.is_superuser
            }
            
            # 检查是否有重要变更
            important_changes = ['is_active', 'is_staff', 'is_superuser']
            has_important_changes = any(
                old_values.get(field) != new_values.get(field) 
                for field in important_changes
            )
            
            if has_important_changes:
                log_security_audit(
                    action='update',
                    resource_type='user',
                    user=instance,
                    old_values=old_values,
                    new_values=new_values
                )
                logger.warning(f"Important user changes detected: {instance.username}")
        except User.DoesNotExist:
            pass


@receiver(post_delete, sender=User)
def log_user_deletion(sender, instance, **kwargs):
    """记录用户删除"""
    log_security_audit(
        action='delete',
        resource_type='user',
        user=instance,
        old_values={'username': instance.username, 'email': instance.email}
    )
    logger.warning(f"User deleted: {instance.username}")
