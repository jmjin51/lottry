"""
短信管理API视图
"""
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.shortcuts import get_object_or_404
from django.db.models import Q
from django.utils import timezone

from .models import (
    SMSConfig, SMSTemplateVariable, SMSTemplate, 
    SMSSendRecord, SMSBlacklist
)
from .serializers import (
    SMSConfigSerializer, SMSTemplateVariableSerializer, SMSTemplateSerializer,
    SMSSendRecordSerializer, SMSBlacklistSerializer, SMSSendRequestSerializer,
    SMSTemplateRenderSerializer, SMSConfigTestSerializer, SMSAnalyticsSerializer,
    SMSBatchSendSerializer, SMSBlacklistAddSerializer
)
from .services import (
    SMSConfigService, SMSTemplateVariableService, SMSTemplateService,
    SMSSendService, SMSBlacklistService, SMSAnalyticsService
)


class SMSConfigViewSet(viewsets.ModelViewSet):
    """短信配置视图集"""
    queryset = SMSConfig.objects.all()
    serializer_class = SMSConfigSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """获取查询集"""
        queryset = super().get_queryset()
        
        # 过滤参数
        config_type = self.request.query_params.get('config_type')
        status = self.request.query_params.get('status')
        is_default = self.request.query_params.get('is_default')
        
        if config_type:
            queryset = queryset.filter(config_type=config_type)
        if status:
            queryset = queryset.filter(status=status)
        if is_default is not None:
            queryset = queryset.filter(is_default=is_default.lower() == 'true')
        
        return queryset.order_by('-is_default', '-created_at')
    
    def perform_create(self, serializer):
        """创建时设置创建人"""
        serializer.save(created_by=self.request.user)
    
    @action(detail=True, methods=['post'])
    def test_config(self, request, pk=None):
        """测试配置"""
        config = self.get_object()
        result = SMSConfigService.test_config(str(config.config_id))
        
        return Response({
            'success': result['success'],
            'message': result['message'],
            'response_time': result['response_time'],
            'tested_at': result['tested_at']
        })
    
    @action(detail=False, methods=['get'])
    def active_configs(self, request):
        """获取启用的配置"""
        configs = SMSConfigService.get_active_configs()
        serializer = self.get_serializer(configs, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def default_config(self, request):
        """获取默认配置"""
        config = SMSConfigService.get_default_config()
        if config:
            serializer = self.get_serializer(config)
            return Response(serializer.data)
        return Response({'message': '没有默认配置'}, status=status.HTTP_404_NOT_FOUND)


class SMSTemplateVariableViewSet(viewsets.ModelViewSet):
    """短信模板变量视图集"""
    queryset = SMSTemplateVariable.objects.all()
    serializer_class = SMSTemplateVariableSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """获取查询集"""
        queryset = super().get_queryset()
        
        # 过滤参数
        variable_type = self.request.query_params.get('variable_type')
        is_active = self.request.query_params.get('is_active')
        is_required = self.request.query_params.get('is_required')
        
        if variable_type:
            queryset = queryset.filter(variable_type=variable_type)
        if is_active is not None:
            queryset = queryset.filter(is_active=is_active.lower() == 'true')
        if is_required is not None:
            queryset = queryset.filter(is_required=is_required.lower() == 'true')
        
        return queryset.order_by('variable_name')
    
    def perform_create(self, serializer):
        """创建时设置创建人"""
        serializer.save(created_by=self.request.user)
    
    @action(detail=False, methods=['get'])
    def active_variables(self, request):
        """获取启用的变量"""
        variables = SMSTemplateVariableService.get_active_variables()
        serializer = self.get_serializer(variables, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def validate_value(self, request, pk=None):
        """验证变量值"""
        variable = self.get_object()
        value = request.data.get('value', '')
        
        is_valid, message = SMSTemplateVariableService.validate_variable_value(
            variable.variable_code, value
        )
        
        return Response({
            'is_valid': is_valid,
            'message': message,
            'variable_code': variable.variable_code,
            'value': value
        })


class SMSTemplateViewSet(viewsets.ModelViewSet):
    """短信模板视图集"""
    queryset = SMSTemplate.objects.all()
    serializer_class = SMSTemplateSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """获取查询集"""
        queryset = super().get_queryset()
        
        # 过滤参数
        template_type = self.request.query_params.get('template_type')
        status = self.request.query_params.get('status')
        audit_status = self.request.query_params.get('audit_status')
        is_default = self.request.query_params.get('is_default')
        sms_config = self.request.query_params.get('sms_config')
        
        if template_type:
            queryset = queryset.filter(template_type=template_type)
        if status:
            queryset = queryset.filter(status=status)
        if audit_status:
            queryset = queryset.filter(audit_status=audit_status)
        if is_default is not None:
            queryset = queryset.filter(is_default=is_default.lower() == 'true')
        if sms_config:
            queryset = queryset.filter(sms_config=sms_config)
        
        return queryset.order_by('-is_default', '-created_at')
    
    def perform_create(self, serializer):
        """创建时设置创建人"""
        serializer.save(created_by=self.request.user)
    
    @action(detail=False, methods=['get'])
    def active_templates(self, request):
        """获取启用的模板"""
        templates = SMSTemplateService.get_active_templates()
        serializer = self.get_serializer(templates, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def templates_by_type(self, request):
        """根据类型获取模板"""
        template_type = request.query_params.get('template_type')
        if not template_type:
            return Response({'error': '缺少template_type参数'}, status=status.HTTP_400_BAD_REQUEST)
        
        templates = SMSTemplateService.get_templates_by_type(template_type)
        serializer = self.get_serializer(templates, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def render_template(self, request, pk=None):
        """渲染模板"""
        template = self.get_object()
        variables = request.data.get('variables', {})
        
        try:
            content = SMSTemplateService.render_template(template.template_code, variables)
            return Response({
                'template_code': template.template_code,
                'template_name': template.template_name,
                'variables': variables,
                'rendered_content': content
            })
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=True, methods=['post'])
    def audit_template(self, request, pk=None):
        """审核模板"""
        template = self.get_object()
        audit_status = request.data.get('audit_status')
        audit_comment = request.data.get('audit_comment', '')
        
        if audit_status not in ['approved', 'rejected']:
            return Response({'error': '无效的审核状态'}, status=status.HTTP_400_BAD_REQUEST)
        
        template.audit_status = audit_status
        template.audit_comment = audit_comment
        template.audited_at = timezone.now()
        template.audited_by = request.user
        
        if audit_status == 'approved':
            template.status = 'active'
        
        template.save()
        
        serializer = self.get_serializer(template)
        return Response(serializer.data)


class SMSSendRecordViewSet(viewsets.ReadOnlyModelViewSet):
    """短信发送记录视图集（只读）"""
    queryset = SMSSendRecord.objects.all()
    serializer_class = SMSSendRecordSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """获取查询集"""
        queryset = super().get_queryset()
        
        # 过滤参数
        phone_number = self.request.query_params.get('phone_number')
        status = self.request.query_params.get('status')
        template = self.request.query_params.get('template')
        sms_config = self.request.query_params.get('sms_config')
        start_date = self.request.query_params.get('start_date')
        end_date = self.request.query_params.get('end_date')
        
        if phone_number:
            queryset = queryset.filter(phone_number__icontains=phone_number)
        if status:
            queryset = queryset.filter(status=status)
        if template:
            queryset = queryset.filter(template=template)
        if sms_config:
            queryset = queryset.filter(sms_config=sms_config)
        if start_date:
            queryset = queryset.filter(created_at__gte=start_date)
        if end_date:
            queryset = queryset.filter(created_at__lte=end_date)
        
        return queryset.order_by('-created_at')


class SMSBlacklistViewSet(viewsets.ModelViewSet):
    """短信黑名单视图集"""
    queryset = SMSBlacklist.objects.all()
    serializer_class = SMSBlacklistSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """获取查询集"""
        queryset = super().get_queryset()
        
        # 过滤参数
        blacklist_type = self.request.query_params.get('blacklist_type')
        is_expired = self.request.query_params.get('is_expired')
        
        if blacklist_type:
            queryset = queryset.filter(blacklist_type=blacklist_type)
        if is_expired is not None:
            if is_expired.lower() == 'true':
                queryset = queryset.filter(expires_at__lt=timezone.now())
            else:
                queryset = queryset.filter(
                    Q(expires_at__isnull=True) | Q(expires_at__gte=timezone.now())
                )
        
        return queryset.order_by('-created_at')
    
    def perform_create(self, serializer):
        """创建时设置创建人"""
        serializer.save(created_by=self.request.user)
    
    @action(detail=False, methods=['post'])
    def check_blacklist(self, request):
        """检查黑名单"""
        blacklist_type = request.data.get('blacklist_type')
        blacklist_value = request.data.get('blacklist_value')
        
        if not blacklist_type or not blacklist_value:
            return Response({'error': '缺少必要参数'}, status=status.HTTP_400_BAD_REQUEST)
        
        is_blacklisted = SMSBlacklist.objects.filter(
            blacklist_type=blacklist_type,
            blacklist_value=blacklist_value,
            expires_at__gt=timezone.now()
        ).exists()
        
        return Response({
            'is_blacklisted': is_blacklisted,
            'blacklist_type': blacklist_type,
            'blacklist_value': blacklist_value
        })


class SMSSendView(viewsets.GenericViewSet):
    """短信发送视图"""
    permission_classes = [IsAuthenticated]
    
    @action(detail=False, methods=['post'])
    def send_sms(self, request):
        """发送短信"""
        serializer = SMSSendRequestSerializer(data=request.data)
        if serializer.is_valid():
            try:
                record = SMSSendService.send_sms(
                    phone_number=serializer.validated_data['phone_number'],
                    template_code=serializer.validated_data['template_code'],
                    variables=serializer.validated_data['variables'],
                    sent_by=request.user
                )
                
                return Response({
                    'success': True,
                    'message': '短信发送成功',
                    'record_id': str(record.record_id),
                    'status': record.status
                })
            except Exception as e:
                return Response({
                    'success': False,
                    'message': str(e)
                }, status=status.HTTP_400_BAD_REQUEST)
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=False, methods=['post'])
    def batch_send(self, request):
        """批量发送短信"""
        serializer = SMSBatchSendSerializer(data=request.data)
        if serializer.is_valid():
            phone_numbers = serializer.validated_data['phone_numbers']
            template_code = serializer.validated_data['template_code']
            variables = serializer.validated_data['variables']
            
            results = []
            for phone_number in phone_numbers:
                try:
                    record = SMSSendService.send_sms(
                        phone_number=phone_number,
                        template_code=template_code,
                        variables=variables,
                        sent_by=request.user
                    )
                    results.append({
                        'phone_number': phone_number,
                        'success': True,
                        'record_id': str(record.record_id),
                        'status': record.status
                    })
                except Exception as e:
                    results.append({
                        'phone_number': phone_number,
                        'success': False,
                        'error': str(e)
                    })
            
            return Response({
                'success': True,
                'message': f'批量发送完成，共{len(phone_numbers)}条',
                'results': results
            })
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=False, methods=['post'])
    def render_template(self, request):
        """渲染模板"""
        serializer = SMSTemplateRenderSerializer(data=request.data)
        if serializer.is_valid():
            return Response({
                'success': True,
                'template_code': serializer.validated_data['template_code'],
                'variables': serializer.validated_data['variables'],
                'rendered_content': serializer.validated_data['rendered_content']
            })
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class SMSAnalyticsView(viewsets.GenericViewSet):
    """短信分析视图"""
    permission_classes = [IsAuthenticated]
    
    @action(detail=False, methods=['get'])
    def statistics(self, request):
        """获取发送统计"""
        serializer = SMSAnalyticsSerializer(data=request.query_params)
        if serializer.is_valid():
            days = serializer.validated_data['days']
            stats = SMSAnalyticsService.get_send_statistics(days)
            return Response(stats)
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=False, methods=['get'])
    def success_rate(self, request):
        """获取成功率"""
        serializer = SMSAnalyticsSerializer(data=request.query_params)
        if serializer.is_valid():
            days = serializer.validated_data['days']
            success_rate = SMSAnalyticsService.get_success_rate(days)
            return Response(success_rate)
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=False, methods=['get'])
    def dashboard(self, request):
        """获取仪表板数据"""
        # 获取基本统计
        total_configs = SMSConfig.objects.count()
        active_configs = SMSConfig.objects.filter(status='active').count()
        total_templates = SMSTemplate.objects.count()
        active_templates = SMSTemplate.objects.filter(status='active').count()
        total_variables = SMSTemplateVariable.objects.count()
        active_variables = SMSTemplateVariable.objects.filter(is_active=True).count()
        
        # 获取今日发送统计
        today = timezone.now().date()
        today_sent = SMSSendRecord.objects.filter(created_at__date=today).count()
        today_success = SMSSendRecord.objects.filter(
            created_at__date=today, 
            status='success'
        ).count()
        
        # 获取最近7天统计
        week_stats = SMSAnalyticsService.get_send_statistics(7)
        week_success_rate = SMSAnalyticsService.get_success_rate(7)
        
        return Response({
            'configs': {
                'total': total_configs,
                'active': active_configs
            },
            'templates': {
                'total': total_templates,
                'active': active_templates
            },
            'variables': {
                'total': total_variables,
                'active': active_variables
            },
            'today': {
                'sent': today_sent,
                'success': today_success,
                'success_rate': (today_success / today_sent * 100) if today_sent > 0 else 0
            },
            'week_stats': week_stats,
            'week_success_rate': week_success_rate
        })