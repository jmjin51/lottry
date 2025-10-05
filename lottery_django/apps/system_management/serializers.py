"""
系统管理序列化器
"""
from rest_framework import serializers
from django.utils import timezone
from .models import (
    PaymentChannel, SystemGameplay, ComplaintFeedback, 
    DomainConfig, LayoutManagement
)


class PaymentChannelSerializer(serializers.ModelSerializer):
    """收款渠道配置序列化器"""
    created_by_username = serializers.CharField(source='created_by.username', read_only=True)
    
    class Meta:
        model = PaymentChannel
        fields = [
            'channel_id', 'channel_name', 'channel_type', 'channel_code',
            'config_data', 'api_url', 'callback_url', 'fee_rate',
            'min_amount', 'max_amount', 'status', 'is_default',
            'sort_order', 'created_at', 'updated_at', 'created_by',
            'created_by_username', 'description', 'remark'
        ]
        read_only_fields = ['channel_id', 'created_at', 'updated_at']


class SystemGameplaySerializer(serializers.ModelSerializer):
    """系统玩法配置序列化器"""
    created_by_username = serializers.CharField(source='created_by.username', read_only=True)
    
    class Meta:
        model = SystemGameplay
        fields = [
            'gameplay_id', 'gameplay_name', 'gameplay_type', 'gameplay_code',
            'config_data', 'rules_data', 'odds_data', 'min_bet_amount',
            'max_bet_amount', 'max_odds', 'min_odds', 'status',
            'is_hot', 'is_recommended', 'sort_order', 'created_at',
            'updated_at', 'created_by', 'created_by_username',
            'description', 'remark'
        ]
        read_only_fields = ['gameplay_id', 'created_at', 'updated_at']


class ComplaintFeedbackSerializer(serializers.ModelSerializer):
    """投诉反馈序列化器"""
    user_username = serializers.CharField(source='user.username', read_only=True)
    assigned_to_username = serializers.CharField(source='assigned_to.username', read_only=True)
    
    class Meta:
        model = ComplaintFeedback
        fields = [
            'feedback_id', 'user', 'user_username', 'feedback_type',
            'priority', 'title', 'content', 'attachments', 'status',
            'assigned_to', 'assigned_to_username', 'reply_content',
            'created_at', 'updated_at', 'resolved_at',
            'contact_method', 'contact_info'
        ]
        read_only_fields = ['feedback_id', 'created_at', 'updated_at']


class DomainConfigSerializer(serializers.ModelSerializer):
    """域名配置序列化器"""
    created_by_username = serializers.CharField(source='created_by.username', read_only=True)
    
    class Meta:
        model = DomainConfig
        fields = [
            'domain_id', 'domain_name', 'domain_type', 'config_data',
            'ssl_enabled', 'ssl_cert', 'ssl_key', 'status',
            'is_default', 'sort_order', 'created_at', 'updated_at',
            'created_by', 'created_by_username', 'description', 'remark'
        ]
        read_only_fields = ['domain_id', 'created_at', 'updated_at']


class LayoutManagementSerializer(serializers.ModelSerializer):
    """布局管理序列化器"""
    created_by_username = serializers.CharField(source='created_by.username', read_only=True)
    
    class Meta:
        model = LayoutManagement
        fields = [
            'layout_id', 'layout_name', 'layout_type', 'layout_code',
            'layout_data', 'css_data', 'js_data', 'status',
            'is_default', 'is_mobile', 'sort_order', 'created_at',
            'updated_at', 'created_by', 'created_by_username',
            'description', 'remark'
        ]
        read_only_fields = ['layout_id', 'created_at', 'updated_at']


# 创建序列化器
class PaymentChannelCreateSerializer(serializers.ModelSerializer):
    """收款渠道创建序列化器"""
    
    class Meta:
        model = PaymentChannel
        fields = [
            'channel_name', 'channel_type', 'channel_code',
            'config_data', 'api_url', 'callback_url', 'fee_rate',
            'min_amount', 'max_amount', 'status', 'is_default',
            'sort_order', 'description', 'remark'
        ]


class SystemGameplayCreateSerializer(serializers.ModelSerializer):
    """系统玩法创建序列化器"""
    
    class Meta:
        model = SystemGameplay
        fields = [
            'gameplay_name', 'gameplay_type', 'gameplay_code',
            'config_data', 'rules_data', 'odds_data', 'min_bet_amount',
            'max_bet_amount', 'max_odds', 'min_odds', 'status',
            'is_hot', 'is_recommended', 'sort_order', 'description', 'remark'
        ]


class ComplaintFeedbackCreateSerializer(serializers.ModelSerializer):
    """投诉反馈创建序列化器"""
    
    class Meta:
        model = ComplaintFeedback
        fields = [
            'feedback_type', 'priority', 'title', 'content',
            'attachments', 'contact_method', 'contact_info'
        ]


class DomainConfigCreateSerializer(serializers.ModelSerializer):
    """域名配置创建序列化器"""
    
    class Meta:
        model = DomainConfig
        fields = [
            'domain_name', 'domain_type', 'config_data',
            'ssl_enabled', 'ssl_cert', 'ssl_key', 'status',
            'is_default', 'sort_order', 'description', 'remark'
        ]


class LayoutManagementCreateSerializer(serializers.ModelSerializer):
    """布局管理创建序列化器"""
    
    class Meta:
        model = LayoutManagement
        fields = [
            'layout_name', 'layout_type', 'layout_code',
            'layout_data', 'css_data', 'js_data', 'status',
            'is_default', 'is_mobile', 'sort_order', 'description', 'remark'
        ]
