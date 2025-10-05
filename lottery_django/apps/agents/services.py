"""
代理商服务
"""
import uuid
from decimal import Decimal
from django.db import models, transaction
from django.utils import timezone
from django.core.exceptions import ValidationError
from typing import Dict, Any, Optional, List, Tuple
import logging
from datetime import timedelta

from .models import Agent, AgentLevel, Invitation, Commission, AgentDepositRecord, AgentWithdrawRecord
from .validators import AgentValidator, validate_agent_data
from .levels import LevelUpgradeService, LevelBenefitService, LevelAdjustmentService, LevelStatisticsService

logger = logging.getLogger('lottery_django.agents')


class AgentService:
    """代理商服务"""
    
    def __init__(self):
        self.validator = AgentValidator()
        self.level_upgrade_service = LevelUpgradeService()
        self.level_benefit_service = LevelBenefitService()
        self.level_adjustment_service = LevelAdjustmentService()
        self.level_statistics_service = LevelStatisticsService()
        self.logger = logger
    
    def create_agent(self, user, agent_data: Dict[str, Any], parent_agent=None) -> Dict[str, Any]:
        """
        创建代理商
        
        Args:
            user: 用户对象
            agent_data: 代理商数据
            parent_agent: 上级代理商
            
        Returns:
            创建结果
        """
        try:
            # 验证代理商数据
            validation_result = validate_agent_data(agent_data)
            if not validation_result['success']:
                return validation_result
            
            # 检查用户是否已经是代理商
            if Agent.objects.filter(user=user).exists():
                return {
                    'success': False,
                    'error_code': 'AGENT_ALREADY_EXISTS',
                    'error_message': '用户已经是代理商'
                }
            
            # 检查代理商代码是否重复
            if Agent.objects.filter(agent_code=agent_data['agent_code']).exists():
                return {
                    'success': False,
                    'error_code': 'AGENT_CODE_EXISTS',
                    'error_message': '代理商代码已存在'
                }
            
            # 检查邀请码是否重复
            if Agent.objects.filter(invite_code=agent_data['invite_code']).exists():
                return {
                    'success': False,
                    'error_code': 'INVITE_CODE_EXISTS',
                    'error_message': '邀请码已存在'
                }
            
            with transaction.atomic():
                # 创建代理商
                agent = Agent.objects.create(
                    user=user,
                    agent_name=agent_data['agent_name'],
                    agent_code=agent_data['agent_code'],
                    agent_type=agent_data.get('agent_type', 'individual'),
                    contact_person=agent_data['contact_person'],
                    contact_phone=agent_data['contact_phone'],
                    contact_email=agent_data['contact_email'],
                    contact_address=agent_data.get('contact_address', ''),
                    status='pending',
                    invite_code=agent_data['invite_code'],
                    parent_agent=parent_agent,
                    commission_rate=agent_data.get('commission_rate', Decimal('0.0000')),
                    max_withdraw_amount=agent_data.get('max_withdraw_amount', Decimal('0.00')),
                    daily_withdraw_limit=agent_data.get('daily_withdraw_limit', Decimal('0.00'))
                )
                
                self.logger.info(f"代理商创建成功: {agent.agent_name} ({agent.agent_code})")
                
                return {
                    'success': True,
                    'data': {
                        'agent_id': str(agent.agent_id),
                        'agent_name': agent.agent_name,
                        'agent_code': agent.agent_code,
                        'agent_type': agent.agent_type,
                        'status': agent.status,
                        'invite_code': agent.invite_code,
                        'create_time': agent.create_time.isoformat()
                    }
                }
                
        except Exception as e:
            self.logger.error(f"创建代理商失败: {e}")
            return {
                'success': False,
                'error_code': 'SYSTEM_ERROR',
                'error_message': '系统错误，请稍后重试'
            }
    
    def get_agent_info(self, agent_id: str) -> Dict[str, Any]:
        """
        获取代理商信息
        
        Args:
            agent_id: 代理商ID
            
        Returns:
            代理商信息
        """
        try:
            agent = Agent.objects.select_related('user', 'agent_level', 'parent_agent').get(agent_id=agent_id)
            
            # 获取等级权益
            benefits_result = self.level_benefit_service.get_agent_benefits(agent)
            
            # 获取等级进度
            progress_result = self.level_statistics_service.get_agent_level_progress(agent)
            
            return {
                'success': True,
                'data': {
                    'agent_id': str(agent.agent_id),
                    'agent_name': agent.agent_name,
                    'agent_code': agent.agent_code,
                    'agent_type': agent.agent_type,
                    'status': agent.status,
                    'invite_code': agent.invite_code,
                    'contact_info': {
                        'contact_person': agent.contact_person,
                        'contact_phone': agent.contact_phone,
                        'contact_email': agent.contact_email,
                        'contact_address': agent.contact_address
                    },
                    'level_info': {
                        'level_id': str(agent.agent_level.level_id) if agent.agent_level else None,
                        'level_name': agent.agent_level.name if agent.agent_level else None,
                        'level_type': agent.agent_level.level_type if agent.agent_level else None,
                        'level_order': agent.agent_level.level_order if agent.agent_level else 0
                    },
                    'parent_info': {
                        'parent_id': str(agent.parent_agent.agent_id) if agent.parent_agent else None,
                        'parent_name': agent.parent_agent.agent_name if agent.parent_agent else None,
                        'parent_code': agent.parent_agent.agent_code if agent.parent_agent else None
                    },
                    'statistics': {
                        'total_deposit': float(agent.total_deposit),
                        'total_withdraw': float(agent.total_withdraw),
                        'total_bet': float(agent.total_bet),
                        'total_win': float(agent.total_win),
                        'total_commission': float(agent.total_commission),
                        'team_count': agent.team_count,
                        'team_total_deposit': float(agent.team_total_deposit),
                        'team_total_bet': float(agent.team_total_bet),
                        'team_total_win': float(agent.team_total_win)
                    },
                    'config': {
                        'commission_rate': float(agent.commission_rate),
                        'max_withdraw_amount': float(agent.max_withdraw_amount),
                        'daily_withdraw_limit': float(agent.daily_withdraw_limit)
                    },
                    'benefits': benefits_result['data']['benefits'] if benefits_result['success'] else {},
                    'level_progress': progress_result['data'] if progress_result['success'] else {},
                    'create_time': agent.create_time.isoformat(),
                    'update_time': agent.update_time.isoformat(),
                    'last_active_time': agent.last_active_time.isoformat() if agent.last_active_time else None
                }
            }
            
        except Agent.DoesNotExist:
            return {
                'success': False,
                'error_code': 'AGENT_NOT_FOUND',
                'error_message': '代理商不存在'
            }
        except Exception as e:
            self.logger.error(f"获取代理商信息失败: {e}")
            return {
                'success': False,
                'error_code': 'SYSTEM_ERROR',
                'error_message': '系统错误，请稍后重试'
            }
    
    def update_agent_info(self, agent_id: str, update_data: Dict[str, Any], operator=None) -> Dict[str, Any]:
        """
        更新代理商信息
        
        Args:
            agent_id: 代理商ID
            update_data: 更新数据
            operator: 操作人员
            
        Returns:
            更新结果
        """
        try:
            agent = Agent.objects.get(agent_id=agent_id)
            
            # 验证更新数据
            validation_result = validate_agent_data(update_data)
            if not validation_result['success']:
                return validation_result
            
            with transaction.atomic():
                # 更新代理商信息
                if 'agent_name' in update_data:
                    agent.agent_name = update_data['agent_name']
                if 'contact_person' in update_data:
                    agent.contact_person = update_data['contact_person']
                if 'contact_phone' in update_data:
                    agent.contact_phone = update_data['contact_phone']
                if 'contact_email' in update_data:
                    agent.contact_email = update_data['contact_email']
                if 'contact_address' in update_data:
                    agent.contact_address = update_data['contact_address']
                if 'commission_rate' in update_data:
                    agent.commission_rate = Decimal(str(update_data['commission_rate']))
                if 'max_withdraw_amount' in update_data:
                    agent.max_withdraw_amount = Decimal(str(update_data['max_withdraw_amount']))
                if 'daily_withdraw_limit' in update_data:
                    agent.daily_withdraw_limit = Decimal(str(update_data['daily_withdraw_limit']))
                
                agent.save()
                
                self.logger.info(f"代理商信息更新成功: {agent.agent_name} ({agent.agent_code})")
                
                return {
                    'success': True,
                    'data': {
                        'agent_id': str(agent.agent_id),
                        'agent_name': agent.agent_name,
                        'update_time': agent.update_time.isoformat()
                    }
                }
                
        except Agent.DoesNotExist:
            return {
                'success': False,
                'error_code': 'AGENT_NOT_FOUND',
                'error_message': '代理商不存在'
            }
        except Exception as e:
            self.logger.error(f"更新代理商信息失败: {e}")
            return {
                'success': False,
                'error_code': 'SYSTEM_ERROR',
                'error_message': '系统错误，请稍后重试'
            }
    
    def approve_agent(self, agent_id: str, operator, comment: str = '') -> Dict[str, Any]:
        """
        审核通过代理商
        
        Args:
            agent_id: 代理商ID
            operator: 审核人员
            comment: 审核意见
            
        Returns:
            审核结果
        """
        try:
            agent = Agent.objects.get(agent_id=agent_id)
            
            if not agent.is_pending():
                return {
                    'success': False,
                    'error_code': 'INVALID_STATUS',
                    'error_message': '代理商状态异常'
                }
            
            with transaction.atomic():
                # 审核通过
                if not agent.approve(operator, comment):
                    return {
                        'success': False,
                        'error_code': 'APPROVE_FAILED',
                        'error_message': '审核通过失败'
                    }
                
                # 设置默认等级
                if not agent.agent_level:
                    default_level = AgentLevel.objects.filter(
                        level_type='bronze',
                        status='active'
                    ).order_by('level_order').first()
                    
                    if default_level:
                        agent.agent_level = default_level
                        agent.save(update_fields=['agent_level'])
                
                self.logger.info(f"代理商审核通过: {agent.agent_name} ({agent.agent_code})")
                
                return {
                    'success': True,
                    'data': {
                        'agent_id': str(agent.agent_id),
                        'agent_name': agent.agent_name,
                        'status': agent.status,
                        'auditor': operator.username,
                        'audit_time': agent.audit_time.isoformat()
                    }
                }
                
        except Agent.DoesNotExist:
            return {
                'success': False,
                'error_code': 'AGENT_NOT_FOUND',
                'error_message': '代理商不存在'
            }
        except Exception as e:
            self.logger.error(f"审核代理商失败: {e}")
            return {
                'success': False,
                'error_code': 'SYSTEM_ERROR',
                'error_message': '系统错误，请稍后重试'
            }
    
    def reject_agent(self, agent_id: str, operator, comment: str = '') -> Dict[str, Any]:
        """
        审核拒绝代理商
        
        Args:
            agent_id: 代理商ID
            operator: 审核人员
            comment: 审核意见
            
        Returns:
            审核结果
        """
        try:
            agent = Agent.objects.get(agent_id=agent_id)
            
            if not agent.is_pending():
                return {
                    'success': False,
                    'error_code': 'INVALID_STATUS',
                    'error_message': '代理商状态异常'
                }
            
            with transaction.atomic():
                # 审核拒绝
                if not agent.reject(operator, comment):
                    return {
                        'success': False,
                        'error_code': 'REJECT_FAILED',
                        'error_message': '审核拒绝失败'
                    }
                
                self.logger.info(f"代理商审核拒绝: {agent.agent_name} ({agent.agent_code})")
                
                return {
                    'success': True,
                    'data': {
                        'agent_id': str(agent.agent_id),
                        'agent_name': agent.agent_name,
                        'status': agent.status,
                        'auditor': operator.username,
                        'audit_time': agent.audit_time.isoformat()
                    }
                }
                
        except Agent.DoesNotExist:
            return {
                'success': False,
                'error_code': 'AGENT_NOT_FOUND',
                'error_message': '代理商不存在'
            }
        except Exception as e:
            self.logger.error(f"审核拒绝代理商失败: {e}")
            return {
                'success': False,
                'error_code': 'SYSTEM_ERROR',
                'error_message': '系统错误，请稍后重试'
            }
    
    def suspend_agent(self, agent_id: str, operator, comment: str = '') -> Dict[str, Any]:
        """
        暂停代理商
        
        Args:
            agent_id: 代理商ID
            operator: 操作人员
            comment: 暂停原因
            
        Returns:
            暂停结果
        """
        try:
            agent = Agent.objects.get(agent_id=agent_id)
            
            if not agent.is_active():
                return {
                    'success': False,
                    'error_code': 'INVALID_STATUS',
                    'error_message': '代理商状态异常'
                }
            
            with transaction.atomic():
                # 暂停代理商
                if not agent.suspend(operator, comment):
                    return {
                        'success': False,
                        'error_code': 'SUSPEND_FAILED',
                        'error_message': '暂停代理商失败'
                    }
                
                self.logger.info(f"代理商暂停: {agent.agent_name} ({agent.agent_code})")
                
                return {
                    'success': True,
                    'data': {
                        'agent_id': str(agent.agent_id),
                        'agent_name': agent.agent_name,
                        'status': agent.status,
                        'auditor': operator.username,
                        'audit_time': agent.audit_time.isoformat()
                    }
                }
                
        except Agent.DoesNotExist:
            return {
                'success': False,
                'error_code': 'AGENT_NOT_FOUND',
                'error_message': '代理商不存在'
            }
        except Exception as e:
            self.logger.error(f"暂停代理商失败: {e}")
            return {
                'success': False,
                'error_code': 'SYSTEM_ERROR',
                'error_message': '系统错误，请稍后重试'
            }
    
    def disable_agent(self, agent_id: str, operator, comment: str = '') -> Dict[str, Any]:
        """
        禁用代理商
        
        Args:
            agent_id: 代理商ID
            operator: 操作人员
            comment: 禁用原因
            
        Returns:
            禁用结果
        """
        try:
            agent = Agent.objects.get(agent_id=agent_id)
            
            if not agent.is_active():
                return {
                    'success': False,
                    'error_code': 'INVALID_STATUS',
                    'error_message': '代理商状态异常'
                }
            
            with transaction.atomic():
                # 禁用代理商
                if not agent.disable(operator, comment):
                    return {
                        'success': False,
                        'error_code': 'DISABLE_FAILED',
                        'error_message': '禁用代理商失败'
                    }
                
                self.logger.info(f"代理商禁用: {agent.agent_name} ({agent.agent_code})")
                
                return {
                    'success': True,
                    'data': {
                        'agent_id': str(agent.agent_id),
                        'agent_name': agent.agent_name,
                        'status': agent.status,
                        'auditor': operator.username,
                        'audit_time': agent.audit_time.isoformat()
                    }
                }
                
        except Agent.DoesNotExist:
            return {
                'success': False,
                'error_code': 'AGENT_NOT_FOUND',
                'error_message': '代理商不存在'
            }
        except Exception as e:
            self.logger.error(f"禁用代理商失败: {e}")
            return {
                'success': False,
                'error_code': 'SYSTEM_ERROR',
                'error_message': '系统错误，请稍后重试'
            }
    
    def get_agent_list(self, filters: Dict[str, Any] = None, page: int = 1, page_size: int = 20) -> Dict[str, Any]:
        """
        获取代理商列表
        
        Args:
            filters: 筛选条件
            page: 页码
            page_size: 每页数量
            
        Returns:
            代理商列表
        """
        try:
            queryset = Agent.objects.select_related('user', 'agent_level', 'parent_agent')
            
            # 应用筛选条件
            if filters:
                if 'status' in filters:
                    queryset = queryset.filter(status=filters['status'])
                if 'agent_type' in filters:
                    queryset = queryset.filter(agent_type=filters['agent_type'])
                if 'agent_level' in filters:
                    queryset = queryset.filter(agent_level_id=filters['agent_level'])
                if 'parent_agent' in filters:
                    queryset = queryset.filter(parent_agent_id=filters['parent_agent'])
                if 'search' in filters:
                    search_term = filters['search']
                    queryset = queryset.filter(
                        models.Q(agent_name__icontains=search_term) |
                        models.Q(agent_code__icontains=search_term) |
                        models.Q(invite_code__icontains=search_term) |
                        models.Q(contact_person__icontains=search_term)
                    )
            
            # 分页
            total_count = queryset.count()
            start_index = (page - 1) * page_size
            end_index = start_index + page_size
            agents = queryset.order_by('-create_time')[start_index:end_index]
            
            # 构建返回数据
            agent_list = []
            for agent in agents:
                agent_list.append({
                    'agent_id': str(agent.agent_id),
                    'agent_name': agent.agent_name,
                    'agent_code': agent.agent_code,
                    'agent_type': agent.agent_type,
                    'status': agent.status,
                    'invite_code': agent.invite_code,
                    'level_info': {
                        'level_id': str(agent.agent_level.level_id) if agent.agent_level else None,
                        'level_name': agent.agent_level.name if agent.agent_level else None,
                        'level_type': agent.agent_level.level_type if agent.agent_level else None
                    },
                    'parent_info': {
                        'parent_id': str(agent.parent_agent.agent_id) if agent.parent_agent else None,
                        'parent_name': agent.parent_agent.agent_name if agent.parent_agent else None
                    },
                    'statistics': {
                        'total_deposit': float(agent.total_deposit),
                        'total_withdraw': float(agent.total_withdraw),
                        'total_bet': float(agent.total_bet),
                        'total_win': float(agent.total_win),
                        'total_commission': float(agent.total_commission),
                        'team_count': agent.team_count
                    },
                    'create_time': agent.create_time.isoformat(),
                    'update_time': agent.update_time.isoformat()
                })
            
            return {
                'success': True,
                'data': {
                    'agents': agent_list,
                    'total_count': total_count,
                    'page': page,
                    'page_size': page_size,
                    'total_pages': (total_count + page_size - 1) // page_size
                }
            }
            
        except Exception as e:
            self.logger.error(f"获取代理商列表失败: {e}")
            return {
                'success': False,
                'error_code': 'SYSTEM_ERROR',
                'error_message': '系统错误，请稍后重试'
            }
    
    def get_agent_statistics(self, agent_id: str = None) -> Dict[str, Any]:
        """
        获取代理商统计信息
        
        Args:
            agent_id: 代理商ID，如果为None则获取全局统计
            
        Returns:
            统计信息
        """
        try:
            if agent_id:
                # 获取单个代理商统计
                agent = Agent.objects.get(agent_id=agent_id)
                
                # 获取团队代理商
                team_agents = agent.get_all_team_agents()
                
                # 获取下级代理商统计
                child_stats = {
                    'total_count': len(team_agents),
                    'total_deposit': sum(ag.total_deposit for ag in team_agents),
                    'total_bet': sum(ag.total_bet for ag in team_agents),
                    'total_win': sum(ag.total_win for ag in team_agents),
                    'total_commission': sum(ag.total_commission for ag in team_agents)
                }
                
                return {
                    'success': True,
                    'data': {
                        'agent': {
                            'agent_id': str(agent.agent_id),
                            'agent_name': agent.agent_name,
                            'agent_code': agent.agent_code
                        },
                        'self_statistics': {
                            'total_deposit': float(agent.total_deposit),
                            'total_withdraw': float(agent.total_withdraw),
                            'total_bet': float(agent.total_bet),
                            'total_win': float(agent.total_win),
                            'total_commission': float(agent.total_commission),
                            'team_count': agent.team_count,
                            'team_total_deposit': float(agent.team_total_deposit),
                            'team_total_bet': float(agent.team_total_bet),
                            'team_total_win': float(agent.team_total_win)
                        },
                        'child_statistics': {
                            'total_count': child_stats['total_count'],
                            'total_deposit': float(child_stats['total_deposit']),
                            'total_bet': float(child_stats['total_bet']),
                            'total_win': float(child_stats['total_win']),
                            'total_commission': float(child_stats['total_commission'])
                        }
                    }
                }
            else:
                # 获取全局统计
                total_agents = Agent.objects.filter(status='active').count()
                total_deposit = Agent.objects.filter(status='active').aggregate(
                    total=models.Sum('total_deposit')
                )['total'] or Decimal('0.00')
                
                total_bet = Agent.objects.filter(status='active').aggregate(
                    total=models.Sum('total_bet')
                )['total'] or Decimal('0.00')
                
                total_win = Agent.objects.filter(status='active').aggregate(
                    total=models.Sum('total_win')
                )['total'] or Decimal('0.00')
                
                total_commission = Agent.objects.filter(status='active').aggregate(
                    total=models.Sum('total_commission')
                )['total'] or Decimal('0.00')
                
                return {
                    'success': True,
                    'data': {
                        'total_agents': total_agents,
                        'total_deposit': float(total_deposit),
                        'total_bet': float(total_bet),
                        'total_win': float(total_win),
                        'total_commission': float(total_commission)
                    }
                }
                
        except Agent.DoesNotExist:
            return {
                'success': False,
                'error_code': 'AGENT_NOT_FOUND',
                'error_message': '代理商不存在'
            }
        except Exception as e:
            self.logger.error(f"获取代理商统计信息失败: {e}")
            return {
                'success': False,
                'error_code': 'SYSTEM_ERROR',
                'error_message': '系统错误，请稍后重试'
            }
