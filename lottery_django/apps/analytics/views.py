"""
数据分析视图
"""
from django.shortcuts import render
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from django.views import View
from django.db.models import Count, Sum, Avg, Q
from django.utils import timezone
from datetime import datetime, timedelta
import json

from .models import UserBehavior, SystemMetrics, BusinessMetrics, AlertRule, Alert


class AnalyticsDashboardView(View):
    """数据分析仪表板"""
    
    def get(self, request):
        """获取仪表板数据"""
        try:
            # 时间范围
            end_date = timezone.now()
            start_date = end_date - timedelta(days=30)
            
            # 用户行为统计
            user_behaviors = UserBehavior.objects.filter(
                timestamp__gte=start_date,
                timestamp__lte=end_date
            )
            
            behavior_stats = user_behaviors.values('action_type').annotate(
                count=Count('id')
            ).order_by('-count')
            
            # 系统指标
            system_metrics = SystemMetrics.objects.filter(
                timestamp__gte=start_date,
                timestamp__lte=end_date
            ).order_by('-timestamp')[:100]
            
            # 业务指标
            business_metrics = BusinessMetrics.objects.filter(
                date__gte=start_date.date(),
                date__lte=end_date.date()
            ).order_by('-date')
            
            # 活跃告警
            active_alerts = Alert.objects.filter(
                status='active'
            ).order_by('-triggered_at')[:10]
            
            return JsonResponse({
                'code': 200,
                'message': '数据分析获取成功',
                'data': {
                    'behavior_stats': list(behavior_stats),
                    'system_metrics': [
                        {
                            'metric_type': m.metric_type,
                            'metric_name': m.metric_name,
                            'metric_value': m.metric_value,
                            'metric_unit': m.metric_unit,
                            'timestamp': m.timestamp.isoformat()
                        } for m in system_metrics
                    ],
                    'business_metrics': [
                        {
                            'metric_type': m.metric_type,
                            'metric_name': m.metric_name,
                            'metric_value': m.metric_value,
                            'metric_unit': m.metric_unit,
                            'date': m.date.isoformat()
                        } for m in business_metrics
                    ],
                    'active_alerts': [
                        {
                            'id': str(a.id),
                            'title': a.title,
                            'message': a.message,
                            'severity': a.severity,
                            'triggered_at': a.triggered_at.isoformat()
                        } for a in active_alerts
                    ]
                }
            })
            
        except Exception as e:
            return JsonResponse({
                'code': 500,
                'message': f'数据分析获取失败: {str(e)}',
                'data': None
            }, status=500)


@require_http_methods(["POST"])
@csrf_exempt
def track_user_behavior(request):
    """跟踪用户行为"""
    try:
        data = json.loads(request.body)
        
        behavior = UserBehavior.objects.create(
            user_id=data.get('user_id'),
            action_type=data.get('action_type'),
            action_detail=data.get('action_detail', {}),
            ip_address=request.META.get('REMOTE_ADDR'),
            user_agent=request.META.get('HTTP_USER_AGENT', ''),
            session_id=data.get('session_id', '')
        )
        
        return JsonResponse({
            'code': 200,
            'message': '用户行为记录成功',
            'data': {'behavior_id': str(behavior.id)}
        })
        
    except Exception as e:
        return JsonResponse({
            'code': 500,
            'message': f'用户行为记录失败: {str(e)}',
            'data': None
        }, status=500)


@require_http_methods(["GET"])
def get_user_analytics(request, user_id):
    """获取用户分析数据"""
    try:
        # 时间范围
        end_date = timezone.now()
        start_date = end_date - timedelta(days=30)
        
        # 用户行为统计
        behaviors = UserBehavior.objects.filter(
            user_id=user_id,
            timestamp__gte=start_date
        ).order_by('-timestamp')
        
        # 行为类型统计
        behavior_stats = behaviors.values('action_type').annotate(
            count=Count('id')
        ).order_by('-count')
        
        # 最近活动
        recent_activities = behaviors[:20]
        
        return JsonResponse({
            'code': 200,
            'message': '用户分析数据获取成功',
            'data': {
                'behavior_stats': list(behavior_stats),
                'recent_activities': [
                    {
                        'action_type': b.action_type,
                        'action_detail': b.action_detail,
                        'timestamp': b.timestamp.isoformat()
                    } for b in recent_activities
                ]
            }
        })
        
    except Exception as e:
        return JsonResponse({
            'code': 500,
            'message': f'用户分析数据获取失败: {str(e)}',
            'data': None
        }, status=500)


@require_http_methods(["GET"])
def get_system_metrics(request):
    """获取系统指标"""
    try:
        # 时间范围
        hours = int(request.GET.get('hours', 24))
        end_time = timezone.now()
        start_time = end_time - timedelta(hours=hours)
        
        # 获取指标
        metrics = SystemMetrics.objects.filter(
            timestamp__gte=start_time,
            timestamp__lte=end_time
        ).order_by('-timestamp')
        
        # 按类型分组
        metrics_by_type = {}
        for metric in metrics:
            if metric.metric_type not in metrics_by_type:
                metrics_by_type[metric.metric_type] = []
            metrics_by_type[metric.metric_type].append({
                'name': metric.metric_name,
                'value': metric.metric_value,
                'unit': metric.metric_unit,
                'timestamp': metric.timestamp.isoformat()
            })
        
        return JsonResponse({
            'code': 200,
            'message': '系统指标获取成功',
            'data': metrics_by_type
        })
        
    except Exception as e:
        return JsonResponse({
            'code': 500,
            'message': f'系统指标获取失败: {str(e)}',
            'data': None
        }, status=500)


@require_http_methods(["GET"])
def get_business_metrics(request):
    """获取业务指标"""
    try:
        # 时间范围
        days = int(request.GET.get('days', 30))
        end_date = timezone.now().date()
        start_date = end_date - timedelta(days=days)
        
        # 获取指标
        metrics = BusinessMetrics.objects.filter(
            date__gte=start_date,
            date__lte=end_date
        ).order_by('-date')
        
        # 按类型分组
        metrics_by_type = {}
        for metric in metrics:
            if metric.metric_type not in metrics_by_type:
                metrics_by_type[metric.metric_type] = []
            metrics_by_type[metric.metric_type].append({
                'name': metric.metric_name,
                'value': metric.metric_value,
                'unit': metric.metric_unit,
                'date': metric.date.isoformat()
            })
        
        return JsonResponse({
            'code': 200,
            'message': '业务指标获取成功',
            'data': metrics_by_type
        })
        
    except Exception as e:
        return JsonResponse({
            'code': 500,
            'message': f'业务指标获取失败: {str(e)}',
            'data': None
        }, status=500)


@require_http_methods(["GET"])
def get_alerts(request):
    """获取告警列表"""
    try:
        status = request.GET.get('status', 'active')
        severity = request.GET.get('severity')
        
        alerts = Alert.objects.all()
        
        if status:
            alerts = alerts.filter(status=status)
        if severity:
            alerts = alerts.filter(severity=severity)
        
        alerts = alerts.order_by('-triggered_at')[:50]
        
        return JsonResponse({
            'code': 200,
            'message': '告警列表获取成功',
            'data': [
                {
                    'id': str(a.id),
                    'title': a.title,
                    'message': a.message,
                    'severity': a.severity,
                    'status': a.status,
                    'triggered_at': a.triggered_at.isoformat(),
                    'acknowledged_at': a.acknowledged_at.isoformat() if a.acknowledged_at else None,
                    'resolved_at': a.resolved_at.isoformat() if a.resolved_at else None
                } for a in alerts
            ]
        })
        
    except Exception as e:
        return JsonResponse({
            'code': 500,
            'message': f'告警列表获取失败: {str(e)}',
            'data': None
        }, status=500)
