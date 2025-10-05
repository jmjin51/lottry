"""
投注管理器
"""
from django.db import models, transaction
from django.utils import timezone
from decimal import Decimal
from .models import Bet, BetType, BetSelection, BetLimit, BetStatistics, Order
from .validators import BetValidator, BetSettlementValidator, BetLimitValidator
from apps.users.models import User
import logging
import uuid

logger = logging.getLogger('lottery_django.betting')


class BetManager:
    """投注管理器"""
    
    def __init__(self):
        self.logger = logger
    
    def create_bet(self, user, bet_data):
        """创建投注"""
        try:
            with transaction.atomic():
                # 验证投注数据
                validator = BetValidator(user, bet_data)
                validator.validate()
                
                # 创建投注记录
                bet = self._create_bet_record(user, bet_data)
                
                # 创建投注选择
                self._create_bet_selections(bet, bet_data.get('selections', []))
                
                # 创建订单
                self._create_order(bet, bet_data)
                
                # 扣除用户余额
                self._deduct_user_balance(user, bet.bet_amount)
                
                # 更新投注限制
                self._update_bet_limits(user, bet)
                
                # 记录投注历史
                self._record_bet_history(bet, 'create', bet_data)
                
                self.logger.info(f"投注创建成功: {bet.bet_id}")
                return bet
        
        except Exception as e:
            self.logger.error(f"投注创建失败: {e}")
            raise
    
    def _create_bet_record(self, user, bet_data):
        """创建投注记录"""
        bet_type = BetType.objects.get(bet_type_id=bet_data['bet_type_id'])
        
        # 计算总赔率
        total_odds = self._calculate_total_odds(bet_data.get('selections', []))
        
        # 计算潜在奖金
        bet_amount = bet_data['bet_amount']
        potential_win = bet_amount * total_odds
        
        # 计算佣金
        commission = bet_amount * bet_type.commission_rate
        
        bet = Bet.objects.create(
            user=user,
            bet_type=bet_type,
            bet_amount=bet_amount,
            potential_win=potential_win,
            total_odds=total_odds,
            commission=commission,
            selections=bet_data.get('selections', []),
            bet_slip=bet_data.get('bet_slip', {}),
            bet_status='pending',
            payment_status='pending'
        )
        
        return bet
    
    def _create_bet_selections(self, bet, selections_data):
        """创建投注选择"""
        for selection_data in selections_data:
            BetSelection.objects.create(
                bet=bet,
                market_id=selection_data['market_id'],
                bookmaker_id=selection_data['bookmaker_id'],
                match_id=selection_data['match_id'],
                sport_type=selection_data['sport_type'],
                selection_name=selection_data['selection_name'],
                selection_odds=selection_data['odds'],
                selection_data=selection_data
            )
    
    def _create_order(self, bet, bet_data):
        """创建订单"""
        order_data = {
            'bet_id': str(bet.bet_id),
            'bet_amount': bet.bet_amount,
            'total_odds': bet.total_odds,
            'potential_win': bet.potential_win
        }
        
        Order.objects.create(
            user=bet.user,
            order_type='bet',
            order_status='pending',
            amount=bet.bet_amount,
            fee=bet.commission,
            total_amount=bet.bet_amount + bet.commission,
            bet=bet,
            order_data=order_data
        )
    
    def _deduct_user_balance(self, user, amount):
        """扣除用户余额"""
        if user.money < amount:
            raise ValueError("用户余额不足")
        
        user.money -= amount
        user.save(update_fields=['money'])
        
        # 记录资金流水
        from apps.users.models import UserMoneyLog
        UserMoneyLog.objects.create(
            user=user,
            type='bet',
            amount=-amount,
            balance=user.money,
            remark=f'投注扣除: {amount}元'
        )
    
    def _update_bet_limits(self, user, bet):
        """更新投注限制"""
        bet_type = bet.bet_type
        
        # 更新每日限制
        daily_limit = BetLimit.objects.filter(
            user=user,
            bet_type=bet_type,
            limit_type='daily',
            period_start__lte=timezone.now(),
            period_end__gte=timezone.now()
        ).first()
        
        if daily_limit:
            daily_limit.used_amount += bet.bet_amount
            daily_limit.calculate_remaining_amount()
            daily_limit.save()
        
        # 更新每周限制
        weekly_limit = BetLimit.objects.filter(
            user=user,
            bet_type=bet_type,
            limit_type='weekly',
            period_start__lte=timezone.now(),
            period_end__gte=timezone.now()
        ).first()
        
        if weekly_limit:
            weekly_limit.used_amount += bet.bet_amount
            weekly_limit.calculate_remaining_amount()
            weekly_limit.save()
        
        # 更新每月限制
        monthly_limit = BetLimit.objects.filter(
            user=user,
            bet_type=bet_type,
            limit_type='monthly',
            period_start__lte=timezone.now(),
            period_end__gte=timezone.now()
        ).first()
        
        if monthly_limit:
            monthly_limit.used_amount += bet.bet_amount
            monthly_limit.calculate_remaining_amount()
            monthly_limit.save()
    
    def _record_bet_history(self, bet, action, data):
        """记录投注历史"""
        from .models import BetHistory
        BetHistory.objects.create(
            user=bet.user,
            bet=bet,
            action=action,
            new_data=data
        )
    
    def _calculate_total_odds(self, selections):
        """计算总赔率"""
        if not selections:
            return Decimal('1.00')
        
        total_odds = Decimal('1.00')
        for selection in selections:
            odds = Decimal(str(selection.get('odds', 1.0)))
            total_odds *= odds
        
        return total_odds
    
    def accept_bet(self, bet, operator=None):
        """接受投注"""
        try:
            with transaction.atomic():
                if bet.bet_status != 'pending':
                    raise ValueError("只能接受待处理的投注")
                
                bet.bet_status = 'accepted'
                bet.accept_time = timezone.now()
                bet.save()
                
                # 更新订单状态
                order = Order.objects.get(bet=bet)
                order.order_status = 'completed'
                order.complete_time = timezone.now()
                order.save()
                
                # 记录历史
                self._record_bet_history(bet, 'accept', {'operator': str(operator) if operator else None})
                
                self.logger.info(f"投注接受成功: {bet.bet_id}")
                return bet
        
        except Exception as e:
            self.logger.error(f"投注接受失败: {e}")
            raise
    
    def reject_bet(self, bet, reason, operator=None):
        """拒绝投注"""
        try:
            with transaction.atomic():
                if bet.bet_status != 'pending':
                    raise ValueError("只能拒绝待处理的投注")
                
                bet.bet_status = 'rejected'
                bet.reject_time = timezone.now()
                bet.reject_reason = reason
                bet.save()
                
                # 退还用户余额
                self._refund_user_balance(bet.user, bet.bet_amount)
                
                # 更新订单状态
                order = Order.objects.get(bet=bet)
                order.order_status = 'cancelled'
                order.save()
                
                # 记录历史
                self._record_bet_history(bet, 'reject', {'reason': reason, 'operator': str(operator) if operator else None})
                
                self.logger.info(f"投注拒绝成功: {bet.bet_id}")
                return bet
        
        except Exception as e:
            self.logger.error(f"投注拒绝失败: {e}")
            raise
    
    def cancel_bet(self, bet, reason, operator=None):
        """取消投注"""
        try:
            with transaction.atomic():
                if bet.bet_status not in ['pending', 'accepted']:
                    raise ValueError("只能取消待处理或已接受的投注")
                
                bet.bet_status = 'cancelled'
                bet.cancel_time = timezone.now()
                bet.notes = reason
                bet.save()
                
                # 退还用户余额
                self._refund_user_balance(bet.user, bet.bet_amount)
                
                # 更新订单状态
                order = Order.objects.get(bet=bet)
                order.order_status = 'cancelled'
                order.save()
                
                # 记录历史
                self._record_bet_history(bet, 'cancel', {'reason': reason, 'operator': str(operator) if operator else None})
                
                self.logger.info(f"投注取消成功: {bet.bet_id}")
                return bet
        
        except Exception as e:
            self.logger.error(f"投注取消失败: {e}")
            raise
    
    def _refund_user_balance(self, user, amount):
        """退还用户余额"""
        user.money += amount
        user.save(update_fields=['money'])
        
        # 记录资金流水
        from apps.users.models import UserMoneyLog
        UserMoneyLog.objects.create(
            user=user,
            type='refund',
            amount=amount,
            balance=user.money,
            remark=f'投注退款: {amount}元'
        )
    
    def settle_bet(self, bet, settlement_data):
        """结算投注"""
        try:
            with transaction.atomic():
                # 验证结算数据
                validator = BetSettlementValidator(bet)
                validator.validate()
                
                # 计算结算金额
                settled_amount = self._calculate_settled_amount(bet, settlement_data)
                
                # 更新投注状态
                bet.bet_status = 'settled'
                bet.settled_amount = settled_amount
                bet.settled_time = timezone.now()
                bet.settlement_data = settlement_data
                bet.save()
                
                # 更新投注选择状态
                self._update_selection_status(bet, settlement_data)
                
                # 处理奖金发放
                if settled_amount > 0:
                    self._pay_winnings(bet.user, settled_amount)
                    bet.bet_status = 'won'
                else:
                    bet.bet_status = 'lost'
                
                bet.save()
                
                # 更新统计
                self._update_bet_statistics(bet)
                
                # 记录历史
                self._record_bet_history(bet, 'settle', settlement_data)
                
                self.logger.info(f"投注结算成功: {bet.bet_id}, 结算金额: {settled_amount}")
                return bet
        
        except Exception as e:
            self.logger.error(f"投注结算失败: {e}")
            raise
    
    def _calculate_settled_amount(self, bet, settlement_data):
        """计算结算金额"""
        # 这里实现具体的结算逻辑
        # 根据比赛结果和投注选择计算结算金额
        return Decimal('0.00')
    
    def _update_selection_status(self, bet, settlement_data):
        """更新选择状态"""
        for selection in bet.bet_selections.all():
            # 根据结算数据更新选择状态
            selection.selection_status = 'settled'
            selection.settled_time = timezone.now()
            selection.save()
    
    def _pay_winnings(self, user, amount):
        """发放奖金"""
        user.money += amount
        user.save(update_fields=['money'])
        
        # 记录资金流水
        from apps.users.models import UserMoneyLog
        UserMoneyLog.objects.create(
            user=user,
            type='win',
            amount=amount,
            balance=user.money,
            remark=f'投注中奖: {amount}元'
        )
    
    def _update_bet_statistics(self, bet):
        """更新投注统计"""
        # 更新用户投注统计
        self._update_user_statistics(bet.user, bet)
    
    def _update_user_statistics(self, user, bet):
        """更新用户统计"""
        # 获取当前统计周期
        now = timezone.now()
        
        # 更新每日统计
        daily_stats = BetStatistics.objects.filter(
            user=user,
            statistics_type='daily',
            period_start__date=now.date()
        ).first()
        
        if not daily_stats:
            daily_stats = BetStatistics.objects.create(
                user=user,
                statistics_type='daily',
                period_start=now.replace(hour=0, minute=0, second=0, microsecond=0),
                period_end=now.replace(hour=23, minute=59, second=59, microsecond=999999)
            )
        
        # 更新统计数据
        daily_stats.total_bets += 1
        daily_stats.total_amount += bet.bet_amount
        
        if bet.bet_status == 'won':
            daily_stats.total_wins += 1
            daily_stats.total_win_amount += bet.settled_amount
        else:
            daily_stats.total_losses += 1
            daily_stats.total_loss_amount += bet.bet_amount
        
        daily_stats.calculate_win_rate()
        daily_stats.calculate_profit_loss()
        daily_stats.save()


class BetTypeManager:
    """投注类型管理器"""
    
    def __init__(self):
        self.logger = logger
    
    def get_active_bet_types(self, sport_type=None):
        """获取活跃的投注类型"""
        queryset = BetType.objects.filter(is_active=True)
        
        if sport_type:
            queryset = queryset.filter(sport_type=sport_type)
        
        return queryset.order_by('sort_order', 'name')
    
    def create_bet_type(self, bet_type_data):
        """创建投注类型"""
        try:
            bet_type = BetType.objects.create(**bet_type_data)
            self.logger.info(f"投注类型创建成功: {bet_type.bet_type_id}")
            return bet_type
        except Exception as e:
            self.logger.error(f"投注类型创建失败: {e}")
            raise
    
    def update_bet_type(self, bet_type, bet_type_data):
        """更新投注类型"""
        try:
            for key, value in bet_type_data.items():
                setattr(bet_type, key, value)
            bet_type.save()
            self.logger.info(f"投注类型更新成功: {bet_type.bet_type_id}")
            return bet_type
        except Exception as e:
            self.logger.error(f"投注类型更新失败: {e}")
            raise
    
    def deactivate_bet_type(self, bet_type):
        """停用投注类型"""
        try:
            bet_type.is_active = False
            bet_type.save()
            self.logger.info(f"投注类型停用成功: {bet_type.bet_type_id}")
            return bet_type
        except Exception as e:
            self.logger.error(f"投注类型停用失败: {e}")
            raise


class BetLimitManager:
    """投注限制管理器"""
    
    def __init__(self):
        self.logger = logger
    
    def create_bet_limit(self, user, bet_type, limit_type, max_amount, period_start, period_end):
        """创建投注限制"""
        try:
            bet_limit = BetLimit.objects.create(
                user=user,
                bet_type=bet_type,
                limit_type=limit_type,
                max_amount=max_amount,
                used_amount=Decimal('0.00'),
                remaining_amount=max_amount,
                period_start=period_start,
                period_end=period_end
            )
            self.logger.info(f"投注限制创建成功: {bet_limit.limit_id}")
            return bet_limit
        except Exception as e:
            self.logger.error(f"投注限制创建失败: {e}")
            raise
    
    def update_bet_limit(self, bet_limit, max_amount):
        """更新投注限制"""
        try:
            bet_limit.max_amount = max_amount
            bet_limit.calculate_remaining_amount()
            bet_limit.save()
            self.logger.info(f"投注限制更新成功: {bet_limit.limit_id}")
            return bet_limit
        except Exception as e:
            self.logger.error(f"投注限制更新失败: {e}")
            raise
    
    def check_bet_limit(self, user, bet_type, bet_amount):
        """检查投注限制"""
        try:
            validator = BetLimitValidator(user, bet_type, bet_amount)
            validator.validate()
            return True
        except Exception as e:
            self.logger.warning(f"投注限制检查失败: {e}")
            return False
    
    def get_user_limits(self, user, limit_type=None):
        """获取用户限制"""
        queryset = BetLimit.objects.filter(user=user)
        
        if limit_type:
            queryset = queryset.filter(limit_type=limit_type)
        
        return queryset.order_by('-create_time')


class BetStatisticsManager:
    """投注统计管理器"""
    
    def __init__(self):
        self.logger = logger
    
    def get_user_statistics(self, user, statistics_type, period_start, period_end):
        """获取用户统计"""
        try:
            stats = BetStatistics.objects.get(
                user=user,
                statistics_type=statistics_type,
                period_start=period_start,
                period_end=period_end
            )
            return stats
        except BetStatistics.DoesNotExist:
            return None
    
    def create_user_statistics(self, user, statistics_type, period_start, period_end):
        """创建用户统计"""
        try:
            stats = BetStatistics.objects.create(
                user=user,
                statistics_type=statistics_type,
                period_start=period_start,
                period_end=period_end
            )
            self.logger.info(f"用户统计创建成功: {user.username} - {statistics_type}")
            return stats
        except Exception as e:
            self.logger.error(f"用户统计创建失败: {e}")
            raise
    
    def update_user_statistics(self, user, statistics_type, period_start, period_end, bet_data):
        """更新用户统计"""
        try:
            stats = self.get_user_statistics(user, statistics_type, period_start, period_end)
            
            if not stats:
                stats = self.create_user_statistics(user, statistics_type, period_start, period_end)
            
            # 更新统计数据
            stats.total_bets += 1
            stats.total_amount += bet_data['bet_amount']
            
            if bet_data['bet_status'] == 'won':
                stats.total_wins += 1
                stats.total_win_amount += bet_data['settled_amount']
            else:
                stats.total_losses += 1
                stats.total_loss_amount += bet_data['bet_amount']
            
            stats.calculate_win_rate()
            stats.calculate_profit_loss()
            stats.save()
            
            self.logger.info(f"用户统计更新成功: {user.username} - {statistics_type}")
            return stats
        
        except Exception as e:
            self.logger.error(f"用户统计更新失败: {e}")
            raise
