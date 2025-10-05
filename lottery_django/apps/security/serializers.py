"""
安全相关序列化器
"""
from rest_framework import serializers
from django.contrib.auth import get_user_model
from .models import UserLoginDevice, SecurityEvent, SecurityAuditLog, SecurityViolation

User = get_user_model()


class UserLoginDeviceSerializer(serializers.ModelSerializer):
    """用户登录设备序列化器"""
    
    device_type_display = serializers.CharField(source='get_device_type_display', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    trust_level_display = serializers.CharField(source='get_trust_level_display', read_only=True)
    last_login_formatted = serializers.DateTimeField(source='last_login', format='%Y-%m-%d %H:%M:%S', read_only=True)
    created_at_formatted = serializers.DateTimeField(source='created_at', format='%Y-%m-%d %H:%M:%S', read_only=True)
    
    class Meta:
        model = UserLoginDevice
        fields = [
            'id', 'user', 'device_fingerprint', 'device_hash', 'device_name', 'device_type',
            'device_type_display', 'device_model', 'device_os', 'device_browser', 'device_version',
            'screen_resolution', 'timezone', 'language', 'user_agent', 'ip_address',
            'country', 'region', 'city', 'status', 'status_display', 'trust_level',
            'trust_level_display', 'is_trusted', 'is_primary', 'last_login',
            'last_login_formatted', 'login_count', 'failed_attempts', 'last_failed_attempt',
            'device_config', 'security_settings', 'created_at', 'created_at_formatted',
            'updated_at', 'last_seen'
        ]
        read_only_fields = [
            'id', 'device_fingerprint', 'device_hash', 'user', 'created_at', 'updated_at',
            'last_login', 'login_count', 'failed_attempts', 'last_failed_attempt', 'last_seen'
        ]


class UserLoginDeviceCreateSerializer(serializers.ModelSerializer):
    """用户登录设备创建序列化器"""
    
    class Meta:
        model = UserLoginDevice
        fields = [
            'device_name', 'device_type', 'device_model', 'device_os', 'device_browser',
            'device_version', 'screen_resolution', 'timezone', 'language', 'user_agent',
            'ip_address', 'country', 'region', 'city', 'device_config', 'security_settings'
        ]
    
    def create(self, validated_data):
        """创建设备记录"""
        user = self.context['request'].user
        user_agent = validated_data.get('user_agent', '')
        screen_resolution = validated_data.get('screen_resolution', '')
        timezone = validated_data.get('timezone', '')
        language = validated_data.get('language', '')
        
        # 生成设备指纹
        device_fingerprint = self.generate_device_fingerprint(
            user_agent, screen_resolution, timezone, language
        )
        
        # 检查设备是否已存在
        existing_device = UserLoginDevice.objects.filter(
            user=user, device_fingerprint=device_fingerprint
        ).first()
        
        if existing_device:
            # 更新现有设备信息
            for key, value in validated_data.items():
                setattr(existing_device, key, value)
            existing_device.save()
            return existing_device
        
        # 创建新设备
        validated_data['user'] = user
        validated_data['device_fingerprint'] = device_fingerprint
        validated_data['device_hash'] = device_fingerprint[:32]  # 使用前32位作为哈希
        
        return super().create(validated_data)
    
    def generate_device_fingerprint(self, user_agent, screen_resolution, timezone, language):
        """生成设备指纹"""
        import hashlib
        fingerprint_data = f"{user_agent}|{screen_resolution}|{timezone}|{language}"
        return hashlib.sha256(fingerprint_data.encode()).hexdigest()


class UserLoginDeviceUpdateSerializer(serializers.ModelSerializer):
    """用户登录设备更新序列化器"""
    
    class Meta:
        model = UserLoginDevice
        fields = [
            'device_name', 'status', 'trust_level', 'is_trusted', 'is_primary',
            'device_config', 'security_settings'
        ]
    
    def update(self, instance, validated_data):
        """更新设备信息"""
        # 如果设置为信任设备，更新信任级别
        if validated_data.get('is_trusted'):
            validated_data['trust_level'] = 'trusted'
        
        return super().update(instance, validated_data)


class UserLoginDeviceListSerializer(serializers.ModelSerializer):
    """用户登录设备列表序列化器"""
    
    device_type_display = serializers.CharField(source='get_device_type_display', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    trust_level_display = serializers.CharField(source='get_trust_level_display', read_only=True)
    last_login_formatted = serializers.DateTimeField(source='last_login', format='%Y-%m-%d %H:%M:%S', read_only=True)
    
    class Meta:
        model = UserLoginDevice
        fields = [
            'id', 'device_name', 'device_type', 'device_type_display', 'device_os',
            'device_browser', 'status', 'status_display', 'trust_level', 'trust_level_display',
            'is_trusted', 'is_primary', 'last_login', 'last_login_formatted', 'login_count',
            'created_at', 'ip_address', 'country', 'city'
        ]


class SecurityEventSerializer(serializers.ModelSerializer):
    """安全事件序列化器"""
    
    event_type_display = serializers.CharField(source='get_event_type_display', read_only=True)
    severity_display = serializers.CharField(source='get_severity_display', read_only=True)
    timestamp_formatted = serializers.DateTimeField(source='timestamp', format='%Y-%m-%d %H:%M:%S', read_only=True)
    
    class Meta:
        model = SecurityEvent
        fields = [
            'id', 'event_type', 'event_type_display', 'severity', 'severity_display',
            'user', 'ip_address', 'user_agent', 'request_path', 'request_method',
            'request_data', 'response_status', 'error_message', 'additional_info',
            'timestamp', 'timestamp_formatted', 'session_id'
        ]
        read_only_fields = ['id', 'timestamp']


class SecurityAuditLogSerializer(serializers.ModelSerializer):
    """安全审计日志序列化器"""
    
    action_display = serializers.CharField(source='get_action_display', read_only=True)
    timestamp_formatted = serializers.DateTimeField(source='timestamp', format='%Y-%m-%d %H:%M:%S', read_only=True)
    
    class Meta:
        model = SecurityAuditLog
        fields = [
            'id', 'user', 'action', 'action_display', 'resource_type', 'resource_id',
            'old_values', 'new_values', 'ip_address', 'user_agent', 'timestamp',
            'timestamp_formatted', 'session_id', 'additional_info'
        ]
        read_only_fields = ['id', 'timestamp']


class SecurityViolationSerializer(serializers.ModelSerializer):
    """安全违规序列化器"""
    
    violation_type_display = serializers.CharField(source='get_violation_type_display', read_only=True)
    severity_display = serializers.CharField(source='get_severity_display', read_only=True)
    timestamp_formatted = serializers.DateTimeField(source='timestamp', format='%Y-%m-%d %H:%M:%S', read_only=True)
    
    class Meta:
        model = SecurityViolation
        fields = [
            'id', 'violation_type', 'violation_type_display', 'severity', 'severity_display',
            'user', 'ip_address', 'user_agent', 'request_path', 'request_method',
            'violation_data', 'description', 'is_blocked', 'block_duration', 'timestamp',
            'timestamp_formatted', 'resolved_at', 'resolved_by'
        ]
        read_only_fields = ['id', 'timestamp']
