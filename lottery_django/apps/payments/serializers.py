"""
支付相关序列化器
"""
from rest_framework import serializers
from .models import Payment, PaymentMethod, Transaction, PaymentRecord, PaymentLimit
from .notification_models import PaymentNotification, NotificationSettings, NotificationTemplate
from .admin_models import AdminUser, AdminRole, AdminLog, SystemConfig, SystemAnnouncement, AdminDashboard
from .monitoring_models import SystemMetric, AlertRule, Alert, NotificationChannel, AlertNotification, SystemHealth, PerformanceLog


class PaymentMethodSerializer(serializers.ModelSerializer):
    """支付方式序列化器"""
    
    class Meta:
        model = PaymentMethod
        fields = [
            'payment_method_id',
            'name',
            'name_en',
            'payment_type',
            'description',
            'icon',
            'min_amount',
            'max_amount',
            'commission_rate',
            'fixed_commission',
            'status',
            'is_default',
            'sort_order'
        ]


class PaymentSerializer(serializers.ModelSerializer):
    """支付序列化器"""
    payment_method_name = serializers.CharField(source='payment_method.name', read_only=True)
    payment_method_type = serializers.CharField(source='payment_method.payment_type', read_only=True)
    user_username = serializers.CharField(source='user.username', read_only=True)
    
    class Meta:
        model = Payment
        fields = [
            'payment_id',
            'user',
            'user_username',
            'payment_method',
            'payment_method_name',
            'payment_method_type',
            'amount',
            'commission',
            'actual_amount',
            'status',
            'purpose',
            'third_party_id',
            'third_party_order_id',
            'third_party_transaction_id',
            'payment_time',
            'success_time',
            'failure_time',
            'cancel_time',
            'remark',
            'failure_reason',
            'create_time',
            'update_time'
        ]
        read_only_fields = [
            'payment_id',
            'user',
            'commission',
            'actual_amount',
            'third_party_id',
            'third_party_order_id',
            'third_party_transaction_id',
            'payment_time',
            'success_time',
            'failure_time',
            'cancel_time',
            'create_time',
            'update_time'
        ]


class PaymentCreateSerializer(serializers.Serializer):
    """创建支付序列化器"""
    payment_method_id = serializers.UUIDField(required=True)
    amount = serializers.DecimalField(max_digits=15, decimal_places=2, required=True)
    remark = serializers.CharField(max_length=500, required=False, allow_blank=True)
    
    def validate_amount(self, value):
        if value <= 0:
            raise serializers.ValidationError("支付金额必须大于0")
        return value


class TransactionSerializer(serializers.ModelSerializer):
    """交易序列化器"""
    user_username = serializers.CharField(source='user.username', read_only=True)
    payment_id = serializers.UUIDField(source='payment.payment_id', read_only=True)
    
    class Meta:
        model = Transaction
        fields = [
            'transaction_id',
            'user',
            'user_username',
            'payment',
            'payment_id',
            'transaction_type',
            'amount',
            'balance_before',
            'balance_after',
            'status',
            'related_id',
            'related_type',
            'remark',
            'failure_reason',
            'create_time',
            'update_time',
            'success_time',
            'failure_time'
        ]
        read_only_fields = [
            'transaction_id',
            'user',
            'payment',
            'balance_before',
            'balance_after',
            'create_time',
            'update_time',
            'success_time',
            'failure_time'
        ]


class PaymentRecordSerializer(serializers.ModelSerializer):
    """支付记录序列化器"""
    user_username = serializers.CharField(source='user.username', read_only=True)
    payment_id = serializers.UUIDField(source='payment.payment_id', read_only=True)
    
    class Meta:
        model = PaymentRecord
        fields = [
            'record_id',
            'payment',
            'payment_id',
            'user',
            'user_username',
            'record_type',
            'old_status',
            'new_status',
            'amount',
            'balance',
            'remark',
            'ip_address',
            'user_agent',
            'create_time'
        ]
        read_only_fields = [
            'record_id',
            'payment',
            'user',
            'create_time'
        ]


class RechargeCreateSerializer(serializers.Serializer):
    """充值创建序列化器"""
    payment_method_id = serializers.UUIDField(required=True)
    amount = serializers.DecimalField(max_digits=15, decimal_places=2, required=True)
    remark = serializers.CharField(max_length=500, required=False, allow_blank=True)
    
    def validate_amount(self, value):
        if value <= 0:
            raise serializers.ValidationError("充值金额必须大于0")
        if value < 1:
            raise serializers.ValidationError("充值金额不能少于1元")
        if value > 100000:
            raise serializers.ValidationError("充值金额不能超过100000元")
        return value


class PaymentStatusSerializer(serializers.Serializer):
    """支付状态序列化器"""
    payment_id = serializers.UUIDField(required=True)
    status = serializers.CharField(required=True)
    third_party_id = serializers.CharField(required=False, allow_blank=True)
    third_party_order_id = serializers.CharField(required=False, allow_blank=True)
    third_party_transaction_id = serializers.CharField(required=False, allow_blank=True)
    remark = serializers.CharField(required=False, allow_blank=True)
    failure_reason = serializers.CharField(required=False, allow_blank=True)


class PaymentLimitSerializer(serializers.ModelSerializer):
    """支付限额序列化器"""
    payment_method_name = serializers.CharField(source='payment_method.name', read_only=True)
    payment_method_type = serializers.CharField(source='payment_method.payment_type', read_only=True)
    user_username = serializers.CharField(source='user.username', read_only=True)
    
    class Meta:
        model = PaymentLimit
        fields = [
            'limit_id',
            'user',
            'user_username',
            'payment_method',
            'payment_method_name',
            'payment_method_type',
            'limit_type',
            'limit_value',
            'current_value',
            'period_start',
            'period_end',
            'status',
            'create_time',
            'update_time'
        ]
        read_only_fields = [
            'limit_id',
            'user',
            'current_value',
            'create_time',
            'update_time'
        ]


class PaymentNotificationSerializer(serializers.ModelSerializer):
    """支付通知序列化器"""
    class Meta:
        model = PaymentNotification
        fields = '__all__'
        read_only_fields = ('created_at', 'updated_at', 'read_at', 'sent_at')


class NotificationSettingsSerializer(serializers.ModelSerializer):
    """通知设置序列化器"""
    class Meta:
        model = NotificationSettings
        fields = '__all__'
        read_only_fields = ('created_at', 'updated_at')


class NotificationTemplateSerializer(serializers.ModelSerializer):
    """通知模板序列化器"""
    class Meta:
        model = NotificationTemplate
        fields = '__all__'
        read_only_fields = ('created_at', 'updated_at')


class AdminUserSerializer(serializers.ModelSerializer):
    """管理员用户序列化器"""
    username = serializers.CharField(source='user.username', read_only=True)
    email = serializers.CharField(source='user.email', read_only=True)
    role_name = serializers.CharField(source='role.name', read_only=True)
    
    class Meta:
        model = AdminUser
        fields = '__all__'
        read_only_fields = ('created_at', 'updated_at')


class AdminRoleSerializer(serializers.ModelSerializer):
    """管理员角色序列化器"""
    class Meta:
        model = AdminRole
        fields = '__all__'
        read_only_fields = ('created_at', 'updated_at')


class AdminLogSerializer(serializers.ModelSerializer):
    """管理员日志序列化器"""
    admin_username = serializers.CharField(source='admin_user.user.username', read_only=True)
    
    class Meta:
        model = AdminLog
        fields = '__all__'
        read_only_fields = ('created_at',)


class SystemConfigSerializer(serializers.ModelSerializer):
    """系统配置序列化器"""
    class Meta:
        model = SystemConfig
        fields = '__all__'
        read_only_fields = ('created_at', 'updated_at')


class SystemAnnouncementSerializer(serializers.ModelSerializer):
    """系统公告序列化器"""
    created_by_username = serializers.CharField(source='created_by.user.username', read_only=True)
    
    class Meta:
        model = SystemAnnouncement
        fields = '__all__'
        read_only_fields = ('created_at', 'updated_at')


class AdminDashboardSerializer(serializers.ModelSerializer):
    """管理员仪表板序列化器"""
    class Meta:
        model = AdminDashboard
        fields = '__all__'
        read_only_fields = ('created_at', 'updated_at')


class SystemMetricSerializer(serializers.ModelSerializer):
    """系统指标序列化器"""
    class Meta:
        model = SystemMetric
        fields = '__all__'
        read_only_fields = ('timestamp',)


class AlertRuleSerializer(serializers.ModelSerializer):
    """告警规则序列化器"""
    created_by_username = serializers.CharField(source='created_by.username', read_only=True)
    
    class Meta:
        model = AlertRule
        fields = '__all__'
        read_only_fields = ('created_at', 'updated_at')


class AlertSerializer(serializers.ModelSerializer):
    """告警序列化器"""
    rule_name = serializers.CharField(source='rule.name', read_only=True)
    acknowledged_by_username = serializers.CharField(source='acknowledged_by.username', read_only=True)
    
    class Meta:
        model = Alert
        fields = '__all__'
        read_only_fields = ('started_at', 'resolved_at', 'acknowledged_at', 'created_at', 'updated_at')


class NotificationChannelSerializer(serializers.ModelSerializer):
    """通知渠道序列化器"""
    class Meta:
        model = NotificationChannel
        fields = '__all__'
        read_only_fields = ('created_at', 'updated_at')


class AlertNotificationSerializer(serializers.ModelSerializer):
    """告警通知序列化器"""
    alert_rule_name = serializers.CharField(source='alert.rule.name', read_only=True)
    channel_name = serializers.CharField(source='channel.name', read_only=True)
    
    class Meta:
        model = AlertNotification
        fields = '__all__'
        read_only_fields = ('sent_at', 'created_at')


class SystemHealthSerializer(serializers.ModelSerializer):
    """系统健康状态序列化器"""
    class Meta:
        model = SystemHealth
        fields = '__all__'
        read_only_fields = ('created_at', 'updated_at')


class PerformanceLogSerializer(serializers.ModelSerializer):
    """性能日志序列化器"""
    username = serializers.CharField(source='user_id.username', read_only=True)
    
    class Meta:
        model = PerformanceLog
        fields = '__all__'
        read_only_fields = ('created_at',)