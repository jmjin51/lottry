"""
会员管理信号处理
"""

from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver
from django.contrib.auth import get_user_model
from django.utils import timezone

from .models import Member, MemberDetail, MemberBalance, MemberLog

User = get_user_model()


@receiver(post_save, sender=User)
def create_member_profile(sender, instance, created, **kwargs):
    """用户创建时自动创建会员档案"""
    if created:
        try:
            # 创建会员记录
            member = Member.objects.create(
                user=instance,
                nickname=instance.username,
                level='bronze'
            )
            
            # 创建会员详情
            MemberDetail.objects.create(member=member)
            
            # 创建主账户余额
            MemberBalance.objects.create(
                member=member,
                balance_type='main',
                amount=0.00
            )
            
            # 记录日志
            MemberLog.objects.create(
                member=member,
                log_type='register',
                description='用户注册自动创建会员档案'
            )
            
        except Exception as e:
            # 记录错误但不阻止用户创建
            print(f"创建会员档案失败: {str(e)}")


@receiver(pre_save, sender=Member)
def update_member_level(sender, instance, **kwargs):
    """会员信息更新前检查等级变化"""
    if instance.pk:
        try:
            old_member = Member.objects.get(pk=instance.pk)
            
            # 检查积分变化
            if old_member.points != instance.points:
                # 检查是否可以升级
                if instance.can_upgrade():
                    available_groups = instance.get_available_groups()
                    if available_groups.exists():
                        best_group = available_groups.first()
                        if instance.group != best_group:
                            instance.group = best_group
                            instance.level = best_group.level
                            instance.upgraded_at = timezone.now()
                            
                            # 记录升级日志
                            MemberLog.objects.create(
                                member=instance,
                                log_type='upgrade',
                                description=f'自动升级到 {best_group.name}',
                                related_id=str(best_group.id),
                                related_type='member_group'
                            )
                            
        except Member.DoesNotExist:
            pass
        except Exception as e:
            print(f"更新会员等级失败: {str(e)}")


@receiver(post_save, sender=Member)
def log_member_changes(sender, instance, created, **kwargs):
    """记录会员信息变化"""
    if not created:
        try:
            old_member = Member.objects.get(pk=instance.pk)
            
            # 检查状态变化
            if old_member.status != instance.status:
                MemberLog.objects.create(
                    member=instance,
                    log_type='profile_update',
                    description=f'状态变更: {old_member.get_status_display()} -> {instance.get_status_display()}'
                )
            
            # 检查分组变化
            if old_member.group != instance.group:
                old_group_name = old_member.group.name if old_member.group else '无'
                new_group_name = instance.group.name if instance.group else '无'
                MemberLog.objects.create(
                    member=instance,
                    log_type='profile_update',
                    description=f'分组变更: {old_group_name} -> {new_group_name}',
                    related_id=str(instance.group.id) if instance.group else '',
                    related_type='member_group'
                )
                
        except Member.DoesNotExist:
            pass
        except Exception as e:
            print(f"记录会员变化失败: {str(e)}")
