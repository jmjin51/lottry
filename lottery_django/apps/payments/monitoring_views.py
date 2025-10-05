"""
系统监控API视图
"""
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional

from django.db import models
from django.utils import timezone
from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.pagination import PageNumberPagination

from .monitoring_models import (
    SystemMetric, AlertRule, Alert, NotificationChannel, 
    AlertNotification, SystemHealth, PerformanceLog
)
from .monitoring_service import monitoring_service
from .serializers import (
    SystemMetricSerializer,
    AlertRuleSerializer,
    AlertSerializer,
    NotificationChannelSerializer,
    AlertNotificationSerializer,
    SystemHealthSerializer,
    PerformanceLogSerializer
)

User = get_user_model()
logger = logging.getLogger(__name__)


class MonitoringPagination(PageNumberPagination):
    """监控分页"""
    page_size = 20
    page_size_query_param = 'page_size'
    max_page_size = 100


class SystemMetricsView(APIView):
    """系统指标视图"""
    permission_classes = [IsAuthenticated]
    pagination_class = MonitoringPagination
    
    def get(self, request):
        """获取系统指标"""
        try:
            # 获取查询参数
            metric_name = request.query_params.get('metric_name')
            metric_type = request.query_params.get('metric_type')
            hours = int(request.query_params.get('hours', 24))
            
            # 构建查询
            since = timezone.now() - timedelta(hours=hours)
            metrics = SystemMetric.objects.filter(timestamp__gte=since)
            
            if metric_name:
                metrics = metrics.filter(metric_name=metric_name)
            if metric_type:
                metrics = metrics.filter(metric_type=metric_type)
            
            # 分页
            paginator = self.pagination_class()
            page = paginator.paginate_queryset(metrics, request)
            
            serializer = SystemMetricSerializer(page, many=True)
            
            return paginator.get_paginated_response({
                'code': 1,
                'msg': '获取系统指标成功',
                'data': serializer.data
            })
            
        except Exception as e:
            logger.error(f"获取系统指标失败: {e}")
            return Response({
                'code': 0,
                'msg': f'获取系统指标失败: {str(e)}',
                'data': None
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def post(self, request):
        """收集系统指标"""
        try:
            # 收集指标
            metrics = monitoring_service.collect_system_metrics()
            
            # 保存指标
            monitoring_service.save_metrics(metrics)
            
            # 检查告警规则
            alerts = monitoring_service.check_alert_rules()
            
            return Response({
                'code': 1,
                'msg': '收集系统指标成功',
                'data': {
                    'metrics': metrics,
                    'new_alerts': len(alerts)
                }
            })
            
        except Exception as e:
            logger.error(f"收集系统指标失败: {e}")
            return Response({
                'code': 0,
                'msg': f'收集系统指标失败: {str(e)}',
                'data': None
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class AlertRulesView(APIView):
    """告警规则视图"""
    permission_classes = [IsAuthenticated]
    pagination_class = MonitoringPagination
    
    def get(self, request):
        """获取告警规则"""
        try:
            rules = AlertRule.objects.all()
            
            # 分页
            paginator = self.pagination_class()
            page = paginator.paginate_queryset(rules, request)
            
            serializer = AlertRuleSerializer(page, many=True)
            
            return paginator.get_paginated_response({
                'code': 1,
                'msg': '获取告警规则成功',
                'data': serializer.data
            })
            
        except Exception as e:
            logger.error(f"获取告警规则失败: {e}")
            return Response({
                'code': 0,
                'msg': f'获取告警规则失败: {str(e)}',
                'data': None
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def post(self, request):
        """创建告警规则"""
        try:
            serializer = AlertRuleSerializer(data=request.data)
            if serializer.is_valid():
                serializer.save(created_by=request.user)
                return Response({
                    'code': 1,
                    'msg': '创建告警规则成功',
                    'data': serializer.data
                })
            else:
                return Response({
                    'code': 0,
                    'msg': '创建告警规则失败',
                    'data': serializer.errors
                }, status=status.HTTP_400_BAD_REQUEST)
                
        except Exception as e:
            logger.error(f"创建告警规则失败: {e}")
            return Response({
                'code': 0,
                'msg': f'创建告警规则失败: {str(e)}',
                'data': None
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class AlertsView(APIView):
    """告警视图"""
    permission_classes = [IsAuthenticated]
    pagination_class = MonitoringPagination
    
    def get(self, request):
        """获取告警列表"""
        try:
            # 获取查询参数
            status_filter = request.query_params.get('status')
            severity = request.query_params.get('severity')
            hours = int(request.query_params.get('hours', 24))
            
            # 构建查询
            since = timezone.now() - timedelta(hours=hours)
            alerts = Alert.objects.filter(started_at__gte=since)
            
            if status_filter:
                alerts = alerts.filter(status=status_filter)
            if severity:
                alerts = alerts.filter(severity=severity)
            
            # 分页
            paginator = self.pagination_class()
            page = paginator.paginate_queryset(alerts, request)
            
            serializer = AlertSerializer(page, many=True)
            
            return paginator.get_paginated_response({
                'code': 1,
                'msg': '获取告警列表成功',
                'data': serializer.data
            })
            
        except Exception as e:
            logger.error(f"获取告警列表失败: {e}")
            return Response({
                'code': 0,
                'msg': f'获取告警列表失败: {str(e)}',
                'data': None
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def acknowledge_alert(request, alert_id):
    """确认告警"""
    try:
        try:
            alert = Alert.objects.get(id=alert_id)
        except Alert.DoesNotExist:
            return Response({
                'code': 0,
                'msg': '告警不存在',
                'data': None
            }, status=status.HTTP_404_NOT_FOUND)
        
        alert.acknowledge(request.user)
        
        return Response({
            'code': 1,
            'msg': '确认告警成功',
            'data': None
        })
        
    except Exception as e:
        logger.error(f"确认告警失败: {e}")
        return Response({
            'code': 0,
            'msg': f'确认告警失败: {str(e)}',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def resolve_alert(request, alert_id):
    """解决告警"""
    try:
        try:
            alert = Alert.objects.get(id=alert_id)
        except Alert.DoesNotExist:
            return Response({
                'code': 0,
                'msg': '告警不存在',
                'data': None
            }, status=status.HTTP_404_NOT_FOUND)
        
        alert.resolve()
        
        return Response({
            'code': 1,
            'msg': '解决告警成功',
            'data': None
        })
        
    except Exception as e:
        logger.error(f"解决告警失败: {e}")
        return Response({
            'code': 0,
            'msg': f'解决告警失败: {str(e)}',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class SystemHealthView(APIView):
    """系统健康状态视图"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """获取系统健康状态"""
        try:
            health_status = monitoring_service.get_system_health()
            
            return Response({
                'code': 1,
                'msg': '获取系统健康状态成功',
                'data': health_status
            })
            
        except Exception as e:
            logger.error(f"获取系统健康状态失败: {e}")
            return Response({
                'code': 0,
                'msg': f'获取系统健康状态失败: {str(e)}',
                'data': None
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class PerformanceLogsView(APIView):
    """性能日志视图"""
    permission_classes = [IsAuthenticated]
    pagination_class = MonitoringPagination
    
    def get(self, request):
        """获取性能日志"""
        try:
            # 获取查询参数
            endpoint = request.query_params.get('endpoint')
            status_code = request.query_params.get('status_code')
            hours = int(request.query_params.get('hours', 24))
            
            # 构建查询
            since = timezone.now() - timedelta(hours=hours)
            logs = PerformanceLog.objects.filter(created_at__gte=since)
            
            if endpoint:
                logs = logs.filter(endpoint__icontains=endpoint)
            if status_code:
                logs = logs.filter(status_code=status_code)
            
            # 分页
            paginator = self.pagination_class()
            page = paginator.paginate_queryset(logs, request)
            
            serializer = PerformanceLogSerializer(page, many=True)
            
            return paginator.get_paginated_response({
                'code': 1,
                'msg': '获取性能日志成功',
                'data': serializer.data
            })
            
        except Exception as e:
            logger.error(f"获取性能日志失败: {e}")
            return Response({
                'code': 0,
                'msg': f'获取性能日志失败: {str(e)}',
                'data': None
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def monitoring_dashboard(request):
    """监控仪表板数据"""
    try:
        # 获取指标摘要
        metrics_summary = monitoring_service.get_metrics_summary()
        
        # 获取活跃告警
        active_alerts = Alert.objects.filter(
            status__in=['firing', 'acknowledged']
        ).count()
        
        # 获取系统健康状态
        health_status = monitoring_service.get_system_health()
        
        # 获取最近告警
        recent_alerts = Alert.objects.order_by('-started_at')[:10]
        alert_serializer = AlertSerializer(recent_alerts, many=True)
        
        return Response({
            'code': 1,
            'msg': '获取监控仪表板数据成功',
            'data': {
                'metrics_summary': metrics_summary,
                'active_alerts': active_alerts,
                'health_status': health_status,
                'recent_alerts': alert_serializer.data
            }
        })
        
    except Exception as e:
        logger.error(f"获取监控仪表板数据失败: {e}")
        return Response({
            'code': 0,
            'msg': f'获取监控仪表板数据失败: {str(e)}',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def test_alert_rule(request, rule_id):
    """测试告警规则"""
    try:
        try:
            rule = AlertRule.objects.get(id=rule_id)
        except AlertRule.DoesNotExist:
            return Response({
                'code': 0,
                'msg': '告警规则不存在',
                'data': None
            }, status=status.HTTP_404_NOT_FOUND)
        
        # 手动触发告警检查
        alerts = monitoring_service.check_alert_rules()
        
        return Response({
            'code': 1,
            'msg': '测试告警规则成功',
            'data': {
                'triggered_alerts': len(alerts)
            }
        })
        
    except Exception as e:
        logger.error(f"测试告警规则失败: {e}")
        return Response({
            'code': 0,
            'msg': f'测试告警规则失败: {str(e)}',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
