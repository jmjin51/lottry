"""
代理商验证器
"""
import re
from decimal import Decimal
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _
from typing import Dict, Any, Optional, List
import logging

logger = logging.getLogger('lottery_django.agents')


class AgentValidator:
    """代理商验证器"""
    
    def __init__(self):
        self.logger = logger
    
    def validate_agent_code(self, agent_code: str) -> bool:
        """
        验证代理商代码
        
        Args:
            agent_code: 代理商代码
            
        Returns:
            是否有效
        """
        if not agent_code:
            raise ValidationError("代理商代码不能为空")
        
        if len(agent_code) < 3 or len(agent_code) > 20:
            raise ValidationError("代理商代码长度必须在3-20个字符之间")
        
        if not re.match(r'^[A-Za-z0-9_]+$', agent_code):
            raise ValidationError("代理商代码只能包含字母、数字和下划线")
        
        return True
    
    def validate_invite_code(self, invite_code: str) -> bool:
        """
        验证邀请码
        
        Args:
            invite_code: 邀请码
            
        Returns:
            是否有效
        """
        if not invite_code:
            raise ValidationError("邀请码不能为空")
        
        if len(invite_code) < 6 or len(invite_code) > 20:
            raise ValidationError("邀请码长度必须在6-20个字符之间")
        
        if not re.match(r'^[A-Za-z0-9]+$', invite_code):
            raise ValidationError("邀请码只能包含字母和数字")
        
        return True
    
    def validate_agent_name(self, agent_name: str) -> bool:
        """
        验证代理商名称
        
        Args:
            agent_name: 代理商名称
            
        Returns:
            是否有效
        """
        if not agent_name:
            raise ValidationError("代理商名称不能为空")
        
        if len(agent_name) < 2 or len(agent_name) > 100:
            raise ValidationError("代理商名称长度必须在2-100个字符之间")
        
        # 检查是否包含敏感词
        sensitive_words = ['admin', 'root', 'system', 'test', 'demo']
        if any(word in agent_name.lower() for word in sensitive_words):
            raise ValidationError("代理商名称不能包含敏感词")
        
        return True
    
    def validate_contact_info(self, contact_person: str, contact_phone: str, contact_email: str) -> bool:
        """
        验证联系信息
        
        Args:
            contact_person: 联系人
            contact_phone: 联系电话
            contact_email: 联系邮箱
            
        Returns:
            是否有效
        """
        if not contact_person:
            raise ValidationError("联系人不能为空")
        
        if len(contact_person) < 2 or len(contact_person) > 50:
            raise ValidationError("联系人姓名长度必须在2-50个字符之间")
        
        if not contact_phone:
            raise ValidationError("联系电话不能为空")
        
        if not re.match(r'^1[3-9]\d{9}$', contact_phone):
            raise ValidationError("请输入正确的手机号码")
        
        if not contact_email:
            raise ValidationError("联系邮箱不能为空")
        
        if not re.match(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$', contact_email):
            raise ValidationError("请输入正确的邮箱地址")
        
        return True
    
    def validate_agent_level(self, agent_level) -> bool:
        """
        验证代理商等级
        
        Args:
            agent_level: 代理商等级
            
        Returns:
            是否有效
        """
        if not agent_level:
            raise ValidationError("代理商等级不能为空")
        
        if not agent_level.is_active():
            raise ValidationError("代理商等级未启用")
        
        return True
    
    def validate_commission_rate(self, commission_rate: Decimal) -> bool:
        """
        验证佣金比例
        
        Args:
            commission_rate: 佣金比例
            
        Returns:
            是否有效
        """
        if commission_rate < 0 or commission_rate > 1:
            raise ValidationError("佣金比例必须在0-1之间")
        
        return True
    
    def validate_withdraw_amount(self, agent, amount: Decimal) -> bool:
        """
        验证提现金额
        
        Args:
            agent: 代理商对象
            amount: 提现金额
            
        Returns:
            是否有效
        """
        if amount <= 0:
            raise ValidationError("提现金额必须大于0")
        
        if not agent.can_withdraw(amount):
            raise ValidationError("提现金额超出限制")
        
        return True
    
    def validate_invitation(self, inviter, invitee, invitation_type: str = 'user') -> bool:
        """
        验证邀请关系
        
        Args:
            inviter: 邀请人
            invitee: 被邀请人
            invitation_type: 邀请类型
            
        Returns:
            是否有效
        """
        if not inviter:
            raise ValidationError("邀请人不能为空")
        
        if not invitee:
            raise ValidationError("被邀请人不能为空")
        
        if inviter == invitee:
            raise ValidationError("不能邀请自己")
        
        if not inviter.is_active():
            raise ValidationError("邀请人状态异常")
        
        # 检查是否已经存在邀请关系
        from .models import Invitation
        existing_invitation = Invitation.objects.filter(
            inviter=inviter,
            invitee=invitee,
            status='pending'
        ).first()
        
        if existing_invitation:
            raise ValidationError("已存在待处理的邀请")
        
        return True
    
    def validate_commission_calculation(self, agent, base_amount: Decimal, commission_type: str) -> bool:
        """
        验证佣金计算
        
        Args:
            agent: 代理商对象
            base_amount: 基础金额
            commission_type: 佣金类型
            
        Returns:
            是否有效
        """
        if base_amount <= 0:
            raise ValidationError("基础金额必须大于0")
        
        if not agent.is_active():
            raise ValidationError("代理商状态异常")
        
        # 根据佣金类型验证
        if commission_type == 'deposit':
            if not agent.agent_level or agent.agent_level.deposit_commission_rate <= 0:
                raise ValidationError("充值佣金比例未设置")
        elif commission_type == 'bet':
            if not agent.agent_level or agent.agent_level.bet_commission_rate <= 0:
                raise ValidationError("投注佣金比例未设置")
        elif commission_type == 'win':
            if not agent.agent_level or agent.agent_level.win_commission_rate <= 0:
                raise ValidationError("中奖佣金比例未设置")
        
        return True


class AgentLevelValidator:
    """代理商等级验证器"""
    
    def __init__(self):
        self.logger = logger
    
    def validate_level_name(self, name: str) -> bool:
        """
        验证等级名称
        
        Args:
            name: 等级名称
            
        Returns:
            是否有效
        """
        if not name:
            raise ValidationError("等级名称不能为空")
        
        if len(name) < 2 or len(name) > 50:
            raise ValidationError("等级名称长度必须在2-50个字符之间")
        
        return True
    
    def validate_level_order(self, level_order: int) -> bool:
        """
        验证等级排序
        
        Args:
            level_order: 等级排序
            
        Returns:
            是否有效
        """
        if level_order <= 0:
            raise ValidationError("等级排序必须大于0")
        
        return True
    
    def validate_commission_rates(self, deposit_rate: Decimal, bet_rate: Decimal, win_rate: Decimal) -> bool:
        """
        验证佣金比例
        
        Args:
            deposit_rate: 充值佣金比例
            bet_rate: 投注佣金比例
            win_rate: 中奖佣金比例
            
        Returns:
            是否有效
        """
        if deposit_rate < 0 or deposit_rate > 1:
            raise ValidationError("充值佣金比例必须在0-1之间")
        
        if bet_rate < 0 or bet_rate > 1:
            raise ValidationError("投注佣金比例必须在0-1之间")
        
        if win_rate < 0 or win_rate > 1:
            raise ValidationError("中奖佣金比例必须在0-1之间")
        
        return True
    
    def validate_amount_limits(self, min_deposit: Decimal, min_team_deposit: Decimal, 
                             min_monthly_deposit: Decimal) -> bool:
        """
        验证金额限制
        
        Args:
            min_deposit: 最低充值金额
            min_team_deposit: 最低团队充值金额
            min_monthly_deposit: 最低月充值金额
            
        Returns:
            是否有效
        """
        if min_deposit < 0:
            raise ValidationError("最低充值金额不能为负数")
        
        if min_team_deposit < 0:
            raise ValidationError("最低团队充值金额不能为负数")
        
        if min_monthly_deposit < 0:
            raise ValidationError("最低月充值金额不能为负数")
        
        return True
    
    def validate_withdraw_limits(self, max_withdraw_amount: Decimal, withdraw_fee_rate: Decimal, 
                               daily_withdraw_limit: Decimal) -> bool:
        """
        验证提现限制
        
        Args:
            max_withdraw_amount: 最大提现金额
            withdraw_fee_rate: 提现手续费率
            daily_withdraw_limit: 日提现限额
            
        Returns:
            是否有效
        """
        if max_withdraw_amount < 0:
            raise ValidationError("最大提现金额不能为负数")
        
        if withdraw_fee_rate < 0 or withdraw_fee_rate > 1:
            raise ValidationError("提现手续费率必须在0-1之间")
        
        if daily_withdraw_limit < 0:
            raise ValidationError("日提现限额不能为负数")
        
        return True


class InvitationValidator:
    """邀请关系验证器"""
    
    def __init__(self):
        self.logger = logger
    
    def validate_invitation_code(self, invitation_code: str) -> bool:
        """
        验证邀请码
        
        Args:
            invitation_code: 邀请码
            
        Returns:
            是否有效
        """
        if not invitation_code:
            raise ValidationError("邀请码不能为空")
        
        if len(invitation_code) < 6 or len(invitation_code) > 20:
            raise ValidationError("邀请码长度必须在6-20个字符之间")
        
        if not re.match(r'^[A-Za-z0-9]+$', invitation_code):
            raise ValidationError("邀请码只能包含字母和数字")
        
        return True
    
    def validate_invitation_type(self, invitation_type: str) -> bool:
        """
        验证邀请类型
        
        Args:
            invitation_type: 邀请类型
            
        Returns:
            是否有效
        """
        valid_types = ['agent', 'user']
        if invitation_type not in valid_types:
            raise ValidationError(f"邀请类型必须是以下之一: {', '.join(valid_types)}")
        
        return True
    
    def validate_rewards(self, inviter_reward: Decimal, invitee_reward: Decimal) -> bool:
        """
        验证邀请奖励
        
        Args:
            inviter_reward: 邀请人奖励
            invitee_reward: 被邀请人奖励
            
        Returns:
            是否有效
        """
        if inviter_reward < 0:
            raise ValidationError("邀请人奖励不能为负数")
        
        if invitee_reward < 0:
            raise ValidationError("被邀请人奖励不能为负数")
        
        return True
    
    def validate_invitation_expiry(self, expire_time) -> bool:
        """
        验证邀请过期时间
        
        Args:
            expire_time: 过期时间
            
        Returns:
            是否有效
        """
        if expire_time:
            from django.utils import timezone
            if expire_time <= timezone.now():
                raise ValidationError("过期时间必须大于当前时间")
        
        return True


class CommissionValidator:
    """佣金验证器"""
    
    def __init__(self):
        self.logger = logger
    
    def validate_commission_type(self, commission_type: str) -> bool:
        """
        验证佣金类型
        
        Args:
            commission_type: 佣金类型
            
        Returns:
            是否有效
        """
        valid_types = ['deposit', 'bet', 'win', 'invitation', 'bonus', 'follow_commission', 'group_buying_commission', 'platform_commission', 'other']
        if commission_type not in valid_types:
            raise ValidationError(f"佣金类型必须是以下之一: {', '.join(valid_types)}")
        
        return True
    
    def validate_commission_amount(self, amount: Decimal) -> bool:
        """
        验证佣金金额
        
        Args:
            amount: 佣金金额
            
        Returns:
            是否有效
        """
        if amount <= 0:
            raise ValidationError("佣金金额必须大于0")
        
        return True
    
    def validate_commission_rate(self, rate: Decimal) -> bool:
        """
        验证佣金比例
        
        Args:
            rate: 佣金比例
            
        Returns:
            是否有效
        """
        if rate < 0 or rate > 1:
            raise ValidationError("佣金比例必须在0-1之间")
        
        return True
    
    def validate_betting_method_commission_rate(self, rate: Decimal, commission_type: str) -> bool:
        """
        验证投注方式佣金比例（跟单和合买佣金）
        
        Args:
            rate: 佣金比例
            commission_type: 佣金类型
            
        Returns:
            是否有效
        """
        if commission_type in ['follow_commission', 'group_buying_commission']:
            # 跟单和合买佣金比例必须在1%-10%之间
            if rate < Decimal('0.01') or rate > Decimal('0.10'):
                raise ValidationError("跟单和合买佣金比例必须在1%-10%之间")
        elif commission_type == 'platform_commission':
            # 平台佣金比例限制
            if rate < 0 or rate > Decimal('0.50'):
                raise ValidationError("平台佣金比例必须在0%-50%之间")
        
        return True
    
    def validate_base_amount(self, base_amount: Decimal) -> bool:
        """
        验证基础金额
        
        Args:
            base_amount: 基础金额
            
        Returns:
            是否有效
        """
        if base_amount <= 0:
            raise ValidationError("基础金额必须大于0")
        
        return True
    
    def validate_commission_calculation(self, base_amount: Decimal, rate: Decimal, amount: Decimal) -> bool:
        """
        验证佣金计算
        
        Args:
            base_amount: 基础金额
            rate: 佣金比例
            amount: 佣金金额
            
        Returns:
            是否有效
        """
        expected_amount = base_amount * rate
        if abs(amount - expected_amount) > Decimal('0.01'):
            raise ValidationError("佣金金额计算错误")
        
        return True


def validate_agent_data(data: Dict[str, Any]) -> Dict[str, Any]:
    """
    验证代理商数据
    
    Args:
        data: 代理商数据
        
    Returns:
        验证结果
    """
    try:
        validator = AgentValidator()
        
        # 验证代理商代码
        if 'agent_code' in data:
            validator.validate_agent_code(data['agent_code'])
        
        # 验证邀请码
        if 'invite_code' in data:
            validator.validate_invite_code(data['invite_code'])
        
        # 验证代理商名称
        if 'agent_name' in data:
            validator.validate_agent_name(data['agent_name'])
        
        # 验证联系信息
        if all(key in data for key in ['contact_person', 'contact_phone', 'contact_email']):
            validator.validate_contact_info(
                data['contact_person'],
                data['contact_phone'],
                data['contact_email']
            )
        
        # 验证佣金比例
        if 'commission_rate' in data:
            validator.validate_commission_rate(Decimal(str(data['commission_rate'])))
        
        return {
            'success': True,
            'message': '数据验证通过'
        }
        
    except ValidationError as e:
        return {
            'success': False,
            'error_code': 'VALIDATION_ERROR',
            'error_message': str(e)
        }
    except Exception as e:
        logger.error(f"代理商数据验证失败: {e}")
        return {
            'success': False,
            'error_code': 'SYSTEM_ERROR',
            'error_message': '系统错误，请稍后重试'
        }


def validate_agent_level_data(data: Dict[str, Any]) -> Dict[str, Any]:
    """
    验证代理商等级数据
    
    Args:
        data: 代理商等级数据
        
    Returns:
        验证结果
    """
    try:
        validator = AgentLevelValidator()
        
        # 验证等级名称
        if 'name' in data:
            validator.validate_level_name(data['name'])
        
        # 验证等级排序
        if 'level_order' in data:
            validator.validate_level_order(data['level_order'])
        
        # 验证佣金比例
        if all(key in data for key in ['deposit_commission_rate', 'bet_commission_rate', 'win_commission_rate']):
            validator.validate_commission_rates(
                Decimal(str(data['deposit_commission_rate'])),
                Decimal(str(data['bet_commission_rate'])),
                Decimal(str(data['win_commission_rate']))
            )
        
        # 验证金额限制
        if all(key in data for key in ['min_deposit', 'min_team_deposit', 'min_monthly_deposit']):
            validator.validate_amount_limits(
                Decimal(str(data['min_deposit'])),
                Decimal(str(data['min_team_deposit'])),
                Decimal(str(data['min_monthly_deposit']))
            )
        
        # 验证提现限制
        if all(key in data for key in ['max_withdraw_amount', 'withdraw_fee_rate', 'daily_withdraw_limit']):
            validator.validate_withdraw_limits(
                Decimal(str(data['max_withdraw_amount'])),
                Decimal(str(data['withdraw_fee_rate'])),
                Decimal(str(data['daily_withdraw_limit']))
            )
        
        return {
            'success': True,
            'message': '数据验证通过'
        }
        
    except ValidationError as e:
        return {
            'success': False,
            'error_code': 'VALIDATION_ERROR',
            'error_message': str(e)
        }
    except Exception as e:
        logger.error(f"代理商等级数据验证失败: {e}")
        return {
            'success': False,
            'error_code': 'SYSTEM_ERROR',
            'error_message': '系统错误，请稍后重试'
        }


def validate_invitation_data(data: Dict[str, Any]) -> Dict[str, Any]:
    """
    验证邀请关系数据
    
    Args:
        data: 邀请关系数据
        
    Returns:
        验证结果
    """
    try:
        validator = InvitationValidator()
        
        # 验证邀请码
        if 'invitation_code' in data:
            validator.validate_invitation_code(data['invitation_code'])
        
        # 验证邀请类型
        if 'invitation_type' in data:
            validator.validate_invitation_type(data['invitation_type'])
        
        # 验证邀请奖励
        if all(key in data for key in ['inviter_reward', 'invitee_reward']):
            validator.validate_rewards(
                Decimal(str(data['inviter_reward'])),
                Decimal(str(data['invitee_reward']))
            )
        
        return {
            'success': True,
            'message': '数据验证通过'
        }
        
    except ValidationError as e:
        return {
            'success': False,
            'error_code': 'VALIDATION_ERROR',
            'error_message': str(e)
        }
    except Exception as e:
        logger.error(f"邀请关系数据验证失败: {e}")
        return {
            'success': False,
            'error_code': 'SYSTEM_ERROR',
            'error_message': '系统错误，请稍后重试'
        }


def validate_commission_data(data: Dict[str, Any]) -> Dict[str, Any]:
    """
    验证佣金数据
    
    Args:
        data: 佣金数据
        
    Returns:
        验证结果
    """
    try:
        validator = CommissionValidator()
        
        # 验证佣金类型
        if 'commission_type' in data:
            validator.validate_commission_type(data['commission_type'])
        
        # 验证佣金金额
        if 'amount' in data:
            validator.validate_commission_amount(Decimal(str(data['amount'])))
        
        # 验证佣金比例
        if 'rate' in data:
            validator.validate_commission_rate(Decimal(str(data['rate'])))
        
        # 验证基础金额
        if 'base_amount' in data:
            validator.validate_base_amount(Decimal(str(data['base_amount'])))
        
        # 验证佣金计算
        if all(key in data for key in ['base_amount', 'rate', 'amount']):
            validator.validate_commission_calculation(
                Decimal(str(data['base_amount'])),
                Decimal(str(data['rate'])),
                Decimal(str(data['amount']))
            )
        
        return {
            'success': True,
            'message': '数据验证通过'
        }
        
    except ValidationError as e:
        return {
            'success': False,
            'error_code': 'VALIDATION_ERROR',
            'error_message': str(e)
        }
    except Exception as e:
        logger.error(f"佣金数据验证失败: {e}")
        return {
            'success': False,
            'error_code': 'SYSTEM_ERROR',
            'error_message': '系统错误，请稍后重试'
        }
