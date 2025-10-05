"""
赔率服务
"""
from django.utils import timezone
from django.db import models
from decimal import Decimal
from .models import BetType, BetSelection
from .calculators import (
    OddsCalculatorFactory, MarketOddsCalculator, DynamicOddsCalculator,
    OddsValidator, OddsHistoryManager
)
from apps.sports.models import FootballMatch, BasketballMatch, Market, Bookmaker
from apps.cache.decorators import cache_match
import logging
import json

logger = logging.getLogger('lottery_django.betting')


class OddsService:
    """赔率服务"""
    
    def __init__(self):
        self.logger = logger
        self.calculator_factory = OddsCalculatorFactory()
        self.market_calculator = MarketOddsCalculator()
        self.dynamic_calculator = DynamicOddsCalculator()
        self.validator = OddsValidator()
        self.history_manager = OddsHistoryManager()
    
    def calculate_bet_odds(self, selections, bet_type):
        """计算投注赔率"""
        try:
            # 验证投注选择
            validation_errors = self.validator.validate_bet_odds(selections, bet_type)
            if validation_errors:
                raise ValueError(f"投注验证失败: {validation_errors}")
            
            # 计算赔率
            calculator = self.calculator_factory.get_calculator(bet_type)
            total_odds = calculator.calculate_odds(selections, bet_type)
            
            self.logger.info(f"投注赔率计算成功: {bet_type}, 总赔率: {total_odds}")
            
            return total_odds
        
        except Exception as e:
            self.logger.error(f"计算投注赔率失败: {e}")
            raise
    
    def calculate_potential_win(self, bet_amount, selections, bet_type):
        """计算潜在奖金"""
        try:
            total_odds = self.calculate_bet_odds(selections, bet_type)
            potential_win = bet_amount * total_odds
            
            self.logger.info(f"潜在奖金计算成功: {bet_amount} * {total_odds} = {potential_win}")
            
            return potential_win
        
        except Exception as e:
            self.logger.error(f"计算潜在奖金失败: {e}")
            raise
    
    def calculate_commission(self, bet_amount, bet_type_id):
        """计算佣金"""
        try:
            bet_type = BetType.objects.get(bet_type_id=bet_type_id)
            commission = bet_amount * bet_type.commission_rate
            
            self.logger.info(f"佣金计算成功: {bet_amount} * {bet_type.commission_rate} = {commission}")
            
            return commission
        
        except BetType.DoesNotExist:
            raise ValueError("投注类型不存在")
        except Exception as e:
            self.logger.error(f"计算佣金失败: {e}")
            raise
    
    def update_market_odds(self, market_id, bookmaker_id, match_id, sport_type, new_odds):
        """更新市场赔率"""
        try:
            # 获取相关对象
            market = Market.objects.get(market_id=market_id)
            bookmaker = Bookmaker.objects.get(bookmaker_id=bookmaker_id)
            
            if sport_type == 'football':
                match = FootballMatch.objects.get(match_id=match_id)
            elif sport_type == 'basketball':
                match = BasketballMatch.objects.get(match_id=match_id)
            else:
                raise ValueError(f"不支持的运动类型: {sport_type}")
            
            # 获取当前赔率
            current_odds = self.get_current_odds(market, bookmaker, match)
            
            # 记录赔率变化
            if current_odds != new_odds:
                self.history_manager.record_odds_change(
                    market, bookmaker, match, current_odds, new_odds
                )
            
            # 更新赔率
            self._update_odds_in_cache(market, bookmaker, match, new_odds)
            
            self.logger.info(f"市场赔率更新成功: {market.name} - {bookmaker.name}")
            
            return True
        
        except Exception as e:
            self.logger.error(f"更新市场赔率失败: {e}")
            raise
    
    def get_current_odds(self, market, bookmaker, match):
        """获取当前赔率"""
        try:
            # 从缓存获取赔率
            cache_key = f"odds:{market.market_id}:{bookmaker.bookmaker_id}:{match.match_id}"
            
            # 这里应该从缓存获取，暂时返回默认值
            return {}
        
        except Exception as e:
            self.logger.error(f"获取当前赔率失败: {e}")
            return {}
    
    def _update_odds_in_cache(self, market, bookmaker, match, new_odds):
        """更新缓存中的赔率"""
        try:
            cache_key = f"odds:{market.market_id}:{bookmaker.bookmaker_id}:{match.match_id}"
            
            # 这里应该更新缓存，暂时跳过
            pass
        
        except Exception as e:
            self.logger.error(f"更新缓存赔率失败: {e}")
    
    def get_market_odds(self, market_id, bookmaker_id, match_id, sport_type):
        """获取市场赔率"""
        try:
            # 获取相关对象
            market = Market.objects.get(market_id=market_id)
            bookmaker = Bookmaker.objects.get(bookmaker_id=bookmaker_id)
            
            if sport_type == 'football':
                match = FootballMatch.objects.get(match_id=match_id)
            elif sport_type == 'basketball':
                match = BasketballMatch.objects.get(match_id=match_id)
            else:
                raise ValueError(f"不支持的运动类型: {sport_type}")
            
            # 计算动态赔率
            odds = self.dynamic_calculator.calculate_dynamic_odds(market, bookmaker, match)
            
            self.logger.info(f"获取市场赔率成功: {market.name} - {bookmaker.name}")
            
            return odds
        
        except Exception as e:
            self.logger.error(f"获取市场赔率失败: {e}")
            raise
    
    def get_odds_history(self, market_id, bookmaker_id, match_id, limit=100):
        """获取赔率历史"""
        try:
            # 获取相关对象
            market = Market.objects.get(market_id=market_id)
            bookmaker = Bookmaker.objects.get(bookmaker_id=bookmaker_id)
            
            # 获取比赛对象
            try:
                match = FootballMatch.objects.get(match_id=match_id)
            except FootballMatch.DoesNotExist:
                try:
                    match = BasketballMatch.objects.get(match_id=match_id)
                except BasketballMatch.DoesNotExist:
                    raise ValueError("比赛不存在")
            
            # 获取赔率历史
            history = self.history_manager.get_odds_history(market, bookmaker, match, limit)
            
            self.logger.info(f"获取赔率历史成功: {market.name} - {bookmaker.name}")
            
            return history
        
        except Exception as e:
            self.logger.error(f"获取赔率历史失败: {e}")
            raise
    
    def get_odds_trend(self, market_id, bookmaker_id, match_id):
        """获取赔率趋势"""
        try:
            # 获取相关对象
            market = Market.objects.get(market_id=market_id)
            bookmaker = Bookmaker.objects.get(bookmaker_id=bookmaker_id)
            
            # 获取比赛对象
            try:
                match = FootballMatch.objects.get(match_id=match_id)
            except FootballMatch.DoesNotExist:
                try:
                    match = BasketballMatch.objects.get(match_id=match_id)
                except BasketballMatch.DoesNotExist:
                    raise ValueError("比赛不存在")
            
            # 获取赔率趋势
            trend = self.history_manager.get_odds_trend(market, bookmaker, match)
            
            self.logger.info(f"获取赔率趋势成功: {market.name} - {bookmaker.name}, 趋势: {trend}")
            
            return trend
        
        except Exception as e:
            self.logger.error(f"获取赔率趋势失败: {e}")
            raise
    
    def validate_odds(self, odds, bet_type_id=None):
        """验证赔率"""
        try:
            errors = self.validator.validate_odds(odds, bet_type_id)
            
            if errors:
                self.logger.warning(f"赔率验证失败: {errors}")
                return False, errors
            
            self.logger.info(f"赔率验证成功: {odds}")
            return True, []
        
        except Exception as e:
            self.logger.error(f"赔率验证异常: {e}")
            return False, [str(e)]
    
    def calculate_bet_summary(self, bet_amount, selections, bet_type_id):
        """计算投注摘要"""
        try:
            # 获取投注类型
            bet_type = BetType.objects.get(bet_type_id=bet_type_id)
            
            # 计算总赔率
            total_odds = self.calculate_bet_odds(selections, bet_type.bet_type)
            
            # 计算潜在奖金
            potential_win = self.calculate_potential_win(bet_amount, selections, bet_type.bet_type)
            
            # 计算佣金
            commission = self.calculate_commission(bet_amount, bet_type_id)
            
            # 计算净收益
            net_profit = potential_win - bet_amount - commission
            
            summary = {
                'bet_amount': bet_amount,
                'total_odds': total_odds,
                'potential_win': potential_win,
                'commission': commission,
                'net_profit': net_profit,
                'bet_type': bet_type.name,
                'selections_count': len(selections)
            }
            
            self.logger.info(f"投注摘要计算成功: {summary}")
            
            return summary
        
        except Exception as e:
            self.logger.error(f"计算投注摘要失败: {e}")
            raise


class RealTimeOddsService:
    """实时赔率服务"""
    
    def __init__(self):
        self.logger = logger
        self.odds_service = OddsService()
    
    def start_odds_monitoring(self, market_id, bookmaker_id, match_id, sport_type):
        """开始赔率监控"""
        try:
            # 这里实现赔率监控逻辑
            # 实际应用中可能需要使用WebSocket或定时任务
            
            self.logger.info(f"开始赔率监控: {market_id} - {bookmaker_id} - {match_id}")
            
            return True
        
        except Exception as e:
            self.logger.error(f"开始赔率监控失败: {e}")
            raise
    
    def stop_odds_monitoring(self, market_id, bookmaker_id, match_id, sport_type):
        """停止赔率监控"""
        try:
            # 这里实现停止赔率监控的逻辑
            
            self.logger.info(f"停止赔率监控: {market_id} - {bookmaker_id} - {match_id}")
            
            return True
        
        except Exception as e:
            self.logger.error(f"停止赔率监控失败: {e}")
            raise
    
    def get_live_odds(self, market_id, bookmaker_id, match_id, sport_type):
        """获取实时赔率"""
        try:
            # 获取市场赔率
            odds = self.odds_service.get_market_odds(market_id, bookmaker_id, match_id, sport_type)
            
            # 添加实时标识
            odds['live'] = True
            odds['timestamp'] = timezone.now().isoformat()
            
            self.logger.info(f"获取实时赔率成功: {market_id} - {bookmaker_id} - {match_id}")
            
            return odds
        
        except Exception as e:
            self.logger.error(f"获取实时赔率失败: {e}")
            raise
    
    def notify_odds_change(self, market_id, bookmaker_id, match_id, sport_type, old_odds, new_odds):
        """通知赔率变化"""
        try:
            # 这里实现赔率变化通知逻辑
            # 实际应用中可能需要使用WebSocket或消息队列
            
            self.logger.info(f"赔率变化通知: {market_id} - {bookmaker_id} - {match_id}")
            
            return True
        
        except Exception as e:
            self.logger.error(f"赔率变化通知失败: {e}")
            raise


class OddsNotificationService:
    """赔率通知服务"""
    
    def __init__(self):
        self.logger = logger
    
    def send_odds_change_notification(self, user_id, market_id, bookmaker_id, match_id, old_odds, new_odds):
        """发送赔率变化通知"""
        try:
            # 这里实现赔率变化通知逻辑
            # 实际应用中可能需要使用WebSocket、推送通知或邮件
            
            self.logger.info(f"发送赔率变化通知: 用户{user_id} - 市场{market_id}")
            
            return True
        
        except Exception as e:
            self.logger.error(f"发送赔率变化通知失败: {e}")
            raise
    
    def send_odds_alert(self, user_id, market_id, bookmaker_id, match_id, alert_type, message):
        """发送赔率提醒"""
        try:
            # 这里实现赔率提醒逻辑
            
            self.logger.info(f"发送赔率提醒: 用户{user_id} - 类型{alert_type}")
            
            return True
        
        except Exception as e:
            self.logger.error(f"发送赔率提醒失败: {e}")
            raise
    
    def subscribe_odds_updates(self, user_id, market_id, bookmaker_id, match_id):
        """订阅赔率更新"""
        try:
            # 这里实现赔率更新订阅逻辑
            
            self.logger.info(f"订阅赔率更新: 用户{user_id} - 市场{market_id}")
            
            return True
        
        except Exception as e:
            self.logger.error(f"订阅赔率更新失败: {e}")
            raise
    
    def unsubscribe_odds_updates(self, user_id, market_id, bookmaker_id, match_id):
        """取消订阅赔率更新"""
        try:
            # 这里实现取消赔率更新订阅的逻辑
            
            self.logger.info(f"取消订阅赔率更新: 用户{user_id} - 市场{market_id}")
            
            return True
        
        except Exception as e:
            self.logger.error(f"取消订阅赔率更新失败: {e}")
            raise


class BettingMethodService:
    """投注方式业务服务"""
    
    def __init__(self):
        self.logger = logger
    
    def create_betting_method(self, method_data):
        """
        创建投注方式
        
        Args:
            method_data: 投注方式数据
            
        Returns:
            创建结果
        """
        try:
            from .models import BettingMethod
            
            # 验证数据
            if not method_data.get('method_type'):
                raise ValueError("投注方式类型不能为空")
            
            if not method_data.get('name'):
                raise ValueError("投注方式名称不能为空")
            
            # 验证佣金比例
            min_rate = Decimal(str(method_data.get('min_commission_rate', '0.01')))
            max_rate = Decimal(str(method_data.get('max_commission_rate', '0.10')))
            default_rate = Decimal(str(method_data.get('default_commission_rate', '0.05')))
            
            if min_rate < Decimal('0.01') or min_rate > Decimal('0.10'):
                raise ValueError("最小佣金比例必须在1%-10%之间")
            
            if max_rate < Decimal('0.01') or max_rate > Decimal('0.10'):
                raise ValueError("最大佣金比例必须在1%-10%之间")
            
            if default_rate < min_rate or default_rate > max_rate:
                raise ValueError("默认佣金比例必须在最小和最大佣金比例之间")
            
            # 创建投注方式
            betting_method = BettingMethod.objects.create(
                method_type=method_data['method_type'],
                name=method_data['name'],
                description=method_data.get('description', ''),
                min_commission_rate=min_rate,
                max_commission_rate=max_rate,
                default_commission_rate=default_rate,
                platform_commission_rate=Decimal(str(method_data.get('platform_commission_rate', '0.10'))),
                sort_order=method_data.get('sort_order', 0),
                icon=method_data.get('icon', ''),
                is_active=method_data.get('is_active', True)
            )
            
            self.logger.info(f"投注方式创建成功: {betting_method.name} ({betting_method.method_type})")
            
            return {
                'success': True,
                'data': betting_method,
                'message': '投注方式创建成功'
            }
            
        except Exception as e:
            self.logger.error(f"创建投注方式失败: {e}")
            return {
                'success': False,
                'error': str(e),
                'message': '创建投注方式失败'
            }
    
    def set_commission_rate(self, betting_method_id, commission_rate, user_id=None):
        """
        设置佣金比例
        
        Args:
            betting_method_id: 投注方式ID
            commission_rate: 佣金比例
            user_id: 用户ID（可选）
            
        Returns:
            设置结果
        """
        try:
            from .models import BettingMethod, BettingMethodSetting
            
            betting_method = BettingMethod.objects.get(method_id=betting_method_id)
            commission_rate = Decimal(str(commission_rate))
            
            # 验证佣金比例范围
            if commission_rate < betting_method.min_commission_rate or commission_rate > betting_method.max_commission_rate:
                raise ValueError(f"佣金比例必须在{betting_method.min_commission_rate*100}%-{betting_method.max_commission_rate*100}%之间")
            
            # 更新或创建佣金设置
            setting, created = BettingMethodSetting.objects.update_or_create(
                betting_method=betting_method,
                setting_key='commission_rate',
                defaults={
                    'setting_type': 'commission',
                    'setting_value': str(commission_rate),
                    'setting_description': f'用户{user_id}设置的佣金比例' if user_id else '系统设置的佣金比例',
                    'is_active': True
                }
            )
            
            self.logger.info(f"佣金比例设置成功: {betting_method.name} -> {commission_rate*100}%")
            
            return {
                'success': True,
                'data': setting,
                'message': '佣金比例设置成功'
            }
            
        except Exception as e:
            self.logger.error(f"设置佣金比例失败: {e}")
            return {
                'success': False,
                'error': str(e),
                'message': '设置佣金比例失败'
            }
    
    def calculate_commission_from_winning(self, winning_amount, betting_method_id, user_id, related_id=None, related_type=None):
        """
        从中奖金额扣除佣金
        
        Args:
            winning_amount: 中奖金额
            betting_method_id: 投注方式ID
            user_id: 用户ID
            related_id: 关联ID
            related_type: 关联类型
            
        Returns:
            佣金计算结果
        """
        try:
            from .models import BettingMethod, BettingMethodCommission, BettingMethodSetting
            from apps.users.models import User
            
            betting_method = BettingMethod.objects.get(method_id=betting_method_id)
            user = User.objects.get(id=user_id)
            winning_amount = Decimal(str(winning_amount))
            
            if winning_amount <= 0:
                raise ValueError("中奖金额必须大于0")
            
            # 获取佣金比例设置
            try:
                setting = BettingMethodSetting.objects.get(
                    betting_method=betting_method,
                    setting_key='commission_rate',
                    is_active=True
                )
                commission_rate = Decimal(setting.setting_value)
            except BettingMethodSetting.DoesNotExist:
                # 使用默认佣金比例
                commission_rate = betting_method.default_commission_rate
            
            # 计算发起者佣金
            creator_commission = winning_amount * commission_rate
            creator_commission = creator_commission.quantize(Decimal('0.01'))
            
            # 计算平台佣金
            platform_commission = creator_commission * betting_method.platform_commission_rate
            platform_commission = platform_commission.quantize(Decimal('0.01'))
            
            # 实际给发起者的佣金（扣除平台佣金）
            actual_creator_commission = creator_commission - platform_commission
            
            # 创建佣金记录
            commission_record = BettingMethodCommission.objects.create(
                betting_method=betting_method,
                user=user,
                commission_type='creator_commission',
                base_amount=winning_amount,
                commission_rate=commission_rate,
                commission_amount=actual_creator_commission,
                related_id=related_id or '',
                related_type=related_type or '',
                remark=f'从中奖金额{winning_amount}扣除佣金，平台佣金{platform_commission}'
            )
            
            # 创建平台佣金记录
            platform_commission_record = BettingMethodCommission.objects.create(
                betting_method=betting_method,
                user=user,
                commission_type='platform_commission',
                base_amount=creator_commission,
                commission_rate=betting_method.platform_commission_rate,
                commission_amount=platform_commission,
                related_id=related_id or '',
                related_type=related_type or '',
                remark=f'平台从发起者佣金{creator_commission}中扣除'
            )
            
            self.logger.info(f"佣金计算完成: 中奖金额{winning_amount}, 发起者佣金{actual_creator_commission}, 平台佣金{platform_commission}")
            
            return {
                'success': True,
                'data': {
                    'winning_amount': float(winning_amount),
                    'creator_commission': float(actual_creator_commission),
                    'platform_commission': float(platform_commission),
                    'total_commission': float(creator_commission),
                    'net_amount': float(winning_amount - creator_commission),
                    'commission_records': [commission_record, platform_commission_record]
                },
                'message': '佣金计算成功'
            }
            
        except Exception as e:
            self.logger.error(f"计算佣金失败: {e}")
            return {
                'success': False,
                'error': str(e),
                'message': '计算佣金失败'
            }
    
    def get_betting_method_stats(self, betting_method_id=None):
        """
        获取投注方式统计信息
        
        Args:
            betting_method_id: 投注方式ID（可选）
            
        Returns:
            统计信息
        """
        try:
            from .models import BettingMethod, BettingMethodCommission
            
            if betting_method_id:
                betting_methods = BettingMethod.objects.filter(method_id=betting_method_id)
            else:
                betting_methods = BettingMethod.objects.all()
            
            stats = []
            for method in betting_methods:
                commissions = BettingMethodCommission.objects.filter(betting_method=method)
                
                total_commission = commissions.aggregate(
                    total=models.Sum('commission_amount')
                )['total'] or Decimal('0.00')
                
                creator_commission = commissions.filter(
                    commission_type='creator_commission'
                ).aggregate(
                    total=models.Sum('commission_amount')
                )['total'] or Decimal('0.00')
                
                platform_commission = commissions.filter(
                    commission_type='platform_commission'
                ).aggregate(
                    total=models.Sum('commission_amount')
                )['total'] or Decimal('0.00')
                
                stats.append({
                    'betting_method': method,
                    'total_commission': float(total_commission),
                    'creator_commission': float(creator_commission),
                    'platform_commission': float(platform_commission),
                    'commission_count': commissions.count(),
                    'settled_count': commissions.filter(status='settled').count(),
                    'pending_count': commissions.filter(status='pending').count()
                })
            
            return {
                'success': True,
                'data': stats,
                'message': '统计信息获取成功'
            }
            
        except Exception as e:
            self.logger.error(f"获取统计信息失败: {e}")
            return {
                'success': False,
                'error': str(e),
                'message': '获取统计信息失败'
            }


class FollowOrderService:
    """跟单业务服务"""
    
    def __init__(self):
        self.logger = logger
    
    def create_follow_order_with_commission(self, follower_id, target_user_id, follow_data):
        """
        创建带佣金的跟单
        
        Args:
            follower_id: 跟单用户ID
            target_user_id: 目标用户ID
            follow_data: 跟单数据
            
        Returns:
            创建结果
        """
        try:
            from .models import FollowOrder
            from apps.users.models import User
            
            follower = User.objects.get(id=follower_id)
            target_user = User.objects.get(id=target_user_id)
            
            # 验证佣金比例
            commission_rate = Decimal(str(follow_data.get('commission_rate', '0.05')))
            if commission_rate < Decimal('0.01') or commission_rate > Decimal('0.10'):
                raise ValueError("佣金比例必须在1%-10%之间")
            
            # 创建跟单记录
            follow_order = FollowOrder.objects.create(
                follower=follower,
                target_user=target_user,
                follow_type=follow_data.get('follow_type', 'percentage'),
                follow_percentage=Decimal(str(follow_data.get('follow_percentage', '50.00'))),
                follow_amount=Decimal(str(follow_data.get('follow_amount', '10.00'))),
                min_follow_amount=Decimal(str(follow_data.get('min_follow_amount', '1.00'))),
                max_follow_amount=Decimal(str(follow_data.get('max_follow_amount', '100.00'))),
                max_follow_bets=follow_data.get('max_follow_bets', 10),
                follow_hours=follow_data.get('follow_hours', 24),
                auto_follow=follow_data.get('auto_follow', True),
                commission_rate=commission_rate,
                remark=follow_data.get('remark', '')
            )
            
            self.logger.info(f"跟单创建成功: {follower.username} -> {target_user.username}, 佣金比例{commission_rate*100}%")
            
            return {
                'success': True,
                'data': follow_order,
                'message': '跟单创建成功'
            }
            
        except Exception as e:
            self.logger.error(f"创建跟单失败: {e}")
            return {
                'success': False,
                'error': str(e),
                'message': '创建跟单失败'
            }
    
    def calculate_follow_commission(self, follow_order_id, winning_amount):
        """
        计算跟单佣金
        
        Args:
            follow_order_id: 跟单ID
            winning_amount: 中奖金额
            
        Returns:
            佣金计算结果
        """
        try:
            from .models import FollowOrder
            from apps.agents.commission import CommissionRule, CommissionType
            
            follow_order = FollowOrder.objects.get(follow_id=follow_order_id)
            winning_amount = Decimal(str(winning_amount))
            
            if winning_amount <= 0:
                raise ValueError("中奖金额必须大于0")
            
            # 使用CommissionRule计算佣金
            # 这里需要创建一个模拟的Agent对象，因为CommissionRule需要Agent
            class MockAgentLevel:
                def __init__(self):
                    self.name = "Test Level"
                    self.deposit_commission_rate = Decimal('0.0100')
                    self.bet_commission_rate = Decimal('0.0050')
                    self.win_commission_rate = Decimal('0.0200')
            
            class MockAgent:
                def __init__(self, user):
                    self.agent_id = user.id
                    self.agent_name = user.username
                    self.agent_level = MockAgentLevel()
                
                def is_active(self):
                    return True
            
            mock_agent = MockAgent(follow_order.target_user)
            commission_rule = CommissionRule(mock_agent)
            
            # 计算佣金
            commission_result = commission_rule.calculate_commission(
                CommissionType.FOLLOW_COMMISSION,
                winning_amount,
                str(follow_order.follow_id),
                'follow_order'
            )
            
            if commission_result['success']:
                # 更新跟单记录的中奖金额
                follow_order.win_amount += winning_amount
                follow_order.save()
                
                self.logger.info(f"跟单佣金计算成功: {follow_order.follow_id}, 佣金{commission_result['data']['commission_amount']}")
                
                return {
                    'success': True,
                    'data': commission_result['data'],
                    'message': '跟单佣金计算成功'
                }
            else:
                raise ValueError(commission_result['error_message'])
            
        except Exception as e:
            self.logger.error(f"计算跟单佣金失败: {e}")
            return {
                'success': False,
                'error': str(e),
                'message': '计算跟单佣金失败'
            }