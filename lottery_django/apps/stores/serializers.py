"""
店铺管理序列化器
"""

from rest_framework import serializers
from django.contrib.auth import get_user_model
from .models import (
    Store, StoreStaff, StorePoints, StoreRedPacket,
    StorePartnership, StoreAnnouncement, StoreTransaction,
    StoreGameplay, StoreCollection
)

User = get_user_model()


class StoreSerializer(serializers.ModelSerializer):
    """店铺序列化器"""
    owner_username = serializers.CharField(source='owner.username', read_only=True)
    owner_email = serializers.EmailField(source='owner.email', read_only=True)
    created_by_username = serializers.CharField(source='created_by.username', read_only=True)
    
    class Meta:
        model = Store
        fields = [
            'id', 'store_code', 'store_name', 'store_type', 'description',
            'contact_person', 'phone', 'email', 'address', 'province', 'city', 'district',
            'business_hours', 'status', 'level', 'commission_rate',
            'min_withdraw_amount', 'max_withdraw_amount',
            'total_sales', 'total_commission', 'customer_count', 'order_count',
            'owner', 'owner_username', 'owner_email', 'created_by', 'created_by_username',
            'created_at', 'updated_at', 'last_active_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at', 'last_active_at']


class StoreCreateSerializer(serializers.ModelSerializer):
    """店铺创建序列化器"""
    
    class Meta:
        model = Store
        fields = [
            'store_code', 'store_name', 'store_type', 'description',
            'contact_person', 'phone', 'email', 'address', 'province', 'city', 'district',
            'business_hours', 'commission_rate', 'min_withdraw_amount', 'max_withdraw_amount'
        ]
    
    def validate_store_code(self, value):
        """验证店铺编码唯一性"""
        if Store.objects.filter(store_code=value).exists():
            raise serializers.ValidationError("店铺编码已存在")
        return value


class StoreStaffSerializer(serializers.ModelSerializer):
    """店铺员工序列化器"""
    user_username = serializers.CharField(source='user.username', read_only=True)
    user_email = serializers.EmailField(source='user.email', read_only=True)
    user_nickname = serializers.CharField(source='user.nickname', read_only=True)
    store_name = serializers.CharField(source='store.store_name', read_only=True)
    
    class Meta:
        model = StoreStaff
        fields = [
            'id', 'store', 'store_name', 'user', 'user_username', 'user_email', 'user_nickname',
            'role', 'status', 'can_sell', 'can_withdraw', 'can_manage_staff', 'can_view_reports',
            'base_salary', 'commission_rate', 'joined_at', 'left_at', 'last_login_at'
        ]
        read_only_fields = ['id', 'joined_at', 'left_at', 'last_login_at']


class StoreStaffCreateSerializer(serializers.ModelSerializer):
    """店铺员工创建序列化器"""
    
    class Meta:
        model = StoreStaff
        fields = [
            'user', 'role', 'can_sell', 'can_withdraw', 'can_manage_staff', 'can_view_reports',
            'base_salary', 'commission_rate'
        ]
    
    def validate(self, data):
        """验证员工唯一性"""
        store = self.context['store']
        user = data['user']
        
        if StoreStaff.objects.filter(store=store, user=user).exists():
            raise serializers.ValidationError("该用户已经是店铺员工")
        
        return data


class StorePointsSerializer(serializers.ModelSerializer):
    """店铺积分序列化器"""
    user_username = serializers.CharField(source='user.username', read_only=True)
    user_nickname = serializers.CharField(source='user.nickname', read_only=True)
    store_name = serializers.CharField(source='store.store_name', read_only=True)
    staff_username = serializers.CharField(source='staff.user.username', read_only=True)
    
    class Meta:
        model = StorePoints
        fields = [
            'id', 'store', 'store_name', 'user', 'user_username', 'user_nickname',
            'point_type', 'points', 'balance', 'description', 'order_id',
            'staff', 'staff_username', 'created_at', 'expires_at'
        ]
        read_only_fields = ['id', 'created_at']


class StoreRedPacketSerializer(serializers.ModelSerializer):
    """店铺红包序列化器"""
    store_name = serializers.CharField(source='store.store_name', read_only=True)
    remaining_amount = serializers.SerializerMethodField()
    is_valid = serializers.SerializerMethodField()
    
    class Meta:
        model = StoreRedPacket
        fields = [
            'id', 'store', 'store_name', 'packet_name', 'packet_type', 'description',
            'total_amount', 'min_amount', 'max_amount', 'used_amount', 'remaining_amount',
            'min_order_amount', 'max_use_count', 'used_count', 'status', 'is_public',
            'is_valid', 'start_time', 'end_time', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'used_amount', 'used_count', 'created_at', 'updated_at']
    
    def get_remaining_amount(self, obj):
        return obj.get_remaining_amount()
    
    def get_is_valid(self, obj):
        return obj.is_valid()


class StorePartnershipSerializer(serializers.ModelSerializer):
    """店铺合作序列化器"""
    store_name = serializers.CharField(source='store.store_name', read_only=True)
    is_active = serializers.SerializerMethodField()
    
    class Meta:
        model = StorePartnership
        fields = [
            'id', 'store', 'store_name', 'partner_name', 'partner_type',
            'contact_person', 'contact_phone', 'contact_email',
            'cooperation_content', 'commission_rate', 'contract_start', 'contract_end',
            'status', 'notes', 'is_active', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']
    
    def get_is_active(self, obj):
        return obj.is_active()


class StoreAnnouncementSerializer(serializers.ModelSerializer):
    """店铺公告序列化器"""
    store_name = serializers.CharField(source='store.store_name', read_only=True)
    is_published = serializers.SerializerMethodField()
    
    class Meta:
        model = StoreAnnouncement
        fields = [
            'id', 'store', 'store_name', 'title', 'content', 'priority', 'status',
            'is_pinned', 'target_audience', 'is_published', 'publish_time', 'expire_time',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']
    
    def get_is_published(self, obj):
        return obj.is_published()


class StoreTransactionSerializer(serializers.ModelSerializer):
    """店铺流水序列化器"""
    store_name = serializers.CharField(source='store.store_name', read_only=True)
    staff_username = serializers.CharField(source='staff.user.username', read_only=True)
    
    class Meta:
        model = StoreTransaction
        fields = [
            'id', 'store', 'store_name', 'transaction_type', 'amount',
            'balance_before', 'balance_after', 'status', 'order_id', 'description',
            'staff', 'staff_username', 'created_at', 'completed_at'
        ]
        read_only_fields = ['id', 'created_at', 'completed_at']


class StoreGameplaySerializer(serializers.ModelSerializer):
    """店铺玩法序列化器"""
    store_name = serializers.CharField(source='store.store_name', read_only=True)
    is_active = serializers.SerializerMethodField()
    
    class Meta:
        model = StoreGameplay
        fields = [
            'id', 'store', 'store_name', 'gameplay_name', 'gameplay_type', 'description',
            'min_bet_amount', 'max_bet_amount', 'commission_rate', 'status',
            'is_featured', 'sort_order', 'is_active', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']
    
    def get_is_active(self, obj):
        return obj.is_active()


class StoreCollectionSerializer(serializers.ModelSerializer):
    """店铺收款序列化器"""
    store_name = serializers.CharField(source='store.store_name', read_only=True)
    customer_username = serializers.CharField(source='customer.username', read_only=True)
    staff_username = serializers.CharField(source='staff.user.username', read_only=True)
    
    class Meta:
        model = StoreCollection
        fields = [
            'id', 'store', 'store_name', 'order_id', 'customer', 'customer_username',
            'amount', 'payment_method', 'transaction_id', 'status', 'staff', 'staff_username',
            'notes', 'created_at', 'completed_at'
        ]
        read_only_fields = ['id', 'created_at', 'completed_at']


class StoreStatisticsSerializer(serializers.Serializer):
    """店铺统计序列化器"""
    store = StoreSerializer(read_only=True)
    today_sales = serializers.DecimalField(max_digits=15, decimal_places=2)
    today_orders = serializers.IntegerField()
    month_sales = serializers.DecimalField(max_digits=15, decimal_places=2)
    month_orders = serializers.IntegerField()
    active_staff = serializers.IntegerField()
    total_points_earned = serializers.IntegerField()
    total_customers = serializers.IntegerField()
    total_commission = serializers.DecimalField(max_digits=15, decimal_places=2)


class StoreDashboardSerializer(serializers.Serializer):
    """店铺仪表板序列化器"""
    total_stores = serializers.IntegerField()
    active_stores = serializers.IntegerField()
    total_sales = serializers.DecimalField(max_digits=15, decimal_places=2)
    total_commission = serializers.DecimalField(max_digits=15, decimal_places=2)
    total_staff = serializers.IntegerField()
    recent_stores = StoreSerializer(many=True, read_only=True)
    top_stores = StoreSerializer(many=True, read_only=True)
