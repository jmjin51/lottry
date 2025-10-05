"""
投注验证器
"""
from django.core.exceptions import ValidationError
from django.utils import timezone
from decimal import Decimal
from .models import Bet, BetType, BetLimit, BetSelection
from .rules import BetValidationService
from apps.users.models import User
from apps.sports.models import FootballMatch, BasketballMatch
import logging

logger = logging.getLogger('lottery_django.betting')


class BetValidator:
    """投注验证器"""
    
    def __init__(self, user, bet_data):
        self.user = user
        self.bet_data = bet_data
        self.errors = []
    
    def validate(self):
        """执行所有验证"""
        self.validate_user_status()
        self.validate_bet_amount()
        self.validate_bet_type()
        self.validate_selections()
        self.validate_bet_limits()
        self.validate_match_status()
        self.validate_odds()
        
        if self.errors:
            raise ValidationError(self.errors)
        
        return True
    
    def validate_user_status(self):
        """验证用户状态"""
        if not self.user.is_active:
            self.errors.append("用户账户已被禁用")
        
        if self.user.is_locked():
            self.errors.append("用户账户已被锁定")
        
        if self.user.money < self.bet_data.get('bet_amount', 0):
            self.errors.append("用户余额不足")
    
    def validate_bet_amount(self):
        """验证投注金额"""
        bet_amount = self.bet_data.get('bet_amount')
        
        if not bet_amount:
            self.errors.append("投注金额不能为空")
            return
        
        if bet_amount <= 0:
            self.errors.append("投注金额必须大于0")
        
        if bet_amount < Decimal('1.00'):
            self.errors.append("投注金额不能少于1元")
        
        if bet_amount > Decimal('100000.00'):
            self.errors.append("投注金额不能超过100000元")
    
    def validate_bet_type(self):
        """验证投注类型"""
        bet_type_id = self.bet_data.get('bet_type_id')
        
        if not bet_type_id:
            self.errors.append("投注类型不能为空")
            return
        
        try:
            bet_type = BetType.objects.get(bet_type_id=bet_type_id, is_active=True)
            self.bet_type = bet_type
        except BetType.DoesNotExist:
            self.errors.append("投注类型不存在或已禁用")
            return
        
        # 验证投注金额范围
        bet_amount = self.bet_data.get('bet_amount')
        if bet_amount:
            if bet_amount < bet_type.min_bet_amount:
                self.errors.append(f"投注金额不能少于{bet_type.min_bet_amount}元")
            
            if bet_amount > bet_type.max_bet_amount:
                self.errors.append(f"投注金额不能超过{bet_type.max_bet_amount}元")
    
    def validate_selections(self):
        """验证投注选择"""
        selections = self.bet_data.get('selections', [])
        
        if not selections:
            self.errors.append("投注选择不能为空")
            return
        
        if hasattr(self, 'bet_type'):
            if len(selections) < self.bet_type.min_selections:
                self.errors.append(f"至少需要{self.bet_type.min_selections}个选择")
            
            if len(selections) > self.bet_type.max_selections:
                self.errors.append(f"最多只能选择{self.bet_type.max_selections}个选择")
        
        # 验证每个选择
        for selection in selections:
            self.validate_single_selection(selection)
    
    def validate_single_selection(self, selection):
        """验证单个选择"""
        match_id = selection.get('match_id')
        sport_type = selection.get('sport_type')
        market_id = selection.get('market_id')
        odds = selection.get('odds')
        
        if not match_id:
            self.errors.append("比赛ID不能为空")
            return
        
        if not sport_type:
            self.errors.append("运动类型不能为空")
            return
        
        if not market_id:
            self.errors.append("投注市场ID不能为空")
            return
        
        if not odds:
            self.errors.append("赔率不能为空")
            return
        
        # 验证赔率范围
        if hasattr(self, 'bet_type'):
            if odds < self.bet_type.min_odds:
                self.errors.append(f"赔率不能低于{self.bet_type.min_odds}")
            
            if odds > self.bet_type.max_odds:
                self.errors.append(f"赔率不能高于{self.bet_type.max_odds}")
        
        # 验证比赛状态
        self.validate_match_for_selection(match_id, sport_type)
    
    def validate_match_for_selection(self, match_id, sport_type):
        """验证选择对应的比赛"""
        try:
            if sport_type == 'football':
                match = FootballMatch.objects.get(match_id=match_id)
            elif sport_type == 'basketball':
                match = BasketballMatch.objects.get(match_id=match_id)
            else:
                self.errors.append(f"不支持的运动类型: {sport_type}")
                return
            
            # 验证比赛状态
            if match.is_finished:
                self.errors.append(f"比赛{match_id}已结束，无法投注")
            
            if match.betting_status != 'open':
                self.errors.append(f"比赛{match_id}投注已关闭")
            
            # 验证比赛时间
            if match.start_time <= timezone.now():
                self.errors.append(f"比赛{match_id}已开始，无法投注")
        
        except (FootballMatch.DoesNotExist, BasketballMatch.DoesNotExist):
            self.errors.append(f"比赛{match_id}不存在")
    
    def validate_bet_limits(self):
        """验证投注限制"""
        bet_amount = self.bet_data.get('bet_amount')
        
        if not bet_amount:
            return
        
        # 检查每日投注限制
        daily_limit = BetLimit.objects.filter(
            user=self.user,
            limit_type='daily',
            period_start__lte=timezone.now(),
            period_end__gte=timezone.now()
        ).first()
        
        if daily_limit:
            if daily_limit.used_amount + bet_amount > daily_limit.max_amount:
                self.errors.append(f"超出每日投注限制，剩余额度: {daily_limit.remaining_amount}元")
        
        # 检查单注限制
        per_bet_limit = BetLimit.objects.filter(
            user=self.user,
            limit_type='per_bet',
            period_start__lte=timezone.now(),
            period_end__gte=timezone.now()
        ).first()
        
        if per_bet_limit:
            if bet_amount > per_bet_limit.max_amount:
                self.errors.append(f"超出单注投注限制，最大额度: {per_bet_limit.max_amount}元")
    
    def validate_match_status(self):
        """验证比赛状态"""
        selections = self.bet_data.get('selections', [])
        
        for selection in selections:
            match_id = selection.get('match_id')
            sport_type = selection.get('sport_type')
            
            try:
                if sport_type == 'football':
                    match = FootballMatch.objects.get(match_id=match_id)
                elif sport_type == 'basketball':
                    match = BasketballMatch.objects.get(match_id=match_id)
                else:
                    continue
                
                # 验证比赛状态
                if match.betting_status != 'open':
                    self.errors.append(f"比赛{match_id}投注已关闭")
                
                if match.is_finished:
                    self.errors.append(f"比赛{match_id}已结束")
                
                if match.start_time <= timezone.now():
                    self.errors.append(f"比赛{match_id}已开始")
            
            except (FootballMatch.DoesNotExist, BasketballMatch.DoesNotExist):
                self.errors.append(f"比赛{match_id}不存在")
    
    def validate_odds(self):
        """验证赔率"""
        selections = self.bet_data.get('selections', [])
        
        for selection in selections:
            odds = selection.get('odds')
            
            if not odds:
                self.errors.append("赔率不能为空")
                continue
            
            if odds <= 1.0:
                self.errors.append("赔率必须大于1.0")
            
            if odds > 1000.0:
                self.errors.append("赔率不能超过1000.0")


class BetSettlementValidator:
    """投注结算验证器"""
    
    def __init__(self, bet):
        self.bet = bet
        self.errors = []
    
    def validate(self):
        """执行结算验证"""
        self.validate_bet_status()
        self.validate_selections_status()
        self.validate_settlement_data()
        
        if self.errors:
            raise ValidationError(self.errors)
        
        return True
    
    def validate_bet_status(self):
        """验证投注状态"""
        if self.bet.bet_status not in ['accepted', 'pending']:
            self.errors.append("只能结算已接受或待处理的投注")
    
    def validate_selections_status(self):
        """验证选择状态"""
        for selection in self.bet.bet_selections.all():
            if selection.selection_status == 'pending':
                self.errors.append(f"选择{selection.selection_id}尚未结算")
    
    def validate_settlement_data(self):
        """验证结算数据"""
        if not self.bet.settlement_data:
            self.errors.append("结算数据不能为空")


class BetLimitValidator:
    """投注限制验证器"""
    
    def __init__(self, user, bet_type, bet_amount):
        self.user = user
        self.bet_type = bet_type
        self.bet_amount = bet_amount
        self.errors = []
    
    def validate(self):
        """执行限制验证"""
        self.validate_daily_limit()
        self.validate_weekly_limit()
        self.validate_monthly_limit()
        self.validate_per_bet_limit()
        
        if self.errors:
            raise ValidationError(self.errors)
        
        return True
    
    def validate_daily_limit(self):
        """验证每日限制"""
        daily_limit = BetLimit.objects.filter(
            user=self.user,
            bet_type=self.bet_type,
            limit_type='daily',
            period_start__lte=timezone.now(),
            period_end__gte=timezone.now()
        ).first()
        
        if daily_limit:
            if daily_limit.used_amount + self.bet_amount > daily_limit.max_amount:
                self.errors.append(f"超出每日投注限制，剩余额度: {daily_limit.remaining_amount}元")
    
    def validate_weekly_limit(self):
        """验证每周限制"""
        weekly_limit = BetLimit.objects.filter(
            user=self.user,
            bet_type=self.bet_type,
            limit_type='weekly',
            period_start__lte=timezone.now(),
            period_end__gte=timezone.now()
        ).first()
        
        if weekly_limit:
            if weekly_limit.used_amount + self.bet_amount > weekly_limit.max_amount:
                self.errors.append(f"超出每周投注限制，剩余额度: {weekly_limit.remaining_amount}元")
    
    def validate_monthly_limit(self):
        """验证每月限制"""
        monthly_limit = BetLimit.objects.filter(
            user=self.user,
            bet_type=self.bet_type,
            limit_type='monthly',
            period_start__lte=timezone.now(),
            period_end__gte=timezone.now()
        ).first()
        
        if monthly_limit:
            if monthly_limit.used_amount + self.bet_amount > monthly_limit.max_amount:
                self.errors.append(f"超出每月投注限制，剩余额度: {monthly_limit.remaining_amount}元")
    
    def validate_per_bet_limit(self):
        """验证单注限制"""
        per_bet_limit = BetLimit.objects.filter(
            user=self.user,
            bet_type=self.bet_type,
            limit_type='per_bet',
            period_start__lte=timezone.now(),
            period_end__gte=timezone.now()
        ).first()
        
        if per_bet_limit:
            if self.bet_amount > per_bet_limit.max_amount:
                self.errors.append(f"超出单注投注限制，最大额度: {per_bet_limit.max_amount}元")


class BetRuleValidator:
    """投注规则验证器"""
    
    def __init__(self, bet_data):
        self.bet_data = bet_data
        self.errors = []
    
    def validate(self):
        """执行规则验证"""
        self.validate_bet_type_rules()
        self.validate_sport_type_rules()
        self.validate_amount_rules()
        self.validate_odds_rules()
        self.validate_time_rules()
        
        if self.errors:
            raise ValidationError(self.errors)
        
        return True
    
    def validate_bet_type_rules(self):
        """验证投注类型规则"""
        bet_type_id = self.bet_data.get('bet_type_id')
        
        if not bet_type_id:
            return
        
        try:
            bet_type = BetType.objects.get(bet_type_id=bet_type_id)
            
            # 获取相关规则
            rules = BetRule.objects.filter(
                bet_type=bet_type,
                is_active=True
            ).order_by('-priority')
            
            for rule in rules:
                self.apply_rule(rule)
        
        except BetType.DoesNotExist:
            self.errors.append("投注类型不存在")
    
    def validate_sport_type_rules(self):
        """验证运动类型规则"""
        sport_type = self.bet_data.get('sport_type')
        
        if not sport_type:
            return
        
        # 获取运动类型相关规则
        rules = BetRule.objects.filter(
            sport_type=sport_type,
            is_active=True
        ).order_by('-priority')
        
        for rule in rules:
            self.apply_rule(rule)
    
    def validate_amount_rules(self):
        """验证金额规则"""
        bet_amount = self.bet_data.get('bet_amount')
        
        if not bet_amount:
            return
        
        # 获取金额相关规则
        rules = BetRule.objects.filter(
            rule_type='amount',
            is_active=True
        ).order_by('-priority')
        
        for rule in rules:
            self.apply_rule(rule)
    
    def validate_odds_rules(self):
        """验证赔率规则"""
        selections = self.bet_data.get('selections', [])
        
        for selection in selections:
            odds = selection.get('odds')
            
            if not odds:
                continue
            
            # 获取赔率相关规则
            rules = BetRule.objects.filter(
                rule_type='odds',
                is_active=True
            ).order_by('-priority')
            
            for rule in rules:
                self.apply_rule(rule)
    
    def validate_time_rules(self):
        """验证时间规则"""
        # 获取时间相关规则
        rules = BetRule.objects.filter(
            rule_type='time',
            is_active=True
        ).order_by('-priority')
        
        for rule in rules:
            self.apply_rule(rule)
    
    def apply_rule(self, rule):
        """应用规则"""
        try:
            condition = rule.condition
            action = rule.action
            
            # 检查条件
            if self.check_condition(condition):
                # 执行动作
                self.execute_action(action)
        
        except Exception as e:
            logger.error(f"应用规则失败: {rule.rule_id}, 错误: {e}")
    
    def check_condition(self, condition):
        """检查条件"""
        # 这里实现具体的条件检查逻辑
        # 根据规则类型和条件进行判断
        return True
    
    def execute_action(self, action):
        """执行动作"""
        # 这里实现具体的动作执行逻辑
        # 根据动作类型执行相应的操作
        pass


class EnhancedBetValidator:
    """增强的投注验证器"""
    
    def __init__(self, user, bet_data):
        self.user = user
        self.bet_data = bet_data
        self.validation_service = BetValidationService()
        self.errors = []
    
    def validate(self):
        """执行所有验证"""
        try:
            # 使用新的验证服务
            self.validation_service.validate_bet(self.user, self.bet_data)
            return True
        except ValidationError as e:
            self.errors.extend(e.messages)
            raise ValidationError(self.errors)
    
    def validate_bet_selection(self, selection_data):
        """验证投注选择"""
        try:
            errors = self.validation_service.validate_bet_selection(self.user, selection_data)
            if errors:
                raise ValidationError(errors)
            return True
        except ValidationError as e:
            raise e
    
    def validate_bet_type(self, bet_type_id):
        """验证投注类型"""
        try:
            errors = self.validation_service.validate_bet_type(bet_type_id)
            if errors:
                raise ValidationError(errors)
            return True
        except ValidationError as e:
            raise e


class BetValidationMiddleware:
    """投注验证中间件"""
    
    def __init__(self):
        self.logger = logger
        self.validation_service = BetValidationService()
    
    def process_bet_request(self, user, bet_data):
        """处理投注请求"""
        try:
            # 执行完整验证
            self.validation_service.validate_bet(user, bet_data)
            
            # 记录验证成功
            self.logger.info(f"投注验证成功: {user.username}, 金额: {bet_data.get('bet_amount')}")
            
            return True
        
        except ValidationError as e:
            # 记录验证失败
            self.logger.warning(f"投注验证失败: {user.username}, 错误: {e.messages}")
            
            # 返回验证错误
            return {
                'success': False,
                'errors': e.messages
            }
    
    def process_bet_selection(self, user, selection_data):
        """处理投注选择"""
        try:
            errors = self.validation_service.validate_bet_selection(user, selection_data)
            if errors:
                return {
                    'success': False,
                    'errors': errors
                }
            
            return {
                'success': True,
                'message': '投注选择验证成功'
            }
        
        except Exception as e:
            self.logger.error(f"投注选择验证异常: {e}")
            return {
                'success': False,
                'errors': ['投注选择验证异常']
            }
    
    def process_bet_type_validation(self, bet_type_id):
        """处理投注类型验证"""
        try:
            errors = self.validation_service.validate_bet_type(bet_type_id)
            if errors:
                return {
                    'success': False,
                    'errors': errors
                }
            
            return {
                'success': True,
                'message': '投注类型验证成功'
            }
        
        except Exception as e:
            self.logger.error(f"投注类型验证异常: {e}")
            return {
                'success': False,
                'errors': ['投注类型验证异常']
            }
