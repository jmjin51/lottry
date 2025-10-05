"""
代理商等级管理
"""
import uuid
from decimal import Decimal
from django.db import models, transaction
from django.utils import timezone
from django.core.exceptions import ValidationError
from typing import Dict, Any, Optional, List, Tuple
import logging
from datetime import timedelta

from .models import AgentLevel, Agent, Commission, AgentDepositRecord
from .validators import AgentLevelValidator

logger = logging.getLogger('lottery_django.agents')


class LevelRule:
    """等级规则类"""
    
    def __init__(self, level: AgentLevel):
        self.level = level
        self.logger = logger
    
    def check_upgrade_conditions(self, agent: Agent) -> Dict[str, Any]:
        """
        检查升级条件
        
        Args:
            agent: 代理商对象
            
        Returns:
            检查结果
        """
        try:
            conditions = {
                'min_deposit': {
                    'required': self.level.min_deposit,
                    'current': agent.total_deposit,
                    'met': agent.total_deposit >= self.level.min_deposit
                },
                'min_team_deposit': {
                    'required': self.level.min_team_deposit,
                    'current': agent.team_total_deposit,
                    'met': agent.team_total_deposit >= self.level.min_team_deposit
                },
                'min_team_count': {
                    'required': self.level.min_team_count,
                    'current': agent.team_count,
                    'met': agent.team_count >= self.level.min_team_count
                },
                'min_monthly_deposit': {
                    'required': self.level.min_monthly_deposit,
                    'current': self._get_monthly_deposit(agent),
                    'met': self._get_monthly_deposit(agent) >= self.level.min_monthly_deposit
                }
            }
            
            all_met = all(condition['met'] for condition in conditions.values())
            
            return {
                'success': True,
                'can_upgrade': all_met,
                'conditions': conditions,
                'level': {
                    'id': str(self.level.level_id),
                    'name': self.level.name,
                    'level_type': self.level.level_type,
                    'level_order': self.level.level_order
                }
            }
            
        except Exception as e:
            self.logger.error(f"检查升级条件失败: {e}")
            return {
                'success': False,
                'error_code': 'SYSTEM_ERROR',
                'error_message': '系统错误，请稍后重试'
            }
    
    def _get_monthly_deposit(self, agent: Agent) -> Decimal:
        """获取月充值金额"""
        try:
            one_month_ago = timezone.now() - timedelta(days=30)
            monthly_deposit = AgentDepositRecord.objects.filter(
                agent=agent,
                create_time__gte=one_month_ago,
                status='success'
            ).aggregate(total=models.Sum('amount'))['total'] or Decimal('0.00')
            
            return monthly_deposit
        except Exception:
            return Decimal('0.00')
    
    def calculate_benefits(self, agent: Agent) -> Dict[str, Any]:
        """
        计算等级权益
        
        Args:
            agent: 代理商对象
            
        Returns:
            权益计算结果
        """
        try:
            benefits = {
                'commission_rates': {
                    'deposit_rate': self.level.deposit_commission_rate,
                    'bet_rate': self.level.bet_commission_rate,
                    'win_rate': self.level.win_commission_rate
                },
                'withdraw_limits': {
                    'max_amount': self.level.max_withdraw_amount,
                    'fee_rate': self.level.withdraw_fee_rate,
                    'daily_limit': self.level.daily_withdraw_limit
                },
                'custom_benefits': self.level.benefits,
                'level_privileges': self._get_level_privileges()
            }
            
            return {
                'success': True,
                'benefits': benefits,
                'level': {
                    'id': str(self.level.level_id),
                    'name': self.level.name,
                    'level_type': self.level.level_type
                }
            }
            
        except Exception as e:
            self.logger.error(f"计算等级权益失败: {e}")
            return {
                'success': False,
                'error_code': 'SYSTEM_ERROR',
                'error_message': '系统错误，请稍后重试'
            }
    
    def _get_level_privileges(self) -> Dict[str, Any]:
        """获取等级特权"""
        privileges = {
            'daily_bonus': self.level.benefits.get('daily_bonus', 0),
            'monthly_bonus': self.level.benefits.get('monthly_bonus', 0),
            'special_rate': self.level.benefits.get('special_rate', 0),
            'priority_support': self.level.benefits.get('priority_support', False),
            'exclusive_events': self.level.benefits.get('exclusive_events', False),
            'custom_features': self.level.benefits.get('custom_features', [])
        }
        
        return privileges


class LevelUpgradeService:
    """等级升级服务"""
    
    def __init__(self):
        self.logger = logger
    
    def check_upgrade_eligibility(self, agent: Agent) -> Dict[str, Any]:
        """
        检查升级资格
        
        Args:
            agent: 代理商对象
            
        Returns:
            升级资格检查结果
        """
        try:
            if not agent.is_active():
                return {
                    'success': False,
                    'error_code': 'AGENT_NOT_ACTIVE',
                    'error_message': '代理商状态异常'
                }
            
            # 获取所有可升级的等级
            available_levels = AgentLevel.objects.filter(
                level_order__gt=agent.agent_level.level_order if agent.agent_level else 0,
                status='active'
            ).order_by('level_order')
            
            upgrade_options = []
            for level in available_levels:
                rule = LevelRule(level)
                check_result = rule.check_upgrade_conditions(agent)
                
                if check_result['success']:
                    upgrade_options.append({
                        'level': check_result['level'],
                        'can_upgrade': check_result['can_upgrade'],
                        'conditions': check_result['conditions']
                    })
            
            return {
                'success': True,
                'current_level': {
                    'id': str(agent.agent_level.level_id) if agent.agent_level else None,
                    'name': agent.agent_level.name if agent.agent_level else '无等级',
                    'level_type': agent.agent_level.level_type if agent.agent_level else None,
                    'level_order': agent.agent_level.level_order if agent.agent_level else 0
                },
                'upgrade_options': upgrade_options
            }
            
        except Exception as e:
            self.logger.error(f"检查升级资格失败: {e}")
            return {
                'success': False,
                'error_code': 'SYSTEM_ERROR',
                'error_message': '系统错误，请稍后重试'
            }
    
    def upgrade_agent_level(self, agent: Agent, target_level: AgentLevel, 
                           operator=None, reason: str = '') -> Dict[str, Any]:
        """
        升级代理商等级
        
        Args:
            agent: 代理商对象
            target_level: 目标等级
            operator: 操作人员
            reason: 升级原因
            
        Returns:
            升级结果
        """
        try:
            if not agent.is_active():
                return {
                    'success': False,
                    'error_code': 'AGENT_NOT_ACTIVE',
                    'error_message': '代理商状态异常'
                }
            
            if not target_level.is_active():
                return {
                    'success': False,
                    'error_code': 'LEVEL_NOT_ACTIVE',
                    'error_message': '目标等级未启用'
                }
            
            # 检查升级条件
            rule = LevelRule(target_level)
            check_result = rule.check_upgrade_conditions(agent)
            
            if not check_result['success']:
                return check_result
            
            if not check_result['can_upgrade']:
                return {
                    'success': False,
                    'error_code': 'UPGRADE_CONDITIONS_NOT_MET',
                    'error_message': '升级条件不满足',
                    'conditions': check_result['conditions']
                }
            
            with transaction.atomic():
                # 记录原等级
                old_level = agent.agent_level
                
                # 更新代理商等级
                agent.agent_level = target_level
                agent.save(update_fields=['agent_level'])
                
                # 记录升级日志
                self._log_level_upgrade(agent, old_level, target_level, operator, reason)
                
                # 发放升级奖励
                upgrade_reward = self._calculate_upgrade_reward(old_level, target_level)
                if upgrade_reward > 0:
                    self._give_upgrade_reward(agent, upgrade_reward, target_level)
                
                self.logger.info(f"代理商等级升级成功: {agent.agent_name} -> {target_level.name}")
                
                return {
                    'success': True,
                    'data': {
                        'agent': agent.agent_name,
                        'old_level': old_level.name if old_level else '无等级',
                        'new_level': target_level.name,
                        'upgrade_reward': float(upgrade_reward),
                        'upgrade_time': timezone.now().isoformat()
                    }
                }
                
        except Exception as e:
            self.logger.error(f"升级代理商等级失败: {e}")
            return {
                'success': False,
                'error_code': 'SYSTEM_ERROR',
                'error_message': '系统错误，请稍后重试'
            }
    
    def _log_level_upgrade(self, agent: Agent, old_level: AgentLevel, 
                          new_level: AgentLevel, operator, reason: str):
        """记录等级升级日志"""
        try:
            # 这里可以创建升级日志记录
            # 暂时使用日志记录
            self.logger.info(f"等级升级日志: {agent.agent_name} 从 {old_level.name if old_level else '无等级'} 升级到 {new_level.name}, 操作人: {operator.username if operator else '系统'}, 原因: {reason}")
        except Exception as e:
            self.logger.error(f"记录等级升级日志失败: {e}")
    
    def _calculate_upgrade_reward(self, old_level: AgentLevel, new_level: AgentLevel) -> Decimal:
        """计算升级奖励"""
        try:
            if not old_level:
                return Decimal('0.00')
            
            # 根据等级差异计算奖励
            level_diff = new_level.level_order - old_level.level_order
            base_reward = Decimal('100.00')  # 基础奖励
            
            return base_reward * level_diff
        except Exception:
            return Decimal('0.00')
    
    def _give_upgrade_reward(self, agent: Agent, reward: Decimal, level: AgentLevel):
        """发放升级奖励"""
        try:
            from apps.payments.balance_service import BalanceService
            balance_service = BalanceService()
            
            result = balance_service.add_balance(
                user=agent.user,
                amount=reward,
                balance_type='available',
                flow_type='bonus',
                related_id=str(level.level_id),
                related_type='level_upgrade',
                remark=f'等级升级奖励: {level.name}'
            )
            
            if result['success']:
                self.logger.info(f"升级奖励发放成功: {agent.agent_name}, 金额: {reward}")
            else:
                self.logger.error(f"升级奖励发放失败: {result['error_message']}")
                
        except Exception as e:
            self.logger.error(f"发放升级奖励失败: {e}")


class LevelBenefitService:
    """等级权益服务"""
    
    def __init__(self):
        self.logger = logger
    
    def get_agent_benefits(self, agent: Agent) -> Dict[str, Any]:
        """
        获取代理商权益
        
        Args:
            agent: 代理商对象
            
        Returns:
            权益信息
        """
        try:
            if not agent.agent_level:
                return {
                    'success': False,
                    'error_code': 'NO_LEVEL',
                    'error_message': '代理商未设置等级'
                }
            
            rule = LevelRule(agent.agent_level)
            benefits_result = rule.calculate_benefits(agent)
            
            if not benefits_result['success']:
                return benefits_result
            
            # 添加动态权益计算
            dynamic_benefits = self._calculate_dynamic_benefits(agent)
            
            return {
                'success': True,
                'data': {
                    'agent': {
                        'id': agent.agent_id,
                        'name': agent.agent_name,
                        'level': benefits_result['level']
                    },
                    'benefits': benefits_result['benefits'],
                    'dynamic_benefits': dynamic_benefits
                }
            }
            
        except Exception as e:
            self.logger.error(f"获取代理商权益失败: {e}")
            return {
                'success': False,
                'error_code': 'SYSTEM_ERROR',
                'error_message': '系统错误，请稍后重试'
            }
    
    def _calculate_dynamic_benefits(self, agent: Agent) -> Dict[str, Any]:
        """计算动态权益"""
        try:
            dynamic_benefits = {
                'team_bonus': self._calculate_team_bonus(agent),
                'performance_bonus': self._calculate_performance_bonus(agent),
                'loyalty_bonus': self._calculate_loyalty_bonus(agent),
                'special_privileges': self._get_special_privileges(agent)
            }
            
            return dynamic_benefits
        except Exception as e:
            self.logger.error(f"计算动态权益失败: {e}")
            return {}
    
    def _calculate_team_bonus(self, agent: Agent) -> Dict[str, Any]:
        """计算团队奖金"""
        try:
            team_bonus = {
                'team_size_bonus': Decimal('0.00'),
                'team_performance_bonus': Decimal('0.00'),
                'team_growth_bonus': Decimal('0.00')
            }
            
            # 团队规模奖金
            if agent.team_count >= 50:
                team_bonus['team_size_bonus'] = Decimal('500.00')
            elif agent.team_count >= 20:
                team_bonus['team_size_bonus'] = Decimal('200.00')
            elif agent.team_count >= 10:
                team_bonus['team_size_bonus'] = Decimal('100.00')
            
            # 团队业绩奖金
            if agent.team_total_deposit >= Decimal('100000.00'):
                team_bonus['team_performance_bonus'] = Decimal('1000.00')
            elif agent.team_total_deposit >= Decimal('50000.00'):
                team_bonus['team_performance_bonus'] = Decimal('500.00')
            elif agent.team_total_deposit >= Decimal('20000.00'):
                team_bonus['team_performance_bonus'] = Decimal('200.00')
            
            return team_bonus
        except Exception:
            return {'team_size_bonus': Decimal('0.00'), 'team_performance_bonus': Decimal('0.00'), 'team_growth_bonus': Decimal('0.00')}
    
    def _calculate_performance_bonus(self, agent: Agent) -> Dict[str, Any]:
        """计算业绩奖金"""
        try:
            performance_bonus = {
                'deposit_bonus': Decimal('0.00'),
                'bet_bonus': Decimal('0.00'),
                'win_bonus': Decimal('0.00')
            }
            
            # 充值业绩奖金
            if agent.total_deposit >= Decimal('50000.00'):
                performance_bonus['deposit_bonus'] = Decimal('2000.00')
            elif agent.total_deposit >= Decimal('20000.00'):
                performance_bonus['deposit_bonus'] = Decimal('1000.00')
            elif agent.total_deposit >= Decimal('10000.00'):
                performance_bonus['deposit_bonus'] = Decimal('500.00')
            
            # 投注业绩奖金
            if agent.total_bet >= Decimal('200000.00'):
                performance_bonus['bet_bonus'] = Decimal('1000.00')
            elif agent.total_bet >= Decimal('100000.00'):
                performance_bonus['bet_bonus'] = Decimal('500.00')
            elif agent.total_bet >= Decimal('50000.00'):
                performance_bonus['bet_bonus'] = Decimal('200.00')
            
            return performance_bonus
        except Exception:
            return {'deposit_bonus': Decimal('0.00'), 'bet_bonus': Decimal('0.00'), 'win_bonus': Decimal('0.00')}
    
    def _calculate_loyalty_bonus(self, agent: Agent) -> Dict[str, Any]:
        """计算忠诚度奖金"""
        try:
            loyalty_bonus = {
                'loyalty_amount': Decimal('0.00'),
                'loyalty_rate': Decimal('0.0000')
            }
            
            # 根据注册时间计算忠诚度
            days_since_join = (timezone.now() - agent.create_time).days
            
            if days_since_join >= 365:  # 1年以上
                loyalty_bonus['loyalty_rate'] = Decimal('0.0050')
                loyalty_bonus['loyalty_amount'] = agent.total_deposit * loyalty_bonus['loyalty_rate']
            elif days_since_join >= 180:  # 半年以上
                loyalty_bonus['loyalty_rate'] = Decimal('0.0030')
                loyalty_bonus['loyalty_amount'] = agent.total_deposit * loyalty_bonus['loyalty_rate']
            elif days_since_join >= 90:  # 3个月以上
                loyalty_bonus['loyalty_rate'] = Decimal('0.0020')
                loyalty_bonus['loyalty_amount'] = agent.total_deposit * loyalty_bonus['loyalty_rate']
            
            return loyalty_bonus
        except Exception:
            return {'loyalty_amount': Decimal('0.00'), 'loyalty_rate': Decimal('0.0000')}
    
    def _get_special_privileges(self, agent: Agent) -> Dict[str, Any]:
        """获取特殊特权"""
        try:
            privileges = {
                'priority_support': False,
                'exclusive_events': False,
                'custom_features': [],
                'vip_status': False
            }
            
            if agent.agent_level and agent.agent_level.level_type in ['platinum', 'diamond', 'crown']:
                privileges['priority_support'] = True
                privileges['exclusive_events'] = True
                privileges['vip_status'] = True
                privileges['custom_features'] = ['专属客服', '优先处理', '专属活动']
            
            return privileges
        except Exception:
            return {'priority_support': False, 'exclusive_events': False, 'custom_features': [], 'vip_status': False}


class LevelAdjustmentService:
    """等级调整服务"""
    
    def __init__(self):
        self.logger = logger
    
    def adjust_agent_level(self, agent: Agent, target_level: AgentLevel, 
                          operator, reason: str = '', adjustment_type: str = 'manual') -> Dict[str, Any]:
        """
        调整代理商等级
        
        Args:
            agent: 代理商对象
            target_level: 目标等级
            operator: 操作人员
            reason: 调整原因
            adjustment_type: 调整类型 (manual, automatic, system)
            
        Returns:
            调整结果
        """
        try:
            if not agent.is_active():
                return {
                    'success': False,
                    'error_code': 'AGENT_NOT_ACTIVE',
                    'error_message': '代理商状态异常'
                }
            
            if not target_level.is_active():
                return {
                    'success': False,
                    'error_code': 'LEVEL_NOT_ACTIVE',
                    'error_message': '目标等级未启用'
                }
            
            with transaction.atomic():
                # 记录原等级
                old_level = agent.agent_level
                
                # 更新代理商等级
                agent.agent_level = target_level
                agent.save(update_fields=['agent_level'])
                
                # 记录调整日志
                self._log_level_adjustment(agent, old_level, target_level, operator, reason, adjustment_type)
                
                # 处理等级调整影响
                self._handle_level_adjustment_impact(agent, old_level, target_level)
                
                self.logger.info(f"代理商等级调整成功: {agent.agent_name} -> {target_level.name}")
                
                return {
                    'success': True,
                    'data': {
                        'agent': agent.agent_name,
                        'old_level': old_level.name if old_level else '无等级',
                        'new_level': target_level.name,
                        'adjustment_type': adjustment_type,
                        'adjustment_time': timezone.now().isoformat(),
                        'reason': reason
                    }
                }
                
        except Exception as e:
            self.logger.error(f"调整代理商等级失败: {e}")
            return {
                'success': False,
                'error_code': 'SYSTEM_ERROR',
                'error_message': '系统错误，请稍后重试'
            }
    
    def _log_level_adjustment(self, agent: Agent, old_level: AgentLevel, 
                            new_level: AgentLevel, operator, reason: str, adjustment_type: str):
        """记录等级调整日志"""
        try:
            self.logger.info(f"等级调整日志: {agent.agent_name} 从 {old_level.name if old_level else '无等级'} 调整到 {new_level.name}, 操作人: {operator.username if operator else '系统'}, 原因: {reason}, 类型: {adjustment_type}")
        except Exception as e:
            self.logger.error(f"记录等级调整日志失败: {e}")
    
    def _handle_level_adjustment_impact(self, agent: Agent, old_level: AgentLevel, new_level: AgentLevel):
        """处理等级调整影响"""
        try:
            # 更新代理商配置
            if new_level:
                agent.commission_rate = new_level.deposit_commission_rate
                agent.max_withdraw_amount = new_level.max_withdraw_amount
                agent.daily_withdraw_limit = new_level.daily_withdraw_limit
                agent.save(update_fields=['commission_rate', 'max_withdraw_amount', 'daily_withdraw_limit'])
            
            # 处理佣金比例变化
            if old_level and new_level:
                self._handle_commission_rate_change(agent, old_level, new_level)
            
        except Exception as e:
            self.logger.error(f"处理等级调整影响失败: {e}")
    
    def _handle_commission_rate_change(self, agent: Agent, old_level: AgentLevel, new_level: AgentLevel):
        """处理佣金比例变化"""
        try:
            # 如果新等级的佣金比例更高，可以给予一次性奖励
            if new_level.deposit_commission_rate > old_level.deposit_commission_rate:
                rate_increase = new_level.deposit_commission_rate - old_level.deposit_commission_rate
                bonus_amount = agent.total_deposit * rate_increase * Decimal('0.1')  # 10%的额外奖励
                
                if bonus_amount > 0:
                    from apps.payments.balance_service import BalanceService
                    balance_service = BalanceService()
                    
                    result = balance_service.add_balance(
                        user=agent.user,
                        amount=bonus_amount,
                        balance_type='available',
                        flow_type='bonus',
                        related_id=str(new_level.level_id),
                        related_type='level_adjustment',
                        remark=f'等级调整奖励: {new_level.name}'
                    )
                    
                    if result['success']:
                        self.logger.info(f"等级调整奖励发放成功: {agent.agent_name}, 金额: {bonus_amount}")
                        
        except Exception as e:
            self.logger.error(f"处理佣金比例变化失败: {e}")


class LevelStatisticsService:
    """等级统计服务"""
    
    def __init__(self):
        self.logger = logger
    
    def get_level_statistics(self) -> Dict[str, Any]:
        """
        获取等级统计信息
        
        Returns:
            统计信息
        """
        try:
            # 等级分布统计
            level_distribution = self._get_level_distribution()
            
            # 等级升级统计
            upgrade_statistics = self._get_upgrade_statistics()
            
            # 等级权益统计
            benefit_statistics = self._get_benefit_statistics()
            
            return {
                'success': True,
                'data': {
                    'level_distribution': level_distribution,
                    'upgrade_statistics': upgrade_statistics,
                    'benefit_statistics': benefit_statistics,
                    'statistics_time': timezone.now().isoformat()
                }
            }
            
        except Exception as e:
            self.logger.error(f"获取等级统计信息失败: {e}")
            return {
                'success': False,
                'error_code': 'SYSTEM_ERROR',
                'error_message': '系统错误，请稍后重试'
            }
    
    def _get_level_distribution(self) -> Dict[str, Any]:
        """获取等级分布统计"""
        try:
            levels = AgentLevel.objects.filter(status='active').order_by('level_order')
            distribution = []
            
            for level in levels:
                agent_count = Agent.objects.filter(agent_level=level, status='active').count()
                distribution.append({
                    'level_id': str(level.level_id),
                    'level_name': level.name,
                    'level_type': level.level_type,
                    'level_order': level.level_order,
                    'agent_count': agent_count,
                    'percentage': 0  # 将在后面计算
                })
            
            total_agents = sum(item['agent_count'] for item in distribution)
            for item in distribution:
                if total_agents > 0:
                    item['percentage'] = round((item['agent_count'] / total_agents) * 100, 2)
            
            return {
                'total_levels': len(distribution),
                'total_agents': total_agents,
                'distribution': distribution
            }
        except Exception:
            return {'total_levels': 0, 'total_agents': 0, 'distribution': []}
    
    def _get_upgrade_statistics(self) -> Dict[str, Any]:
        """获取升级统计"""
        try:
            # 这里可以添加升级统计逻辑
            # 暂时返回基础统计
            return {
                'total_upgrades': 0,
                'monthly_upgrades': 0,
                'upgrade_trend': []
            }
        except Exception:
            return {'total_upgrades': 0, 'monthly_upgrades': 0, 'upgrade_trend': []}
    
    def _get_benefit_statistics(self) -> Dict[str, Any]:
        """获取权益统计"""
        try:
            # 这里可以添加权益统计逻辑
            # 暂时返回基础统计
            return {
                'total_benefits_given': Decimal('0.00'),
                'monthly_benefits': Decimal('0.00'),
                'benefit_distribution': []
            }
        except Exception:
            return {'total_benefits_given': Decimal('0.00'), 'monthly_benefits': Decimal('0.00'), 'benefit_distribution': []}
    
    def get_agent_level_progress(self, agent: Agent) -> Dict[str, Any]:
        """
        获取代理商等级进度
        
        Args:
            agent: 代理商对象
            
        Returns:
            等级进度信息
        """
        try:
            if not agent.agent_level:
                return {
                    'success': False,
                    'error_code': 'NO_LEVEL',
                    'error_message': '代理商未设置等级'
                }
            
            # 获取下一等级
            next_level = AgentLevel.objects.filter(
                level_order__gt=agent.agent_level.level_order,
                status='active'
            ).order_by('level_order').first()
            
            if not next_level:
                return {
                    'success': True,
                    'data': {
                        'current_level': {
                            'id': str(agent.agent_level.level_id),
                            'name': agent.agent_level.name,
                            'level_type': agent.agent_level.level_type,
                            'level_order': agent.agent_level.level_order
                        },
                        'next_level': None,
                        'progress': 100,
                        'is_max_level': True
                    }
                }
            
            # 检查升级条件
            rule = LevelRule(next_level)
            check_result = rule.check_upgrade_conditions(agent)
            
            if not check_result['success']:
                return check_result
            
            # 计算进度
            progress = self._calculate_progress(agent, next_level, check_result['conditions'])
            
            return {
                'success': True,
                'data': {
                    'current_level': {
                        'id': str(agent.agent_level.level_id),
                        'name': agent.agent_level.name,
                        'level_type': agent.agent_level.level_type,
                        'level_order': agent.agent_level.level_order
                    },
                    'next_level': {
                        'id': str(next_level.level_id),
                        'name': next_level.name,
                        'level_type': next_level.level_type,
                        'level_order': next_level.level_order
                    },
                    'progress': progress,
                    'conditions': check_result['conditions'],
                    'is_max_level': False
                }
            }
            
        except Exception as e:
            self.logger.error(f"获取代理商等级进度失败: {e}")
            return {
                'success': False,
                'error_code': 'SYSTEM_ERROR',
                'error_message': '系统错误，请稍后重试'
            }
    
    def _calculate_progress(self, agent: Agent, next_level: AgentLevel, conditions: Dict[str, Any]) -> int:
        """计算升级进度"""
        try:
            progress_scores = []
            
            # 充值进度
            if conditions['min_deposit']['required'] > 0:
                deposit_progress = min(100, (conditions['min_deposit']['current'] / conditions['min_deposit']['required']) * 100)
                progress_scores.append(deposit_progress)
            
            # 团队充值进度
            if conditions['min_team_deposit']['required'] > 0:
                team_deposit_progress = min(100, (conditions['min_team_deposit']['current'] / conditions['min_team_deposit']['required']) * 100)
                progress_scores.append(team_deposit_progress)
            
            # 团队人数进度
            if conditions['min_team_count']['required'] > 0:
                team_count_progress = min(100, (conditions['min_team_count']['current'] / conditions['min_team_count']['required']) * 100)
                progress_scores.append(team_count_progress)
            
            # 月充值进度
            if conditions['min_monthly_deposit']['required'] > 0:
                monthly_deposit_progress = min(100, (conditions['min_monthly_deposit']['current'] / conditions['min_monthly_deposit']['required']) * 100)
                progress_scores.append(monthly_deposit_progress)
            
            if progress_scores:
                return round(sum(progress_scores) / len(progress_scores), 2)
            else:
                return 0
                
        except Exception:
            return 0
