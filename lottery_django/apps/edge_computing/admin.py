"""
边缘计算管理界面
"""
from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from django.utils.safestring import mark_safe
from .models import (
    EdgeNode, EdgeApplication, EdgeTask, EdgeModel, EdgeData,
    EdgeNetwork, EdgeConnection, EdgeMetric, EdgeLog
)


@admin.register(EdgeNode)
class EdgeNodeAdmin(admin.ModelAdmin):
    """边缘节点管理"""
    list_display = [
        'name', 'node_type', 'owner', 'ip_address', 'port', 'status', 'last_seen', 'created_at'
    ]
    list_filter = ['node_type', 'status', 'created_at', 'owner']
    search_fields = ['name', 'description', 'owner__username', 'ip_address']
    readonly_fields = ['created_at', 'updated_at', 'last_seen']
    fieldsets = [
        ('基本信息', {
            'fields': ['name', 'description', 'owner', 'node_type']
        }),
        ('网络信息', {
            'fields': ['ip_address', 'port', 'protocol']
        }),
        ('硬件信息', {
            'fields': ['cpu_cores', 'memory_gb', 'storage_gb', 'capabilities']
        }),
        ('状态信息', {
            'fields': ['status', 'last_seen']
        }),
        ('时间信息', {
            'fields': ['created_at', 'updated_at'],
            'classes': ['collapse']
        })
    ]
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('owner')


@admin.register(EdgeApplication)
class EdgeApplicationAdmin(admin.ModelAdmin):
    """边缘应用管理"""
    list_display = [
        'name', 'node', 'deployment_type', 'status', 'port', 'created_at'
    ]
    list_filter = ['deployment_type', 'status', 'created_at']
    search_fields = ['name', 'description', 'node__name']
    readonly_fields = ['created_at', 'updated_at', 'container_id', 'pod_name']
    fieldsets = [
        ('基本信息', {
            'fields': ['name', 'description', 'node']
        }),
        ('部署信息', {
            'fields': ['deployment_type', 'source_path', 'port', 'environment']
        }),
        ('容器信息', {
            'fields': ['container_id', 'pod_name', 'requirements']
        }),
        ('状态信息', {
            'fields': ['status', 'is_active']
        }),
        ('时间信息', {
            'fields': ['created_at', 'updated_at'],
            'classes': ['collapse']
        })
    ]
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('node')


@admin.register(EdgeTask)
class EdgeTaskAdmin(admin.ModelAdmin):
    """边缘任务管理"""
    list_display = [
        'name', 'task_type', 'assigned_node', 'status', 'priority', 'created_by', 'created_at'
    ]
    list_filter = ['task_type', 'status', 'priority', 'created_at', 'created_by']
    search_fields = ['name', 'description', 'created_by__username']
    readonly_fields = ['created_at', 'updated_at', 'started_at', 'completed_at']
    fieldsets = [
        ('基本信息', {
            'fields': ['name', 'description', 'created_by', 'task_type']
        }),
        ('任务信息', {
            'fields': ['assigned_node', 'parameters', 'requirements', 'priority']
        }),
        ('状态信息', {
            'fields': ['status', 'started_at', 'completed_at', 'result']
        }),
        ('时间信息', {
            'fields': ['created_at', 'updated_at'],
            'classes': ['collapse']
        })
    ]
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('assigned_node', 'created_by')


@admin.register(EdgeModel)
class EdgeModelAdmin(admin.ModelAdmin):
    """边缘模型管理"""
    list_display = [
        'name', 'node', 'model_type', 'version', 'status', 'created_at'
    ]
    list_filter = ['model_type', 'status', 'created_at']
    search_fields = ['name', 'description', 'node__name']
    readonly_fields = ['created_at', 'updated_at']
    fieldsets = [
        ('基本信息', {
            'fields': ['name', 'description', 'node']
        }),
        ('模型信息', {
            'fields': ['model_type', 'version', 'model_data', 'config']
        }),
        ('状态信息', {
            'fields': ['status', 'is_active']
        }),
        ('时间信息', {
            'fields': ['created_at', 'updated_at'],
            'classes': ['collapse']
        })
    ]
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('node')


@admin.register(EdgeData)
class EdgeDataAdmin(admin.ModelAdmin):
    """边缘数据管理"""
    list_display = [
        'name', 'node', 'data_type', 'processing_type', 'status', 'created_at'
    ]
    list_filter = ['data_type', 'processing_type', 'status', 'created_at']
    search_fields = ['name', 'description', 'node__name']
    readonly_fields = ['created_at', 'updated_at']
    fieldsets = [
        ('基本信息', {
            'fields': ['name', 'description', 'node']
        }),
        ('数据信息', {
            'fields': ['data_type', 'raw_data', 'processed_data']
        }),
        ('处理信息', {
            'fields': ['processing_type', 'parameters', 'status']
        }),
        ('时间信息', {
            'fields': ['created_at', 'updated_at'],
            'classes': ['collapse']
        })
    ]
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('node')


@admin.register(EdgeNetwork)
class EdgeNetworkAdmin(admin.ModelAdmin):
    """边缘网络管理"""
    list_display = [
        'name', 'network_type', 'owner', 'node_count', 'created_at'
    ]
    list_filter = ['network_type', 'created_at', 'owner']
    search_fields = ['name', 'description', 'owner__username']
    readonly_fields = ['created_at', 'updated_at']
    fieldsets = [
        ('基本信息', {
            'fields': ['name', 'description', 'owner', 'network_type']
        }),
        ('网络信息', {
            'fields': ['topology', 'capabilities', 'rules']
        }),
        ('时间信息', {
            'fields': ['created_at', 'updated_at'],
            'classes': ['collapse']
        })
    ]
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('owner')
    
    def node_count(self, obj):
        return obj.connections.count()
    node_count.short_description = '节点数量'


@admin.register(EdgeConnection)
class EdgeConnectionAdmin(admin.ModelAdmin):
    """边缘连接管理"""
    list_display = [
        'network', 'node', 'from_node', 'connection_type', 'bandwidth', 'latency', 'created_at'
    ]
    list_filter = ['connection_type', 'created_at']
    search_fields = ['network__name', 'node__name', 'from_node__name']
    readonly_fields = ['created_at', 'updated_at']
    fieldsets = [
        ('基本信息', {
            'fields': ['network', 'node', 'from_node']
        }),
        ('连接信息', {
            'fields': ['connection_type', 'bandwidth', 'latency', 'protocol']
        }),
        ('时间信息', {
            'fields': ['created_at', 'updated_at'],
            'classes': ['collapse']
        })
    ]
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('network', 'node', 'from_node')


@admin.register(EdgeMetric)
class EdgeMetricAdmin(admin.ModelAdmin):
    """边缘指标管理"""
    list_display = [
        'node', 'metric_name', 'value', 'timestamp'
    ]
    list_filter = ['metric_name', 'timestamp']
    search_fields = ['node__name', 'metric_name']
    readonly_fields = ['timestamp']
    fieldsets = [
        ('基本信息', {
            'fields': ['node', 'metric_name', 'value']
        }),
        ('时间信息', {
            'fields': ['timestamp']
        })
    ]
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('node')


@admin.register(EdgeLog)
class EdgeLogAdmin(admin.ModelAdmin):
    """边缘日志管理"""
    list_display = [
        'node', 'level', 'message', 'created_at'
    ]
    list_filter = ['level', 'created_at']
    search_fields = ['message', 'node__name']
    readonly_fields = ['created_at']
    fieldsets = [
        ('基本信息', {
            'fields': ['node', 'level', 'message']
        }),
        ('详细信息', {
            'fields': ['details', 'context']
        }),
        ('时间信息', {
            'fields': ['created_at']
        })
    ]
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('node')


# 自定义管理界面
class EdgeComputingAdminSite(admin.AdminSite):
    """边缘计算管理站点"""
    site_header = "边缘计算管理系统"
    site_title = "边缘计算管理"
    index_title = "边缘计算管理首页"
    
    def get_urls(self):
        from django.urls import path
        urls = super().get_urls()
        custom_urls = [
            path('edge-dashboard/', self.edge_dashboard, name='edge-dashboard'),
            path('edge-statistics/', self.edge_statistics, name='edge-statistics'),
            path('edge-monitoring/', self.edge_monitoring, name='edge-monitoring'),
        ]
        return custom_urls + urls
    
    def edge_dashboard(self, request):
        """边缘计算仪表板"""
        from django.shortcuts import render
        from django.db.models import Count, Avg
        
        # 统计信息
        stats = {
            'total_nodes': EdgeNode.objects.count(),
            'total_applications': EdgeApplication.objects.count(),
            'total_tasks': EdgeTask.objects.count(),
            'total_models': EdgeModel.objects.count(),
            'total_networks': EdgeNetwork.objects.count(),
            'active_nodes': EdgeNode.objects.filter(status='online').count(),
            'running_applications': EdgeApplication.objects.filter(status='running').count(),
            'running_tasks': EdgeTask.objects.filter(status='running').count(),
        }
        
        # 最近的节点
        recent_nodes = EdgeNode.objects.select_related('owner').order_by('-created_at')[:10]
        
        # 节点状态
        node_status = EdgeNode.objects.values('status').annotate(count=Count('id'))
        
        # 应用状态
        application_status = EdgeApplication.objects.values('status').annotate(count=Count('id'))
        
        context = {
            'stats': stats,
            'recent_nodes': recent_nodes,
            'node_status': node_status,
            'application_status': application_status,
        }
        
        return render(request, 'admin/edge_dashboard.html', context)
    
    def edge_statistics(self, request):
        """边缘计算统计"""
        from django.shortcuts import render
        from django.db.models import Count, Avg
        from django.utils import timezone
        from datetime import timedelta
        
        # 时间范围
        now = timezone.now()
        last_24h = now - timedelta(hours=24)
        last_7d = now - timedelta(days=7)
        last_30d = now - timedelta(days=30)
        
        # 统计信息
        stats = {
            'tasks_24h': EdgeTask.objects.filter(created_at__gte=last_24h).count(),
            'tasks_7d': EdgeTask.objects.filter(created_at__gte=last_7d).count(),
            'tasks_30d': EdgeTask.objects.filter(created_at__gte=last_30d).count(),
            'avg_execution_time': EdgeTask.objects.filter(
                status='completed', 
                started_at__isnull=False, 
                completed_at__isnull=False
            ).aggregate(avg_time=Avg('completed_at' - 'started_at'))['avg_time'],
            'success_rate': EdgeTask.objects.filter(
                created_at__gte=last_7d
            ).aggregate(
                success_rate=Count('id', filter=Q(status='completed')) / Count('id') * 100
            )['success_rate'],
        }
        
        # 按类型统计任务
        task_type_stats = EdgeTask.objects.values('task_type').annotate(count=Count('id'))
        
        # 按状态统计任务
        task_status_stats = EdgeTask.objects.values('status').annotate(count=Count('id'))
        
        context = {
            'stats': stats,
            'task_type_stats': task_type_stats,
            'task_status_stats': task_status_stats,
        }
        
        return render(request, 'admin/edge_statistics.html', context)
    
    def edge_monitoring(self, request):
        """边缘计算监控"""
        from django.shortcuts import render
        from django.db.models import Count, Avg
        from django.utils import timezone
        from datetime import timedelta
        
        # 当前时间
        now = timezone.now()
        last_hour = now - timedelta(hours=1)
        
        # 监控数据
        monitoring_data = {
            'active_nodes': EdgeNode.objects.filter(status='online').count(),
            'running_applications': EdgeApplication.objects.filter(status='running').count(),
            'running_tasks': EdgeTask.objects.filter(status='running').count(),
            'deployed_models': EdgeModel.objects.filter(status='deployed').count(),
            'recent_errors': EdgeLog.objects.filter(
                level='error', created_at__gte=last_hour
            ).count(),
            'avg_cpu_usage': EdgeMetric.objects.filter(
                metric_name='cpu_usage', timestamp__gte=last_hour
            ).aggregate(avg=Avg('value'))['avg'],
        }
        
        # 最近的错误
        recent_errors = EdgeLog.objects.filter(level='error').order_by('-created_at')[:10]
        
        # 节点性能
        node_performance = EdgeNode.objects.annotate(
            application_count=Count('edgeapplication'),
            task_count=Count('edgetask'),
            model_count=Count('edgemodel')
        ).filter(application_count__gt=0)
        
        context = {
            'monitoring_data': monitoring_data,
            'recent_errors': recent_errors,
            'node_performance': node_performance,
        }
        
        return render(request, 'admin/edge_monitoring.html', context)


# 注册管理界面
admin.site.register(EdgeNode, EdgeNodeAdmin)
admin.site.register(EdgeApplication, EdgeApplicationAdmin)
admin.site.register(EdgeTask, EdgeTaskAdmin)
admin.site.register(EdgeModel, EdgeModelAdmin)
admin.site.register(EdgeData, EdgeDataAdmin)
admin.site.register(EdgeNetwork, EdgeNetworkAdmin)
admin.site.register(EdgeConnection, EdgeConnectionAdmin)
admin.site.register(EdgeMetric, EdgeMetricAdmin)
admin.site.register(EdgeLog, EdgeLogAdmin)
