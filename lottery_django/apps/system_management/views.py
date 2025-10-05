"""
系统管理视图
"""
from rest_framework import status, viewsets, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from django.utils import timezone
from django.db import transaction
from django.core.paginator import Paginator
from .models import (
    PaymentChannel, SystemGameplay, ComplaintFeedback, 
    DomainConfig, LayoutManagement
)
from .serializers import (
    PaymentChannelSerializer, SystemGameplaySerializer, ComplaintFeedbackSerializer,
    DomainConfigSerializer, LayoutManagementSerializer,
    PaymentChannelCreateSerializer, SystemGameplayCreateSerializer,
    ComplaintFeedbackCreateSerializer, DomainConfigCreateSerializer,
    LayoutManagementCreateSerializer
)
import logging

logger = logging.getLogger('lottery_django.system_management')


class PaymentChannelViewSet(viewsets.ModelViewSet):
    """收款渠道配置视图集"""
    queryset = PaymentChannel.objects.all()
    permission_classes = [permissions.IsAuthenticated]
    
    def get_serializer_class(self):
        if self.action == 'create':
            return PaymentChannelCreateSerializer
        return PaymentChannelSerializer
    
    def get_queryset(self):
        queryset = super().get_queryset()
        channel_type = self.request.query_params.get('channel_type')
        status = self.request.query_params.get('status')
        
        if channel_type:
            queryset = queryset.filter(channel_type=channel_type)
        if status:
            queryset = queryset.filter(status=status)
            
        return queryset.order_by('sort_order', 'channel_name')
    
    @action(detail=False, methods=['get'])
    def active_channels(self, request):
        """获取启用的收款渠道"""
        channels = self.get_queryset().filter(status='active')
        serializer = self.get_serializer(channels, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def toggle_status(self, request, pk=None):
        """切换渠道状态"""
        channel = self.get_object()
        if channel.status == 'active':
            channel.status = 'inactive'
        else:
            channel.status = 'active'
        channel.save()
        
        serializer = self.get_serializer(channel)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def set_default(self, request, pk=None):
        """设置为默认渠道"""
        channel = self.get_object()
        
        # 取消其他渠道的默认状态
        PaymentChannel.objects.filter(channel_type=channel.channel_type).update(is_default=False)
        
        # 设置当前渠道为默认
        channel.is_default = True
        channel.save()
        
        serializer = self.get_serializer(channel)
        return Response(serializer.data)


class SystemGameplayViewSet(viewsets.ModelViewSet):
    """系统玩法配置视图集"""
    queryset = SystemGameplay.objects.all()
    permission_classes = [permissions.IsAuthenticated]
    
    def get_serializer_class(self):
        if self.action == 'create':
            return SystemGameplayCreateSerializer
        return SystemGameplaySerializer
    
    def get_queryset(self):
        queryset = super().get_queryset()
        gameplay_type = self.request.query_params.get('gameplay_type')
        status = self.request.query_params.get('status')
        is_hot = self.request.query_params.get('is_hot')
        
        if gameplay_type:
            queryset = queryset.filter(gameplay_type=gameplay_type)
        if status:
            queryset = queryset.filter(status=status)
        if is_hot is not None:
            queryset = queryset.filter(is_hot=is_hot.lower() == 'true')
            
        return queryset.order_by('sort_order', 'gameplay_name')
    
    @action(detail=False, methods=['get'])
    def active_gameplays(self, request):
        """获取启用的玩法"""
        gameplays = self.get_queryset().filter(status='active')
        serializer = self.get_serializer(gameplays, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def hot_gameplays(self, request):
        """获取热门玩法"""
        gameplays = self.get_queryset().filter(status='active', is_hot=True)
        serializer = self.get_serializer(gameplays, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def toggle_hot(self, request, pk=None):
        """切换热门状态"""
        gameplay = self.get_object()
        gameplay.is_hot = not gameplay.is_hot
        gameplay.save()
        
        serializer = self.get_serializer(gameplay)
        return Response(serializer.data)


class ComplaintFeedbackViewSet(viewsets.ModelViewSet):
    """投诉反馈视图集"""
    queryset = ComplaintFeedback.objects.all()
    permission_classes = [permissions.IsAuthenticated]
    
    def get_serializer_class(self):
        if self.action == 'create':
            return ComplaintFeedbackCreateSerializer
        return ComplaintFeedbackSerializer
    
    def get_queryset(self):
        queryset = super().get_queryset()
        feedback_type = self.request.query_params.get('feedback_type')
        status = self.request.query_params.get('status')
        priority = self.request.query_params.get('priority')
        
        if feedback_type:
            queryset = queryset.filter(feedback_type=feedback_type)
        if status:
            queryset = queryset.filter(status=status)
        if priority:
            queryset = queryset.filter(priority=priority)
            
        return queryset.order_by('-created_at')
    
    def perform_create(self, serializer):
        serializer.save(user=self.request.user)
    
    @action(detail=True, methods=['post'])
    def assign(self, request, pk=None):
        """分配处理人"""
        feedback = self.get_object()
        assigned_to_id = request.data.get('assigned_to_id')
        
        if assigned_to_id:
            feedback.assigned_to_id = assigned_to_id
            feedback.status = 'processing'
            feedback.save()
        
        serializer = self.get_serializer(feedback)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def reply(self, request, pk=None):
        """回复反馈"""
        feedback = self.get_object()
        reply_content = request.data.get('reply_content')
        
        if reply_content:
            feedback.reply_content = reply_content
            feedback.status = 'resolved'
            feedback.resolved_at = timezone.now()
            feedback.save()
        
        serializer = self.get_serializer(feedback)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def my_feedbacks(self, request):
        """获取我的反馈"""
        feedbacks = self.get_queryset().filter(user=request.user)
        serializer = self.get_serializer(feedbacks, many=True)
        return Response(serializer.data)


class DomainConfigViewSet(viewsets.ModelViewSet):
    """域名配置视图集"""
    queryset = DomainConfig.objects.all()
    permission_classes = [permissions.IsAuthenticated]
    
    def get_serializer_class(self):
        if self.action == 'create':
            return DomainConfigCreateSerializer
        return DomainConfigSerializer
    
    def get_queryset(self):
        queryset = super().get_queryset()
        domain_type = self.request.query_params.get('domain_type')
        status = self.request.query_params.get('status')
        
        if domain_type:
            queryset = queryset.filter(domain_type=domain_type)
        if status:
            queryset = queryset.filter(status=status)
            
        return queryset.order_by('sort_order', 'domain_name')
    
    @action(detail=False, methods=['get'])
    def active_domains(self, request):
        """获取启用的域名"""
        domains = self.get_queryset().filter(status='active')
        serializer = self.get_serializer(domains, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def toggle_ssl(self, request, pk=None):
        """切换SSL状态"""
        domain = self.get_object()
        domain.ssl_enabled = not domain.ssl_enabled
        domain.save()
        
        serializer = self.get_serializer(domain)
        return Response(serializer.data)


class LayoutManagementViewSet(viewsets.ModelViewSet):
    """布局管理视图集"""
    queryset = LayoutManagement.objects.all()
    permission_classes = [permissions.IsAuthenticated]
    
    def get_serializer_class(self):
        if self.action == 'create':
            return LayoutManagementCreateSerializer
        return LayoutManagementSerializer
    
    def get_queryset(self):
        queryset = super().get_queryset()
        layout_type = self.request.query_params.get('layout_type')
        status = self.request.query_params.get('status')
        is_mobile = self.request.query_params.get('is_mobile')
        
        if layout_type:
            queryset = queryset.filter(layout_type=layout_type)
        if status:
            queryset = queryset.filter(status=status)
        if is_mobile is not None:
            queryset = queryset.filter(is_mobile=is_mobile.lower() == 'true')
            
        return queryset.order_by('sort_order', 'layout_name')
    
    @action(detail=False, methods=['get'])
    def active_layouts(self, request):
        """获取启用的布局"""
        layouts = self.get_queryset().filter(status='active')
        serializer = self.get_serializer(layouts, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def preview(self, request, pk=None):
        """预览布局"""
        layout = self.get_object()
        # 这里可以返回布局的预览数据
        return Response({
            'layout_data': layout.layout_data,
            'css_data': layout.css_data,
            'js_data': layout.js_data
        })