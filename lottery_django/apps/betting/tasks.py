"""
投注方式相关的异步任务
"""
from celery import shared_task
from django.utils import timezone
from django.db import transaction
from decimal import Decimal
import logging
from typing import Dict, Any, List

from .models import BettingMethod, BettingMethodCommission, FollowOrder

logger = logging.getLogger('lottery_django.betting_tasks')

@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def calculate_betting_method_commission_task(self, betting_method_id: str, user_id: int, 
                                        winning_amount: Decimal, related_id: str = None, 
                                        related_type: str = None):
    """
    计算投注方式佣金任务
    """
    try:
        logger.info(f"开始计算投注方式佣金: 投注方式{betting_method_id}, 用户{user_id}, 中奖金额{winning_amount}")
        
        with transaction.atomic():
            # 获取投注方式
            betting_method = BettingMethod.objects.get(method_id=betting_method_id)
            
            # 计算佣金
            commission_rate = betting_method.default_commission_rate
            commission_amount = winning_amount * commission_rate
            
            # 创建佣金记录
            commission = BettingMethodCommission.objects.create(
                betting_method=betting_method,
                user_id=user_id,
                base_amount=winning_amount,
                commission_rate=commission_rate,
                commission_amount=commission_amount,
                status='pending',
                related_id=related_id,
                related_type=related_type
            )
            
            logger.info(f"投注方式佣金计算完成: {commission.commission_id}")
            return str(commission.commission_id)
            
    except Exception as e:
        logger.error(f"计算投注方式佣金任务失败: {e}")
        raise self.retry(exc=e)

@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def deduct_commission_from_winning_task(self, winning_amount: Decimal, betting_method_id: str, 
                                    user_id: int, related_id: str = None, 
                                    related_type: str = None):
    """
    从中奖金额扣除佣金任务
    """
    try:
        logger.info(f"开始从中奖金额扣除佣金: 中奖金额{winning_amount}, 投注方式{betting_method_id}, 用户{user_id}")
        
        with transaction.atomic():
            # 获取投注方式
            betting_method = BettingMethod.objects.get(method_id=betting_method_id)
            
            # 计算佣金
            commission_rate = betting_method.default_commission_rate
            commission_amount = winning_amount * commission_rate
            actual_amount = winning_amount - commission_amount
            
            # 创建佣金记录
            commission = BettingMethodCommission.objects.create(
                betting_method=betting_method,
                user_id=user_id,
                base_amount=winning_amount,
                commission_rate=commission_rate,
                commission_amount=commission_amount,
                status='settled',
                related_id=related_id,
                related_type=related_type,
                settle_time=timezone.now(),
                settle_remark='自动扣除佣金'
            )
            
            # 更新用户余额
            from apps.payments.balance_service import BalanceService
            balance_service = BalanceService()
            balance_service.add_balance(
                user_id=user_id,
                amount=actual_amount,
                balance_type='winning',
                source='commission_deduction',
                description=f'中奖金额扣除佣金: {actual_amount}'
            )
            
            logger.info(f"从中奖金额扣除佣金完成: {commission.commission_id}")
            return str(commission.commission_id)
            
    except Exception as e:
        logger.error(f"从中奖金额扣除佣金任务失败: {e}")
        raise self.retry(exc=e)

@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def calculate_follow_order_commission_task(self, follow_order_id: int, winning_amount: Decimal):
    """
    计算跟单佣金任务
    """
    try:
        logger.info(f"开始计算跟单佣金: 跟单{follow_order_id}, 中奖金额{winning_amount}")
        
        with transaction.atomic():
            # 获取跟单信息
            follow_order = FollowOrder.objects.get(id=follow_order_id)
            
            # 计算佣金
            commission_rate = follow_order.commission_rate
            commission_amount = winning_amount * commission_rate
            actual_amount = winning_amount - commission_amount
            
            # 创建佣金记录
            commission = BettingMethodCommission.objects.create(
                betting_method=follow_order.betting_method,
                user=follow_order.follower,
                base_amount=winning_amount,
                commission_rate=commission_rate,
                commission_amount=commission_amount,
                status='settled',
                related_id=str(follow_order_id),
                related_type='follow_order',
                settle_time=timezone.now(),
                settle_remark='跟单佣金'
            )
            
            # 更新用户余额
            from apps.payments.balance_service import BalanceService
            balance_service = BalanceService()
            
            # 给跟单者添加实际金额
            balance_service.add_balance(
                user_id=follow_order.follower.id,
                amount=actual_amount,
                balance_type='winning',
                source='follow_order_winning',
                description=f'跟单中奖金额: {actual_amount}'
            )
            
            # 给发起者添加佣金
            balance_service.add_balance(
                user_id=follow_order.initiator.id,
                amount=commission_amount,
                balance_type='commission',
                source='follow_order_commission',
                description=f'跟单佣金: {commission_amount}'
            )
            
            logger.info(f"跟单佣金计算完成: {commission.commission_id}")
            return str(commission.commission_id)
            
    except Exception as e:
        logger.error(f"计算跟单佣金任务失败: {e}")
        raise self.retry(exc=e)

@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def settle_betting_method_commission_task(self, commission_id: str):
    """
    结算投注方式佣金任务
    """
    try:
        logger.info(f"开始结算投注方式佣金: {commission_id}")
        
        with transaction.atomic():
            # 获取佣金记录
            commission = BettingMethodCommission.objects.get(commission_id=commission_id)
            
            # 如果已经结算，直接返回
            if commission.status != 'pending':
                logger.info(f"佣金记录已结算: {commission_id}")
                return str(commission_id)
            
            # 更新佣金状态
            commission.status = 'settled'
            commission.settle_time = timezone.now()
            commission.settle_remark = '自动结算'
            commission.save()
            
            # 更新用户余额
            from apps.payments.balance_service import BalanceService
            balance_service = BalanceService()
            balance_service.add_balance(
                user_id=commission.user.id,
                amount=commission.commission_amount,
                balance_type='commission',
                source='commission_settlement',
                description=f'佣金结算: {commission.commission_amount}'
            )
            
            logger.info(f"投注方式佣金结算完成: {commission_id}")
            return str(commission_id)
            
    except Exception as e:
        logger.error(f"结算投注方式佣金任务失败: {e}")
        raise self.retry(exc=e)

@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def calculate_group_buying_commission_task(self, group_buying_id: int, winning_amount: Decimal):
    """
    计算合买佣金任务
    """
    try:
        logger.info(f"开始计算合买佣金: 合买{group_buying_id}, 中奖金额{winning_amount}")
        
        with transaction.atomic():
            from apps.group_buying.models import GroupBuying
            
            # 获取合买信息
            group_buying = GroupBuying.objects.get(id=group_buying_id)
            
            # 计算佣金
            commission_rate = group_buying.commission_rate
            commission_amount = winning_amount * commission_rate
            
            # 创建佣金记录
            commission = BettingMethodCommission.objects.create(
                betting_method=group_buying.betting_method,
                user=group_buying.initiator,
                base_amount=winning_amount,
                commission_rate=commission_rate,
                commission_amount=commission_amount,
                status='settled',
                related_id=str(group_buying_id),
                related_type='group_buying',
                settle_time=timezone.now(),
                settle_remark='合买佣金'
            )
            
            logger.info(f"合买佣金计算完成: {commission.commission_id}")
            return str(commission.commission_id)
            
    except Exception as e:
        logger.error(f"计算合买佣金任务失败: {e}")
        raise self.retry(exc=e)

@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def distribute_group_buying_winnings_with_commission_task(self, group_buying_id: int, winning_amount: Decimal):
    """
    分配合买奖金并扣除佣金任务
    """
    try:
        logger.info(f"开始分配合买奖金并扣除佣金: 合买{group_buying_id}, 中奖金额{winning_amount}")
        
        with transaction.atomic():
            from apps.group_buying.models import GroupBuying, GroupBuyingParticipant
            
            # 获取合买信息
            group_buying = GroupBuying.objects.get(id=group_buying_id)
            
            # 计算佣金
            commission_rate = group_buying.commission_rate
            commission_amount = winning_amount * commission_rate
            actual_amount = winning_amount - commission_amount
            
            # 获取所有参与者
            participants = GroupBuyingParticipant.objects.filter(
                group_buying=group_buying,
                status='confirmed'
            )
            
            # 计算每份金额
            total_shares = sum(p.shares for p in participants)
            amount_per_share = actual_amount / total_shares
            
            # 分配奖金
            from apps.payments.balance_service import BalanceService
            balance_service = BalanceService()
            
            for participant in participants:
                participant_amount = amount_per_share * participant.shares
                
                # 给参与者添加奖金
                balance_service.add_balance(
                    user_id=participant.user.id,
                    amount=participant_amount,
                    balance_type='winning',
                    source='group_buying_winning',
                    description=f'合买中奖金额: {participant_amount}'
                )
            
            # 给发起者添加佣金
            balance_service.add_balance(
                user_id=group_buying.initiator.id,
                amount=commission_amount,
                balance_type='commission',
                source='group_buying_commission',
                description=f'合买佣金: {commission_amount}'
            )
            
            logger.info(f"合买奖金分配完成: {group_buying_id}")
            return {
                'group_buying_id': group_buying_id,
                'winning_amount': float(winning_amount),
                'commission_amount': float(commission_amount),
                'actual_amount': float(actual_amount),
                'participants_count': participants.count(),
                'amount_per_share': float(amount_per_share)
            }
            
    except Exception as e:
        logger.error(f"分配合买奖金任务失败: {e}")
        raise self.retry(exc=e)