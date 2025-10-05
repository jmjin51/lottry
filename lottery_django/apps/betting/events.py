"""
投注事件处理函数
"""
from decimal import Decimal
import logging

logger = logging.getLogger('lottery_django.events')

def trigger_betting_method_commission_calculation(betting_method_id: str, user_id: int, 
                                              winning_amount: Decimal, related_id: str = None, 
                                              related_type: str = None):
    """
    触发投注方式佣金计算
    """
    from .tasks import calculate_betting_method_commission_task
    
    try:
        logger.info(f"触发投注方式佣金计算: 投注方式{betting_method_id}, 用户{user_id}, 中奖金额{winning_amount}")
        
        calculate_betting_method_commission_task.delay(
            betting_method_id=betting_method_id,
            user_id=user_id,
            winning_amount=winning_amount,
            related_id=related_id,
            related_type=related_type
        )
        
        logger.info(f"投注方式佣金计算任务已启动")
        
    except Exception as e:
        logger.error(f"触发投注方式佣金计算失败: {e}")

def trigger_commission_deduction_from_winning(winning_amount: Decimal, betting_method_id: str, 
                                          user_id: int, related_id: str = None, 
                                          related_type: str = None):
    """
    触发从中奖金额扣除佣金
    """
    from .tasks import deduct_commission_from_winning_task
    
    try:
        logger.info(f"触发从中奖金额扣除佣金: 中奖金额{winning_amount}, 投注方式{betting_method_id}, 用户{user_id}")
        
        deduct_commission_from_winning_task.delay(
            winning_amount=winning_amount,
            betting_method_id=betting_method_id,
            user_id=user_id,
            related_id=related_id,
            related_type=related_type
        )
        
        logger.info(f"从中奖金额扣除佣金任务已启动")
        
    except Exception as e:
        logger.error(f"触发从中奖金额扣除佣金失败: {e}")

def trigger_follow_order_commission_calculation(follow_order_id: int, winning_amount: Decimal):
    """
    触发跟单佣金计算
    """
    from .tasks import calculate_follow_order_commission_task
    
    try:
        logger.info(f"触发跟单佣金计算: 跟单{follow_order_id}, 中奖金额{winning_amount}")
        
        calculate_follow_order_commission_task.delay(
            follow_order_id=follow_order_id,
            winning_amount=winning_amount
        )
        
        logger.info(f"跟单佣金计算任务已启动")
        
    except Exception as e:
        logger.error(f"触发跟单佣金计算失败: {e}")

def handle_betting_winning(betting_id: int, winning_amount: Decimal, betting_method_id: str = None):
    """
    处理投注中奖事件
    """
    try:
        from .models import Bet
        
        # 获取投注信息
        bet = Bet.objects.get(id=betting_id)
        user_id = bet.user.id
        
        # 如果有投注方式ID，使用投注方式佣金计算
        if betting_method_id:
            trigger_betting_method_commission_calculation(
                betting_method_id=betting_method_id,
                user_id=user_id,
                winning_amount=winning_amount,
                related_id=str(betting_id),
                related_type='bet'
            )
        else:
            # 否则使用默认的佣金计算
            trigger_commission_deduction_from_winning(
                winning_amount=winning_amount,
                betting_method_id=betting_method_id or 'default',
                user_id=user_id,
                related_id=str(betting_id),
                related_type='bet'
            )
            
    except Exception as e:
        logger.error(f"处理投注中奖事件失败: {e}")

def handle_follow_order_winning(follow_order_id: int, winning_amount: Decimal):
    """
    处理跟单中奖事件
    """
    try:
        trigger_follow_order_commission_calculation(
            follow_order_id=follow_order_id,
            winning_amount=winning_amount
        )
        
    except Exception as e:
        logger.error(f"处理跟单中奖事件失败: {e}")

def handle_group_buying_winning(group_buying_id: int, winning_amount: Decimal):
    """
    处理合买中奖事件
    """
    try:
        from .tasks import (
            calculate_group_buying_commission_task,
            distribute_group_buying_winnings_with_commission_task
        )
        
        logger.info(f"处理合买中奖事件: 合买{group_buying_id}, 中奖金额{winning_amount}")
        
        # 启动合买佣金计算任务
        calculate_group_buying_commission_task.delay(
            group_buying_id=group_buying_id,
            winning_amount=winning_amount
        )
        
        # 启动合买奖金分配并扣除佣金任务
        distribute_group_buying_winnings_with_commission_task.delay(
            group_buying_id=group_buying_id,
            winning_amount=winning_amount
        )
        
        logger.info(f"合买中奖事件处理任务已启动")
        
    except Exception as e:
        logger.error(f"处理合买中奖事件失败: {e}")
