"""
短信管理序列化器
"""
from rest_framework import serializers
from django.contrib.auth import get_user_model

from .models import (
    SMSConfig, SMSTemplateVariable, SMSTemplate, 
    SMSSendRecord, SMSBlacklist
)

User = get_user_model()


class SMSConfigSerializer(serializers.ModelSerializer):
    """短信配置序列化器"""
    config_type_display = serializers.CharField(source='get_config_type_display', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    success_rate = serializers.SerializerMethodField()
    
    class Meta:
        model = SMSConfig
        fields = [
            'config_id', 'config_name', 'config_type', 'config_type_display',
            'provider_name', 'access_key', 'secret_key', 'region', 'endpoint',
            'sign_name', 'template_code', 'daily_limit', 'rate_limit',
            'status', 'status_display', 'is_default', 'total_sent',
            'success_count', 'failure_count', 'success_rate',
            'created_at', 'updated_at', 'created_by'
        ]
        read_only_fields = [
            'config_id', 'total_sent', 'success_count', 'failure_count',
            'created_at', 'updated_at'
        ]
    
    def get_success_rate(self, obj):
        """计算成功率"""
        if obj.total_sent > 0:
            return round((obj.success_count / obj.total_sent) * 100, 2)
        return 0
    
    def validate(self, data):
        """验证数据"""
        # 如果设置为默认，确保只有一个默认配置
        if data.get('is_default'):
            existing_default = SMSConfig.objects.filter(is_default=True)
            if self.instance:
                existing_default = existing_default.exclude(pk=self.instance.pk)
            if existing_default.exists():
                raise serializers.ValidationError("只能有一个默认配置")
        
        return data


class SMSTemplateVariableSerializer(serializers.ModelSerializer):
    """短信模板变量序列化器"""
    variable_type_display = serializers.CharField(source='get_variable_type_display', read_only=True)
    
    class Meta:
        model = SMSTemplateVariable
        fields = [
            'variable_id', 'variable_name', 'variable_code', 'variable_type',
            'variable_type_display', 'default_value', 'description', 'example_value',
            'is_required', 'min_length', 'max_length', 'regex_pattern',
            'is_active', 'created_at', 'updated_at', 'created_by'
        ]
        read_only_fields = ['variable_id', 'created_at', 'updated_at']
    
    def validate_variable_code(self, value):
        """验证变量代码"""
        if not value.isidentifier():
            raise serializers.ValidationError("变量代码必须是有效的标识符")
        return value
    
    def validate(self, data):
        """验证数据"""
        min_length = data.get('min_length')
        max_length = data.get('max_length')
        
        if min_length and max_length and min_length > max_length:
            raise serializers.ValidationError("最小长度不能大于最大长度")
        
        return data


class SMSTemplateSerializer(serializers.ModelSerializer):
    """短信模板序列化器"""
    template_type_display = serializers.CharField(source='get_template_type_display', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    audit_status_display = serializers.CharField(source='get_audit_status_display', read_only=True)
    sms_config_name = serializers.CharField(source='sms_config.config_name', read_only=True)
    template_variables_info = SMSTemplateVariableSerializer(source='template_variables', many=True, read_only=True)
    
    class Meta:
        model = SMSTemplate
        fields = [
            'template_id', 'template_name', 'template_code', 'template_type',
            'template_type_display', 'template_content', 'template_variables',
            'template_variables_info', 'sms_config', 'sms_config_name',
            'status', 'status_display', 'audit_status', 'audit_status_display',
            'is_default', 'audit_comment', 'audited_at', 'audited_by',
            'total_sent', 'success_count', 'failure_count',
            'created_at', 'updated_at', 'created_by'
        ]
        read_only_fields = [
            'template_id', 'audit_status', 'audited_at', 'audited_by',
            'total_sent', 'success_count', 'failure_count',
            'created_at', 'updated_at'
        ]
    
    def validate(self, data):
        """验证数据"""
        # 如果设置为默认，确保同类型只有一个默认模板
        if data.get('is_default'):
            template_type = data.get('template_type')
            existing_default = SMSTemplate.objects.filter(
                template_type=template_type,
                is_default=True
            )
            if self.instance:
                existing_default = existing_default.exclude(pk=self.instance.pk)
            if existing_default.exists():
                raise serializers.ValidationError(f"该类型只能有一个默认模板")
        
        return data


class SMSSendRecordSerializer(serializers.ModelSerializer):
    """短信发送记录序列化器"""
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    template_name = serializers.CharField(source='template.template_name', read_only=True)
    config_name = serializers.CharField(source='sms_config.config_name', read_only=True)
    sent_by_name = serializers.CharField(source='sent_by.username', read_only=True)
    
    class Meta:
        model = SMSSendRecord
        fields = [
            'record_id', 'phone_number', 'template', 'template_name',
            'sms_config', 'config_name', 'content', 'variables',
            'status', 'status_display', 'error_message',
            'provider_message_id', 'provider_response',
            'created_at', 'sent_at', 'completed_at', 'sent_by', 'sent_by_name'
        ]
        read_only_fields = [
            'record_id', 'content', 'provider_message_id', 'provider_response',
            'created_at', 'sent_at', 'completed_at'
        ]


class SMSBlacklistSerializer(serializers.ModelSerializer):
    """短信黑名单序列化器"""
    blacklist_type_display = serializers.CharField(source='get_blacklist_type_display', read_only=True)
    is_expired = serializers.SerializerMethodField()
    created_by_name = serializers.CharField(source='created_by.username', read_only=True)
    
    class Meta:
        model = SMSBlacklist
        fields = [
            'blacklist_id', 'blacklist_type', 'blacklist_type_display',
            'blacklist_value', 'reason', 'is_expired',
            'created_at', 'expires_at', 'created_by', 'created_by_name'
        ]
        read_only_fields = ['blacklist_id', 'created_at']
    
    def get_is_expired(self, obj):
        """是否过期"""
        if obj.expires_at:
            from django.utils import timezone
            return obj.expires_at < timezone.now()
        return False


class SMSSendRequestSerializer(serializers.Serializer):
    """短信发送请求序列化器"""
    phone_number = serializers.CharField(max_length=20, help_text="手机号")
    template_code = serializers.CharField(max_length=50, help_text="模板代码")
    variables = serializers.DictField(help_text="模板变量")
    
    def validate_phone_number(self, value):
        """验证手机号"""
        import re
        if not re.match(r'^1[3-9]\d{9}$', value):
            raise serializers.ValidationError("请输入有效的手机号")
        return value


class SMSTemplateRenderSerializer(serializers.Serializer):
    """短信模板渲染序列化器"""
    template_code = serializers.CharField(max_length=50, help_text="模板代码")
    variables = serializers.DictField(help_text="模板变量")
    
    def validate(self, data):
        """验证并渲染模板"""
        from .services import SMSTemplateService
        
        try:
            content = SMSTemplateService.render_template(
                data['template_code'], 
                data['variables']
            )
            data['rendered_content'] = content
            return data
        except Exception as e:
            raise serializers.ValidationError(str(e))


class SMSConfigTestSerializer(serializers.Serializer):
    """短信配置测试序列化器"""
    config_id = serializers.UUIDField(help_text="配置ID")
    
    def validate_config_id(self, value):
        """验证配置ID"""
        try:
            SMSConfig.objects.get(config_id=value)
            return value
        except SMSConfig.DoesNotExist:
            raise serializers.ValidationError("配置不存在")


class SMSAnalyticsSerializer(serializers.Serializer):
    """短信分析序列化器"""
    days = serializers.IntegerField(default=30, min_value=1, max_value=365, help_text="统计天数")
    
    def validate_days(self, value):
        """验证天数"""
        if value < 1 or value > 365:
            raise serializers.ValidationError("统计天数必须在1-365之间")
        return value


class SMSBatchSendSerializer(serializers.Serializer):
    """短信批量发送序列化器"""
    phone_numbers = serializers.ListField(
        child=serializers.CharField(max_length=20),
        help_text="手机号列表"
    )
    template_code = serializers.CharField(max_length=50, help_text="模板代码")
    variables = serializers.DictField(help_text="模板变量")
    
    def validate_phone_numbers(self, value):
        """验证手机号列表"""
        import re
        valid_phones = []
        invalid_phones = []
        
        for phone in value:
            if re.match(r'^1[3-9]\d{9}$', phone):
                valid_phones.append(phone)
            else:
                invalid_phones.append(phone)
        
        if invalid_phones:
            raise serializers.ValidationError(f"无效手机号: {', '.join(invalid_phones)}")
        
        if len(valid_phones) > 100:
            raise serializers.ValidationError("批量发送最多支持100个手机号")
        
        return valid_phones


class SMSBlacklistAddSerializer(serializers.Serializer):
    """短信黑名单添加序列化器"""
    blacklist_type = serializers.ChoiceField(
        choices=SMSBlacklist.BLACKLIST_TYPES,
        help_text="黑名单类型"
    )
    blacklist_value = serializers.CharField(max_length=100, help_text="黑名单值")
    reason = serializers.CharField(max_length=500, help_text="加入原因")
    expires_at = serializers.DateTimeField(required=False, help_text="过期时间")
    
    def validate(self, data):
        """验证数据"""
        blacklist_type = data['blacklist_type']
        blacklist_value = data['blacklist_value']
        
        # 检查是否已存在
        if SMSBlacklist.objects.filter(
            blacklist_type=blacklist_type,
            blacklist_value=blacklist_value
        ).exists():
            raise serializers.ValidationError("该记录已存在于黑名单中")
        
        # 验证黑名单值格式
        if blacklist_type == 'phone':
            import re
            if not re.match(r'^1[3-9]\d{9}$', blacklist_value):
                raise serializers.ValidationError("请输入有效的手机号")
        elif blacklist_type == 'ip':
            import ipaddress
            try:
                ipaddress.ip_address(blacklist_value)
            except ValueError:
                raise serializers.ValidationError("请输入有效的IP地址")
        
        return data
