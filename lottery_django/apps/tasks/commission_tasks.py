"""
代理佣金任务实现
"""
from celery import shared_task
from django.utils import timezone
from django.db import transaction, models
from decimal import Decimal
import logging
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional

from apps.agents.models import Agent, Commission, AgentLevel
from apps.users.models import User
from apps.betting.models import Bet, BetSelection, BettingMethod, BettingMethodCommission, FollowOrder
from apps.group_buying.models import GroupBuying
from apps.payments.balance_service import BalanceService
from apps.agents.settlement import CommissionSettlementService
from apps.agents.commission import CommissionCalculator, CommissionRule, CommissionType
from apps.betting.services import BettingMethodService, FollowOrderService
from apps.group_buying.services import GroupBuyingService

logger = logging.getLogger('lottery_django.tasks')


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def calculate_commission_task(self, agent_id: int, commission_type: str, amount: Decimal, related_id: str = None):
    """
    计算佣金任务
    
    Args:
        agent_id: 代理商ID
        commission_type: 佣金类型 (betting, winning, deposit, withdraw等)
        amount: 相关金额
        related_id: 关联ID
        
    Returns:
        计算结果
    """
    try:
        logger.info(f"开始计算佣金: 代理商{agent_id}, 类型{commission_type}, 金额{amount}")
        
        with transaction.atomic():
            # 获取代理商
            agent = Agent.objects.get(id=agent_id)
            
            # 获取佣金规则（从代理商等级获取）
            if not agent.level:
                logger.warning(f"代理商没有等级: {agent_id}")
                return {
                    'status': 'warning',
                    'message': '代理商没有等级',
                    'data': None
                }
            
            # 根据佣金类型获取对应的佣金率
            if commission_type == 'betting':
                commission_rate = agent.level.bet_commission_rate
            elif commission_type == 'winning':
                commission_rate = agent.level.win_commission_rate
            elif commission_type == 'deposit':
                commission_rate = agent.level.deposit_commission_rate
            else:
                logger.warning(f"不支持的佣金类型: {commission_type}")
                return {
                    'status': 'warning',
                    'message': '不支持的佣金类型',
                    'data': None
                }
            
            # 计算佣金
            calculator = CommissionCalculator()
            commission_data = {
                'agent': agent,
                'commission_type': commission_type,
                'amount': amount,
                'rate': commission_rate,
                'base_amount': amount,
                'related_id': related_id,
                'related_type': commission_type,
                'remark': f'佣金计算: {commission_type}'
            }
            
            result = calculator.calculate_commission(commission_data)
            
            if result['success']:
                logger.info(f"佣金计算成功: 代理商{agent.username}, 佣金{result['data']['commission_amount']}")
                return {
                    'status': 'success',
                    'message': '佣金计算成功',
                    'data': result['data']
                }
            else:
                logger.error(f"佣金计算失败: {result['error_message']}")
                raise Exception(result['error_message'])
                
    except Exception as e:
        logger.error(f"计算佣金任务异常: {e}")
        raise self.retry(exc=e)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def settle_commissions_task(self, agent_id: int = None, settlement_date: datetime = None):
    """
    佣金结算任务
    
    Args:
        agent_id: 代理商ID，如果为None则结算所有代理商
        settlement_date: 结算日期，如果为None则使用当前日期
        
    Returns:
        结算结果
    """
    try:
        logger.info(f"开始佣金结算: 代理商{agent_id}, 日期{settlement_date}")
        
        if settlement_date is None:
            settlement_date = timezone.now().date()
        
        with transaction.atomic():
            settlement_service = CommissionSettlementService()
            
            if agent_id:
                # 结算指定代理商
                agent = Agent.objects.get(id=agent_id)
                result = settlement_service.settle_agent_commissions(agent, settlement_date)
                
                if result['success']:
                    logger.info(f"代理商佣金结算成功: {agent.username}, 结算金额{result['data']['total_settlement']}")
                    return {
                        'status': 'success',
                        'message': '代理商佣金结算成功',
                        'data': result['data']
                    }
                else:
                    logger.error(f"代理商佣金结算失败: {result['error_message']}")
                    raise Exception(result['error_message'])
            else:
                # 结算所有代理商
                agents = Agent.objects.filter(is_active=True)
                total_settlement = Decimal('0.00')
                settled_count = 0
                
                for agent in agents:
                    try:
                        result = settlement_service.settle_agent_commissions(agent, settlement_date)
                        if result['success']:
                            total_settlement += result['data']['total_settlement']
                            settled_count += 1
                            logger.info(f"代理商佣金结算成功: {agent.username}")
                        else:
                            logger.error(f"代理商佣金结算失败: {agent.username}, {result['error_message']}")
                    except Exception as e:
                        logger.error(f"代理商佣金结算异常: {agent.username}, {e}")
                
                logger.info(f"批量佣金结算完成: 结算{settled_count}个代理商, 总金额{total_settlement}")
                
                return {
                    'status': 'success',
                    'message': '批量佣金结算完成',
                    'data': {
                        'settled_count': settled_count,
                        'total_settlement': float(total_settlement),
                        'settlement_date': settlement_date.isoformat()
                    }
                }
                
    except Exception as e:
        logger.error(f"佣金结算任务异常: {e}")
        raise self.retry(exc=e)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def distribute_commission_task(self, commission_id: int):
    """
    佣金发放任务
    
    Args:
        commission_id: 佣金记录ID
        
    Returns:
        发放结果
    """
    try:
        logger.info(f"开始佣金发放: 佣金记录{commission_id}")
        
        with transaction.atomic():
            # 获取佣金记录
            commission = Commission.objects.get(id=commission_id)
            
            if commission.status != 'pending':
                logger.warning(f"佣金记录状态不正确: {commission.status}")
                return {
                    'status': 'warning',
                    'message': '佣金记录状态不正确',
                    'data': None
                }
            
            # 发放佣金到代理商余额
            balance_service = BalanceService()
            
            result = balance_service.add_balance(
                user=commission.agent.user,
                amount=commission.commission_amount,
                balance_type='available',
                flow_type='commission',
                related_id=str(commission.id),
                related_type='commission_distribution',
                remark=f'佣金发放: {commission.commission_type}'
            )
            
            if result['success']:
                # 更新佣金记录状态
                commission.status = 'paid'
                commission.paid_time = timezone.now()
                commission.save(update_fields=['status', 'paid_time'])
                
                logger.info(f"佣金发放成功: 代理商{commission.agent.username}, 金额{commission.commission_amount}")
                
                return {
                    'status': 'success',
                    'message': '佣金发放成功',
                    'data': {
                        'commission_id': commission.id,
                        'agent_id': commission.agent.id,
                        'amount': float(commission.commission_amount),
                        'paid_time': commission.paid_time.isoformat()
                    }
                }
            else:
                logger.error(f"佣金发放失败: {result['error_message']}")
                raise Exception(result['error_message'])
                
    except Exception as e:
        logger.error(f"佣金发放任务异常: {e}")
        raise self.retry(exc=e)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def batch_distribute_commissions_task(self, commission_ids: List[int]):
    """
    批量佣金发放任务
    
    Args:
        commission_ids: 佣金记录ID列表
        
    Returns:
        发放结果
    """
    try:
        logger.info(f"开始批量佣金发放: {len(commission_ids)}条记录")
        
        success_count = 0
        failed_count = 0
        total_amount = Decimal('0.00')
        
        for commission_id in commission_ids:
            try:
                result = distribute_commission_task.delay(commission_id)
                if result.ready() and result.result['status'] == 'success':
                    success_count += 1
                    total_amount += Decimal(str(result.result['data']['amount']))
                    logger.info(f"佣金发放成功: {commission_id}")
                else:
                    failed_count += 1
                    logger.error(f"佣金发放失败: {commission_id}")
            except Exception as e:
                failed_count += 1
                logger.error(f"佣金发放异常: {commission_id}, {e}")
        
        logger.info(f"批量佣金发放完成: 成功{success_count}条, 失败{failed_count}条, 总金额{total_amount}")
        
        return {
            'status': 'success',
            'message': '批量佣金发放完成',
            'data': {
                'success_count': success_count,
                'failed_count': failed_count,
                'total_amount': float(total_amount),
                'total_count': len(commission_ids)
            }
        }
        
    except Exception as e:
        logger.error(f"批量佣金发放任务异常: {e}")
        raise self.retry(exc=e)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def calculate_commission_statistics_task(self, agent_id: int = None, start_date: datetime = None, end_date: datetime = None):
    """
    佣金统计任务
    
    Args:
        agent_id: 代理商ID，如果为None则统计所有代理商
        start_date: 开始日期
        end_date: 结束日期
        
    Returns:
        统计结果
    """
    try:
        logger.info(f"开始佣金统计: 代理商{agent_id}, 日期范围{start_date}-{end_date}")
        
        if start_date is None:
            start_date = timezone.now().date() - timedelta(days=30)
        if end_date is None:
            end_date = timezone.now().date()
        
        with transaction.atomic():
            # 构建查询条件
            query_filter = {
                'create_time__date__range': [start_date, end_date]
            }
            
            if agent_id:
                query_filter['agent_id'] = agent_id
            
            # 统计佣金数据
            commissions = Commission.objects.filter(**query_filter)
            
            # 按类型统计
            type_stats = commissions.values('commission_type').annotate(
                count=models.Count('id'),
                total_amount=models.Sum('commission_amount'),
                avg_amount=models.Avg('commission_amount')
            )
            
            # 按状态统计
            status_stats = commissions.values('status').annotate(
                count=models.Count('id'),
                total_amount=models.Sum('commission_amount')
            )
            
            # 按代理商统计
            agent_stats = commissions.values('agent__username').annotate(
                count=models.Count('id'),
                total_amount=models.Sum('commission_amount'),
                avg_amount=models.Avg('commission_amount')
            ).order_by('-total_amount')
            
            # 总体统计
            total_stats = commissions.aggregate(
                total_count=models.Count('id'),
                total_amount=models.Sum('commission_amount'),
                avg_amount=models.Avg('commission_amount'),
                pending_count=models.Count('id', filter={'status': 'pending'}),
                paid_count=models.Count('id', filter={'status': 'paid'}),
                cancelled_count=models.Count('id', filter={'status': 'cancelled'})
            )
            
            statistics_data = {
                'period': {
                    'start_date': start_date.isoformat(),
                    'end_date': end_date.isoformat()
                },
                'total_stats': {
                    'total_count': total_stats['total_count'] or 0,
                    'total_amount': float(total_stats['total_amount'] or 0),
                    'avg_amount': float(total_stats['avg_amount'] or 0),
                    'pending_count': total_stats['pending_count'] or 0,
                    'paid_count': total_stats['paid_count'] or 0,
                    'cancelled_count': total_stats['cancelled_count'] or 0
                },
                'type_stats': list(type_stats),
                'status_stats': list(status_stats),
                'agent_stats': list(agent_stats),
                'generate_time': timezone.now().isoformat()
            }
            
            logger.info(f"佣金统计完成: {statistics_data}")
            
            return {
                'status': 'success',
                'message': '佣金统计完成',
                'data': statistics_data
            }
            
    except Exception as e:
        logger.error(f"佣金统计任务异常: {e}")
        raise self.retry(exc=e)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def adjust_commission_task(self, commission_id: int, adjustment_amount: Decimal, adjustment_reason: str):
    """
    佣金调整任务
    
    Args:
        commission_id: 佣金记录ID
        adjustment_amount: 调整金额
        adjustment_reason: 调整原因
        
    Returns:
        调整结果
    """
    try:
        logger.info(f"开始佣金调整: 佣金记录{commission_id}, 调整金额{adjustment_amount}")
        
        with transaction.atomic():
            # 获取佣金记录
            commission = Commission.objects.get(id=commission_id)
            
            # 计算调整后的金额
            new_amount = commission.commission_amount + adjustment_amount
            
            if new_amount < 0:
                logger.error(f"调整后金额不能为负数: {new_amount}")
                raise Exception("调整后金额不能为负数")
            
            # 更新佣金记录
            commission.commission_amount = new_amount
            commission.adjustment_amount = adjustment_amount
            commission.adjustment_reason = adjustment_reason
            commission.adjustment_time = timezone.now()
            commission.save(update_fields=[
                'commission_amount', 'adjustment_amount', 
                'adjustment_reason', 'adjustment_time'
            ])
            
            logger.info(f"佣金调整成功: 代理商{commission.agent.username}, 原金额{commission.commission_amount - adjustment_amount}, 新金额{new_amount}")
            
            return {
                'status': 'success',
                'message': '佣金调整成功',
                'data': {
                    'commission_id': commission.id,
                    'agent_id': commission.agent.id,
                    'original_amount': float(commission.commission_amount - adjustment_amount),
                    'adjustment_amount': float(adjustment_amount),
                    'new_amount': float(new_amount),
                    'adjustment_reason': adjustment_reason,
                    'adjustment_time': commission.adjustment_time.isoformat()
                }
            }
            
    except Exception as e:
        logger.error(f"佣金调整任务异常: {e}")
        raise self.retry(exc=e)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def process_betting_commission_task(self, bet_id: int):
    """
    处理投注佣金任务
    
    Args:
        bet_id: 投注ID
        
    Returns:
        处理结果
    """
    try:
        logger.info(f"开始处理投注佣金: 投注{bet_id}")
        
        with transaction.atomic():
            # 获取投注记录
            bet = Bet.objects.get(id=bet_id)
            
            if not bet.user.agent:
                logger.info(f"用户没有代理商: {bet.user.username}")
                return {
                    'status': 'info',
                    'message': '用户没有代理商',
                    'data': None
                }
            
            agent = bet.user.agent
            
            # 计算投注佣金
            commission_data = {
                'agent': agent,
                'commission_type': 'betting',
                'amount': bet.bet_amount,
                'related_id': str(bet.id),
                'related_type': 'bet',
                'related_user': bet.user,
                'remark': f'投注佣金: {bet.lottery_type} {bet.draw_number}'
            }
            
            result = calculate_commission_task.delay(agent.id, 'betting', bet.bet_amount, str(bet.id))
            
            if result.ready() and result.result['status'] == 'success':
                logger.info(f"投注佣金计算成功: 代理商{agent.username}, 投注{bet.id}")
                return {
                    'status': 'success',
                    'message': '投注佣金计算成功',
                    'data': result.result['data']
                }
            else:
                logger.error(f"投注佣金计算失败: {result.result['message']}")
                raise Exception(result.result['message'])
                
    except Exception as e:
        logger.error(f"处理投注佣金任务异常: {e}")
        raise self.retry(exc=e)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def process_winning_commission_task(self, bet_id: int):
    """
    处理中奖佣金任务
    
    Args:
        bet_id: 投注ID
        
    Returns:
        处理结果
    """
    try:
        logger.info(f"开始处理中奖佣金: 投注{bet_id}")
        
        with transaction.atomic():
            # 获取投注记录
            bet = Bet.objects.get(id=bet_id)
            
            if bet.status != 'won':
                logger.warning(f"投注状态不是中奖: {bet.status}")
                return {
                    'status': 'warning',
                    'message': '投注状态不是中奖',
                    'data': None
                }
            
            if not bet.user.agent:
                logger.info(f"用户没有代理商: {bet.user.username}")
                return {
                    'status': 'info',
                    'message': '用户没有代理商',
                    'data': None
                }
            
            agent = bet.user.agent
            
            # 计算中奖佣金
            commission_data = {
                'agent': agent,
                'commission_type': 'winning',
                'amount': bet.winning_amount,
                'related_id': str(bet.id),
                'related_type': 'bet_winning',
                'related_user': bet.user,
                'remark': f'中奖佣金: {bet.lottery_type} {bet.draw_number}'
            }
            
            result = calculate_commission_task.delay(agent.id, 'winning', bet.winning_amount, str(bet.id))
            
            if result.ready() and result.result['status'] == 'success':
                logger.info(f"中奖佣金计算成功: 代理商{agent.username}, 投注{bet.id}")
                return {
                    'status': 'success',
                    'message': '中奖佣金计算成功',
                    'data': result.result['data']
                }
            else:
                logger.error(f"中奖佣金计算失败: {result.result['message']}")
                raise Exception(result.result['message'])
                
    except Exception as e:
        logger.error(f"处理中奖佣金任务异常: {e}")
        raise self.retry(exc=e)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def process_deposit_commission_task(self, deposit_id: int):
    """
    处理充值佣金任务
    
    Args:
        deposit_id: 充值记录ID
        
    Returns:
        处理结果
    """
    try:
        logger.info(f"开始处理充值佣金: 充值记录{deposit_id}")
        
        with transaction.atomic():
            # 获取充值记录
            from apps.payments.models import DepositRecord
            deposit = DepositRecord.objects.get(id=deposit_id)
            
            if not deposit.user.agent:
                logger.info(f"用户没有代理商: {deposit.user.username}")
                return {
                    'status': 'info',
                    'message': '用户没有代理商',
                    'data': None
                }
            
            agent = deposit.user.agent
            
            # 计算充值佣金
            commission_data = {
                'agent': agent,
                'commission_type': 'deposit',
                'amount': deposit.amount,
                'related_id': str(deposit.id),
                'related_type': 'deposit',
                'related_user': deposit.user,
                'remark': f'充值佣金: {deposit.amount}元'
            }
            
            result = calculate_commission_task.delay(agent.id, 'deposit', deposit.amount, str(deposit.id))
            
            if result.ready() and result.result['status'] == 'success':
                logger.info(f"充值佣金计算成功: 代理商{agent.username}, 充值{deposit.id}")
                return {
                    'status': 'success',
                    'message': '充值佣金计算成功',
                    'data': result.result['data']
                }
            else:
                logger.error(f"充值佣金计算失败: {result.result['message']}")
                raise Exception(result.result['message'])
                
    except Exception as e:
        logger.error(f"处理充值佣金任务异常: {e}")
        raise self.retry(exc=e)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def process_commission_workflow_task(self, agent_id: int, workflow_type: str):
    """
    处理佣金工作流任务（主任务）
    
    Args:
        agent_id: 代理商ID
        workflow_type: 工作流类型 (daily_settlement, monthly_settlement, manual_settlement)
        
    Returns:
        处理结果
    """
    try:
        logger.info(f"开始处理佣金工作流: 代理商{agent_id}, 类型{workflow_type}")
        
        # 1. 计算佣金
        if workflow_type == 'daily_settlement':
            # 日结算：计算当天的所有佣金
            result = calculate_commission_statistics_task.delay(agent_id)
            statistics = result.get()
            
            if statistics['status'] == 'success':
                logger.info(f"日结算佣金统计完成: {statistics['data']}")
            else:
                raise Exception(f"日结算佣金统计失败: {statistics['message']}")
        
        # 2. 结算佣金
        settlement_result = settle_commissions_task.delay(agent_id)
        settlement = settlement_result.get()
        
        if settlement['status'] == 'success':
            logger.info(f"佣金结算完成: {settlement['data']}")
        else:
            raise Exception(f"佣金结算失败: {settlement['message']}")
        
        # 3. 发放佣金
        # 获取待发放的佣金记录
        pending_commissions = Commission.objects.filter(
            agent_id=agent_id,
            status='pending'
        ).values_list('id', flat=True)
        
        if pending_commissions:
            distribute_result = batch_distribute_commissions_task.delay(list(pending_commissions))
            distribution = distribute_result.get()
            
            if distribution['status'] == 'success':
                logger.info(f"佣金发放完成: {distribution['data']}")
            else:
                raise Exception(f"佣金发放失败: {distribution['message']}")
        
        logger.info(f"佣金工作流处理完成: 代理商{agent_id}, 类型{workflow_type}")
        
        return {
            'status': 'success',
            'message': '佣金工作流处理完成',
            'data': {
                'agent_id': agent_id,
                'workflow_type': workflow_type,
                'settlement_data': settlement['data'],
                'distribution_data': distribution['data'] if pending_commissions else None
            }
        }
        
    except Exception as e:
        logger.error(f"处理佣金工作流任务异常: {e}")
        raise self.retry(exc=e)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def calculate_betting_method_commission_task(self, betting_method_id: str, user_id: int, 
                                           winning_amount: Decimal, related_id: str = None, 
                                           related_type: str = None):
    """
    计算投注方式佣金任务
    
    Args:
        betting_method_id: 投注方式ID
        user_id: 用户ID
        winning_amount: 中奖金额
        related_id: 关联ID
        related_type: 关联类型
        
    Returns:
        计算结果
    """
    try:
        logger.info(f"开始计算投注方式佣金: 投注方式{betting_method_id}, 用户{user_id}, 中奖金额{winning_amount}")
        
        with transaction.atomic():
            # 获取投注方式
            try:
                betting_method = BettingMethod.objects.get(method_id=betting_method_id)
            except BettingMethod.DoesNotExist:
                logger.error(f"投注方式不存在: {betting_method_id}")
                return {
                    'status': 'error',
                    'message': '投注方式不存在',
                    'data': None
                }
            
            # 获取用户
            try:
                user = User.objects.get(id=user_id)
            except User.DoesNotExist:
                logger.error(f"用户不存在: {user_id}")
                return {
                    'status': 'error',
                    'message': '用户不存在',
                    'data': None
                }
            
            # 使用投注方式服务计算佣金
            service = BettingMethodService()
            result = service.calculate_commission_from_winning(
                winning_amount=winning_amount,
                betting_method_id=betting_method_id,
                user_id=user_id,
                related_id=related_id,
                related_type=related_type
            )
            
            if result['success']:
                logger.info(f"投注方式佣金计算成功: {result['data']}")
                return {
                    'status': 'success',
                    'message': '投注方式佣金计算成功',
                    'data': result['data']
                }
            else:
                logger.error(f"投注方式佣金计算失败: {result['message']}")
                return {
                    'status': 'error',
                    'message': result['message'],
                    'data': None
                }
                
    except Exception as e:
        logger.error(f"计算投注方式佣金任务异常: {e}")
        raise self.retry(exc=e)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def deduct_commission_from_winning_task(self, winning_amount: Decimal, betting_method_id: str, 
                                      user_id: int, related_id: str = None, related_type: str = None):
    """
    从中奖金额扣除佣金任务
    
    Args:
        winning_amount: 中奖金额
        betting_method_id: 投注方式ID
        user_id: 用户ID
        related_id: 关联ID
        related_type: 关联类型
        
    Returns:
        扣除结果
    """
    try:
        logger.info(f"开始从中奖金额扣除佣金: 中奖金额{winning_amount}, 投注方式{betting_method_id}, 用户{user_id}")
        
        with transaction.atomic():
            # 获取投注方式
            try:
                betting_method = BettingMethod.objects.get(method_id=betting_method_id)
            except BettingMethod.DoesNotExist:
                logger.error(f"投注方式不存在: {betting_method_id}")
                return {
                    'status': 'error',
                    'message': '投注方式不存在',
                    'data': None
                }
            
            # 获取用户
            try:
                user = User.objects.get(id=user_id)
            except User.DoesNotExist:
                logger.error(f"用户不存在: {user_id}")
                return {
                    'status': 'error',
                    'message': '用户不存在',
                    'data': None
                }
            
            # 计算佣金
            creator_commission_rate = betting_method.default_commission_rate
            platform_commission_rate = betting_method.platform_commission_rate
            
            creator_commission = winning_amount * creator_commission_rate
            platform_commission = winning_amount * platform_commission_rate
            total_commission = creator_commission + platform_commission
            
            # 计算实际到账金额
            actual_amount = winning_amount - total_commission
            
            # 创建佣金记录
            creator_commission_record = BettingMethodCommission.objects.create(
                betting_method=betting_method,
                user=user,
                commission_type='creator_commission',
                base_amount=winning_amount,
                commission_rate=creator_commission_rate,
                commission_amount=creator_commission,
                status='settled',
                related_id=related_id,
                related_type=related_type,
                settle_time=timezone.now(),
                settle_remark='从中奖金额扣除发起者佣金'
            )
            
            platform_commission_record = BettingMethodCommission.objects.create(
                betting_method=betting_method,
                user=user,
                commission_type='platform_commission',
                base_amount=winning_amount,
                commission_rate=platform_commission_rate,
                commission_amount=platform_commission,
                status='settled',
                related_id=related_id,
                related_type=related_type,
                settle_time=timezone.now(),
                settle_remark='从中奖金额扣除平台佣金'
            )
            
            # 更新用户余额
            balance_service = BalanceService()
            balance_service.add_balance(
                user_id=user_id,
                amount=actual_amount,
                balance_type='winning',
                source='betting_method_commission_deduction',
                description=f'中奖金额扣除佣金后到账: {actual_amount}'
            )
            
            result_data = {
                'winning_amount': float(winning_amount),
                'creator_commission': float(creator_commission),
                'platform_commission': float(platform_commission),
                'total_commission': float(total_commission),
                'actual_amount': float(actual_amount),
                'creator_commission_record_id': str(creator_commission_record.commission_id),
                'platform_commission_record_id': str(platform_commission_record.commission_id)
            }
            
            logger.info(f"从中奖金额扣除佣金成功: {result_data}")
            return {
                'status': 'success',
                'message': '从中奖金额扣除佣金成功',
                'data': result_data
            }
                
    except Exception as e:
        logger.error(f"从中奖金额扣除佣金任务异常: {e}")
        raise self.retry(exc=e)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def calculate_follow_order_commission_task(self, follow_order_id: int, winning_amount: Decimal):
    """
    计算跟单佣金任务
    
    Args:
        follow_order_id: 跟单ID
        winning_amount: 中奖金额
        
    Returns:
        计算结果
    """
    try:
        logger.info(f"开始计算跟单佣金: 跟单{follow_order_id}, 中奖金额{winning_amount}")
        
        with transaction.atomic():
            # 使用跟单服务计算佣金
            service = FollowOrderService()
            result = service.calculate_follow_commission(follow_order_id, winning_amount)
            
            if result['success']:
                logger.info(f"跟单佣金计算成功: {result['data']}")
                return {
                    'status': 'success',
                    'message': '跟单佣金计算成功',
                    'data': result['data']
                }
            else:
                logger.error(f"跟单佣金计算失败: {result['message']}")
                return {
                    'status': 'error',
                    'message': result['message'],
                    'data': None
                }
                
    except Exception as e:
        logger.error(f"计算跟单佣金任务异常: {e}")
        raise self.retry(exc=e)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def calculate_group_buying_commission_task(self, group_buying_id: int, winning_amount: Decimal):
    """
    计算合买佣金任务
    
    Args:
        group_buying_id: 合买ID
        winning_amount: 中奖金额
        
    Returns:
        计算结果
    """
    try:
        logger.info(f"开始计算合买佣金: 合买{group_buying_id}, 中奖金额{winning_amount}")
        
        with transaction.atomic():
            # 使用合买服务计算佣金
            result = GroupBuyingService.calculate_group_buying_commission(group_buying_id, winning_amount)
            
            if result['success']:
                logger.info(f"合买佣金计算成功: {result['data']}")
                return {
                    'status': 'success',
                    'message': '合买佣金计算成功',
                    'data': result['data']
                }
            else:
                logger.error(f"合买佣金计算失败: {result['message']}")
                return {
                    'status': 'error',
                    'message': result['message'],
                    'data': None
                }
                
    except Exception as e:
        logger.error(f"计算合买佣金任务异常: {e}")
        raise self.retry(exc=e)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def distribute_group_buying_winnings_with_commission_task(self, group_buying_id: int, winning_amount: Decimal):
    """
    分配合买奖金并扣除佣金任务
    
    Args:
        group_buying_id: 合买ID
        winning_amount: 中奖金额
        
    Returns:
        分配结果
    """
    try:
        logger.info(f"开始分配合买奖金并扣除佣金: 合买{group_buying_id}, 中奖金额{winning_amount}")
        
        with transaction.atomic():
            # 使用合买服务分配奖金并扣除佣金
            result = GroupBuyingService.distribute_group_buying_winnings_with_commission(group_buying_id, winning_amount)
            
            if result['success']:
                logger.info(f"合买奖金分配并扣除佣金成功: {result['data']}")
                return {
                    'status': 'success',
                    'message': '合买奖金分配并扣除佣金成功',
                    'data': result['data']
                }
            else:
                logger.error(f"合买奖金分配并扣除佣金失败: {result['message']}")
                return {
                    'status': 'error',
                    'message': result['message'],
                    'data': None
                }
                
    except Exception as e:
        logger.error(f"分配合买奖金并扣除佣金任务异常: {e}")
        raise self.retry(exc=e)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def settle_betting_method_commission_task(self, commission_record_id: str):
    """
    结算投注方式佣金任务
    
    Args:
        commission_record_id: 佣金记录ID
        
    Returns:
        结算结果
    """
    try:
        logger.info(f"开始结算投注方式佣金: 佣金记录{commission_record_id}")
        
        with transaction.atomic():
            # 获取佣金记录
            try:
                commission_record = BettingMethodCommission.objects.get(commission_id=commission_record_id)
            except BettingMethodCommission.DoesNotExist:
                logger.error(f"佣金记录不存在: {commission_record_id}")
                return {
                    'status': 'error',
                    'message': '佣金记录不存在',
                    'data': None
                }
            
            # 检查状态
            if commission_record.status != 'pending':
                logger.warning(f"佣金记录状态不是待结算: {commission_record_id}, 状态: {commission_record.status}")
                return {
                    'status': 'warning',
                    'message': '佣金记录状态不是待结算',
                    'data': None
                }
            
            # 更新状态为已结算
            commission_record.status = 'settled'
            commission_record.settle_time = timezone.now()
            commission_record.settle_remark = '系统自动结算'
            commission_record.save()
            
            # 更新用户余额
            balance_service = BalanceService()
            balance_service.add_balance(
                user_id=commission_record.user.id,
                amount=commission_record.commission_amount,
                balance_type='commission',
                source='betting_method_commission_settlement',
                description=f'投注方式佣金结算: {commission_record.commission_amount}'
            )
            
            result_data = {
                'commission_record_id': str(commission_record.commission_id),
                'user_id': commission_record.user.id,
                'commission_amount': float(commission_record.commission_amount),
                'settle_time': commission_record.settle_time.isoformat()
            }
            
            logger.info(f"投注方式佣金结算成功: {result_data}")
            return {
                'status': 'success',
                'message': '投注方式佣金结算成功',
                'data': result_data
            }
                
    except Exception as e:
        logger.error(f"结算投注方式佣金任务异常: {e}")
        raise self.retry(exc=e)
