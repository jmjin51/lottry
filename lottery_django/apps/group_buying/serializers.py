"""
合买系统序列化器
"""
from rest_framework import serializers
from django.contrib.auth import get_user_model
from .models import GroupBuying, GroupBuyingMember, GroupBuyingOrder, GroupBuyingTicket, GroupBuyingStatistics

User = get_user_model()


class GroupBuyingSerializer(serializers.ModelSerializer):
    """合买序列化器"""
    
    creator_name = serializers.CharField(source='creator.username', read_only=True)
    creator_nickname = serializers.CharField(source='creator.nickname', read_only=True)
    creator_avatar = serializers.CharField(source='creator.avatar', read_only=True)
    
    remaining_amount = serializers.SerializerMethodField()
    remaining_members = serializers.SerializerMethodField()
    creator_share = serializers.SerializerMethodField()
    is_full = serializers.SerializerMethodField()
    can_join = serializers.SerializerMethodField()
    
    class Meta:
        model = GroupBuying
        fields = [
            'id', 'title', 'description', 'creator', 'creator_name', 'creator_nickname', 'creator_avatar',
            'lottery_type', 'lottery_period', 'lottery_date', 'total_amount', 'min_join_amount', 
            'max_join_amount', 'max_members', 'status', 'current_amount', 'current_members',
            'winning_amount', 'creator_winning', 'members_winning', 'created_at', 'updated_at',
            'closed_at', 'is_public', 'auto_close', 'close_before_minutes',
            'remaining_amount', 'remaining_members', 'creator_share', 'is_full', 'can_join'
        ]
        read_only_fields = [
            'id', 'creator', 'status', 'current_amount', 'current_members', 'winning_amount',
            'creator_winning', 'members_winning', 'created_at', 'updated_at', 'closed_at'
        ]
    
    def get_remaining_amount(self, obj):
        return obj.get_remaining_amount()
    
    def get_remaining_members(self, obj):
        return obj.get_remaining_members()
    
    def get_creator_share(self, obj):
        return obj.get_creator_share()
    
    def get_is_full(self, obj):
        return obj.is_full()
    
    def get_can_join(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            can_join, _ = obj.can_join(request.user, obj.min_join_amount)
            return can_join
        return False


class GroupBuyingCreateSerializer(serializers.ModelSerializer):
    """合买创建序列化器"""
    
    class Meta:
        model = GroupBuying
        fields = [
            'title', 'description', 'lottery_type', 'lottery_period', 'lottery_date',
            'total_amount', 'min_join_amount', 'max_join_amount', 'max_members',
            'is_public', 'auto_close', 'close_before_minutes'
        ]
    
    def validate_total_amount(self, value):
        if value <= 0:
            raise serializers.ValidationError("总金额必须大于0")
        return value
    
    def validate_min_join_amount(self, value):
        if value <= 0:
            raise serializers.ValidationError("最小参与金额必须大于0")
        return value
    
    def validate_max_join_amount(self, value):
        if value <= 0:
            raise serializers.ValidationError("最大参与金额必须大于0")
        return value
    
    def validate(self, data):
        if data['min_join_amount'] > data['max_join_amount']:
            raise serializers.ValidationError("最小参与金额不能大于最大参与金额")
        
        if data['max_join_amount'] > data['total_amount']:
            raise serializers.ValidationError("最大参与金额不能大于总金额")
        
        return data


class GroupBuyingMemberSerializer(serializers.ModelSerializer):
    """合买参与人序列化器"""
    
    user_name = serializers.CharField(source='user.username', read_only=True)
    user_nickname = serializers.CharField(source='user.nickname', read_only=True)
    user_avatar = serializers.CharField(source='user.avatar', read_only=True)
    group_buying_title = serializers.CharField(source='group_buying.title', read_only=True)
    
    class Meta:
        model = GroupBuyingMember
        fields = [
            'id', 'group_buying', 'group_buying_title', 'user', 'user_name', 'user_nickname', 
            'user_avatar', 'amount', 'share_ratio', 'status', 'winning_amount', 'bonus_amount',
            'joined_at', 'confirmed_at', 'cancelled_at'
        ]
        read_only_fields = [
            'id', 'user', 'share_ratio', 'winning_amount', 'bonus_amount',
            'joined_at', 'confirmed_at', 'cancelled_at'
        ]


class GroupBuyingJoinSerializer(serializers.Serializer):
    """合买参与序列化器"""
    
    amount = serializers.DecimalField(max_digits=10, decimal_places=2)
    
    def validate_amount(self, value):
        if value <= 0:
            raise serializers.ValidationError("参与金额必须大于0")
        return value


class GroupBuyingOrderSerializer(serializers.ModelSerializer):
    """合买订单序列化器"""
    
    group_buying_title = serializers.CharField(source='group_buying.title', read_only=True)
    member_user_name = serializers.CharField(source='member.user.username', read_only=True)
    
    class Meta:
        model = GroupBuyingOrder
        fields = [
            'id', 'order_no', 'group_buying', 'group_buying_title', 'member', 'member_user_name',
            'amount', 'status', 'payment_method', 'payment_time', 'payment_no',
            'created_at', 'updated_at'
        ]
        read_only_fields = [
            'id', 'order_no', 'group_buying', 'member', 'status', 'payment_time', 
            'payment_no', 'created_at', 'updated_at'
        ]


class GroupBuyingTicketSerializer(serializers.ModelSerializer):
    """合买彩票序列化器"""
    
    group_buying_title = serializers.CharField(source='group_buying.title', read_only=True)
    
    class Meta:
        model = GroupBuyingTicket
        fields = [
            'id', 'group_buying', 'group_buying_title', 'ticket_no', 'ticket_type',
            'ticket_content', 'ticket_amount', 'status', 'winning_amount', 'bonus_amount',
            'created_at', 'updated_at'
        ]
        read_only_fields = [
            'id', 'group_buying', 'status', 'winning_amount', 'bonus_amount',
            'created_at', 'updated_at'
        ]


class GroupBuyingStatisticsSerializer(serializers.ModelSerializer):
    """合买统计序列化器"""
    
    user_name = serializers.CharField(source='user.username', read_only=True)
    user_nickname = serializers.CharField(source='user.nickname', read_only=True)
    win_rate = serializers.SerializerMethodField()
    profit_rate = serializers.SerializerMethodField()
    
    class Meta:
        model = GroupBuyingStatistics
        fields = [
            'user', 'user_name', 'user_nickname',
            'created_count', 'created_amount', 'created_winning',
            'participated_count', 'participated_amount', 'participated_winning',
            'total_count', 'total_amount', 'total_winning',
            'win_rate', 'profit_rate', 'updated_at'
        ]
        read_only_fields = [
            'user', 'created_count', 'created_amount', 'created_winning',
            'participated_count', 'participated_amount', 'participated_winning',
            'total_count', 'total_amount', 'total_winning', 'updated_at'
        ]
    
    def get_win_rate(self, obj):
        return obj.get_win_rate()
    
    def get_profit_rate(self, obj):
        return obj.get_profit_rate()


class GroupBuyingListSerializer(serializers.ModelSerializer):
    """合买列表序列化器（简化版）"""
    
    creator_name = serializers.CharField(source='creator.username', read_only=True)
    creator_nickname = serializers.CharField(source='creator.nickname', read_only=True)
    remaining_amount = serializers.SerializerMethodField()
    remaining_members = serializers.SerializerMethodField()
    is_full = serializers.SerializerMethodField()
    
    class Meta:
        model = GroupBuying
        fields = [
            'id', 'title', 'creator_name', 'creator_nickname', 'lottery_type', 
            'lottery_period', 'lottery_date', 'total_amount', 'current_amount',
            'current_members', 'max_members', 'status', 'remaining_amount',
            'remaining_members', 'is_full', 'created_at'
        ]
    
    def get_remaining_amount(self, obj):
        return obj.get_remaining_amount()
    
    def get_remaining_members(self, obj):
        return obj.get_remaining_members()
    
    def get_is_full(self, obj):
        return obj.is_full()


class GroupBuyingDetailSerializer(GroupBuyingSerializer):
    """合买详情序列化器"""
    
    members = GroupBuyingMemberSerializer(many=True, read_only=True)
    tickets = GroupBuyingTicketSerializer(many=True, read_only=True)
    
    class Meta(GroupBuyingSerializer.Meta):
        fields = GroupBuyingSerializer.Meta.fields + ['members', 'tickets']
