"""
后台管理系统序列化器
"""
from rest_framework import serializers
from django.contrib.auth import get_user_model
from .models import (
    AdminUser, AdminLog, AdminPermission, AdminMenu, 
    SystemConfig, AdminNotification, AdminDashboard
)
from apps.group_buying.models import GroupBuying, GroupBuyingMember, GroupBuyingStatistics

User = get_user_model()


class AdminUserSerializer(serializers.ModelSerializer):
    """后台管理员序列化器"""
    
    username = serializers.CharField(source='user.username', read_only=True)
    email = serializers.CharField(source='user.email', read_only=True)
    nickname = serializers.CharField(source='user.nickname', read_only=True)
    avatar = serializers.CharField(source='user.avatar', read_only=True)
    is_active = serializers.BooleanField(source='user.is_active', read_only=True)
    date_joined = serializers.DateTimeField(source='user.date_joined', read_only=True)
    
    class Meta:
        model = AdminUser
        fields = [
            'id', 'user', 'username', 'email', 'nickname', 'avatar', 'is_active', 'date_joined',
            'role', 'status', 'permissions', 'last_login_ip', 'last_login_at', 'login_count',
            'max_operations_per_day', 'current_daily_operations', 'created_at', 'updated_at'
        ]
        read_only_fields = [
            'id', 'user', 'last_login_ip', 'last_login_at', 'login_count',
            'current_daily_operations', 'created_at', 'updated_at'
        ]


class AdminUserCreateSerializer(serializers.ModelSerializer):
    """后台管理员创建序列化器"""
    
    username = serializers.CharField(write_only=True)
    email = serializers.EmailField(write_only=True)
    password = serializers.CharField(write_only=True, min_length=6)
    nickname = serializers.CharField(write_only=True, required=False)
    
    class Meta:
        model = AdminUser
        fields = [
            'username', 'email', 'password', 'nickname', 'role', 'status', 'permissions',
            'max_operations_per_day'
        ]
    
    def create(self, validated_data):
        """创建用户和管理员"""
        from django.contrib.auth import get_user_model
        
        # 创建用户
        user_data = {
            'username': validated_data['username'],
            'email': validated_data['email'],
            'password': validated_data['password'],
            'nickname': validated_data.get('nickname', validated_data['username'])
        }
        
        user = User.objects.create_user(**user_data)
        
        # 创建管理员
        admin_data = {
            'user': user,
            'role': validated_data.get('role', 'operator'),
            'status': validated_data.get('status', 'active'),
            'permissions': validated_data.get('permissions', {}),
            'max_operations_per_day': validated_data.get('max_operations_per_day', 1000)
        }
        
        admin_user = AdminUser.objects.create(**admin_data)
        return admin_user


class AdminLogSerializer(serializers.ModelSerializer):
    """后台日志序列化器"""
    
    admin_username = serializers.CharField(source='admin_user.user.username', read_only=True)
    admin_nickname = serializers.CharField(source='admin_user.user.nickname', read_only=True)
    
    class Meta:
        model = AdminLog
        fields = [
            'id', 'admin_user', 'admin_username', 'admin_nickname', 'action', 'module',
            'description', 'target_type', 'target_id', 'target_name', 'success',
            'error_message', 'ip_address', 'user_agent', 'request_data', 'created_at'
        ]
        read_only_fields = [
            'id', 'admin_user', 'admin_username', 'admin_nickname', 'created_at'
        ]


class AdminPermissionSerializer(serializers.ModelSerializer):
    """后台权限序列化器"""
    
    class Meta:
        model = AdminPermission
        fields = [
            'id', 'name', 'code', 'permission_type', 'module', 'description',
            'is_active', 'sort_order', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class AdminMenuSerializer(serializers.ModelSerializer):
    """后台菜单序列化器"""
    
    children = serializers.SerializerMethodField()
    permission_name = serializers.CharField(source='permission.name', read_only=True)
    
    class Meta:
        model = AdminMenu
        fields = [
            'id', 'name', 'code', 'menu_type', 'parent', 'path', 'component',
            'icon', 'permission', 'permission_name', 'is_active', 'is_visible',
            'sort_order', 'children', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'children', 'created_at', 'updated_at']
    
    def get_children(self, obj):
        """获取子菜单"""
        children = obj.children.filter(is_active=True, is_visible=True).order_by('sort_order')
        return AdminMenuSerializer(children, many=True).data


class SystemConfigSerializer(serializers.ModelSerializer):
    """系统配置序列化器"""
    
    updated_by_username = serializers.CharField(source='updated_by.user.username', read_only=True)
    
    class Meta:
        model = SystemConfig
        fields = [
            'id', 'key', 'name', 'value', 'config_type', 'category', 'description',
            'default_value', 'is_required', 'is_editable', 'validation_rule',
            'updated_by', 'updated_by_username', 'created_at', 'updated_at'
        ]
        read_only_fields = [
            'id', 'updated_by', 'updated_by_username', 'created_at', 'updated_at'
        ]


class SystemConfigUpdateSerializer(serializers.ModelSerializer):
    """系统配置更新序列化器"""
    
    class Meta:
        model = SystemConfig
        fields = ['value']
    
    def validate_value(self, value):
        """验证配置值"""
        config_type = self.instance.config_type
        
        if config_type == 'boolean':
            if value.lower() not in ['true', 'false', '1', '0', 'yes', 'no']:
                raise serializers.ValidationError("布尔值必须是 true/false")
        elif config_type == 'number':
            try:
                float(value)
            except ValueError:
                raise serializers.ValidationError("数字格式不正确")
        elif config_type == 'json':
            try:
                import json
                json.loads(value)
            except (json.JSONDecodeError, TypeError):
                raise serializers.ValidationError("JSON格式不正确")
        
        return value


class AdminNotificationSerializer(serializers.ModelSerializer):
    """后台通知序列化器"""
    
    recipient_username = serializers.CharField(source='recipient.user.username', read_only=True)
    recipient_nickname = serializers.CharField(source='recipient.user.nickname', read_only=True)
    
    class Meta:
        model = AdminNotification
        fields = [
            'id', 'title', 'content', 'notification_type', 'priority', 'recipient',
            'recipient_username', 'recipient_nickname', 'is_read', 'read_at',
            'related_type', 'related_id', 'created_at', 'expires_at'
        ]
        read_only_fields = [
            'id', 'recipient', 'recipient_username', 'recipient_nickname',
            'is_read', 'read_at', 'created_at'
        ]


class AdminDashboardSerializer(serializers.ModelSerializer):
    """后台仪表板序列化器"""
    
    permission_name = serializers.CharField(source='required_permission.name', read_only=True)
    
    class Meta:
        model = AdminDashboard
        fields = [
            'id', 'name', 'widget_type', 'config', 'is_active', 'sort_order',
            'required_permission', 'permission_name', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class GroupBuyingAdminSerializer(serializers.ModelSerializer):
    """合买管理序列化器"""
    
    creator_username = serializers.CharField(source='creator.username', read_only=True)
    creator_nickname = serializers.CharField(source='creator.nickname', read_only=True)
    remaining_amount = serializers.SerializerMethodField()
    remaining_members = serializers.SerializerMethodField()
    is_full = serializers.SerializerMethodField()
    member_count = serializers.SerializerMethodField()
    
    class Meta:
        model = GroupBuying
        fields = [
            'id', 'title', 'description', 'creator', 'creator_username', 'creator_nickname',
            'lottery_type', 'lottery_period', 'lottery_date', 'total_amount', 'min_join_amount',
            'max_join_amount', 'max_members', 'status', 'current_amount', 'current_members',
            'winning_amount', 'creator_winning', 'members_winning', 'created_at', 'updated_at',
            'closed_at', 'is_public', 'auto_close', 'close_before_minutes',
            'remaining_amount', 'remaining_members', 'is_full', 'member_count'
        ]
        read_only_fields = [
            'id', 'creator', 'creator_username', 'creator_nickname', 'current_amount',
            'current_members', 'winning_amount', 'creator_winning', 'members_winning',
            'created_at', 'updated_at', 'closed_at'
        ]
    
    def get_remaining_amount(self, obj):
        return obj.get_remaining_amount()
    
    def get_remaining_members(self, obj):
        return obj.get_remaining_members()
    
    def get_is_full(self, obj):
        return obj.is_full()
    
    def get_member_count(self, obj):
        return obj.members.filter(status='confirmed').count()


class GroupBuyingMemberAdminSerializer(serializers.ModelSerializer):
    """合买参与人管理序列化器"""
    
    user_username = serializers.CharField(source='user.username', read_only=True)
    user_nickname = serializers.CharField(source='user.nickname', read_only=True)
    group_buying_title = serializers.CharField(source='group_buying.title', read_only=True)
    
    class Meta:
        model = GroupBuyingMember
        fields = [
            'id', 'group_buying', 'group_buying_title', 'user', 'user_username', 'user_nickname',
            'amount', 'share_ratio', 'status', 'winning_amount', 'bonus_amount',
            'joined_at', 'confirmed_at', 'cancelled_at'
        ]
        read_only_fields = [
            'id', 'group_buying', 'group_buying_title', 'user', 'user_username', 'user_nickname',
            'share_ratio', 'winning_amount', 'bonus_amount', 'joined_at', 'confirmed_at', 'cancelled_at'
        ]


class UserAdminSerializer(serializers.ModelSerializer):
    """用户管理序列化器"""
    
    group_buying_stats = serializers.SerializerMethodField()
    
    class Meta:
        model = User
        fields = [
            'id', 'username', 'email', 'nickname', 'avatar', 'gender', 'birthday',
            'money', 'score', 'is_active', 'is_staff', 'is_superuser', 'date_joined',
            'last_login_at', 'last_login_ip', 'join_ip', 'join_time', 'motto',
            'group_buying_stats'
        ]
        read_only_fields = [
            'id', 'date_joined', 'last_login_at', 'last_login_ip', 'join_ip', 'join_time'
        ]
    
    def get_group_buying_stats(self, obj):
        """获取用户合买统计"""
        try:
            stats = GroupBuyingStatistics.objects.get(user=obj)
            return {
                'created_count': stats.created_count,
                'created_amount': stats.created_amount,
                'participated_count': stats.participated_count,
                'participated_amount': stats.participated_amount,
                'total_winning': stats.total_winning,
                'win_rate': stats.get_win_rate(),
                'profit_rate': stats.get_profit_rate()
            }
        except GroupBuyingStatistics.DoesNotExist:
            return {
                'created_count': 0,
                'created_amount': 0,
                'participated_count': 0,
                'participated_amount': 0,
                'total_winning': 0,
                'win_rate': 0,
                'profit_rate': 0
            }


class DashboardStatsSerializer(serializers.Serializer):
    """仪表板统计序列化器"""
    
    stats = serializers.DictField()
    today_stats = serializers.DictField()
    revenue_stats = serializers.DictField()
    recent_activities = AdminLogSerializer(many=True)
    recent_group_buyings = GroupBuyingAdminSerializer(many=True)
    recent_bets = serializers.ListField()
    recent_payments = serializers.ListField()
    notifications = AdminNotificationSerializer(many=True)
    charts = serializers.DictField()
    user_activity = serializers.ListField()
    
    # 最近活动
    recent_activities = AdminLogSerializer(many=True)
    recent_group_buyings = GroupBuyingAdminSerializer(many=True)
    notifications = AdminNotificationSerializer(many=True)
