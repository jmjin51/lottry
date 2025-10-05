"""
邀请关系管理
"""
import uuid
import random
import string
from decimal import Decimal
from django.db import models, transaction
from django.utils import timezone
from django.core.exceptions import ValidationError
from typing import Dict, Any, Optional, List, Tuple
import logging
from datetime import timedelta, datetime
from enum import Enum

from .models import Agent, Invitation, Commission
from .validators import InvitationValidator, validate_invitation_data
from .commission import CommissionCalculator, CommissionType

logger = logging.getLogger('lottery_django.agents')


class InvitationType(Enum):
    """邀请类型枚举"""
    AGENT = 'agent'  # 代理商邀请
    USER = 'user'  # 用户邀请
    SPECIAL = 'special'  # 特殊邀请


class InvitationStatus(Enum):
    """邀请状态枚举"""
    PENDING = 'pending'  # 待接受
    ACCEPTED = 'accepted'  # 已接受
    EXPIRED = 'expired'  # 已过期
    CANCELLED = 'cancelled'  # 已取消


class InvitationCodeGenerator:
    """邀请码生成器"""
    
    def __init__(self):
        self.logger = logger
    
    def generate_invitation_code(self, agent: Agent, invitation_type: InvitationType = InvitationType.AGENT) -> str:
        """
        生成邀请码
        
        Args:
            agent: 代理商对象
            invitation_type: 邀请类型
            
        Returns:
            邀请码
        """
        try:
            # 基础前缀
            prefix = self._get_prefix_by_type(invitation_type)
            
            # 代理商ID的简化表示
            agent_suffix = str(agent.agent_id)[:8].upper()
            
            # 时间戳的简化表示
            timestamp_suffix = str(int(timezone.now().timestamp()))[-6:]
            
            # 随机字符串
            random_suffix = ''.join(random.choices(string.ascii_uppercase + string.digits, k=4))
            
            # 组合邀请码
            invitation_code = f"{prefix}{agent_suffix}{timestamp_suffix}{random_suffix}"
            
            # 确保邀请码唯一性
            while Invitation.objects.filter(invitation_code=invitation_code).exists():
                random_suffix = ''.join(random.choices(string.ascii_uppercase + string.digits, k=4))
                invitation_code = f"{prefix}{agent_suffix}{timestamp_suffix}{random_suffix}"
            
            self.logger.info(f"邀请码生成成功: {agent.agent_name}, 邀请码: {invitation_code}")
            
            return invitation_code
            
        except Exception as e:
            self.logger.error(f"生成邀请码失败: {e}")
            raise
    
    def _get_prefix_by_type(self, invitation_type: InvitationType) -> str:
        """根据邀请类型获取前缀"""
        prefix_map = {
            InvitationType.AGENT: 'AG',
            InvitationType.USER: 'US',
            InvitationType.SPECIAL: 'SP'
        }
        return prefix_map.get(invitation_type, 'IN')
    
    def validate_invitation_code(self, invitation_code: str) -> Dict[str, Any]:
        """
        验证邀请码格式
        
        Args:
            invitation_code: 邀请码
            
        Returns:
            验证结果
        """
        try:
            if not invitation_code:
                return {
                    'success': False,
                    'error_code': 'EMPTY_CODE',
                    'error_message': '邀请码不能为空'
                }
            
            if len(invitation_code) < 8 or len(invitation_code) > 20:
                return {
                    'success': False,
                    'error_code': 'INVALID_LENGTH',
                    'error_message': '邀请码长度必须在8-20个字符之间'
                }
            
            # 检查邀请码是否存在
            if not Invitation.objects.filter(invitation_code=invitation_code).exists():
                return {
                    'success': False,
                    'error_code': 'CODE_NOT_EXISTS',
                    'error_message': '邀请码不存在'
                }
            
            return {
                'success': True,
                'data': {
                    'invitation_code': invitation_code,
                    'is_valid': True
                }
            }
            
        except Exception as e:
            self.logger.error(f"验证邀请码失败: {e}")
            return {
                'success': False,
                'error_code': 'SYSTEM_ERROR',
                'error_message': '系统错误，请稍后重试'
            }


class InvitationService:
    """邀请关系服务"""
    
    def __init__(self):
        self.code_generator = InvitationCodeGenerator()
        self.commission_calculator = CommissionCalculator()
        self.logger = logger
    
    def create_invitation(self, inviter: Agent, invitee_data: Dict[str, Any], 
                         invitation_type: InvitationType = InvitationType.AGENT) -> Dict[str, Any]:
        """
        创建邀请关系
        
        Args:
            inviter: 邀请人代理商
            invitee_data: 被邀请人数据
            invitation_type: 邀请类型
            
        Returns:
            创建结果
        """
        try:
            if not inviter.is_active():
                return {
                    'success': False,
                    'error_code': 'INVITER_NOT_ACTIVE',
                    'error_message': '邀请人状态异常'
                }
            
            # 验证被邀请人数据
            validation_result = validate_invitation_data(invitee_data)
            if not validation_result['success']:
                return validation_result
            
            # 生成邀请码
            invitation_code = self.code_generator.generate_invitation_code(inviter, invitation_type)
            
            # 设置邀请过期时间
            expire_time = timezone.now() + timedelta(days=7)  # 7天过期
            
            with transaction.atomic():
                # 创建邀请记录
                invitation = Invitation.objects.create(
                    inviter=inviter,
                    invitation_code=invitation_code,
                    invitation_type=invitation_type.value,
                    status='pending',
                    inviter_reward=Decimal(str(invitee_data.get('inviter_reward', 0))),
                    invitee_reward=Decimal(str(invitee_data.get('invitee_reward', 0))),
                    expire_time=expire_time,
                    remark=invitee_data.get('remark', '')
                )
                
                self.logger.info(f"邀请关系创建成功: {inviter.agent_name}, 邀请码: {invitation_code}")
                
                return {
                    'success': True,
                    'data': {
                        'invitation_id': str(invitation.invitation_id),
                        'invitation_code': invitation_code,
                        'inviter_id': str(inviter.agent_id),
                        'inviter_name': inviter.agent_name,
                        'invitation_type': invitation_type.value,
                        'status': invitation.status,
                        'expire_time': invitation.expire_time.isoformat(),
                        'create_time': invitation.create_time.isoformat()
                    }
                }
                
        except Exception as e:
            self.logger.error(f"创建邀请关系失败: {e}")
            return {
                'success': False,
                'error_code': 'SYSTEM_ERROR',
                'error_message': '系统错误，请稍后重试'
            }
    
    def accept_invitation(self, invitation_code: str, invitee_user, invitee_data: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        接受邀请
        
        Args:
            invitation_code: 邀请码
            invitee_user: 被邀请人用户
            invitee_data: 被邀请人数据
            
        Returns:
            接受结果
        """
        try:
            # 查找邀请记录
            invitation = Invitation.objects.filter(
                invitation_code=invitation_code,
                status='pending'
            ).first()
            
            if not invitation:
                return {
                    'success': False,
                    'error_code': 'INVITATION_NOT_FOUND',
                    'error_message': '邀请码不存在或已失效'
                }
            
            # 检查邀请是否过期
            if invitation.expire_time < timezone.now():
                invitation.status = 'expired'
                invitation.save(update_fields=['status'])
                return {
                    'success': False,
                    'error_code': 'INVITATION_EXPIRED',
                    'error_message': '邀请码已过期'
                }
            
            # 检查用户是否已经接受过邀请
            if Invitation.objects.filter(invitee=invitee_user, status='accepted').exists():
                return {
                    'success': False,
                    'error_code': 'ALREADY_ACCEPTED',
                    'error_message': '用户已经接受过邀请'
                }
            
            with transaction.atomic():
                # 更新邀请记录
                invitation.invitee = invitee_user
                invitation.status = 'accepted'
                invitation.accept_time = timezone.now()
                invitation.save(update_fields=['invitee', 'status', 'accept_time'])
                
                # 处理邀请奖励
                self._process_invitation_rewards(invitation)
                
                # 更新代理商团队统计
                self._update_agent_team_stats(invitation.inviter)
                
                self.logger.info(f"邀请接受成功: {invitation.inviter.agent_name}, 被邀请人: {invitee_user.username}")
                
                return {
                    'success': True,
                    'data': {
                        'invitation_id': str(invitation.invitation_id),
                        'invitation_code': invitation_code,
                        'inviter_id': str(invitation.inviter.agent_id),
                        'inviter_name': invitation.inviter.agent_name,
                        'invitee_id': invitee_user.id,
                        'invitee_username': invitee_user.username,
                        'accept_time': invitation.accept_time.isoformat(),
                        'inviter_reward': float(invitation.inviter_reward),
                        'invitee_reward': float(invitation.invitee_reward)
                    }
                }
                
        except Exception as e:
            self.logger.error(f"接受邀请失败: {e}")
            return {
                'success': False,
                'error_code': 'SYSTEM_ERROR',
                'error_message': '系统错误，请稍后重试'
            }
    
    def _process_invitation_rewards(self, invitation: Invitation):
        """处理邀请奖励"""
        try:
            # 发放邀请人奖励
            if invitation.inviter_reward > 0:
                inviter_result = self.commission_calculator.calculate_invitation_commission(
                    invitation.inviter,
                    invitation.inviter_reward,
                    str(invitation.invitation_id)
                )
                
                if inviter_result['success']:
                    # 创建佣金记录
                    from .settlement import CommissionSettlementService
                    settlement_service = CommissionSettlementService()
                    
                    commission_data = {
                        'commission_type': 'invitation',
                        'amount': inviter_result['data']['commission_amount'],
                        'rate': inviter_result['data']['commission_rate'],
                        'base_amount': inviter_result['data']['base_amount'],
                        'related_id': str(invitation.invitation_id),
                        'related_type': 'invitation',
                        'related_user': invitation.invitee,
                        'remark': f'邀请奖励: {invitation.invitation_code}'
                    }
                    
                    settlement_service.create_commission_record(invitation.inviter, commission_data)
            
            # 发放被邀请人奖励
            if invitation.invitee_reward > 0:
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
                    self.logger.info(f"被邀请人奖励发放成功: {invitation.invitee.username}, 金额: {invitation.invitee_reward}")
                
        except Exception as e:
            self.logger.error(f"处理邀请奖励失败: {e}")
    
    def _update_agent_team_stats(self, agent: Agent):
        """更新代理商团队统计"""
        try:
            # 更新团队人数
            team_count = Invitation.objects.filter(
                inviter=agent,
                status='accepted'
            ).count()
            
            agent.team_count = team_count
            agent.save(update_fields=['team_count'])
            
            self.logger.info(f"代理商团队统计更新成功: {agent.agent_name}, 团队人数: {team_count}")
            
        except Exception as e:
            self.logger.error(f"更新代理商团队统计失败: {e}")
    
    def get_invitation_info(self, invitation_code: str) -> Dict[str, Any]:
        """
        获取邀请信息
        
        Args:
            invitation_code: 邀请码
            
        Returns:
            邀请信息
        """
        try:
            invitation = Invitation.objects.select_related('inviter', 'invitee').filter(
                invitation_code=invitation_code
            ).first()
            
            if not invitation:
                return {
                    'success': False,
                    'error_code': 'INVITATION_NOT_FOUND',
                    'error_message': '邀请码不存在'
                }
            
            return {
                'success': True,
                'data': {
                    'invitation_id': str(invitation.invitation_id),
                    'invitation_code': invitation.invitation_code,
                    'invitation_type': invitation.invitation_type,
                    'status': invitation.status,
                    'inviter': {
                        'agent_id': str(invitation.inviter.agent_id),
                        'agent_name': invitation.inviter.agent_name,
                        'agent_code': invitation.inviter.agent_code
                    },
                    'invitee': {
                        'user_id': invitation.invitee.id,
                        'username': invitation.invitee.username
                    } if invitation.invitee else None,
                    'inviter_reward': float(invitation.inviter_reward),
                    'invitee_reward': float(invitation.invitee_reward),
                    'remark': invitation.remark,
                    'create_time': invitation.create_time.isoformat(),
                    'accept_time': invitation.accept_time.isoformat() if invitation.accept_time else None,
                    'expire_time': invitation.expire_time.isoformat()
                }
            }
            
        except Exception as e:
            self.logger.error(f"获取邀请信息失败: {e}")
            return {
                'success': False,
                'error_code': 'SYSTEM_ERROR',
                'error_message': '系统错误，请稍后重试'
            }
    
    def get_agent_invitations(self, agent_id: str, status: str = None, 
                            page: int = 1, page_size: int = 20) -> Dict[str, Any]:
        """
        获取代理商邀请列表
        
        Args:
            agent_id: 代理商ID
            status: 邀请状态
            page: 页码
            page_size: 每页数量
            
        Returns:
            邀请列表
        """
        try:
            agent = Agent.objects.get(agent_id=agent_id)
            
            queryset = Invitation.objects.filter(inviter=agent).select_related('invitee')
            
            if status:
                queryset = queryset.filter(status=status)
            
            # 分页
            total_count = queryset.count()
            start_index = (page - 1) * page_size
            end_index = start_index + page_size
            invitations = queryset.order_by('-create_time')[start_index:end_index]
            
            # 构建返回数据
            invitation_list = []
            for invitation in invitations:
                invitation_list.append({
                    'invitation_id': str(invitation.invitation_id),
                    'invitation_code': invitation.invitation_code,
                    'invitation_type': invitation.invitation_type,
                    'status': invitation.status,
                    'invitee': {
                        'user_id': invitation.invitee.id,
                        'username': invitation.invitee.username
                    } if invitation.invitee else None,
                    'inviter_reward': float(invitation.inviter_reward),
                    'invitee_reward': float(invitation.invitee_reward),
                    'remark': invitation.remark,
                    'create_time': invitation.create_time.isoformat(),
                    'accept_time': invitation.accept_time.isoformat() if invitation.accept_time else None,
                    'expire_time': invitation.expire_time.isoformat()
                })
            
            return {
                'success': True,
                'data': {
                    'invitations': invitation_list,
                    'total_count': total_count,
                    'page': page,
                    'page_size': page_size,
                    'total_pages': (total_count + page_size - 1) // page_size
                }
            }
            
        except Agent.DoesNotExist:
            return {
                'success': False,
                'error_code': 'AGENT_NOT_FOUND',
                'error_message': '代理商不存在'
            }
        except Exception as e:
            self.logger.error(f"获取代理商邀请列表失败: {e}")
            return {
                'success': False,
                'error_code': 'SYSTEM_ERROR',
                'error_message': '系统错误，请稍后重试'
            }
    
    def cancel_invitation(self, invitation_id: str, operator=None, reason: str = '') -> Dict[str, Any]:
        """
        取消邀请
        
        Args:
            invitation_id: 邀请ID
            operator: 操作人员
            reason: 取消原因
            
        Returns:
            取消结果
        """
        try:
            invitation = Invitation.objects.get(invitation_id=invitation_id)
            
            if invitation.status != 'pending':
                return {
                    'success': False,
                    'error_code': 'INVALID_STATUS',
                    'error_message': '邀请状态异常'
                }
            
            with transaction.atomic():
                # 更新邀请状态
                invitation.status = 'cancelled'
                invitation.save(update_fields=['status'])
                
                # 记录取消日志
                self._log_invitation_cancellation(invitation, operator, reason)
                
                self.logger.info(f"邀请取消成功: {invitation.inviter.agent_name}, 邀请码: {invitation.invitation_code}")
                
                return {
                    'success': True,
                    'data': {
                        'invitation_id': str(invitation.invitation_id),
                        'invitation_code': invitation.invitation_code,
                        'inviter_id': str(invitation.inviter.agent_id),
                        'inviter_name': invitation.inviter.agent_name,
                        'status': invitation.status,
                        'reason': reason,
                        'cancel_time': timezone.now().isoformat()
                    }
                }
                
        except Invitation.DoesNotExist:
            return {
                'success': False,
                'error_code': 'INVITATION_NOT_FOUND',
                'error_message': '邀请记录不存在'
            }
        except Exception as e:
            self.logger.error(f"取消邀请失败: {e}")
            return {
                'success': False,
                'error_code': 'SYSTEM_ERROR',
                'error_message': '系统错误，请稍后重试'
            }
    
    def _log_invitation_cancellation(self, invitation: Invitation, operator, reason: str):
        """记录邀请取消日志"""
        try:
            self.logger.info(f"邀请取消日志: {invitation.inviter.agent_name}, 邀请码: {invitation.invitation_code}, 操作人: {operator.username if operator else '系统'}, 原因: {reason}")
        except Exception as e:
            self.logger.error(f"记录邀请取消日志失败: {e}")


class InvitationStatisticsService:
    """邀请统计服务"""
    
    def __init__(self):
        self.logger = logger
    
    def get_invitation_statistics(self, agent_id: str = None, 
                                start_date: datetime = None, end_date: datetime = None) -> Dict[str, Any]:
        """
        获取邀请统计信息
        
        Args:
            agent_id: 代理商ID
            start_date: 开始日期
            end_date: 结束日期
            
        Returns:
            统计信息
        """
        try:
            queryset = Invitation.objects.all()
            
            if agent_id:
                queryset = queryset.filter(inviter_id=agent_id)
            
            if start_date:
                queryset = queryset.filter(create_time__gte=start_date)
            
            if end_date:
                queryset = queryset.filter(create_time__lte=end_date)
            
            # 统计各状态邀请
            status_stats = queryset.values('status').annotate(
                count=models.Count('invitation_id'),
                total_reward=models.Sum('inviter_reward')
            )
            
            # 统计各类型邀请
            type_stats = queryset.values('invitation_type').annotate(
                count=models.Count('invitation_id'),
                total_reward=models.Sum('inviter_reward')
            )
            
            # 总体统计
            total_stats = queryset.aggregate(
                total_count=models.Count('invitation_id'),
                total_reward=models.Sum('inviter_reward'),
                pending_count=models.Count('invitation_id', filter=models.Q(status='pending')),
                accepted_count=models.Count('invitation_id', filter=models.Q(status='accepted')),
                expired_count=models.Count('invitation_id', filter=models.Q(status='expired')),
                cancelled_count=models.Count('invitation_id', filter=models.Q(status='cancelled'))
            )
            
            return {
                'success': True,
                'data': {
                    'total_stats': {
                        'total_count': total_stats['total_count'],
                        'total_reward': float(total_stats['total_reward'] or 0),
                        'pending_count': total_stats['pending_count'],
                        'accepted_count': total_stats['accepted_count'],
                        'expired_count': total_stats['expired_count'],
                        'cancelled_count': total_stats['cancelled_count']
                    },
                    'status_stats': [
                        {
                            'status': stat['status'],
                            'count': stat['count'],
                            'total_reward': float(stat['total_reward'] or 0)
                        }
                        for stat in status_stats
                    ],
                    'type_stats': [
                        {
                            'invitation_type': stat['invitation_type'],
                            'count': stat['count'],
                            'total_reward': float(stat['total_reward'] or 0)
                        }
                        for stat in type_stats
                    ],
                    'statistics_time': timezone.now().isoformat()
                }
            }
            
        except Exception as e:
            self.logger.error(f"获取邀请统计信息失败: {e}")
            return {
                'success': False,
                'error_code': 'SYSTEM_ERROR',
                'error_message': '系统错误，请稍后重试'
            }
    
    def get_agent_invitation_summary(self, agent_id: str) -> Dict[str, Any]:
        """
        获取代理商邀请汇总
        
        Args:
            agent_id: 代理商ID
            
        Returns:
            邀请汇总信息
        """
        try:
            agent = Agent.objects.get(agent_id=agent_id)
            
            # 获取邀请统计
            invitation_stats = Invitation.objects.filter(inviter=agent).aggregate(
                total_invitations=models.Count('invitation_id'),
                pending_invitations=models.Count('invitation_id', filter=models.Q(status='pending')),
                accepted_invitations=models.Count('invitation_id', filter=models.Q(status='accepted')),
                expired_invitations=models.Count('invitation_id', filter=models.Q(status='expired')),
                cancelled_invitations=models.Count('invitation_id', filter=models.Q(status='cancelled')),
                total_reward=models.Sum('inviter_reward')
            )
            
            # 获取各类型邀请统计
            type_stats = Invitation.objects.filter(inviter=agent).values('invitation_type').annotate(
                count=models.Count('invitation_id'),
                total_reward=models.Sum('inviter_reward')
            )
            
            # 获取最近邀请记录
            recent_invitations = Invitation.objects.filter(inviter=agent).order_by('-create_time')[:10]
            recent_invitation_list = []
            for invitation in recent_invitations:
                recent_invitation_list.append({
                    'invitation_id': str(invitation.invitation_id),
                    'invitation_code': invitation.invitation_code,
                    'invitation_type': invitation.invitation_type,
                    'status': invitation.status,
                    'invitee_username': invitation.invitee.username if invitation.invitee else None,
                    'inviter_reward': float(invitation.inviter_reward),
                    'invitee_reward': float(invitation.invitee_reward),
                    'create_time': invitation.create_time.isoformat(),
                    'accept_time': invitation.accept_time.isoformat() if invitation.accept_time else None
                })
            
            return {
                'success': True,
                'data': {
                    'agent': {
                        'agent_id': str(agent.agent_id),
                        'agent_name': agent.agent_name,
                        'agent_code': agent.agent_code
                    },
                    'invitation_summary': {
                        'total_invitations': invitation_stats['total_invitations'],
                        'pending_invitations': invitation_stats['pending_invitations'],
                        'accepted_invitations': invitation_stats['accepted_invitations'],
                        'expired_invitations': invitation_stats['expired_invitations'],
                        'cancelled_invitations': invitation_stats['cancelled_invitations'],
                        'total_reward': float(invitation_stats['total_reward'] or 0)
                    },
                    'type_summary': [
                        {
                            'invitation_type': stat['invitation_type'],
                            'count': stat['count'],
                            'total_reward': float(stat['total_reward'] or 0)
                        }
                        for stat in type_stats
                    ],
                    'recent_invitations': recent_invitation_list
                }
            }
            
        except Agent.DoesNotExist:
            return {
                'success': False,
                'error_code': 'AGENT_NOT_FOUND',
                'error_message': '代理商不存在'
            }
        except Exception as e:
            self.logger.error(f"获取代理商邀请汇总失败: {e}")
            return {
                'success': False,
                'error_code': 'SYSTEM_ERROR',
                'error_message': '系统错误，请稍后重试'
            }
