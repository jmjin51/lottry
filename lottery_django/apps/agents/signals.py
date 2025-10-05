"""
代理商信号处理器
"""
import uuid
from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver
from django.utils import timezone
import logging

from .models import Agent, AgentLevel, Invitation, Commission

logger = logging.getLogger('lottery_django.agents')


@receiver(post_save, sender=Agent)
def create_agent_config(sender, instance, created, **kwargs):
    """
    创建代理商时自动生成配置
    """
    if created:
        try:
            # 生成代理商代码（如果未提供）
            if not instance.agent_code:
                instance.agent_code = f"AG{instance.user.id:06d}"
                instance.save(update_fields=['agent_code'])
            
            # 生成邀请码（如果未提供）
            if not instance.invite_code:
                instance.invite_code = f"INV{instance.user.id:06d}"
                instance.save(update_fields=['invite_code'])
            
            logger.info(f"代理商配置创建成功: {instance.agent_name} ({instance.agent_code})")
            
        except Exception as e:
            logger.error(f"代理商配置创建失败: {e}")


@receiver(post_save, sender=Agent)
def update_team_statistics(sender, instance, **kwargs):
    """
    更新团队统计信息
    """
    try:
        # 更新上级代理商的团队统计
        if instance.parent_agent:
            instance.parent_agent.update_team_statistics()
            
            # 递归更新所有上级代理商的团队统计
            current_agent = instance.parent_agent
            while current_agent.parent_agent:
                current_agent.parent_agent.update_team_statistics()
                current_agent = current_agent.parent_agent
        
        logger.debug(f"团队统计更新成功: {instance.agent_name}")
        
    except Exception as e:
        logger.error(f"团队统计更新失败: {e}")


@receiver(post_save, sender=Invitation)
def handle_invitation_accepted(sender, instance, **kwargs):
    """
    处理邀请接受
    """
    if instance.status == 'accepted':
        try:
            # 创建代理商关系
            if instance.invitation_type == 'agent':
                # 创建代理商记录
                agent, created = Agent.objects.get_or_create(
                    user=instance.invitee,
                    defaults={
                        'agent_name': instance.invitee.username,
                        'agent_code': f"AG{instance.invitee.id:06d}",
                        'invite_code': f"INV{instance.invitee.id:06d}",
                        'contact_person': instance.invitee.username,
                        'contact_phone': getattr(instance.invitee, 'mobile', ''),
                        'contact_email': instance.invitee.email,
                        'parent_agent': instance.inviter,
                        'status': 'pending'
                    }
                )
                
                if created:
                    logger.info(f"代理商创建成功: {agent.agent_name} ({agent.agent_code})")
            
            # 发放邀请奖励
            if instance.inviter_reward > 0:
                # 给邀请人发放奖励
                from apps.payments.balance_service import BalanceService
                balance_service = BalanceService()
                
                result = balance_service.add_balance(
                    user=instance.inviter.user,
                    amount=instance.inviter_reward,
                    balance_type='available',
                    flow_type='commission',
                    related_id=str(instance.invitation_id),
                    related_type='invitation',
                    remark=f'邀请奖励: {instance.invitee.username}'
                )
                
                if result['success']:
                    logger.info(f"邀请人奖励发放成功: {instance.inviter.agent_name}, 金额: {instance.inviter_reward}")
            
            if instance.invitee_reward > 0:
                # 给被邀请人发放奖励
                from apps.payments.balance_service import BalanceService
                balance_service = BalanceService()
                
                result = balance_service.add_balance(
                    user=instance.invitee,
                    amount=instance.invitee_reward,
                    balance_type='available',
                    flow_type='bonus',
                    related_id=str(instance.invitation_id),
                    related_type='invitation',
                    remark=f'邀请奖励: 来自{instance.inviter.agent_name}'
                )
                
                if result['success']:
                    logger.info(f"被邀请人奖励发放成功: {instance.invitee.username}, 金额: {instance.invitee_reward}")
            
            logger.info(f"邀请处理成功: {instance.inviter.agent_name} -> {instance.invitee.username}")
            
        except Exception as e:
            logger.error(f"邀请处理失败: {e}")


@receiver(post_save, sender=Commission)
def handle_commission_settlement(sender, instance, **kwargs):
    """
    处理佣金结算
    """
    if instance.status == 'settled':
        try:
            # 更新代理商总佣金
            instance.agent.total_commission += instance.amount
            instance.agent.save(update_fields=['total_commission'])
            
            # 发放佣金到代理商账户
            from apps.payments.balance_service import BalanceService
            balance_service = BalanceService()
            
            result = balance_service.add_balance(
                user=instance.agent.user,
                amount=instance.amount,
                balance_type='available',
                flow_type='commission',
                related_id=str(instance.commission_id),
                related_type='commission',
                remark=f'佣金结算: {instance.get_commission_type_display()}'
            )
            
            if result['success']:
                logger.info(f"佣金发放成功: {instance.agent.agent_name}, 金额: {instance.amount}")
            else:
                logger.error(f"佣金发放失败: {result['error_message']}")
            
        except Exception as e:
            logger.error(f"佣金结算处理失败: {e}")


@receiver(pre_save, sender=AgentLevel)
def validate_agent_level(sender, instance, **kwargs):
    """
    验证代理商等级
    """
    try:
        # 检查等级排序是否重复
        if AgentLevel.objects.filter(level_order=instance.level_order).exclude(pk=instance.pk).exists():
            raise ValueError(f"等级排序 {instance.level_order} 已存在")
        
        # 检查等级名称是否重复
        if AgentLevel.objects.filter(name=instance.name).exclude(pk=instance.pk).exists():
            raise ValueError(f"等级名称 {instance.name} 已存在")
        
        logger.debug(f"代理商等级验证通过: {instance.name}")
        
    except Exception as e:
        logger.error(f"代理商等级验证失败: {e}")
        raise


@receiver(pre_save, sender=Agent)
def validate_agent(sender, instance, **kwargs):
    """
    验证代理商
    """
    try:
        # 检查代理商代码是否重复
        if Agent.objects.filter(agent_code=instance.agent_code).exclude(pk=instance.pk).exists():
            raise ValueError(f"代理商代码 {instance.agent_code} 已存在")
        
        # 检查邀请码是否重复
        if Agent.objects.filter(invite_code=instance.invite_code).exclude(pk=instance.pk).exists():
            raise ValueError(f"邀请码 {instance.invite_code} 已存在")
        
        logger.debug(f"代理商验证通过: {instance.agent_name}")
        
    except Exception as e:
        logger.error(f"代理商验证失败: {e}")
        raise


@receiver(pre_save, sender=Invitation)
def validate_invitation(sender, instance, **kwargs):
    """
    验证邀请关系
    """
    try:
        # 检查邀请码是否重复
        if Invitation.objects.filter(invitation_code=instance.invitation_code).exclude(pk=instance.pk).exists():
            raise ValueError(f"邀请码 {instance.invitation_code} 已存在")
        
        # 检查是否重复邀请
        if Invitation.objects.filter(
            inviter=instance.inviter,
            invitee=instance.invitee,
            status='pending'
        ).exclude(pk=instance.pk).exists():
            raise ValueError("已存在待处理的邀请")
        
        logger.debug(f"邀请关系验证通过: {instance.inviter.agent_name} -> {instance.invitee.username}")
        
    except Exception as e:
        logger.error(f"邀请关系验证失败: {e}")
        raise
