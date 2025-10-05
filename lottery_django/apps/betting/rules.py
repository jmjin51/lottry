"""
投注规则引擎
"""
from django.core.exceptions import ValidationError
from django.utils import timezone
from decimal import Decimal
from .models import BetType, BetLimit
from apps.users.models import User
from apps.sports.models import FootballMatch, BasketballMatch
import logging
import json

logger = logging.getLogger('lottery_django.betting')


class BetRuleEngine:
    """投注规则引擎"""
    
    def __init__(self):
        self.logger = logger
        self.rules = []
        self.errors = []
    
    def load_rules(self, bet_type=None, sport_type=None):
        """加载规则"""
        queryset = BetRule.objects.filter(is_active=True)
        
        if bet_type:
            queryset = queryset.filter(bet_type=bet_type)
        
        if sport_type:
            queryset = queryset.filter(sport_type=sport_type)
        
        self.rules = list(queryset.order_by('-priority'))
        self.logger.info(f"加载了 {len(self.rules)} 条规则")
    
    def validate_bet(self, user, bet_data):
        """验证投注"""
        self.errors = []
        
        # 加载相关规则
        self.load_rules(
            bet_type=bet_data.get('bet_type'),
            sport_type=bet_data.get('sport_type')
        )
        
        # 执行规则验证
        for rule in self.rules:
            try:
                self.apply_rule(rule, user, bet_data)
            except Exception as e:
                self.logger.error(f"规则验证失败: {rule.rule_id}, 错误: {e}")
                self.errors.append(f"规则验证失败: {rule.name}")
        
        if self.errors:
            raise ValidationError(self.errors)
        
        return True
    
    def apply_rule(self, rule, user, bet_data):
        """应用规则"""
        try:
            condition = rule.condition
            action = rule.action
            
            # 检查条件
            if self.check_condition(condition, user, bet_data):
                # 执行动作
                self.execute_action(action, user, bet_data)
        
        except Exception as e:
            self.logger.error(f"应用规则失败: {rule.rule_id}, 错误: {e}")
            raise
    
    def check_condition(self, condition, user, bet_data):
        """检查条件"""
        rule_type = condition.get('type')
        
        if rule_type == 'amount':
            return self.check_amount_condition(condition, bet_data)
        elif rule_type == 'odds':
            return self.check_odds_condition(condition, bet_data)
        elif rule_type == 'time':
            return self.check_time_condition(condition, bet_data)
        elif rule_type == 'user':
            return self.check_user_condition(condition, user)
        elif rule_type == 'match':
            return self.check_match_condition(condition, bet_data)
        elif rule_type == 'selection':
            return self.check_selection_condition(condition, bet_data)
        else:
            return True
    
    def check_amount_condition(self, condition, bet_data):
        """检查金额条件"""
        bet_amount = bet_data.get('bet_amount', 0)
        
        min_amount = condition.get('min_amount')
        max_amount = condition.get('max_amount')
        
        if min_amount and bet_amount < min_amount:
            return False
        
        if max_amount and bet_amount > max_amount:
            return False
        
        return True
    
    def check_odds_condition(self, condition, bet_data):
        """检查赔率条件"""
        selections = bet_data.get('selections', [])
        
        min_odds = condition.get('min_odds')
        max_odds = condition.get('max_odds')
        
        for selection in selections:
            odds = selection.get('odds', 1.0)
            
            if min_odds and odds < min_odds:
                return False
            
            if max_odds and odds > max_odds:
                return False
        
        return True
    
    def check_time_condition(self, condition, bet_data):
        """检查时间条件"""
        now = timezone.now()
        
        start_time = condition.get('start_time')
        end_time = condition.get('end_time')
        
        if start_time and now < start_time:
            return False
        
        if end_time and now > end_time:
            return False
        
        return True
    
    def check_user_condition(self, condition, user):
        """检查用户条件"""
        user_level = condition.get('user_level')
        user_status = condition.get('user_status')
        user_balance = condition.get('user_balance')
        
        if user_level and user.group_id != user_level:
            return False
        
        if user_status and user.status != user_status:
            return False
        
        if user_balance and user.money < user_balance:
            return False
        
        return True
    
    def check_match_condition(self, condition, bet_data):
        """检查比赛条件"""
        selections = bet_data.get('selections', [])
        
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
                
                # 检查比赛状态
                match_status = condition.get('match_status')
                if match_status and match.betting_status != match_status:
                    return False
                
                # 检查比赛时间
                match_time = condition.get('match_time')
                if match_time and match.start_time <= timezone.now():
                    return False
            
            except (FootballMatch.DoesNotExist, BasketballMatch.DoesNotExist):
                return False
        
        return True
    
    def check_selection_condition(self, condition, bet_data):
        """检查选择条件"""
        selections = bet_data.get('selections', [])
        
        min_selections = condition.get('min_selections')
        max_selections = condition.get('max_selections')
        
        if min_selections and len(selections) < min_selections:
            return False
        
        if max_selections and len(selections) > max_selections:
            return False
        
        return True
    
    def execute_action(self, action, user, bet_data):
        """执行动作"""
        action_type = action.get('type')
        
        if action_type == 'reject':
            self.execute_reject_action(action, user, bet_data)
        elif action_type == 'limit':
            self.execute_limit_action(action, user, bet_data)
        elif action_type == 'warning':
            self.execute_warning_action(action, user, bet_data)
        elif action_type == 'log':
            self.execute_log_action(action, user, bet_data)
    
    def execute_reject_action(self, action, user, bet_data):
        """执行拒绝动作"""
        message = action.get('message', '投注被规则拒绝')
        self.errors.append(message)
        self.logger.warning(f"投注被规则拒绝: {user.username}, 原因: {message}")
    
    def execute_limit_action(self, action, user, bet_data):
        """执行限制动作"""
        limit_type = action.get('limit_type')
        limit_value = action.get('limit_value')
        
        if limit_type == 'amount':
            bet_data['bet_amount'] = min(bet_data.get('bet_amount', 0), limit_value)
        elif limit_type == 'odds':
            selections = bet_data.get('selections', [])
            for selection in selections:
                selection['odds'] = min(selection.get('odds', 1.0), limit_value)
    
    def execute_warning_action(self, action, user, bet_data):
        """执行警告动作"""
        message = action.get('message', '投注警告')
        self.logger.warning(f"投注警告: {user.username}, 原因: {message}")
    
    def execute_log_action(self, action, user, bet_data):
        """执行日志动作"""
        message = action.get('message', '投注日志')
        self.logger.info(f"投注日志: {user.username}, 信息: {message}")


class BetAmountValidator:
    """投注金额验证器"""
    
    def __init__(self):
        self.logger = logger
    
    def validate(self, user, bet_data):
        """验证投注金额"""
        errors = []
        
        bet_amount = bet_data.get('bet_amount')
        
        if not bet_amount:
            errors.append("投注金额不能为空")
            return errors
        
        # 基础金额验证
        if bet_amount <= 0:
            errors.append("投注金额必须大于0")
        
        if bet_amount < Decimal('1.00'):
            errors.append("投注金额不能少于1元")
        
        if bet_amount > Decimal('100000.00'):
            errors.append("投注金额不能超过100000元")
        
        # 用户余额验证
        if user.money < bet_amount:
            errors.append("用户余额不足")
        
        # 投注类型金额限制验证
        bet_type_id = bet_data.get('bet_type_id')
        if bet_type_id:
            try:
                bet_type = BetType.objects.get(bet_type_id=bet_type_id)
                
                if bet_amount < bet_type.min_bet_amount:
                    errors.append(f"投注金额不能少于{bet_type.min_bet_amount}元")
                
                if bet_amount > bet_type.max_bet_amount:
                    errors.append(f"投注金额不能超过{bet_type.max_bet_amount}元")
            
            except BetType.DoesNotExist:
                errors.append("投注类型不存在")
        
        return errors


class BetTimeValidator:
    """投注时间验证器"""
    
    def __init__(self):
        self.logger = logger
    
    def validate(self, user, bet_data):
        """验证投注时间"""
        errors = []
        
        # 检查投注时间是否在允许的范围内
        now = timezone.now()
        
        # 检查是否在营业时间内
        if not self.is_business_hours(now):
            errors.append("当前时间不在营业时间内")
        
        # 检查比赛时间
        selections = bet_data.get('selections', [])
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
                
                # 检查比赛是否已开始
                if match.start_time <= now:
                    errors.append(f"比赛{match_id}已开始，无法投注")
                
                # 检查比赛是否已结束
                if match.is_finished:
                    errors.append(f"比赛{match_id}已结束，无法投注")
                
                # 检查投注状态
                if match.betting_status != 'open':
                    errors.append(f"比赛{match_id}投注已关闭")
            
            except (FootballMatch.DoesNotExist, BasketballMatch.DoesNotExist):
                errors.append(f"比赛{match_id}不存在")
        
        return errors
    
    def is_business_hours(self, now):
        """检查是否在营业时间内"""
        # 这里可以实现具体的营业时间逻辑
        # 例如：每天8:00-24:00营业
        hour = now.hour
        return 8 <= hour <= 23


class BetRuleValidator:
    """投注规则验证器"""
    
    def __init__(self):
        self.logger = logger
        self.rule_engine = BetRuleEngine()
    
    def validate(self, user, bet_data):
        """验证投注规则"""
        errors = []
        
        try:
            # 使用规则引擎验证
            self.rule_engine.validate_bet(user, bet_data)
        except ValidationError as e:
            errors.extend(e.messages)
        
        return errors


class UserBalanceValidator:
    """用户余额验证器"""
    
    def __init__(self):
        self.logger = logger
    
    def validate(self, user, bet_data):
        """验证用户余额"""
        errors = []
        
        bet_amount = bet_data.get('bet_amount', 0)
        
        # 检查用户状态
        if not user.is_active:
            errors.append("用户账户已被禁用")
        
        if user.is_locked():
            errors.append("用户账户已被锁定")
        
        # 检查用户余额
        if user.money < bet_amount:
            errors.append(f"用户余额不足，当前余额: {user.money}元，需要: {bet_amount}元")
        
        # 检查用户信用额度
        if hasattr(user, 'credit_limit') and user.credit_limit:
            if user.money + user.credit_limit < bet_amount:
                errors.append(f"用户信用额度不足，当前余额: {user.money}元，信用额度: {user.credit_limit}元")
        
        return errors


class BetLimitValidator:
    """投注限制验证器"""
    
    def __init__(self):
        self.logger = logger
    
    def validate(self, user, bet_data):
        """验证投注限制"""
        errors = []
        
        bet_amount = bet_data.get('bet_amount', 0)
        bet_type_id = bet_data.get('bet_type_id')
        
        if not bet_type_id:
            return errors
        
        try:
            bet_type = BetType.objects.get(bet_type_id=bet_type_id)
        except BetType.DoesNotExist:
            errors.append("投注类型不存在")
            return errors
        
        # 检查每日限制
        daily_errors = self.check_daily_limit(user, bet_type, bet_amount)
        errors.extend(daily_errors)
        
        # 检查每周限制
        weekly_errors = self.check_weekly_limit(user, bet_type, bet_amount)
        errors.extend(weekly_errors)
        
        # 检查每月限制
        monthly_errors = self.check_monthly_limit(user, bet_type, bet_amount)
        errors.extend(monthly_errors)
        
        # 检查单注限制
        per_bet_errors = self.check_per_bet_limit(user, bet_type, bet_amount)
        errors.extend(per_bet_errors)
        
        return errors
    
    def check_daily_limit(self, user, bet_type, bet_amount):
        """检查每日限制"""
        errors = []
        
        now = timezone.now()
        period_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        period_end = now.replace(hour=23, minute=59, second=59, microsecond=999999)
        
        daily_limit = BetLimit.objects.filter(
            user=user,
            bet_type=bet_type,
            limit_type='daily',
            period_start__lte=now,
            period_end__gte=now
        ).first()
        
        if daily_limit:
            if daily_limit.used_amount + bet_amount > daily_limit.max_amount:
                errors.append(f"超出每日投注限制，剩余额度: {daily_limit.remaining_amount}元")
        
        return errors
    
    def check_weekly_limit(self, user, bet_type, bet_amount):
        """检查每周限制"""
        errors = []
        
        now = timezone.now()
        # 计算本周开始和结束时间
        week_start = now - timezone.timedelta(days=now.weekday())
        week_start = week_start.replace(hour=0, minute=0, second=0, microsecond=0)
        week_end = week_start + timezone.timedelta(days=6, hours=23, minutes=59, seconds=59, microseconds=999999)
        
        weekly_limit = BetLimit.objects.filter(
            user=user,
            bet_type=bet_type,
            limit_type='weekly',
            period_start__lte=now,
            period_end__gte=now
        ).first()
        
        if weekly_limit:
            if weekly_limit.used_amount + bet_amount > weekly_limit.max_amount:
                errors.append(f"超出每周投注限制，剩余额度: {weekly_limit.remaining_amount}元")
        
        return errors
    
    def check_monthly_limit(self, user, bet_type, bet_amount):
        """检查每月限制"""
        errors = []
        
        now = timezone.now()
        # 计算本月开始和结束时间
        month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        if now.month == 12:
            month_end = now.replace(year=now.year + 1, month=1, day=1) - timezone.timedelta(microseconds=1)
        else:
            month_end = now.replace(month=now.month + 1, day=1) - timezone.timedelta(microseconds=1)
        
        monthly_limit = BetLimit.objects.filter(
            user=user,
            bet_type=bet_type,
            limit_type='monthly',
            period_start__lte=now,
            period_end__gte=now
        ).first()
        
        if monthly_limit:
            if monthly_limit.used_amount + bet_amount > monthly_limit.max_amount:
                errors.append(f"超出每月投注限制，剩余额度: {monthly_limit.remaining_amount}元")
        
        return errors
    
    def check_per_bet_limit(self, user, bet_type, bet_amount):
        """检查单注限制"""
        errors = []
        
        now = timezone.now()
        
        per_bet_limit = BetLimit.objects.filter(
            user=user,
            bet_type=bet_type,
            limit_type='per_bet',
            period_start__lte=now,
            period_end__gte=now
        ).first()
        
        if per_bet_limit:
            if bet_amount > per_bet_limit.max_amount:
                errors.append(f"超出单注投注限制，最大额度: {per_bet_limit.max_amount}元")
        
        return errors


class BetValidationService:
    """投注验证服务"""
    
    def __init__(self):
        self.logger = logger
        self.amount_validator = BetAmountValidator()
        self.time_validator = BetTimeValidator()
        self.rule_validator = BetRuleValidator()
        self.balance_validator = UserBalanceValidator()
        self.limit_validator = BetLimitValidator()
    
    def validate_bet(self, user, bet_data):
        """验证投注"""
        all_errors = []
        
        # 金额验证
        amount_errors = self.amount_validator.validate(user, bet_data)
        all_errors.extend(amount_errors)
        
        # 时间验证
        time_errors = self.time_validator.validate(user, bet_data)
        all_errors.extend(time_errors)
        
        # 规则验证
        rule_errors = self.rule_validator.validate(user, bet_data)
        all_errors.extend(rule_errors)
        
        # 余额验证
        balance_errors = self.balance_validator.validate(user, bet_data)
        all_errors.extend(balance_errors)
        
        # 限制验证
        limit_errors = self.limit_validator.validate(user, bet_data)
        all_errors.extend(limit_errors)
        
        if all_errors:
            raise ValidationError(all_errors)
        
        return True
    
    def validate_bet_selection(self, user, selection_data):
        """验证投注选择"""
        errors = []
        
        match_id = selection_data.get('match_id')
        sport_type = selection_data.get('sport_type')
        odds = selection_data.get('odds')
        
        if not match_id:
            errors.append("比赛ID不能为空")
        
        if not sport_type:
            errors.append("运动类型不能为空")
        
        if not odds:
            errors.append("赔率不能为空")
        
        if odds and odds <= 1.0:
            errors.append("赔率必须大于1.0")
        
        if odds and odds > 1000.0:
            errors.append("赔率不能超过1000.0")
        
        # 验证比赛状态
        if match_id and sport_type:
            try:
                if sport_type == 'football':
                    match = FootballMatch.objects.get(match_id=match_id)
                elif sport_type == 'basketball':
                    match = BasketballMatch.objects.get(match_id=match_id)
                else:
                    errors.append(f"不支持的运动类型: {sport_type}")
                    return errors
                
                if match.betting_status != 'open':
                    errors.append(f"比赛{match_id}投注已关闭")
                
                if match.is_finished:
                    errors.append(f"比赛{match_id}已结束")
                
                if match.start_time <= timezone.now():
                    errors.append(f"比赛{match_id}已开始")
            
            except (FootballMatch.DoesNotExist, BasketballMatch.DoesNotExist):
                errors.append(f"比赛{match_id}不存在")
        
        return errors
    
    def validate_bet_type(self, bet_type_id):
        """验证投注类型"""
        errors = []
        
        try:
            bet_type = BetType.objects.get(bet_type_id=bet_type_id)
            
            if not bet_type.is_active:
                errors.append("投注类型已停用")
        
        except BetType.DoesNotExist:
            errors.append("投注类型不存在")
        
        return errors
