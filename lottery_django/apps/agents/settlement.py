"""
佣金结算服务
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

from .models import Agent, Commission, AgentDepositRecord, AgentWithdrawRecord
from .commission import CommissionCalculator, CommissionType
from .validators import CommissionValidator, validate_commission_data

logger = logging.getLogger('lottery_django.agents')


class SettlementStatus(Enum):
    """结算状态枚举"""
    PENDING = 'pending'  # 待结算
    PROCESSING = 'processing'  # 结算中
    SETTLED = 'settled'  # 已结算
    FAILED = 'failed'  # 结算失败
    CANCELLED = 'cancelled'  # 已取消


class SettlementType(Enum):
    """结算类型枚举"""
    DAILY = 'daily'  # 日结算
    WEEKLY = 'weekly'  # 周结算
    MONTHLY = 'monthly'  # 月结算
    QUARTERLY = 'quarterly'  # 季度结算
    YEARLY = 'yearly'  # 年结算
    MANUAL = 'manual'  # 手动结算
    AUTO = 'auto'  # 自动结算


class CommissionSettlementService:
    """佣金结算服务"""
    
    def __init__(self):
        self.calculator = CommissionCalculator()
        self.logger = logger
    
    def create_commission_record(self, agent: Agent, commission_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        创建佣金记录
        
        Args:
            agent: 代理商对象
            commission_data: 佣金数据
            
        Returns:
            创建结果
        """
        try:
            if not agent.is_active():
                return {
                    'success': False,
                    'error_code': 'AGENT_NOT_ACTIVE',
                    'error_message': '代理商状态异常'
                }
            
            # 验证佣金数据
            validation_result = validate_commission_data(commission_data)
            if not validation_result['success']:
                return validation_result
            
            with transaction.atomic():
                # 创建佣金记录
                commission = Commission.objects.create(
                    agent=agent,
                    commission_type=commission_data['commission_type'],
                    amount=Decimal(str(commission_data['amount'])),
                    rate=Decimal(str(commission_data['rate'])),
                    base_amount=Decimal(str(commission_data['base_amount'])),
                    status='pending',
                    related_id=commission_data.get('related_id'),
                    related_type=commission_data.get('related_type'),
                    related_user=commission_data.get('related_user'),
                    remark=commission_data.get('remark', '')
                )
                
                self.logger.info(f"佣金记录创建成功: {agent.agent_name}, 类型: {commission_data['commission_type']}, 金额: {commission_data['amount']}")
                
                return {
                    'success': True,
                    'data': {
                        'commission_id': str(commission.commission_id),
                        'agent_id': str(agent.agent_id),
                        'agent_name': agent.agent_name,
                        'commission_type': commission.commission_type,
                        'amount': float(commission.amount),
                        'rate': float(commission.rate),
                        'base_amount': float(commission.base_amount),
                        'status': commission.status,
                        'create_time': commission.create_time.isoformat()
                    }
                }
                
        except Exception as e:
            self.logger.error(f"创建佣金记录失败: {e}")
            return {
                'success': False,
                'error_code': 'SYSTEM_ERROR',
                'error_message': '系统错误，请稍后重试'
            }
    
    def settle_commission(self, commission_id: str, operator=None, remark: str = '') -> Dict[str, Any]:
        """
        结算佣金
        
        Args:
            commission_id: 佣金ID
            operator: 操作人员
            remark: 结算备注
            
        Returns:
            结算结果
        """
        try:
            commission = Commission.objects.get(commission_id=commission_id)
            
            if commission.status != 'pending':
                return {
                    'success': False,
                    'error_code': 'INVALID_STATUS',
                    'error_message': '佣金状态异常'
                }
            
            with transaction.atomic():
                # 更新佣金状态
                commission.status = 'settled'
                commission.settle_time = timezone.now()
                commission.settle_remark = remark
                commission.save(update_fields=['status', 'settle_time', 'settle_remark'])
                
                # 更新代理商总佣金
                agent = commission.agent
                agent.total_commission += commission.amount
                agent.save(update_fields=['total_commission'])
                
                # 发放佣金到代理商余额
                self._give_commission_to_agent(agent, commission)
                
                self.logger.info(f"佣金结算成功: {agent.agent_name}, 佣金ID: {commission_id}, 金额: {commission.amount}")
                
                return {
                    'success': True,
                    'data': {
                        'commission_id': str(commission.commission_id),
                        'agent_id': str(agent.agent_id),
                        'agent_name': agent.agent_name,
                        'commission_type': commission.commission_type,
                        'amount': float(commission.amount),
                        'settle_time': commission.settle_time.isoformat(),
                        'settle_remark': commission.settle_remark
                    }
                }
                
        except Commission.DoesNotExist:
            return {
                'success': False,
                'error_code': 'COMMISSION_NOT_FOUND',
                'error_message': '佣金记录不存在'
            }
        except Exception as e:
            self.logger.error(f"结算佣金失败: {e}")
            return {
                'success': False,
                'error_code': 'SYSTEM_ERROR',
                'error_message': '系统错误，请稍后重试'
            }
    
    def _give_commission_to_agent(self, agent: Agent, commission: Commission):
        """发放佣金到代理商余额"""
        try:
            from apps.payments.balance_service import BalanceService
            balance_service = BalanceService()
            
            result = balance_service.add_balance(
                user=agent.user,
                amount=commission.amount,
                balance_type='available',
                flow_type='commission',
                related_id=str(commission.commission_id),
                related_type='commission_settlement',
                remark=f'佣金结算: {commission.commission_type}'
            )
            
            if result['success']:
                self.logger.info(f"佣金发放成功: {agent.agent_name}, 金额: {commission.amount}")
            else:
                self.logger.error(f"佣金发放失败: {result['error_message']}")
                
        except Exception as e:
            self.logger.error(f"发放佣金到代理商余额失败: {e}")
    
    def batch_settle_commissions(self, commission_ids: List[str], operator=None, remark: str = '') -> Dict[str, Any]:
        """
        批量结算佣金
        
        Args:
            commission_ids: 佣金ID列表
            operator: 操作人员
            remark: 结算备注
            
        Returns:
            批量结算结果
        """
        try:
            settled_count = 0
            failed_count = 0
            total_amount = Decimal('0.00')
            results = []
            
            for commission_id in commission_ids:
                result = self.settle_commission(commission_id, operator, remark)
                if result['success']:
                    settled_count += 1
                    total_amount += Decimal(str(result['data']['amount']))
                    results.append({
                        'commission_id': commission_id,
                        'status': 'success',
                        'amount': result['data']['amount']
                    })
                else:
                    failed_count += 1
                    results.append({
                        'commission_id': commission_id,
                        'status': 'failed',
                        'error': result['error_message']
                    })
            
            return {
                'success': True,
                'data': {
                    'total_count': len(commission_ids),
                    'settled_count': settled_count,
                    'failed_count': failed_count,
                    'total_amount': float(total_amount),
                    'results': results
                }
            }
            
        except Exception as e:
            self.logger.error(f"批量结算佣金失败: {e}")
            return {
                'success': False,
                'error_code': 'SYSTEM_ERROR',
                'error_message': '系统错误，请稍后重试'
            }
    
    def auto_settle_commissions(self, settlement_type: SettlementType, 
                              start_date: datetime, end_date: datetime) -> Dict[str, Any]:
        """
        自动结算佣金
        
        Args:
            settlement_type: 结算类型
            start_date: 开始日期
            end_date: 结束日期
            
        Returns:
            自动结算结果
        """
        try:
            # 获取待结算的佣金记录
            pending_commissions = Commission.objects.filter(
                status='pending',
                create_time__gte=start_date,
                create_time__lte=end_date
            ).select_related('agent')
            
            if not pending_commissions.exists():
                return {
                    'success': True,
                    'data': {
                        'message': '没有待结算的佣金记录',
                        'settlement_type': settlement_type.value,
                        'start_date': start_date.isoformat(),
                        'end_date': end_date.isoformat(),
                        'settled_count': 0,
                        'total_amount': 0.0
                    }
                }
            
            # 批量结算
            commission_ids = [str(commission.commission_id) for commission in pending_commissions]
            batch_result = self.batch_settle_commissions(
                commission_ids=commission_ids,
                remark=f'自动结算: {settlement_type.value}'
            )
            
            if batch_result['success']:
                self.logger.info(f"自动结算完成: {settlement_type.value}, 结算数量: {batch_result['data']['settled_count']}")
            
            return batch_result
            
        except Exception as e:
            self.logger.error(f"自动结算佣金失败: {e}")
            return {
                'success': False,
                'error_code': 'SYSTEM_ERROR',
                'error_message': '系统错误，请稍后重试'
            }
    
    def get_settlement_statistics(self, agent_id: str = None, 
                                start_date: datetime = None, end_date: datetime = None) -> Dict[str, Any]:
        """
        获取结算统计信息
        
        Args:
            agent_id: 代理商ID
            start_date: 开始日期
            end_date: 结束日期
            
        Returns:
            统计信息
        """
        try:
            queryset = Commission.objects.all()
            
            if agent_id:
                queryset = queryset.filter(agent_id=agent_id)
            
            if start_date:
                queryset = queryset.filter(create_time__gte=start_date)
            
            if end_date:
                queryset = queryset.filter(create_time__lte=end_date)
            
            # 统计各状态佣金
            status_stats = queryset.values('status').annotate(
                count=models.Count('commission_id'),
                total_amount=models.Sum('amount')
            )
            
            # 统计各类型佣金
            type_stats = queryset.values('commission_type').annotate(
                count=models.Count('commission_id'),
                total_amount=models.Sum('amount')
            )
            
            # 总体统计
            total_stats = queryset.aggregate(
                total_count=models.Count('commission_id'),
                total_amount=models.Sum('amount'),
                pending_count=models.Count('commission_id', filter=models.Q(status='pending')),
                settled_count=models.Count('commission_id', filter=models.Q(status='settled')),
                failed_count=models.Count('commission_id', filter=models.Q(status='failed'))
            )
            
            return {
                'success': True,
                'data': {
                    'total_stats': {
                        'total_count': total_stats['total_count'],
                        'total_amount': float(total_stats['total_amount'] or 0),
                        'pending_count': total_stats['pending_count'],
                        'settled_count': total_stats['settled_count'],
                        'failed_count': total_stats['failed_count']
                    },
                    'status_stats': [
                        {
                            'status': stat['status'],
                            'count': stat['count'],
                            'total_amount': float(stat['total_amount'] or 0)
                        }
                        for stat in status_stats
                    ],
                    'type_stats': [
                        {
                            'commission_type': stat['commission_type'],
                            'count': stat['count'],
                            'total_amount': float(stat['total_amount'] or 0)
                        }
                        for stat in type_stats
                    ],
                    'statistics_time': timezone.now().isoformat()
                }
            }
            
        except Exception as e:
            self.logger.error(f"获取结算统计信息失败: {e}")
            return {
                'success': False,
                'error_code': 'SYSTEM_ERROR',
                'error_message': '系统错误，请稍后重试'
            }
    
    def get_agent_commission_summary(self, agent_id: str) -> Dict[str, Any]:
        """
        获取代理商佣金汇总
        
        Args:
            agent_id: 代理商ID
            
        Returns:
            佣金汇总信息
        """
        try:
            agent = Agent.objects.get(agent_id=agent_id)
            
            # 获取佣金统计
            commission_stats = Commission.objects.filter(agent=agent).aggregate(
                total_commission=models.Sum('amount'),
                pending_commission=models.Sum('amount', filter=models.Q(status='pending')),
                settled_commission=models.Sum('amount', filter=models.Q(status='settled')),
                failed_commission=models.Sum('amount', filter=models.Q(status='failed'))
            )
            
            # 获取各类型佣金统计
            type_stats = Commission.objects.filter(agent=agent).values('commission_type').annotate(
                count=models.Count('commission_id'),
                total_amount=models.Sum('amount')
            )
            
            # 获取最近佣金记录
            recent_commissions = Commission.objects.filter(agent=agent).order_by('-create_time')[:10]
            recent_commission_list = []
            for commission in recent_commissions:
                recent_commission_list.append({
                    'commission_id': str(commission.commission_id),
                    'commission_type': commission.commission_type,
                    'amount': float(commission.amount),
                    'status': commission.status,
                    'create_time': commission.create_time.isoformat(),
                    'settle_time': commission.settle_time.isoformat() if commission.settle_time else None
                })
            
            return {
                'success': True,
                'data': {
                    'agent': {
                        'agent_id': str(agent.agent_id),
                        'agent_name': agent.agent_name,
                        'agent_code': agent.agent_code
                    },
                    'commission_summary': {
                        'total_commission': float(commission_stats['total_commission'] or 0),
                        'pending_commission': float(commission_stats['pending_commission'] or 0),
                        'settled_commission': float(commission_stats['settled_commission'] or 0),
                        'failed_commission': float(commission_stats['failed_commission'] or 0)
                    },
                    'type_summary': [
                        {
                            'commission_type': stat['commission_type'],
                            'count': stat['count'],
                            'total_amount': float(stat['total_amount'] or 0)
                        }
                        for stat in type_stats
                    ],
                    'recent_commissions': recent_commission_list
                }
            }
            
        except Agent.DoesNotExist:
            return {
                'success': False,
                'error_code': 'AGENT_NOT_FOUND',
                'error_message': '代理商不存在'
            }
        except Exception as e:
            self.logger.error(f"获取代理商佣金汇总失败: {e}")
            return {
                'success': False,
                'error_code': 'SYSTEM_ERROR',
                'error_message': '系统错误，请稍后重试'
            }


class CommissionAdjustmentService:
    """佣金调整服务"""
    
    def __init__(self):
        self.logger = logger
    
    def adjust_commission(self, commission_id: str, adjustment_data: Dict[str, Any], 
                        operator=None, reason: str = '') -> Dict[str, Any]:
        """
        调整佣金
        
        Args:
            commission_id: 佣金ID
            adjustment_data: 调整数据
            operator: 操作人员
            reason: 调整原因
            
        Returns:
            调整结果
        """
        try:
            commission = Commission.objects.get(commission_id=commission_id)
            
            if commission.status == 'settled':
                return {
                    'success': False,
                    'error_code': 'COMMISSION_ALREADY_SETTLED',
                    'error_message': '佣金已结算，无法调整'
                }
            
            with transaction.atomic():
                # 记录原佣金金额
                original_amount = commission.amount
                
                # 调整佣金金额
                adjustment_type = adjustment_data.get('adjustment_type')
                if adjustment_type == 'amount':
                    # 直接调整金额
                    new_amount = Decimal(str(adjustment_data['new_amount']))
                    commission.amount = new_amount
                elif adjustment_type == 'rate':
                    # 调整比例
                    new_rate = Decimal(str(adjustment_data['new_rate']))
                    commission.rate = new_rate
                    commission.amount = commission.base_amount * new_rate
                elif adjustment_type == 'percentage':
                    # 按百分比调整
                    adjustment_percentage = Decimal(str(adjustment_data['adjustment_percentage']))
                    commission.amount = commission.amount * (1 + adjustment_percentage)
                
                commission.save(update_fields=['amount', 'rate'])
                
                # 记录调整日志
                self._log_commission_adjustment(commission, original_amount, adjustment_data, operator, reason)
                
                self.logger.info(f"佣金调整成功: {commission.agent.agent_name}, 佣金ID: {commission_id}, 原金额: {original_amount}, 新金额: {commission.amount}")
                
                return {
                    'success': True,
                    'data': {
                        'commission_id': str(commission.commission_id),
                        'agent_id': str(commission.agent.agent_id),
                        'agent_name': commission.agent.agent_name,
                        'original_amount': float(original_amount),
                        'new_amount': float(commission.amount),
                        'adjustment_type': adjustment_type,
                        'reason': reason,
                        'adjustment_time': timezone.now().isoformat()
                    }
                }
                
        except Commission.DoesNotExist:
            return {
                'success': False,
                'error_code': 'COMMISSION_NOT_FOUND',
                'error_message': '佣金记录不存在'
            }
        except Exception as e:
            self.logger.error(f"调整佣金失败: {e}")
            return {
                'success': False,
                'error_code': 'SYSTEM_ERROR',
                'error_message': '系统错误，请稍后重试'
            }
    
    def _log_commission_adjustment(self, commission: Commission, original_amount: Decimal, 
                                 adjustment_data: Dict[str, Any], operator, reason: str):
        """记录佣金调整日志"""
        try:
            self.logger.info(f"佣金调整日志: {commission.agent.agent_name}, 佣金ID: {commission.commission_id}, 原金额: {original_amount}, 新金额: {commission.amount}, 调整类型: {adjustment_data.get('adjustment_type')}, 操作人: {operator.username if operator else '系统'}, 原因: {reason}")
        except Exception as e:
            self.logger.error(f"记录佣金调整日志失败: {e}")
    
    def cancel_commission(self, commission_id: str, operator=None, reason: str = '') -> Dict[str, Any]:
        """
        取消佣金
        
        Args:
            commission_id: 佣金ID
            operator: 操作人员
            reason: 取消原因
            
        Returns:
            取消结果
        """
        try:
            commission = Commission.objects.get(commission_id=commission_id)
            
            if commission.status == 'settled':
                return {
                    'success': False,
                    'error_code': 'COMMISSION_ALREADY_SETTLED',
                    'error_message': '佣金已结算，无法取消'
                }
            
            with transaction.atomic():
                # 更新佣金状态
                commission.status = 'cancelled'
                commission.save(update_fields=['status'])
                
                # 记录取消日志
                self._log_commission_cancellation(commission, operator, reason)
                
                self.logger.info(f"佣金取消成功: {commission.agent.agent_name}, 佣金ID: {commission_id}")
                
                return {
                    'success': True,
                    'data': {
                        'commission_id': str(commission.commission_id),
                        'agent_id': str(commission.agent.agent_id),
                        'agent_name': commission.agent.agent_name,
                        'commission_type': commission.commission_type,
                        'amount': float(commission.amount),
                        'reason': reason,
                        'cancellation_time': timezone.now().isoformat()
                    }
                }
                
        except Commission.DoesNotExist:
            return {
                'success': False,
                'error_code': 'COMMISSION_NOT_FOUND',
                'error_message': '佣金记录不存在'
            }
        except Exception as e:
            self.logger.error(f"取消佣金失败: {e}")
            return {
                'success': False,
                'error_code': 'SYSTEM_ERROR',
                'error_message': '系统错误，请稍后重试'
            }
    
    def _log_commission_cancellation(self, commission: Commission, operator, reason: str):
        """记录佣金取消日志"""
        try:
            self.logger.info(f"佣金取消日志: {commission.agent.agent_name}, 佣金ID: {commission.commission_id}, 操作人: {operator.username if operator else '系统'}, 原因: {reason}")
        except Exception as e:
            self.logger.error(f"记录佣金取消日志失败: {e}")
