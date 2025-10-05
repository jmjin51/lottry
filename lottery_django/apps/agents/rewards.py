"""
邀请奖励
"""
import uuid
from decimal import Decimal, ROUND_HALF_UP
from django.db import models, transaction
from django.utils import timezone
from django.core.exceptions import ValidationError
from typing import Dict, Any, Optional, List, Tuple
import logging
from datetime import timedelta, datetime
from enum import Enum

from .models import Agent, Invitation, Commission
from .commission import CommissionCalculator, CommissionType
from .invitations import InvitationService

logger = logging.getLogger('lottery_django.agents')


class RewardType(Enum):
    """奖励类型枚举"""
    INVITATION = 'invitation'  # 邀请奖励
    LEVEL_UPGRADE = 'level_upgrade'  # 等级升级奖励
    TEAM_PERFORMANCE = 'team_performance'  # 团队业绩奖励
    SPECIAL = 'special'  # 特殊奖励


class RewardStatus(Enum):
    """奖励状态枚举"""
    PENDING = 'pending'  # 待发放
    PROCESSING = 'processing'  # 发放中
    COMPLETED = 'completed'  # 已发放
    FAILED = 'failed'  # 发放失败
    CANCELLED = 'cancelled'  # 已取消


class InvitationRewardService:
    """邀请奖励服务"""
    
    def __init__(self):
        self.commission_calculator = CommissionCalculator()
        self.invitation_service = InvitationService()
        self.logger = logger
    
    def calculate_invitation_reward(self, agent: Agent, invitation_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        计算邀请奖励
        
        Args:
            agent: 代理商对象
            invitation_data: 邀请数据
            
        Returns:
            奖励计算结果
        """
        try:
            if not agent.is_active():
                return {
                    'success': False,
                    'error_code': 'AGENT_NOT_ACTIVE',
                    'error_message': '代理商状态异常'
                }
            
            # 获取邀请奖励配置
            reward_config = self._get_invitation_reward_config(agent)
            
            # 计算邀请人奖励
            inviter_reward = self._calculate_inviter_reward(agent, invitation_data, reward_config)
            
            # 计算被邀请人奖励
            invitee_reward = self._calculate_invitee_reward(invitation_data, reward_config)
            
            return {
                'success': True,
                'data': {
                    'inviter_reward': float(inviter_reward),
                    'invitee_reward': float(invitee_reward),
                    'reward_config': reward_config,
                    'agent_id': str(agent.agent_id),
                    'agent_name': agent.agent_name,
                    'calculation_time': timezone.now().isoformat()
                }
            }
            
        except Exception as e:
            self.logger.error(f"计算邀请奖励失败: {e}")
            return {
                'success': False,
                'error_code': 'SYSTEM_ERROR',
                'error_message': '系统错误，请稍后重试'
            }
    
    def _get_invitation_reward_config(self, agent: Agent) -> Dict[str, Any]:
        """获取邀请奖励配置"""
        try:
            # 根据代理商等级获取奖励配置
            if agent.agent_level:
                level_type = agent.agent_level.level_type
                
                # 不同等级的奖励配置
                reward_configs = {
                    'bronze': {
                        'inviter_rate': Decimal('0.0200'),  # 邀请人奖励比例 2%
                        'invitee_amount': Decimal('50.00'),  # 被邀请人固定奖励 50元
                        'max_inviter_reward': Decimal('200.00'),  # 邀请人最高奖励 200元
                        'max_invitee_reward': Decimal('100.00')  # 被邀请人最高奖励 100元
                    },
                    'silver': {
                        'inviter_rate': Decimal('0.0250'),  # 邀请人奖励比例 2.5%
                        'invitee_amount': Decimal('80.00'),  # 被邀请人固定奖励 80元
                        'max_inviter_reward': Decimal('300.00'),  # 邀请人最高奖励 300元
                        'max_invitee_reward': Decimal('150.00')  # 被邀请人最高奖励 150元
                    },
                    'gold': {
                        'inviter_rate': Decimal('0.0300'),  # 邀请人奖励比例 3%
                        'invitee_amount': Decimal('120.00'),  # 被邀请人固定奖励 120元
                        'max_inviter_reward': Decimal('500.00'),  # 邀请人最高奖励 500元
                        'max_invitee_reward': Decimal('200.00')  # 被邀请人最高奖励 200元
                    },
                    'platinum': {
                        'inviter_rate': Decimal('0.0350'),  # 邀请人奖励比例 3.5%
                        'invitee_amount': Decimal('150.00'),  # 被邀请人固定奖励 150元
                        'max_inviter_reward': Decimal('800.00'),  # 邀请人最高奖励 800元
                        'max_invitee_reward': Decimal('300.00')  # 被邀请人最高奖励 300元
                    },
                    'diamond': {
                        'inviter_rate': Decimal('0.0400'),  # 邀请人奖励比例 4%
                        'invitee_amount': Decimal('200.00'),  # 被邀请人固定奖励 200元
                        'max_inviter_reward': Decimal('1000.00'),  # 邀请人最高奖励 1000元
                        'max_invitee_reward': Decimal('500.00')  # 被邀请人最高奖励 500元
                    }
                }
                
                return reward_configs.get(level_type, reward_configs['bronze'])
            else:
                # 默认配置
                return {
                    'inviter_rate': Decimal('0.0200'),
                    'invitee_amount': Decimal('50.00'),
                    'max_inviter_reward': Decimal('200.00'),
                    'max_invitee_reward': Decimal('100.00')
                }
                
        except Exception:
            # 默认配置
            return {
                'inviter_rate': Decimal('0.0200'),
                'invitee_amount': Decimal('50.00'),
                'max_inviter_reward': Decimal('200.00'),
                'max_invitee_reward': Decimal('100.00')
            }
    
    def _calculate_inviter_reward(self, agent: Agent, invitation_data: Dict[str, Any], 
                                reward_config: Dict[str, Any]) -> Decimal:
        """计算邀请人奖励"""
        try:
            # 基础奖励金额（通常是被邀请人的首充金额）
            base_amount = Decimal(str(invitation_data.get('base_amount', 1000)))
            
            # 计算奖励金额
            reward_amount = base_amount * reward_config['inviter_rate']
            reward_amount = reward_amount.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
            
            # 应用最高奖励限制
            max_reward = reward_config['max_inviter_reward']
            reward_amount = min(reward_amount, max_reward)
            
            return reward_amount
            
        except Exception:
            return Decimal('0.00')
    
    def _calculate_invitee_reward(self, invitation_data: Dict[str, Any], 
                                reward_config: Dict[str, Any]) -> Decimal:
        """计算被邀请人奖励"""
        try:
            # 固定奖励金额
            reward_amount = reward_config['invitee_amount']
            
            # 应用最高奖励限制
            max_reward = reward_config['max_invitee_reward']
            reward_amount = min(reward_amount, max_reward)
            
            return reward_amount
            
        except Exception:
            return Decimal('0.00')
    
    def give_invitation_reward(self, invitation: Invitation) -> Dict[str, Any]:
        """
        发放邀请奖励
        
        Args:
            invitation: 邀请记录
            
        Returns:
            发放结果
        """
        try:
            if invitation.status != 'accepted':
                return {
                    'success': False,
                    'error_code': 'INVITATION_NOT_ACCEPTED',
                    'error_message': '邀请尚未被接受'
                }
            
            with transaction.atomic():
                # 发放邀请人奖励
                inviter_result = self._give_inviter_reward(invitation)
                
                # 发放被邀请人奖励
                invitee_result = self._give_invitee_reward(invitation)
                
                # 记录奖励发放日志
                self._log_reward_distribution(invitation, inviter_result, invitee_result)
                
                return {
                    'success': True,
                    'data': {
                        'invitation_id': str(invitation.invitation_id),
                        'invitation_code': invitation.invitation_code,
                        'inviter_reward': {
                            'success': inviter_result['success'],
                            'amount': inviter_result.get('amount', 0),
                            'message': inviter_result.get('message', '')
                        },
                        'invitee_reward': {
                            'success': invitee_result['success'],
                            'amount': invitee_result.get('amount', 0),
                            'message': invitee_result.get('message', '')
                        },
                        'distribution_time': timezone.now().isoformat()
                    }
                }
                
        except Exception as e:
            self.logger.error(f"发放邀请奖励失败: {e}")
            return {
                'success': False,
                'error_code': 'SYSTEM_ERROR',
                'error_message': '系统错误，请稍后重试'
            }
    
    def _give_inviter_reward(self, invitation: Invitation) -> Dict[str, Any]:
        """发放邀请人奖励"""
        try:
            if invitation.inviter_reward <= 0:
                return {
                    'success': True,
                    'amount': 0,
                    'message': '邀请人奖励为0'
                }
            
            # 计算佣金
            commission_result = self.commission_calculator.calculate_invitation_commission(
                invitation.inviter,
                invitation.inviter_reward,
                str(invitation.invitation_id)
            )
            
            if commission_result['success']:
                # 创建佣金记录
                from .settlement import CommissionSettlementService
                settlement_service = CommissionSettlementService()
                
                commission_data = {
                    'commission_type': 'invitation',
                    'amount': commission_result['data']['commission_amount'],
                    'rate': commission_result['data']['commission_rate'],
                    'base_amount': commission_result['data']['base_amount'],
                    'related_id': str(invitation.invitation_id),
                    'related_type': 'invitation',
                    'related_user': invitation.invitee,
                    'remark': f'邀请奖励: {invitation.invitation_code}'
                }
                
                create_result = settlement_service.create_commission_record(invitation.inviter, commission_data)
                
                if create_result['success']:
                    return {
                        'success': True,
                        'amount': float(invitation.inviter_reward),
                        'message': '邀请人奖励发放成功'
                    }
                else:
                    return {
                        'success': False,
                        'amount': 0,
                        'message': f"邀请人奖励发放失败: {create_result['error_message']}"
                    }
            else:
                return {
                    'success': False,
                    'amount': 0,
                    'message': f"邀请人奖励计算失败: {commission_result['error_message']}"
                }
                
        except Exception as e:
            self.logger.error(f"发放邀请人奖励失败: {e}")
            return {
                'success': False,
                'amount': 0,
                'message': f'发放邀请人奖励失败: {str(e)}'
            }
    
    def _give_invitee_reward(self, invitation: Invitation) -> Dict[str, Any]:
        """发放被邀请人奖励"""
        try:
            if invitation.invitee_reward <= 0:
                return {
                    'success': True,
                    'amount': 0,
                    'message': '被邀请人奖励为0'
                }
            
            # 发放到用户余额
            from apps.payments.balance_service import BalanceService
            balance_service = BalanceService()
            
            result = balance_service.add_balance(
                user=invitation.invitee,
                amount=invitation.invitee_reward,
                balance_type='available',
                flow_type='bonus',
                related_id=str(invitation.invitation_id),
                related_type='invitation_reward',
                remark=f'邀请奖励: {invitation.invitation_code}'
            )
            
            if result['success']:
                return {
                    'success': True,
                    'amount': float(invitation.invitee_reward),
                    'message': '被邀请人奖励发放成功'
                }
            else:
                return {
                    'success': False,
                    'amount': 0,
                    'message': f"被邀请人奖励发放失败: {result['error_message']}"
                }
                
        except Exception as e:
            self.logger.error(f"发放被邀请人奖励失败: {e}")
            return {
                'success': False,
                'amount': 0,
                'message': f'发放被邀请人奖励失败: {str(e)}'
            }
    
    def _log_reward_distribution(self, invitation: Invitation, inviter_result: Dict[str, Any], 
                               invitee_result: Dict[str, Any]):
        """记录奖励发放日志"""
        try:
            self.logger.info(f"邀请奖励发放日志: {invitation.invitation_code}, 邀请人奖励: {inviter_result['success']}, 被邀请人奖励: {invitee_result['success']}")
        except Exception as e:
            self.logger.error(f"记录奖励发放日志失败: {e}")
    
    def get_reward_statistics(self, agent_id: str = None, 
                            start_date: datetime = None, end_date: datetime = None) -> Dict[str, Any]:
        """
        获取奖励统计信息
        
        Args:
            agent_id: 代理商ID
            start_date: 开始日期
            end_date: 结束日期
            
        Returns:
            统计信息
        """
        try:
            # 查询邀请记录
            queryset = Invitation.objects.filter(status='accepted')
            
            if agent_id:
                queryset = queryset.filter(inviter_id=agent_id)
            
            if start_date:
                queryset = queryset.filter(accept_time__gte=start_date)
            
            if end_date:
                queryset = queryset.filter(accept_time__lte=end_date)
            
            # 统计奖励
            reward_stats = queryset.aggregate(
                total_invitations=models.Count('invitation_id'),
                total_inviter_reward=models.Sum('inviter_reward'),
                total_invitee_reward=models.Sum('invitee_reward'),
                total_reward=models.Sum(models.F('inviter_reward') + models.F('invitee_reward'))
            )
            
            # 按类型统计
            type_stats = queryset.values('invitation_type').annotate(
                count=models.Count('invitation_id'),
                inviter_reward=models.Sum('inviter_reward'),
                invitee_reward=models.Sum('invitee_reward')
            )
            
            return {
                'success': True,
                'data': {
                    'reward_summary': {
                        'total_invitations': reward_stats['total_invitations'],
                        'total_inviter_reward': float(reward_stats['total_inviter_reward'] or 0),
                        'total_invitee_reward': float(reward_stats['total_invitee_reward'] or 0),
                        'total_reward': float(reward_stats['total_reward'] or 0)
                    },
                    'type_summary': [
                        {
                            'invitation_type': stat['invitation_type'],
                            'count': stat['count'],
                            'inviter_reward': float(stat['inviter_reward'] or 0),
                            'invitee_reward': float(stat['invitee_reward'] or 0)
                        }
                        for stat in type_stats
                    ],
                    'statistics_time': timezone.now().isoformat()
                }
            }
            
        except Exception as e:
            self.logger.error(f"获取奖励统计信息失败: {e}")
            return {
                'success': False,
                'error_code': 'SYSTEM_ERROR',
                'error_message': '系统错误，请稍后重试'
            }


class TeamRewardService:
    """团队奖励服务"""
    
    def __init__(self):
        self.logger = logger
    
    def calculate_team_performance_reward(self, agent: Agent, performance_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        计算团队业绩奖励
        
        Args:
            agent: 代理商对象
            performance_data: 业绩数据
            
        Returns:
            奖励计算结果
        """
        try:
            if not agent.is_active():
                return {
                    'success': False,
                    'error_code': 'AGENT_NOT_ACTIVE',
                    'error_message': '代理商状态异常'
                }
            
            # 获取团队业绩
            team_deposit = Decimal(str(performance_data.get('team_deposit', 0)))
            team_bet = Decimal(str(performance_data.get('team_bet', 0)))
            team_win = Decimal(str(performance_data.get('team_win', 0)))
            
            # 计算奖励
            deposit_reward = self._calculate_deposit_reward(agent, team_deposit)
            bet_reward = self._calculate_bet_reward(agent, team_bet)
            win_reward = self._calculate_win_reward(agent, team_win)
            
            total_reward = deposit_reward + bet_reward + win_reward
            
            return {
                'success': True,
                'data': {
                    'agent_id': str(agent.agent_id),
                    'agent_name': agent.agent_name,
                    'team_deposit': float(team_deposit),
                    'team_bet': float(team_bet),
                    'team_win': float(team_win),
                    'deposit_reward': float(deposit_reward),
                    'bet_reward': float(bet_reward),
                    'win_reward': float(win_reward),
                    'total_reward': float(total_reward),
                    'calculation_time': timezone.now().isoformat()
                }
            }
            
        except Exception as e:
            self.logger.error(f"计算团队业绩奖励失败: {e}")
            return {
                'success': False,
                'error_code': 'SYSTEM_ERROR',
                'error_message': '系统错误，请稍后重试'
            }
    
    def _calculate_deposit_reward(self, agent: Agent, team_deposit: Decimal) -> Decimal:
        """计算团队充值奖励"""
        try:
            if team_deposit <= 0:
                return Decimal('0.00')
            
            # 根据代理商等级获取奖励比例
            if agent.agent_level:
                level_type = agent.agent_level.level_type
                
                # 不同等级的团队充值奖励比例
                reward_rates = {
                    'bronze': Decimal('0.0010'),  # 0.1%
                    'silver': Decimal('0.0015'),  # 0.15%
                    'gold': Decimal('0.0020'),  # 0.2%
                    'platinum': Decimal('0.0025'),  # 0.25%
                    'diamond': Decimal('0.0030')  # 0.3%
                }
                
                rate = reward_rates.get(level_type, Decimal('0.0010'))
            else:
                rate = Decimal('0.0010')
            
            reward = team_deposit * rate
            reward = reward.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
            
            # 最高奖励限制
            max_reward = Decimal('1000.00')
            reward = min(reward, max_reward)
            
            return reward
            
        except Exception:
            return Decimal('0.00')
    
    def _calculate_bet_reward(self, agent: Agent, team_bet: Decimal) -> Decimal:
        """计算团队投注奖励"""
        try:
            if team_bet <= 0:
                return Decimal('0.00')
            
            # 根据代理商等级获取奖励比例
            if agent.agent_level:
                level_type = agent.agent_level.level_type
                
                # 不同等级的团队投注奖励比例
                reward_rates = {
                    'bronze': Decimal('0.0005'),  # 0.05%
                    'silver': Decimal('0.0008'),  # 0.08%
                    'gold': Decimal('0.0010'),  # 0.1%
                    'platinum': Decimal('0.0012'),  # 0.12%
                    'diamond': Decimal('0.0015')  # 0.15%
                }
                
                rate = reward_rates.get(level_type, Decimal('0.0005'))
            else:
                rate = Decimal('0.0005')
            
            reward = team_bet * rate
            reward = reward.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
            
            # 最高奖励限制
            max_reward = Decimal('500.00')
            reward = min(reward, max_reward)
            
            return reward
            
        except Exception:
            return Decimal('0.00')
    
    def _calculate_win_reward(self, agent: Agent, team_win: Decimal) -> Decimal:
        """计算团队中奖奖励"""
        try:
            if team_win <= 0:
                return Decimal('0.00')
            
            # 根据代理商等级获取奖励比例
            if agent.agent_level:
                level_type = agent.agent_level.level_type
                
                # 不同等级的团队中奖奖励比例
                reward_rates = {
                    'bronze': Decimal('0.0003'),  # 0.03%
                    'silver': Decimal('0.0005'),  # 0.05%
                    'gold': Decimal('0.0008'),  # 0.08%
                    'platinum': Decimal('0.0010'),  # 0.1%
                    'diamond': Decimal('0.0012')  # 0.12%
                }
                
                rate = reward_rates.get(level_type, Decimal('0.0003'))
            else:
                rate = Decimal('0.0003')
            
            reward = team_win * rate
            reward = reward.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
            
            # 最高奖励限制
            max_reward = Decimal('800.00')
            reward = min(reward, max_reward)
            
            return reward
            
        except Exception:
            return Decimal('0.00')
