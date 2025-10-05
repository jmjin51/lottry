"""
系统管理服务类
"""
from django.utils import timezone
from django.db import transaction
from decimal import Decimal
from .models import (
    PaymentChannel, SystemGameplay, ComplaintFeedback, 
    DomainConfig, LayoutManagement
)
import logging

logger = logging.getLogger('lottery_django.system_management')


class PaymentChannelService:
    """收款渠道服务"""
    
    @staticmethod
    def get_active_channels(channel_type=None):
        """获取启用的收款渠道"""
        queryset = PaymentChannel.objects.filter(status='active')
        if channel_type:
            queryset = queryset.filter(channel_type=channel_type)
        return queryset.order_by('sort_order', 'channel_name')
    
    @staticmethod
    def get_default_channel(channel_type):
        """获取指定类型的默认渠道"""
        try:
            return PaymentChannel.objects.get(
                channel_type=channel_type,
                status='active',
                is_default=True
            )
        except PaymentChannel.DoesNotExist:
            return None
    
    @staticmethod
    def calculate_fee(amount, channel):
        """计算手续费"""
        if channel.fee_rate:
            return amount * channel.fee_rate
        return Decimal('0.00')
    
    @staticmethod
    def validate_amount(amount, channel):
        """验证金额是否在渠道限制范围内"""
        return channel.min_amount <= amount <= channel.max_amount
    
    @staticmethod
    def set_default_channel(channel):
        """设置默认渠道"""
        with transaction.atomic():
            # 取消同类型其他渠道的默认状态
            PaymentChannel.objects.filter(
                channel_type=channel.channel_type
            ).update(is_default=False)
            
            # 设置当前渠道为默认
            channel.is_default = True
            channel.save()


class SystemGameplayService:
    """系统玩法服务"""
    
    @staticmethod
    def get_active_gameplays(gameplay_type=None):
        """获取启用的玩法"""
        queryset = SystemGameplay.objects.filter(status='active')
        if gameplay_type:
            queryset = queryset.filter(gameplay_type=gameplay_type)
        return queryset.order_by('sort_order', 'gameplay_name')
    
    @staticmethod
    def get_hot_gameplays(gameplay_type=None):
        """获取热门玩法"""
        queryset = SystemGameplay.objects.filter(
            status='active',
            is_hot=True
        )
        if gameplay_type:
            queryset = queryset.filter(gameplay_type=gameplay_type)
        return queryset.order_by('sort_order', 'gameplay_name')
    
    @staticmethod
    def get_recommended_gameplays(gameplay_type=None):
        """获取推荐玩法"""
        queryset = SystemGameplay.objects.filter(
            status='active',
            is_recommended=True
        )
        if gameplay_type:
            queryset = queryset.filter(gameplay_type=gameplay_type)
        return queryset.order_by('sort_order', 'gameplay_name')
    
    @staticmethod
    def validate_bet_amount(amount, gameplay):
        """验证投注金额"""
        return gameplay.min_bet_amount <= amount <= gameplay.max_bet_amount
    
    @staticmethod
    def validate_odds(odds, gameplay):
        """验证赔率"""
        return gameplay.min_odds <= odds <= gameplay.max_odds


class ComplaintFeedbackService:
    """投诉反馈服务"""
    
    @staticmethod
    def create_feedback(user, feedback_data):
        """创建反馈"""
        feedback = ComplaintFeedback.objects.create(
            user=user,
            **feedback_data
        )
        logger.info(f"用户 {user.username} 创建了反馈: {feedback.title}")
        return feedback
    
    @staticmethod
    def assign_feedback(feedback, assigned_to):
        """分配反馈处理人"""
        feedback.assigned_to = assigned_to
        feedback.status = 'processing'
        feedback.save()
        logger.info(f"反馈 {feedback.title} 已分配给 {assigned_to.username}")
    
    @staticmethod
    def reply_feedback(feedback, reply_content):
        """回复反馈"""
        feedback.reply_content = reply_content
        feedback.status = 'resolved'
        feedback.resolved_at = timezone.now()
        feedback.save()
        logger.info(f"反馈 {feedback.title} 已回复")
    
    @staticmethod
    def get_user_feedbacks(user):
        """获取用户的反馈"""
        return ComplaintFeedback.objects.filter(user=user).order_by('-created_at')
    
    @staticmethod
    def get_pending_feedbacks():
        """获取待处理的反馈"""
        return ComplaintFeedback.objects.filter(status='pending').order_by('-created_at')
    
    @staticmethod
    def get_assigned_feedbacks(user):
        """获取分配给用户的反馈"""
        return ComplaintFeedback.objects.filter(
            assigned_to=user,
            status='processing'
        ).order_by('-created_at')


class DomainConfigService:
    """域名配置服务"""
    
    @staticmethod
    def get_active_domains(domain_type=None):
        """获取启用的域名"""
        queryset = DomainConfig.objects.filter(status='active')
        if domain_type:
            queryset = queryset.filter(domain_type=domain_type)
        return queryset.order_by('sort_order', 'domain_name')
    
    @staticmethod
    def get_default_domain(domain_type):
        """获取指定类型的默认域名"""
        try:
            return DomainConfig.objects.get(
                domain_type=domain_type,
                status='active',
                is_default=True
            )
        except DomainConfig.DoesNotExist:
            return None
    
    @staticmethod
    def validate_domain(domain_name):
        """验证域名格式"""
        import re
        pattern = r'^[a-zA-Z0-9]([a-zA-Z0-9\-]{0,61}[a-zA-Z0-9])?(\.[a-zA-Z0-9]([a-zA-Z0-9\-]{0,61}[a-zA-Z0-9])?)*$'
        return re.match(pattern, domain_name) is not None
    
    @staticmethod
    def toggle_ssl(domain):
        """切换SSL状态"""
        domain.ssl_enabled = not domain.ssl_enabled
        domain.save()
        logger.info(f"域名 {domain.domain_name} SSL状态已切换为 {domain.ssl_enabled}")


class LayoutManagementService:
    """布局管理服务"""
    
    @staticmethod
    def get_active_layouts(layout_type=None, is_mobile=None):
        """获取启用的布局"""
        queryset = LayoutManagement.objects.filter(status='active')
        if layout_type:
            queryset = queryset.filter(layout_type=layout_type)
        if is_mobile is not None:
            queryset = queryset.filter(is_mobile=is_mobile)
        return queryset.order_by('sort_order', 'layout_name')
    
    @staticmethod
    def get_default_layout(layout_type, is_mobile=False):
        """获取指定类型的默认布局"""
        try:
            return LayoutManagement.objects.get(
                layout_type=layout_type,
                is_mobile=is_mobile,
                status='active',
                is_default=True
            )
        except LayoutManagement.DoesNotExist:
            return None
    
    @staticmethod
    def preview_layout(layout):
        """预览布局"""
        return {
            'layout_data': layout.layout_data,
            'css_data': layout.css_data,
            'js_data': layout.js_data
        }
    
    @staticmethod
    def validate_layout_data(layout_data):
        """验证布局数据"""
        # 这里可以添加布局数据的验证逻辑
        return isinstance(layout_data, dict)


class SystemConfigService:
    """系统配置服务"""
    
    @staticmethod
    def get_system_status():
        """获取系统状态"""
        return {
            'payment_channels': PaymentChannel.objects.filter(status='active').count(),
            'gameplays': SystemGameplay.objects.filter(status='active').count(),
            'pending_complaints': ComplaintFeedback.objects.filter(status='pending').count(),
            'active_domains': DomainConfig.objects.filter(status='active').count(),
            'active_layouts': LayoutManagement.objects.filter(status='active').count(),
        }
    
    @staticmethod
    def get_dashboard_data():
        """获取仪表板数据"""
        return {
            'recent_complaints': ComplaintFeedback.objects.order_by('-created_at')[:5],
            'hot_gameplays': SystemGameplay.objects.filter(is_hot=True, status='active')[:5],
            'active_channels': PaymentChannel.objects.filter(status='active')[:5],
        }
