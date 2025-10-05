"""
会员管理序列化器
"""

from rest_framework import serializers
from django.contrib.auth import get_user_model
from .models import (
    Member, MemberGroup, MemberRule, MemberBalance,
    MemberPoints, MemberDetail, MemberLog, MemberWithdraw
)

User = get_user_model()


class MemberGroupSerializer(serializers.ModelSerializer):
    """会员分组序列化器"""
    member_count = serializers.SerializerMethodField()
    
    class Meta:
        model = MemberGroup
        fields = [
            'id', 'name', 'level', 'description', 'status',
            'min_points', 'max_points', 'upgrade_points',
            'discount_rate', 'bonus_rate', 'withdraw_limit', 'daily_bet_limit',
            'free_withdraw_count', 'priority_support', 'exclusive_games',
            'member_count', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']
    
    def get_member_count(self, obj):
        return obj.members.filter(status='active').count()


class MemberRuleSerializer(serializers.ModelSerializer):
    """会员规则序列化器"""
    target_groups_names = serializers.SerializerMethodField()
    target_users_count = serializers.SerializerMethodField()
    is_valid = serializers.SerializerMethodField()
    
    class Meta:
        model = MemberRule
        fields = [
            'id', 'name', 'rule_type', 'description', 'status',
            'conditions', 'actions', 'target_groups', 'target_groups_names',
            'target_users', 'target_users_count', 'priority', 'sort_order',
            'start_time', 'end_time', 'is_valid', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']
    
    def get_target_groups_names(self, obj):
        return [group.name for group in obj.target_groups.all()]
    
    def get_target_users_count(self, obj):
        return obj.target_users.count()
    
    def get_is_valid(self, obj):
        return obj.is_valid()


class MemberBalanceSerializer(serializers.ModelSerializer):
    """会员余额序列化器"""
    member_username = serializers.CharField(source='member.user.username', read_only=True)
    
    class Meta:
        model = MemberBalance
        fields = [
            'id', 'member', 'member_username', 'balance_type', 'amount',
            'min_amount', 'max_amount', 'is_frozen', 'freeze_reason',
            'freeze_time', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class MemberPointsSerializer(serializers.ModelSerializer):
    """会员积分序列化器"""
    member_username = serializers.CharField(source='member.user.username', read_only=True)
    
    class Meta:
        model = MemberPoints
        fields = [
            'id', 'member', 'member_username', 'point_type', 'points', 'balance',
            'description', 'order_id', 'activity_id', 'created_at', 'expires_at'
        ]
        read_only_fields = ['id', 'created_at']


class MemberDetailSerializer(serializers.ModelSerializer):
    """会员详情序列化器"""
    member_username = serializers.CharField(source='member.user.username', read_only=True)
    
    class Meta:
        model = MemberDetail
        fields = [
            'id', 'member', 'member_username', 'real_name', 'id_card', 'phone', 'email', 'address',
            'bank_name', 'bank_account', 'bank_holder',
            'language', 'timezone', 'notification_settings',
            'two_factor_enabled', 'security_questions', 'login_ip_whitelist',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class MemberLogSerializer(serializers.ModelSerializer):
    """会员日志序列化器"""
    member_username = serializers.CharField(source='member.user.username', read_only=True)
    
    class Meta:
        model = MemberLog
        fields = [
            'id', 'member', 'member_username', 'log_type', 'description',
            'ip_address', 'user_agent', 'device_info',
            'related_id', 'related_type', 'created_at'
        ]
        read_only_fields = ['id', 'created_at']


class MemberWithdrawSerializer(serializers.ModelSerializer):
    """会员提现序列化器"""
    member_username = serializers.CharField(source='member.user.username', read_only=True)
    reviewer_username = serializers.CharField(source='reviewer.username', read_only=True)
    processor_username = serializers.CharField(source='processor.username', read_only=True)
    
    class Meta:
        model = MemberWithdraw
        fields = [
            'id', 'member', 'member_username', 'withdraw_id', 'amount', 'fee', 'actual_amount',
            'payment_method', 'bank_name', 'bank_account', 'bank_holder',
            'status', 'remark', 'reject_reason',
            'reviewer', 'reviewer_username', 'reviewed_at',
            'processor', 'processor_username', 'processed_at', 'transaction_id',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'withdraw_id', 'actual_amount', 'created_at', 'updated_at']


class MemberSerializer(serializers.ModelSerializer):
    """会员序列化器"""
    user_username = serializers.CharField(source='user.username', read_only=True)
    user_email = serializers.EmailField(source='user.email', read_only=True)
    group_name = serializers.CharField(source='group.name', read_only=True)
    inviter_username = serializers.CharField(source='inviter.username', read_only=True)
    
    # 关联信息
    balances = MemberBalanceSerializer(many=True, read_only=True)
    detail = MemberDetailSerializer(read_only=True)
    
    class Meta:
        model = Member
        fields = [
            'id', 'user', 'user_username', 'user_email', 'member_id', 'nickname', 'avatar',
            'gender', 'birthday', 'group', 'group_name', 'level', 'status',
            'points', 'total_points_earned', 'total_points_spent',
            'total_bet_amount', 'total_win_amount', 'total_withdraw_amount', 'total_deposit_amount',
            'login_count', 'last_login_at', 'last_bet_at', 'last_withdraw_at',
            'inviter', 'inviter_username', 'invite_code',
            'balances', 'detail',
            'joined_at', 'upgraded_at', 'updated_at'
        ]
        read_only_fields = ['id', 'member_id', 'invite_code', 'joined_at', 'upgraded_at', 'updated_at']


class MemberCreateSerializer(serializers.ModelSerializer):
    """会员创建序列化器"""
    
    class Meta:
        model = Member
        fields = [
            'nickname', 'avatar', 'gender', 'birthday', 'group', 'level', 'inviter'
        ]
    
    def validate_invite_code(self, value):
        """验证邀请码"""
        if value:
            try:
                inviter = User.objects.get(member__invite_code=value)
                return inviter.id
            except User.DoesNotExist:
                raise serializers.ValidationError("邀请码无效")
        return None


class MemberWithdrawCreateSerializer(serializers.ModelSerializer):
    """会员提现创建序列化器"""
    
    class Meta:
        model = MemberWithdraw
        fields = [
            'amount', 'payment_method', 'bank_name', 'bank_account', 'bank_holder', 'remark'
        ]
    
    def validate_amount(self, value):
        """验证提现金额"""
        if value <= 0:
            raise serializers.ValidationError("提现金额必须大于0")
        return value


class MemberStatisticsSerializer(serializers.Serializer):
    """会员统计序列化器"""
    total_members = serializers.IntegerField()
    active_members = serializers.IntegerField()
    new_members_today = serializers.IntegerField()
    new_members_this_month = serializers.IntegerField()
    total_points = serializers.IntegerField()
    total_balance = serializers.DecimalField(max_digits=15, decimal_places=2)
    total_withdraw_amount = serializers.DecimalField(max_digits=15, decimal_places=2)
    pending_withdraws = serializers.IntegerField()


class MemberDashboardSerializer(serializers.Serializer):
    """会员仪表板序列化器"""
    total_members = serializers.IntegerField()
    active_members = serializers.IntegerField()
    total_groups = serializers.IntegerField()
    total_rules = serializers.IntegerField()
    total_points = serializers.IntegerField()
    total_balance = serializers.DecimalField(max_digits=15, decimal_places=2)
    recent_members = MemberSerializer(many=True, read_only=True)
    top_groups = MemberGroupSerializer(many=True, read_only=True)
    pending_withdraws = MemberWithdrawSerializer(many=True, read_only=True)


class MemberUpgradeSerializer(serializers.Serializer):
    """会员升级序列化器"""
    new_group_id = serializers.IntegerField()
    
    def validate_new_group_id(self, value):
        """验证新分组ID"""
        try:
            group = MemberGroup.objects.get(id=value, status='active')
            return value
        except MemberGroup.DoesNotExist:
            raise serializers.ValidationError("会员分组不存在")


class MemberPointsEarnSerializer(serializers.Serializer):
    """会员积分获得序列化器"""
    points = serializers.IntegerField(min_value=1)
    point_type = serializers.ChoiceField(choices=MemberPoints.POINT_TYPE_CHOICES)
    description = serializers.CharField(max_length=500)
    order_id = serializers.CharField(max_length=100, required=False)
    activity_id = serializers.CharField(max_length=100, required=False)


class MemberPointsSpendSerializer(serializers.Serializer):
    """会员积分消费序列化器"""
    points = serializers.IntegerField(min_value=1)
    description = serializers.CharField(max_length=500)
    order_id = serializers.CharField(max_length=100, required=False)
