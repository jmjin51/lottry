"""
赔率计算器
"""
from django.utils import timezone
from decimal import Decimal, ROUND_HALF_UP
from .models import BetType, BetSelection
from apps.sports.models import FootballMatch, BasketballMatch, Market, Bookmaker
from apps.cache.decorators import cache_match
import logging
import math

logger = logging.getLogger('lottery_django.betting')


class OddsCalculator:
    """赔率计算器基类"""
    
    def __init__(self):
        self.logger = logger
    
    def calculate_odds(self, selections, bet_type=None):
        """计算赔率"""
        raise NotImplementedError("子类必须实现calculate_odds方法")
    
    def calculate_potential_win(self, bet_amount, odds):
        """计算潜在奖金"""
        return bet_amount * odds
    
    def calculate_commission(self, bet_amount, commission_rate):
        """计算佣金"""
        return bet_amount * commission_rate
    
    def round_odds(self, odds, precision=2):
        """四舍五入赔率"""
        return Decimal(str(odds)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)


class SingleBetCalculator(OddsCalculator):
    """单注赔率计算器"""
    
    def calculate_odds(self, selections, bet_type=None):
        """计算单注赔率"""
        if not selections:
            return Decimal('1.00')
        
        # 单注只有一个选择
        if len(selections) != 1:
            raise ValueError("单注只能有一个选择")
        
        selection = selections[0]
        odds = Decimal(str(selection.get('odds', 1.0)))
        
        return self.round_odds(odds)


class MultipleBetCalculator(OddsCalculator):
    """串注赔率计算器"""
    
    def calculate_odds(self, selections, bet_type=None):
        """计算串注赔率"""
        if not selections:
            return Decimal('1.00')
        
        if len(selections) < 2:
            raise ValueError("串注至少需要两个选择")
        
        total_odds = Decimal('1.00')
        
        for selection in selections:
            odds = Decimal(str(selection.get('odds', 1.0)))
            total_odds *= odds
        
        return self.round_odds(total_odds)


class SystemBetCalculator(OddsCalculator):
    """系统注赔率计算器"""
    
    def calculate_odds(self, selections, bet_type=None):
        """计算系统注赔率"""
        if not selections:
            return Decimal('1.00')
        
        if len(selections) < 3:
            raise ValueError("系统注至少需要三个选择")
        
        # 系统注的赔率计算比较复杂，这里简化处理
        # 实际应用中需要根据具体的系统注规则计算
        
        # 计算所有可能的组合
        combinations = self.get_combinations(selections, 2)  # 2串1系统注
        
        total_odds = Decimal('0.00')
        
        for combination in combinations:
            combination_odds = Decimal('1.00')
            for selection in combination:
                odds = Decimal(str(selection.get('odds', 1.0)))
                combination_odds *= odds
            total_odds += combination_odds
        
        return self.round_odds(total_odds)
    
    def get_combinations(self, selections, r):
        """获取组合"""
        if r == 0:
            return [[]]
        if not selections:
            return []
        
        combinations = []
        for i in range(len(selections)):
            for combo in self.get_combinations(selections[i+1:], r-1):
                combinations.append([selections[i]] + combo)
        
        return combinations


class ComboBetCalculator(OddsCalculator):
    """组合注赔率计算器"""
    
    def calculate_odds(self, selections, bet_type=None):
        """计算组合注赔率"""
        if not selections:
            return Decimal('1.00')
        
        # 组合注的赔率计算
        # 这里简化处理，实际应用中需要根据具体的组合注规则计算
        
        total_odds = Decimal('1.00')
        
        for selection in selections:
            odds = Decimal(str(selection.get('odds', 1.0)))
            total_odds *= odds
        
        # 组合注通常有折扣
        discount_rate = Decimal('0.95')  # 5%折扣
        total_odds *= discount_rate
        
        return self.round_odds(total_odds)


class ParlayBetCalculator(OddsCalculator):
    """过关注赔率计算器"""
    
    def calculate_odds(self, selections, bet_type=None):
        """计算过关注赔率"""
        if not selections:
            return Decimal('1.00')
        
        # 过关注的赔率计算
        # 过关注是指连续投注，前面的投注赢了才能继续后面的投注
        
        total_odds = Decimal('1.00')
        
        for selection in selections:
            odds = Decimal(str(selection.get('odds', 1.0)))
            total_odds *= odds
        
        return self.round_odds(total_odds)


class OddsCalculatorFactory:
    """赔率计算器工厂"""
    
    CALCULATORS = {
        'single': SingleBetCalculator,
        'multiple': MultipleBetCalculator,
        'system': SystemBetCalculator,
        'combo': ComboBetCalculator,
        'parlay': ParlayBetCalculator,
    }
    
    @classmethod
    def get_calculator(cls, bet_type):
        """获取赔率计算器"""
        calculator_class = cls.CALCULATORS.get(bet_type)
        if not calculator_class:
            raise ValueError(f"不支持的投注类型: {bet_type}")
        
        return calculator_class()
    
    @classmethod
    def calculate_odds(cls, selections, bet_type):
        """计算赔率"""
        calculator = cls.get_calculator(bet_type)
        return calculator.calculate_odds(selections, bet_type)


class MarketOddsCalculator:
    """市场赔率计算器"""
    
    def __init__(self):
        self.logger = logger
    
    def calculate_market_odds(self, market, bookmaker, match):
        """计算市场赔率"""
        try:
            if market.market_type == 'match_winner':
                return self.calculate_match_winner_odds(market, bookmaker, match)
            elif market.market_type == 'over_under':
                return self.calculate_over_under_odds(market, bookmaker, match)
            elif market.market_type == 'handicap':
                return self.calculate_handicap_odds(market, bookmaker, match)
            elif market.market_type == 'both_teams_score':
                return self.calculate_both_teams_score_odds(market, bookmaker, match)
            else:
                return self.calculate_default_odds(market, bookmaker, match)
        
        except Exception as e:
            self.logger.error(f"计算市场赔率失败: {e}")
            return {}
    
    def calculate_match_winner_odds(self, market, bookmaker, match):
        """计算比赛胜者赔率"""
        # 这里实现比赛胜者赔率的计算逻辑
        # 实际应用中需要根据比赛数据、历史记录、市场情况等计算
        
        base_odds = {
            'home_win': Decimal('2.50'),
            'draw': Decimal('3.20'),
            'away_win': Decimal('2.80')
        }
        
        # 根据比赛数据调整赔率
        if hasattr(match, 'home_team_strength') and hasattr(match, 'away_team_strength'):
            strength_diff = match.home_team_strength - match.away_team_strength
            
            # 根据实力差距调整赔率
            if strength_diff > 0:
                base_odds['home_win'] *= Decimal('0.9')
                base_odds['away_win'] *= Decimal('1.1')
            elif strength_diff < 0:
                base_odds['home_win'] *= Decimal('1.1')
                base_odds['away_win'] *= Decimal('0.9')
        
        return base_odds
    
    def calculate_over_under_odds(self, market, bookmaker, match):
        """计算大小球赔率"""
        # 这里实现大小球赔率的计算逻辑
        
        base_odds = {
            'over_2_5': Decimal('1.85'),
            'under_2_5': Decimal('1.95')
        }
        
        return base_odds
    
    def calculate_handicap_odds(self, market, bookmaker, match):
        """计算让球赔率"""
        # 这里实现让球赔率的计算逻辑
        
        base_odds = {
            'home_handicap': Decimal('1.90'),
            'away_handicap': Decimal('1.90')
        }
        
        return base_odds
    
    def calculate_both_teams_score_odds(self, market, bookmaker, match):
        """计算双方进球赔率"""
        # 这里实现双方进球赔率的计算逻辑
        
        base_odds = {
            'yes': Decimal('1.75'),
            'no': Decimal('2.05')
        }
        
        return base_odds
    
    def calculate_default_odds(self, market, bookmaker, match):
        """计算默认赔率"""
        # 这里实现默认赔率的计算逻辑
        
        base_odds = {
            'option_1': Decimal('2.00'),
            'option_2': Decimal('2.00')
        }
        
        return base_odds


class DynamicOddsCalculator:
    """动态赔率计算器"""
    
    def __init__(self):
        self.logger = logger
        self.market_calculator = MarketOddsCalculator()
    
    def calculate_dynamic_odds(self, market, bookmaker, match, bet_amount=None):
        """计算动态赔率"""
        try:
            # 获取基础赔率
            base_odds = self.market_calculator.calculate_market_odds(market, bookmaker, match)
            
            # 根据投注金额调整赔率
            if bet_amount:
                adjusted_odds = self.adjust_odds_by_bet_amount(base_odds, bet_amount)
            else:
                adjusted_odds = base_odds
            
            # 根据市场情况调整赔率
            market_adjusted_odds = self.adjust_odds_by_market_conditions(adjusted_odds, market, match)
            
            # 根据博彩公司调整赔率
            final_odds = self.adjust_odds_by_bookmaker(market_adjusted_odds, bookmaker)
            
            return final_odds
        
        except Exception as e:
            self.logger.error(f"计算动态赔率失败: {e}")
            return {}
    
    def adjust_odds_by_bet_amount(self, odds, bet_amount):
        """根据投注金额调整赔率"""
        # 大额投注可能会降低赔率
        if bet_amount > Decimal('1000.00'):
            adjustment_factor = Decimal('0.98')
        elif bet_amount > Decimal('500.00'):
            adjustment_factor = Decimal('0.99')
        else:
            adjustment_factor = Decimal('1.00')
        
        adjusted_odds = {}
        for key, value in odds.items():
            adjusted_odds[key] = value * adjustment_factor
        
        return adjusted_odds
    
    def adjust_odds_by_market_conditions(self, odds, market, match):
        """根据市场情况调整赔率"""
        # 这里实现根据市场情况调整赔率的逻辑
        # 例如：投注量、市场热度、比赛重要性等
        
        return odds
    
    def adjust_odds_by_bookmaker(self, odds, bookmaker):
        """根据博彩公司调整赔率"""
        # 这里实现根据博彩公司调整赔率的逻辑
        # 例如：博彩公司的利润率、风险控制等
        
        return odds


class OddsValidator:
    """赔率验证器"""
    
    def __init__(self):
        self.logger = logger
    
    def validate_odds(self, odds, bet_type=None):
        """验证赔率"""
        errors = []
        
        if not odds:
            errors.append("赔率不能为空")
            return errors
        
        # 检查赔率范围
        if odds <= 1.0:
            errors.append("赔率必须大于1.0")
        
        if odds > 1000.0:
            errors.append("赔率不能超过1000.0")
        
        # 检查投注类型限制
        if bet_type:
            try:
                bet_type_obj = BetType.objects.get(bet_type_id=bet_type)
                
                if odds < bet_type_obj.min_odds:
                    errors.append(f"赔率不能低于{bet_type_obj.min_odds}")
                
                if odds > bet_type_obj.max_odds:
                    errors.append(f"赔率不能高于{bet_type_obj.max_odds}")
            
            except BetType.DoesNotExist:
                errors.append("投注类型不存在")
        
        return errors
    
    def validate_selection_odds(self, selection):
        """验证选择赔率"""
        errors = []
        
        odds = selection.get('odds')
        if not odds:
            errors.append("选择赔率不能为空")
            return errors
        
        # 验证赔率
        odds_errors = self.validate_odds(odds, selection.get('bet_type_id'))
        errors.extend(odds_errors)
        
        return errors
    
    def validate_bet_odds(self, selections, bet_type):
        """验证投注赔率"""
        errors = []
        
        if not selections:
            errors.append("投注选择不能为空")
            return errors
        
        # 验证每个选择的赔率
        for selection in selections:
            selection_errors = self.validate_selection_odds(selection)
            errors.extend(selection_errors)
        
        # 验证总赔率
        try:
            calculator = OddsCalculatorFactory.get_calculator(bet_type)
            total_odds = calculator.calculate_odds(selections, bet_type)
            
            if total_odds <= 1.0:
                errors.append("总赔率必须大于1.0")
            
            if total_odds > 1000.0:
                errors.append("总赔率不能超过1000.0")
        
        except Exception as e:
            errors.append(f"赔率计算失败: {e}")
        
        return errors


class OddsHistoryManager:
    """赔率历史管理器"""
    
    def __init__(self):
        self.logger = logger
    
    def record_odds_change(self, market, bookmaker, match, old_odds, new_odds):
        """记录赔率变化"""
        try:
            from .models import OddsHistory
            
            OddsHistory.objects.create(
                market=market,
                bookmaker=bookmaker,
                match_id=match.match_id,
                sport_type=match.sport_type,
                old_odds=old_odds,
                new_odds=new_odds,
                change_time=timezone.now()
            )
            
            self.logger.info(f"赔率变化记录成功: {market.name} - {bookmaker.name}")
        
        except Exception as e:
            self.logger.error(f"记录赔率变化失败: {e}")
    
    def get_odds_history(self, market, bookmaker, match, limit=100):
        """获取赔率历史"""
        try:
            from .models import OddsHistory
            
            history = OddsHistory.objects.filter(
                market=market,
                bookmaker=bookmaker,
                match_id=match.match_id
            ).order_by('-change_time')[:limit]
            
            return history
        
        except Exception as e:
            self.logger.error(f"获取赔率历史失败: {e}")
            return []
    
    def get_odds_trend(self, market, bookmaker, match):
        """获取赔率趋势"""
        try:
            history = self.get_odds_history(market, bookmaker, match, limit=50)
            
            if len(history) < 2:
                return 'stable'
            
            # 分析赔率趋势
            recent_changes = []
            for i in range(1, len(history)):
                old_odds = history[i].old_odds
                new_odds = history[i].new_odds
                
                if old_odds and new_odds:
                    change = (new_odds - old_odds) / old_odds
                    recent_changes.append(change)
            
            if not recent_changes:
                return 'stable'
            
            avg_change = sum(recent_changes) / len(recent_changes)
            
            if avg_change > 0.05:
                return 'rising'
            elif avg_change < -0.05:
                return 'falling'
            else:
                return 'stable'
        
        except Exception as e:
            self.logger.error(f"获取赔率趋势失败: {e}")
            return 'stable'
