"""
投注序列化器
"""
from rest_framework import serializers
from django.utils import timezone
from decimal import Decimal
from .models import (
    BetType, Bet, BetSelection, Order, BetLimit, 
    FollowOrder, FollowRecord, BettingMethod, BettingMethodSetting, BettingMethodCommission
)
from apps.users.models import User
from apps.sports.models import FootballMatch, BasketballMatch, Market, Bookmaker
import logging

logger = logging.getLogger('lottery_django.betting')


class BetTypeSerializer(serializers.ModelSerializer):
    """投注类型序列化器"""
    
    class Meta:
        model = BetType
        fields = [
            'bet_type_id', 'name', 'bet_type', 'description', 
            'min_selections', 'max_selections', 'min_odds', 'max_odds',
            'commission_rate', 'is_active', 'create_time', 'update_time'
        ]
        read_only_fields = ['bet_type_id', 'create_time', 'update_time']




class BetSelectionSerializer(serializers.ModelSerializer):
    """投注选择序列化器"""
    
    class Meta:
        model = BetSelection
        fields = [
            'selection_id', 'bet', 'match_id', 'sport_type', 
            'market_id', 'bookmaker_id', 'selection_type', 'selection_value',
            'odds', 'status', 'create_time', 'update_time'
        ]
        read_only_fields = ['selection_id', 'create_time', 'update_time']


class BetSerializer(serializers.ModelSerializer):
    """投注序列化器"""
    selections = BetSelectionSerializer(many=True, read_only=True)
    bet_type_name = serializers.CharField(source='bet_type.name', read_only=True)
    user_username = serializers.CharField(source='user.username', read_only=True)
    
    class Meta:
        model = Bet
        fields = [
            'bet_id', 'user', 'user_username', 'bet_type', 'bet_type_name',
            'bet_amount', 'odds', 'potential_win', 'commission', 'net_profit',
            'status', 'selections', 'create_time', 'update_time'
        ]
        read_only_fields = ['bet_id', 'create_time', 'update_time']
    
    def validate_bet_amount(self, value):
        """验证投注金额"""
        if value <= 0:
            raise serializers.ValidationError("投注金额必须大于0")
        if value < Decimal('1.00'):
            raise serializers.ValidationError("投注金额不能少于1元")
        if value > Decimal('100000.00'):
            raise serializers.ValidationError("投注金额不能超过100000元")
        return value
    
    def validate(self, data):
        """验证投注数据"""
        user = data.get('user')
        bet_type = data.get('bet_type')
        bet_amount = data.get('bet_amount')
        
        # 检查用户余额
        if user.money < bet_amount:
            raise serializers.ValidationError("用户余额不足")
        
        # 检查投注类型
        if not bet_type.is_active:
            raise serializers.ValidationError("投注类型已禁用")
        
        return data


class OrderSerializer(serializers.ModelSerializer):
    """订单序列化器"""
    bets = BetSerializer(many=True, read_only=True)
    user_username = serializers.CharField(source='user.username', read_only=True)
    
    class Meta:
        model = Order
        fields = [
            'order_id', 'user', 'user_username', 'order_number', 'bets',
            'total_amount', 'total_odds', 'total_potential_win', 'total_commission',
            'status', 'create_time', 'update_time'
        ]
        read_only_fields = ['order_id', 'create_time', 'update_time']


class BetLimitSerializer(serializers.ModelSerializer):
    """投注限制序列化器"""
    
    class Meta:
        model = BetLimit
        fields = [
            'limit_id', 'user', 'limit_type', 'limit_value', 
            'current_value', 'period_start', 'period_end',
            'status', 'create_time', 'update_time'
        ]
        read_only_fields = ['limit_id', 'create_time', 'update_time']


class FollowOrderSerializer(serializers.ModelSerializer):
    """跟单管理序列化器"""
    follower_username = serializers.CharField(source='follower.username', read_only=True)
    target_username = serializers.CharField(source='target_user.username', read_only=True)
    
    class Meta:
        model = FollowOrder
        fields = [
            'follow_id', 'follower', 'follower_username', 'target_user', 'target_username',
            'follow_type', 'status', 'follow_percentage', 'follow_amount',
            'min_follow_amount', 'max_follow_amount', 'max_follow_bets', 'follow_hours',
            'auto_follow', 'total_followed', 'total_amount', 'success_count', 'win_amount',
            'create_time', 'update_time', 'last_follow_time', 'end_time', 'remark'
        ]
        read_only_fields = ['follow_id', 'create_time', 'update_time', 'last_follow_time', 'end_time']


class FollowRecordSerializer(serializers.ModelSerializer):
    """跟单记录序列化器"""
    follow_order_id = serializers.CharField(source='follow_order.follow_id', read_only=True)
    original_bet_id = serializers.CharField(source='original_bet.bet_id', read_only=True)
    follow_bet_id = serializers.CharField(source='follow_bet.bet_id', read_only=True)
    
    class Meta:
        model = FollowRecord
        fields = [
            'record_id', 'follow_order', 'follow_order_id', 'original_bet', 'original_bet_id',
            'follow_bet', 'follow_bet_id', 'follow_amount', 'original_amount', 'follow_ratio',
            'status', 'is_winner', 'win_amount', 'create_time', 'update_time'
        ]
        read_only_fields = ['record_id', 'create_time', 'update_time']


class BetCreateSerializer(serializers.Serializer):
    """投注创建序列化器"""
    bet_type_id = serializers.CharField(max_length=64)
    bet_amount = serializers.DecimalField(max_digits=15, decimal_places=2)
    selections = serializers.ListField(
        child=serializers.DictField(),
        min_length=1
    )
    
    def validate_bet_type_id(self, value):
        """验证投注类型ID"""
        try:
            bet_type = BetType.objects.get(bet_type_id=value)
            if not bet_type.is_active:
                raise serializers.ValidationError("投注类型已禁用")
            return value
        except BetType.DoesNotExist:
            raise serializers.ValidationError("投注类型不存在")
    
    def validate_selections(self, value):
        """验证投注选择"""
        if not value:
            raise serializers.ValidationError("投注选择不能为空")
        
        for selection in value:
            if 'odds' not in selection:
                raise serializers.ValidationError("投注选择必须包含赔率")
            if 'match_id' not in selection:
                raise serializers.ValidationError("投注选择必须包含比赛ID")
            if 'market_id' not in selection:
                raise serializers.ValidationError("投注选择必须包含市场ID")
        
        return value
    
    def validate(self, data):
        """验证投注数据"""
        bet_type_id = data.get('bet_type_id')
        bet_amount = data.get('bet_amount')
        selections = data.get('selections')
        
        try:
            bet_type = BetType.objects.get(bet_type_id=bet_type_id)
            
            # 检查选择数量
            if len(selections) < bet_type.min_selections:
                raise serializers.ValidationError(f"投注选择数量不能少于{bet_type.min_selections}个")
            
            if len(selections) > bet_type.max_selections:
                raise serializers.ValidationError(f"投注选择数量不能超过{bet_type.max_selections}个")
            
            # 检查投注金额
            if bet_amount < bet_type.min_amount:
                raise serializers.ValidationError(f"投注金额不能少于{bet_type.min_amount}元")
            
            if bet_amount > bet_type.max_amount:
                raise serializers.ValidationError(f"投注金额不能超过{bet_type.max_amount}元")
        
        except BetType.DoesNotExist:
            raise serializers.ValidationError("投注类型不存在")
        
        return data


class BetQuerySerializer(serializers.Serializer):
    """投注查询序列化器"""
    status = serializers.CharField(required=False)
    bet_type_id = serializers.CharField(required=False)
    start_date = serializers.DateTimeField(required=False)
    end_date = serializers.DateTimeField(required=False)
    page = serializers.IntegerField(min_value=1, default=1)
    page_size = serializers.IntegerField(min_value=1, max_value=100, default=20)


class BetCancelSerializer(serializers.Serializer):
    """投注取消序列化器"""
    bet_id = serializers.CharField(max_length=64)
    reason = serializers.CharField(max_length=200, required=False)
    
    def validate_bet_id(self, value):
        """验证投注ID"""
        try:
            bet = Bet.objects.get(bet_id=value)
            if bet.status not in ['pending', 'confirmed']:
                raise serializers.ValidationError("只能取消待处理或已确认的投注")
            return value
        except Bet.DoesNotExist:
            raise serializers.ValidationError("投注不存在")


class BetStatisticsQuerySerializer(serializers.Serializer):
    """投注统计查询序列化器"""
    statistics_type = serializers.ChoiceField(
        choices=['daily', 'weekly', 'monthly', 'yearly'],
        required=False
    )
    start_date = serializers.DateTimeField(required=False)
    end_date = serializers.DateTimeField(required=False)


class BetSummarySerializer(serializers.Serializer):
    """投注摘要序列化器"""
    total_bets = serializers.IntegerField()
    total_amount = serializers.DecimalField(max_digits=15, decimal_places=2)
    total_wins = serializers.IntegerField()
    total_win_amount = serializers.DecimalField(max_digits=15, decimal_places=2)
    total_losses = serializers.IntegerField()
    total_loss_amount = serializers.DecimalField(max_digits=15, decimal_places=2)
    win_rate = serializers.DecimalField(max_digits=5, decimal_places=2)
    profit_loss = serializers.DecimalField(max_digits=15, decimal_places=2)
    pending_bets = serializers.IntegerField()
    pending_amount = serializers.DecimalField(max_digits=15, decimal_places=2)


class BettingMethodSerializer(serializers.ModelSerializer):
    """投注方式序列化器"""
    
    class Meta:
        model = BettingMethod
        fields = [
            'method_id', 'method_type', 'name', 'description',
            'is_active', 'min_commission_rate', 'max_commission_rate', 
            'default_commission_rate', 'platform_commission_rate',
            'sort_order', 'icon', 'create_time', 'update_time'
        ]
        read_only_fields = ['method_id', 'create_time', 'update_time']
    
    def validate_min_commission_rate(self, value):
        """验证最小佣金比例"""
        if value < Decimal('0.01') or value > Decimal('0.10'):
            raise serializers.ValidationError("最小佣金比例必须在1%-10%之间")
        return value
    
    def validate_max_commission_rate(self, value):
        """验证最大佣金比例"""
        if value < Decimal('0.01') or value > Decimal('0.10'):
            raise serializers.ValidationError("最大佣金比例必须在1%-10%之间")
        return value
    
    def validate_default_commission_rate(self, value):
        """验证默认佣金比例"""
        if value < Decimal('0.01') or value > Decimal('0.10'):
            raise serializers.ValidationError("默认佣金比例必须在1%-10%之间")
        return value
    
    def validate(self, data):
        """验证数据一致性"""
        min_rate = data.get('min_commission_rate')
        max_rate = data.get('max_commission_rate')
        default_rate = data.get('default_commission_rate')
        
        if min_rate and max_rate and min_rate > max_rate:
            raise serializers.ValidationError("最小佣金比例不能大于最大佣金比例")
        
        if default_rate and min_rate and max_rate:
            if default_rate < min_rate or default_rate > max_rate:
                raise serializers.ValidationError("默认佣金比例必须在最小和最大佣金比例之间")
        
        return data


class BettingMethodSettingSerializer(serializers.ModelSerializer):
    """投注方式配置序列化器"""
    
    betting_method_name = serializers.CharField(source='betting_method.name', read_only=True)
    
    class Meta:
        model = BettingMethodSetting
        fields = [
            'setting_id', 'betting_method', 'betting_method_name',
            'setting_type', 'setting_key', 'setting_value', 
            'setting_description', 'is_active', 'create_time', 'update_time'
        ]
        read_only_fields = ['setting_id', 'create_time', 'update_time']
    
    def validate_setting_value(self, value):
        """验证配置值"""
        if not value or value.strip() == '':
            raise serializers.ValidationError("配置值不能为空")
        return value.strip()


class BettingMethodCommissionSerializer(serializers.ModelSerializer):
    """投注方式佣金序列化器"""
    
    betting_method_name = serializers.CharField(source='betting_method.name', read_only=True)
    user_username = serializers.CharField(source='user.username', read_only=True)
    
    class Meta:
        model = BettingMethodCommission
        fields = [
            'commission_id', 'betting_method', 'betting_method_name',
            'user', 'user_username', 'commission_type', 'base_amount',
            'commission_rate', 'commission_amount', 'status',
            'related_id', 'related_type', 'settle_time', 'settle_remark',
            'remark', 'create_time', 'update_time'
        ]
        read_only_fields = ['commission_id', 'create_time', 'update_time']
    
    def validate_base_amount(self, value):
        """验证基础金额"""
        if value <= 0:
            raise serializers.ValidationError("基础金额必须大于0")
        return value
    
    def validate_commission_rate(self, value):
        """验证佣金比例"""
        if value < 0 or value > 1:
            raise serializers.ValidationError("佣金比例必须在0-1之间")
        return value


class BettingMethodStatsSerializer(serializers.Serializer):
    """投注方式统计序列化器"""
    
    betting_method = BettingMethodSerializer(read_only=True)
    total_commission = serializers.DecimalField(max_digits=15, decimal_places=2)
    creator_commission = serializers.DecimalField(max_digits=15, decimal_places=2)
    platform_commission = serializers.DecimalField(max_digits=15, decimal_places=2)
    commission_count = serializers.IntegerField()
    settled_count = serializers.IntegerField()
    pending_count = serializers.IntegerField()


class CommissionRateSettingSerializer(serializers.Serializer):
    """佣金比例设置序列化器"""
    
    betting_method_id = serializers.UUIDField()
    commission_rate = serializers.DecimalField(max_digits=5, decimal_places=4)
    user_id = serializers.IntegerField(required=False)
    
    def validate_commission_rate(self, value):
        """验证佣金比例"""
        if value < Decimal('0.01') or value > Decimal('0.10'):
            raise serializers.ValidationError("佣金比例必须在1%-10%之间")
        return value
    
    def validate_betting_method_id(self, value):
        """验证投注方式ID"""
        try:
            betting_method = BettingMethod.objects.get(method_id=value)
            if not betting_method.is_active:
                raise serializers.ValidationError("投注方式已禁用")
        except BettingMethod.DoesNotExist:
            raise serializers.ValidationError("投注方式不存在")
        return value


class CommissionCalculationSerializer(serializers.Serializer):
    """佣金计算序列化器"""
    
    winning_amount = serializers.DecimalField(max_digits=15, decimal_places=2)
    betting_method_id = serializers.UUIDField()
    user_id = serializers.IntegerField()
    related_id = serializers.CharField(required=False, allow_blank=True)
    related_type = serializers.CharField(required=False, allow_blank=True)
    
    def validate_winning_amount(self, value):
        """验证中奖金额"""
        if value <= 0:
            raise serializers.ValidationError("中奖金额必须大于0")
        return value
    
    def validate_betting_method_id(self, value):
        """验证投注方式ID"""
        try:
            betting_method = BettingMethod.objects.get(method_id=value)
            if not betting_method.is_active:
                raise serializers.ValidationError("投注方式已禁用")
        except BettingMethod.DoesNotExist:
            raise serializers.ValidationError("投注方式不存在")
        return value
    
    def validate_user_id(self, value):
        """验证用户ID"""
        try:
            User.objects.get(id=value)
        except User.DoesNotExist:
            raise serializers.ValidationError("用户不存在")
        return value
