"""
佣金计算器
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

from .models import Agent, AgentLevel, Commission, Invitation
from .validators import CommissionValidator, validate_commission_data

logger = logging.getLogger('lottery_django.agents')


class CommissionType(Enum):
    """佣金类型枚举"""
    DEPOSIT = 'deposit'  # 充值佣金
    BET = 'bet'  # 投注佣金
    WIN = 'win'  # 中奖佣金
    TEAM_DEPOSIT = 'team_deposit'  # 团队充值佣金
    TEAM_BET = 'team_bet'  # 团队投注佣金
    TEAM_WIN = 'team_win'  # 团队中奖佣金
    INVITATION = 'invitation'  # 邀请佣金
    LEVEL_UPGRADE = 'level_upgrade'  # 等级升级佣金
    SPECIAL = 'special'  # 特殊佣金
    FOLLOW_COMMISSION = 'follow_commission'  # 跟单佣金
    GROUP_BUYING_COMMISSION = 'group_buying_commission'  # 合买佣金
    PLATFORM_COMMISSION = 'platform_commission'  # 平台佣金


class CommissionRule:
    """佣金规则类"""
    
    def __init__(self, agent: Agent):
        self.agent = agent
        self.logger = logger
    
    def get_commission_rate(self, commission_type: CommissionType) -> Decimal:
        """
        获取佣金比例
        
        Args:
            commission_type: 佣金类型
            
        Returns:
            佣金比例
        """
        try:
            if not self.agent.agent_level:
                return Decimal('0.0000')
            
            level = self.agent.agent_level
            
            if commission_type == CommissionType.DEPOSIT:
                return level.deposit_commission_rate
            elif commission_type == CommissionType.BET:
                return level.bet_commission_rate
            elif commission_type == CommissionType.WIN:
                return level.win_commission_rate
            elif commission_type == CommissionType.TEAM_DEPOSIT:
                return level.deposit_commission_rate * Decimal('0.5')  # 团队佣金为个人佣金的50%
            elif commission_type == CommissionType.TEAM_BET:
                return level.bet_commission_rate * Decimal('0.5')
            elif commission_type == CommissionType.TEAM_WIN:
                return level.win_commission_rate * Decimal('0.5')
            elif commission_type == CommissionType.INVITATION:
                return Decimal('0.0200')  # 邀请佣金2%
            elif commission_type == CommissionType.LEVEL_UPGRADE:
                return Decimal('0.0100')  # 等级升级佣金1%
            elif commission_type == CommissionType.SPECIAL:
                return Decimal('0.0050')  # 特殊佣金0.5%
            elif commission_type == CommissionType.FOLLOW_COMMISSION:
                # 跟单佣金：发起者可设置1%-10%，这里返回默认值，实际值从跟单记录获取
                return Decimal('0.0500')  # 默认5%跟单佣金
            elif commission_type == CommissionType.GROUP_BUYING_COMMISSION:
                # 合买佣金：发起者可设置1%-10%，这里返回默认值，实际值从合买记录获取
                return Decimal('0.0500')  # 默认5%合买佣金
            elif commission_type == CommissionType.PLATFORM_COMMISSION:
                # 平台佣金：平台从所有佣金中抽取的比例
                return Decimal('0.1000')  # 平台佣金10%
            else:
                return Decimal('0.0000')
                
        except Exception as e:
            self.logger.error(f"获取佣金比例失败: {e}")
            return Decimal('0.0000')
    
    def calculate_commission(self, commission_type: CommissionType, base_amount: Decimal, 
                           related_id: str = None, related_type: str = None) -> Dict[str, Any]:
        """
        计算佣金
        
        Args:
            commission_type: 佣金类型
            base_amount: 基础金额
            related_id: 关联ID
            related_type: 关联类型
            
        Returns:
            佣金计算结果
        """
        try:
            if base_amount <= 0:
                return {
                    'success': False,
                    'error_code': 'INVALID_AMOUNT',
                    'error_message': '基础金额必须大于0'
                }
            
            # 获取佣金比例
            commission_rate = self.get_commission_rate(commission_type)
            
            if commission_rate <= 0:
                return {
                    'success': False,
                    'error_code': 'NO_COMMISSION_RATE',
                    'error_message': '佣金比例为0'
                }
            
            # 计算佣金金额
            commission_amount = base_amount * commission_rate
            commission_amount = commission_amount.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
            
            # 应用佣金限制
            commission_amount = self._apply_commission_limits(commission_type, commission_amount)
            
            return {
                'success': True,
                'data': {
                    'commission_type': commission_type.value,
                    'base_amount': float(base_amount),
                    'commission_rate': float(commission_rate),
                    'commission_amount': float(commission_amount),
                    'related_id': related_id,
                    'related_type': related_type,
                    'agent_id': str(self.agent.agent_id),
                    'agent_name': self.agent.agent_name,
                    'agent_level': self.agent.agent_level.name if self.agent.agent_level else None
                }
            }
            
        except Exception as e:
            self.logger.error(f"计算佣金失败: {e}")
            return {
                'success': False,
                'error_code': 'SYSTEM_ERROR',
                'error_message': '系统错误，请稍后重试'
            }
    
    def _apply_commission_limits(self, commission_type: CommissionType, commission_amount: Decimal) -> Decimal:
        """应用佣金限制"""
        try:
            # 根据佣金类型应用不同的限制
            if commission_type == CommissionType.DEPOSIT:
                # 充值佣金限制：单次最高1000元
                max_commission = Decimal('1000.00')
            elif commission_type == CommissionType.BET:
                # 投注佣金限制：单次最高500元
                max_commission = Decimal('500.00')
            elif commission_type == CommissionType.WIN:
                # 中奖佣金限制：单次最高2000元
                max_commission = Decimal('2000.00')
            elif commission_type == CommissionType.INVITATION:
                # 邀请佣金限制：单次最高200元
                max_commission = Decimal('200.00')
            else:
                # 其他佣金类型限制：单次最高100元
                max_commission = Decimal('100.00')
            
            return min(commission_amount, max_commission)
            
        except Exception:
            return commission_amount


class CommissionCalculator:
    """佣金计算器"""
    
    def __init__(self):
        self.logger = logger
    
    def calculate_deposit_commission(self, agent: Agent, deposit_amount: Decimal, 
                                   related_id: str = None) -> Dict[str, Any]:
        """
        计算充值佣金
        
        Args:
            agent: 代理商对象
            deposit_amount: 充值金额
            related_id: 关联ID
            
        Returns:
            佣金计算结果
        """
        try:
            if not agent.is_active():
                return {
                    'success': False,
                    'error_code': 'AGENT_NOT_ACTIVE',
                    'error_message': '代理商状态异常'
                }
            
            rule = CommissionRule(agent)
            result = rule.calculate_commission(
                commission_type=CommissionType.DEPOSIT,
                base_amount=deposit_amount,
                related_id=related_id,
                related_type='deposit'
            )
            
            if result['success']:
                self.logger.info(f"充值佣金计算成功: {agent.agent_name}, 金额: {deposit_amount}, 佣金: {result['data']['commission_amount']}")
            
            return result
            
        except Exception as e:
            self.logger.error(f"计算充值佣金失败: {e}")
            return {
                'success': False,
                'error_code': 'SYSTEM_ERROR',
                'error_message': '系统错误，请稍后重试'
            }
    
    def calculate_bet_commission(self, agent: Agent, bet_amount: Decimal, 
                               related_id: str = None) -> Dict[str, Any]:
        """
        计算投注佣金
        
        Args:
            agent: 代理商对象
            bet_amount: 投注金额
            related_id: 关联ID
            
        Returns:
            佣金计算结果
        """
        try:
            if not agent.is_active():
                return {
                    'success': False,
                    'error_code': 'AGENT_NOT_ACTIVE',
                    'error_message': '代理商状态异常'
                }
            
            rule = CommissionRule(agent)
            result = rule.calculate_commission(
                commission_type=CommissionType.BET,
                base_amount=bet_amount,
                related_id=related_id,
                related_type='bet'
            )
            
            if result['success']:
                self.logger.info(f"投注佣金计算成功: {agent.agent_name}, 金额: {bet_amount}, 佣金: {result['data']['commission_amount']}")
            
            return result
            
        except Exception as e:
            self.logger.error(f"计算投注佣金失败: {e}")
            return {
                'success': False,
                'error_code': 'SYSTEM_ERROR',
                'error_message': '系统错误，请稍后重试'
            }
    
    def calculate_win_commission(self, agent: Agent, win_amount: Decimal, 
                               related_id: str = None) -> Dict[str, Any]:
        """
        计算中奖佣金
        
        Args:
            agent: 代理商对象
            win_amount: 中奖金额
            related_id: 关联ID
            
        Returns:
            佣金计算结果
        """
        try:
            if not agent.is_active():
                return {
                    'success': False,
                    'error_code': 'AGENT_NOT_ACTIVE',
                    'error_message': '代理商状态异常'
                }
            
            rule = CommissionRule(agent)
            result = rule.calculate_commission(
                commission_type=CommissionType.WIN,
                base_amount=win_amount,
                related_id=related_id,
                related_type='win'
            )
            
            if result['success']:
                self.logger.info(f"中奖佣金计算成功: {agent.agent_name}, 金额: {win_amount}, 佣金: {result['data']['commission_amount']}")
            
            return result
            
        except Exception as e:
            self.logger.error(f"计算中奖佣金失败: {e}")
            return {
                'success': False,
                'error_code': 'SYSTEM_ERROR',
                'error_message': '系统错误，请稍后重试'
            }
    
    def calculate_team_commission(self, agent: Agent, team_amount: Decimal, 
                                commission_type: CommissionType, related_id: str = None) -> Dict[str, Any]:
        """
        计算团队佣金
        
        Args:
            agent: 代理商对象
            team_amount: 团队金额
            commission_type: 佣金类型
            related_id: 关联ID
            
        Returns:
            佣金计算结果
        """
        try:
            if not agent.is_active():
                return {
                    'success': False,
                    'error_code': 'AGENT_NOT_ACTIVE',
                    'error_message': '代理商状态异常'
                }
            
            rule = CommissionRule(agent)
            result = rule.calculate_commission(
                commission_type=commission_type,
                base_amount=team_amount,
                related_id=related_id,
                related_type='team'
            )
            
            if result['success']:
                self.logger.info(f"团队佣金计算成功: {agent.agent_name}, 类型: {commission_type.value}, 金额: {team_amount}, 佣金: {result['data']['commission_amount']}")
            
            return result
            
        except Exception as e:
            self.logger.error(f"计算团队佣金失败: {e}")
            return {
                'success': False,
                'error_code': 'SYSTEM_ERROR',
                'error_message': '系统错误，请稍后重试'
            }
    
    def calculate_invitation_commission(self, agent: Agent, invitation_amount: Decimal, 
                                      related_id: str = None) -> Dict[str, Any]:
        """
        计算邀请佣金
        
        Args:
            agent: 代理商对象
            invitation_amount: 邀请金额
            related_id: 关联ID
            
        Returns:
            佣金计算结果
        """
        try:
            if not agent.is_active():
                return {
                    'success': False,
                    'error_code': 'AGENT_NOT_ACTIVE',
                    'error_message': '代理商状态异常'
                }
            
            rule = CommissionRule(agent)
            result = rule.calculate_commission(
                commission_type=CommissionType.INVITATION,
                base_amount=invitation_amount,
                related_id=related_id,
                related_type='invitation'
            )
            
            if result['success']:
                self.logger.info(f"邀请佣金计算成功: {agent.agent_name}, 金额: {invitation_amount}, 佣金: {result['data']['commission_amount']}")
            
            return result
            
        except Exception as e:
            self.logger.error(f"计算邀请佣金失败: {e}")
            return {
                'success': False,
                'error_code': 'SYSTEM_ERROR',
                'error_message': '系统错误，请稍后重试'
            }
    
    def calculate_special_commission(self, agent: Agent, special_amount: Decimal, 
                                   related_id: str = None, related_type: str = None) -> Dict[str, Any]:
        """
        计算特殊佣金
        
        Args:
            agent: 代理商对象
            special_amount: 特殊金额
            related_id: 关联ID
            related_type: 关联类型
            
        Returns:
            佣金计算结果
        """
        try:
            if not agent.is_active():
                return {
                    'success': False,
                    'error_code': 'AGENT_NOT_ACTIVE',
                    'error_message': '代理商状态异常'
                }
            
            rule = CommissionRule(agent)
            result = rule.calculate_commission(
                commission_type=CommissionType.SPECIAL,
                base_amount=special_amount,
                related_id=related_id,
                related_type=related_type
            )
            
            if result['success']:
                self.logger.info(f"特殊佣金计算成功: {agent.agent_name}, 金额: {special_amount}, 佣金: {result['data']['commission_amount']}")
            
            return result
            
        except Exception as e:
            self.logger.error(f"计算特殊佣金失败: {e}")
            return {
                'success': False,
                'error_code': 'SYSTEM_ERROR',
                'error_message': '系统错误，请稍后重试'
            }
    
    def calculate_batch_commission(self, agent: Agent, commission_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        批量计算佣金
        
        Args:
            agent: 代理商对象
            commission_data: 佣金数据列表
            
        Returns:
            批量计算结果
        """
        try:
            if not agent.is_active():
                return {
                    'success': False,
                    'error_code': 'AGENT_NOT_ACTIVE',
                    'error_message': '代理商状态异常'
                }
            
            results = []
            total_commission = Decimal('0.00')
            
            for data in commission_data:
                commission_type = CommissionType(data['commission_type'])
                base_amount = Decimal(str(data['base_amount']))
                related_id = data.get('related_id')
                related_type = data.get('related_type')
                
                rule = CommissionRule(agent)
                result = rule.calculate_commission(
                    commission_type=commission_type,
                    base_amount=base_amount,
                    related_id=related_id,
                    related_type=related_type
                )
                
                if result['success']:
                    results.append(result['data'])
                    total_commission += Decimal(str(result['data']['commission_amount']))
                else:
                    results.append({
                        'error': result['error_message'],
                        'commission_type': commission_type.value,
                        'base_amount': float(base_amount)
                    })
            
            return {
                'success': True,
                'data': {
                    'agent_id': str(agent.agent_id),
                    'agent_name': agent.agent_name,
                    'total_commission': float(total_commission),
                    'commission_count': len(results),
                    'results': results
                }
            }
            
        except Exception as e:
            self.logger.error(f"批量计算佣金失败: {e}")
            return {
                'success': False,
                'error_code': 'SYSTEM_ERROR',
                'error_message': '系统错误，请稍后重试'
            }


class CommissionAdjustmentCalculator:
    """佣金调整计算器"""
    
    def __init__(self):
        self.logger = logger
    
    def calculate_adjustment_commission(self, agent: Agent, adjustment_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        计算调整佣金
        
        Args:
            agent: 代理商对象
            adjustment_data: 调整数据
            
        Returns:
            调整计算结果
        """
        try:
            adjustment_type = adjustment_data.get('adjustment_type')
            base_amount = Decimal(str(adjustment_data.get('base_amount', 0)))
            adjustment_rate = Decimal(str(adjustment_data.get('adjustment_rate', 0)))
            reason = adjustment_data.get('reason', '')
            
            if base_amount <= 0:
                return {
                    'success': False,
                    'error_code': 'INVALID_AMOUNT',
                    'error_message': '基础金额必须大于0'
                }
            
            if adjustment_rate < 0 or adjustment_rate > 1:
                return {
                    'success': False,
                    'error_code': 'INVALID_RATE',
                    'error_message': '调整比例必须在0-1之间'
                }
            
            # 计算调整佣金
            adjustment_commission = base_amount * adjustment_rate
            adjustment_commission = adjustment_commission.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
            
            return {
                'success': True,
                'data': {
                    'adjustment_type': adjustment_type,
                    'base_amount': float(base_amount),
                    'adjustment_rate': float(adjustment_rate),
                    'adjustment_commission': float(adjustment_commission),
                    'reason': reason,
                    'agent_id': str(agent.agent_id),
                    'agent_name': agent.agent_name,
                    'adjustment_time': timezone.now().isoformat()
                }
            }
            
        except Exception as e:
            self.logger.error(f"计算调整佣金失败: {e}")
            return {
                'success': False,
                'error_code': 'SYSTEM_ERROR',
                'error_message': '系统错误，请稍后重试'
            }
    
    def calculate_retroactive_commission(self, agent: Agent, retroactive_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        计算 retroactive 佣金
        
        Args:
            agent: 代理商对象
            retroactive_data: retroactive 数据
            
        Returns:
            retroactive 计算结果
        """
        try:
            start_date = retroactive_data.get('start_date')
            end_date = retroactive_data.get('end_date')
            commission_type = retroactive_data.get('commission_type')
            retroactive_rate = Decimal(str(retroactive_data.get('retroactive_rate', 0)))
            
            if not start_date or not end_date:
                return {
                    'success': False,
                    'error_code': 'INVALID_DATE',
                    'error_message': '开始日期和结束日期不能为空'
                }
            
            if retroactive_rate < 0 or retroactive_rate > 1:
                return {
                    'success': False,
                    'error_code': 'INVALID_RATE',
                    'error_message': 'retroactive 比例必须在0-1之间'
                }
            
            # 查询指定时间范围内的佣金记录
            commissions = Commission.objects.filter(
                agent=agent,
                commission_type=commission_type,
                create_time__gte=start_date,
                create_time__lte=end_date,
                status='settled'
            )
            
            total_base_amount = sum(commission.base_amount for commission in commissions)
            retroactive_commission = total_base_amount * retroactive_rate
            retroactive_commission = retroactive_commission.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
            
            return {
                'success': True,
                'data': {
                    'start_date': start_date.isoformat(),
                    'end_date': end_date.isoformat(),
                    'commission_type': commission_type,
                    'total_base_amount': float(total_base_amount),
                    'retroactive_rate': float(retroactive_rate),
                    'retroactive_commission': float(retroactive_commission),
                    'commission_count': commissions.count(),
                    'agent_id': str(agent.agent_id),
                    'agent_name': agent.agent_name
                }
            }
            
        except Exception as e:
            self.logger.error(f"计算 retroactive 佣金失败: {e}")
            return {
                'success': False,
                'error_code': 'SYSTEM_ERROR',
                'error_message': '系统错误，请稍后重试'
            }
