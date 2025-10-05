"""
量子计算管理界面
"""
from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from django.utils.safestring import mark_safe
from .models import (
    QuantumProcessor, QuantumAlgorithm, QuantumCircuit, QuantumJob,
    QuantumGate, QuantumState, QuantumError, QuantumMetric, QuantumLog
)


@admin.register(QuantumProcessor)
class QuantumProcessorAdmin(admin.ModelAdmin):
    """量子处理器管理"""
    list_display = [
        'name', 'qubit_count', 'coherence_time', 'gate_fidelity', 
        'status', 'created_by', 'created_at', 'last_seen'
    ]
    list_filter = ['status', 'qubit_count', 'created_at', 'created_by']
    search_fields = ['name', 'description', 'created_by__username']
    readonly_fields = ['created_at', 'updated_at', 'last_seen']
    fieldsets = [
        ('基本信息', {
            'fields': ['name', 'description', 'created_by']
        }),
        ('技术规格', {
            'fields': ['qubit_count', 'coherence_time', 'gate_fidelity', 'capabilities']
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
        return super().get_queryset(request).select_related('created_by')


@admin.register(QuantumAlgorithm)
class QuantumAlgorithmAdmin(admin.ModelAdmin):
    """量子算法管理"""
    list_display = [
        'name', 'algorithm_type', 'version', 'created_by', 'created_at'
    ]
    list_filter = ['algorithm_type', 'version', 'created_at', 'created_by']
    search_fields = ['name', 'description', 'created_by__username']
    readonly_fields = ['created_at', 'updated_at']
    fieldsets = [
        ('基本信息', {
            'fields': ['name', 'description', 'created_by']
        }),
        ('算法信息', {
            'fields': ['algorithm_type', 'version', 'parameters', 'code']
        }),
        ('时间信息', {
            'fields': ['created_at', 'updated_at'],
            'classes': ['collapse']
        })
    ]
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('created_by')


@admin.register(QuantumCircuit)
class QuantumCircuitAdmin(admin.ModelAdmin):
    """量子电路管理"""
    list_display = [
        'name', 'algorithm', 'processor', 'qubit_count', 'depth', 'created_at'
    ]
    list_filter = ['qubit_count', 'depth', 'created_at']
    search_fields = ['name', 'description', 'algorithm__name', 'processor__name']
    readonly_fields = ['created_at', 'updated_at']
    fieldsets = [
        ('基本信息', {
            'fields': ['name', 'description']
        }),
        ('电路信息', {
            'fields': ['algorithm', 'processor', 'qubit_count', 'depth', 'gates', 'circuit_data']
        }),
        ('时间信息', {
            'fields': ['created_at', 'updated_at'],
            'classes': ['collapse']
        })
    ]
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('algorithm', 'processor')


@admin.register(QuantumJob)
class QuantumJobAdmin(admin.ModelAdmin):
    """量子任务管理"""
    list_display = [
        'name', 'circuit', 'processor', 'status', 'shots', 'priority', 
        'created_by', 'created_at', 'started_at', 'completed_at'
    ]
    list_filter = ['status', 'priority', 'created_at', 'created_by']
    search_fields = ['name', 'description', 'created_by__username']
    readonly_fields = ['created_at', 'updated_at', 'started_at', 'completed_at']
    fieldsets = [
        ('基本信息', {
            'fields': ['name', 'description', 'created_by']
        }),
        ('任务信息', {
            'fields': ['circuit', 'processor', 'shots', 'parameters', 'priority']
        }),
        ('状态信息', {
            'fields': ['status', 'started_at', 'completed_at']
        }),
        ('时间信息', {
            'fields': ['created_at', 'updated_at'],
            'classes': ['collapse']
        })
    ]
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('circuit', 'processor', 'created_by')


@admin.register(QuantumGate)
class QuantumGateAdmin(admin.ModelAdmin):
    """量子门管理"""
    list_display = [
        'name', 'gate_type', 'qubits', 'parameters', 'created_at'
    ]
    list_filter = ['gate_type', 'created_at']
    search_fields = ['name', 'description']
    readonly_fields = ['created_at', 'updated_at']
    fieldsets = [
        ('基本信息', {
            'fields': ['name', 'description', 'gate_type']
        }),
        ('门参数', {
            'fields': ['qubits', 'parameters', 'matrix']
        }),
        ('时间信息', {
            'fields': ['created_at', 'updated_at'],
            'classes': ['collapse']
        })
    ]


@admin.register(QuantumState)
class QuantumStateAdmin(admin.ModelAdmin):
    """量子状态管理"""
    list_display = [
        'job', 'qubit_count', 'state_vector', 'created_at'
    ]
    list_filter = ['qubit_count', 'created_at']
    search_fields = ['job__name']
    readonly_fields = ['created_at', 'updated_at']
    fieldsets = [
        ('基本信息', {
            'fields': ['job', 'qubit_count']
        }),
        ('状态信息', {
            'fields': ['state_vector', 'measurement_results']
        }),
        ('时间信息', {
            'fields': ['created_at', 'updated_at'],
            'classes': ['collapse']
        })
    ]
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('job')


@admin.register(QuantumError)
class QuantumErrorAdmin(admin.ModelAdmin):
    """量子错误管理"""
    list_display = [
        'processor', 'error_type', 'severity', 'message', 'created_at'
    ]
    list_filter = ['error_type', 'severity', 'created_at']
    search_fields = ['message', 'processor__name']
    readonly_fields = ['created_at', 'updated_at']
    fieldsets = [
        ('基本信息', {
            'fields': ['processor', 'error_type', 'severity']
        }),
        ('错误信息', {
            'fields': ['message', 'details', 'stack_trace']
        }),
        ('时间信息', {
            'fields': ['created_at', 'updated_at'],
            'classes': ['collapse']
        })
    ]
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('processor')


@admin.register(QuantumMetric)
class QuantumMetricAdmin(admin.ModelAdmin):
    """量子指标管理"""
    list_display = [
        'processor', 'metric_name', 'value', 'timestamp'
    ]
    list_filter = ['metric_name', 'timestamp']
    search_fields = ['processor__name', 'metric_name']
    readonly_fields = ['timestamp']
    fieldsets = [
        ('基本信息', {
            'fields': ['processor', 'metric_name', 'value']
        }),
        ('时间信息', {
            'fields': ['timestamp']
        })
    ]
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('processor')


@admin.register(QuantumLog)
class QuantumLogAdmin(admin.ModelAdmin):
    """量子日志管理"""
    list_display = [
        'processor', 'level', 'message', 'created_at'
    ]
    list_filter = ['level', 'created_at']
    search_fields = ['message', 'processor__name']
    readonly_fields = ['created_at']
    fieldsets = [
        ('基本信息', {
            'fields': ['processor', 'level', 'message']
        }),
        ('详细信息', {
            'fields': ['details', 'context']
        }),
        ('时间信息', {
            'fields': ['created_at']
        })
    ]
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('processor')


# 自定义管理界面
class QuantumComputingAdminSite(admin.AdminSite):
    """量子计算管理站点"""
    site_header = "量子计算管理系统"
    site_title = "量子计算管理"
    index_title = "量子计算管理首页"
    
    def get_urls(self):
        from django.urls import path
        urls = super().get_urls()
        custom_urls = [
            path('quantum-dashboard/', self.quantum_dashboard, name='quantum-dashboard'),
            path('quantum-statistics/', self.quantum_statistics, name='quantum-statistics'),
            path('quantum-monitoring/', self.quantum_monitoring, name='quantum-monitoring'),
        ]
        return custom_urls + urls
    
    def quantum_dashboard(self, request):
        """量子计算仪表板"""
        from django.shortcuts import render
        from django.db.models import Count, Avg
        
        # 统计信息
        stats = {
            'total_processors': QuantumProcessor.objects.count(),
            'total_algorithms': QuantumAlgorithm.objects.count(),
            'total_circuits': QuantumCircuit.objects.count(),
            'total_jobs': QuantumJob.objects.count(),
            'active_jobs': QuantumJob.objects.filter(status='running').count(),
            'completed_jobs': QuantumJob.objects.filter(status='completed').count(),
            'failed_jobs': QuantumJob.objects.filter(status='failed').count(),
        }
        
        # 最近的任务
        recent_jobs = QuantumJob.objects.select_related('circuit', 'processor', 'created_by').order_by('-created_at')[:10]
        
        # 处理器状态
        processor_status = QuantumProcessor.objects.values('status').annotate(count=Count('id'))
        
        context = {
            'stats': stats,
            'recent_jobs': recent_jobs,
            'processor_status': processor_status,
        }
        
        return render(request, 'admin/quantum_dashboard.html', context)
    
    def quantum_statistics(self, request):
        """量子计算统计"""
        from django.shortcuts import render
        from django.db.models import Count, Avg, Sum
        from django.utils import timezone
        from datetime import timedelta
        
        # 时间范围
        now = timezone.now()
        last_24h = now - timedelta(hours=24)
        last_7d = now - timedelta(days=7)
        last_30d = now - timedelta(days=30)
        
        # 统计信息
        stats = {
            'jobs_24h': QuantumJob.objects.filter(created_at__gte=last_24h).count(),
            'jobs_7d': QuantumJob.objects.filter(created_at__gte=last_7d).count(),
            'jobs_30d': QuantumJob.objects.filter(created_at__gte=last_30d).count(),
            'avg_execution_time': QuantumJob.objects.filter(
                status='completed', 
                started_at__isnull=False, 
                completed_at__isnull=False
            ).aggregate(avg_time=Avg('completed_at' - 'started_at'))['avg_time'],
            'success_rate': QuantumJob.objects.filter(
                created_at__gte=last_7d
            ).aggregate(
                success_rate=Count('id', filter=Q(status='completed')) / Count('id') * 100
            )['success_rate'],
        }
        
        # 按类型统计算法
        algorithm_stats = QuantumAlgorithm.objects.values('algorithm_type').annotate(count=Count('id'))
        
        # 按状态统计任务
        job_status_stats = QuantumJob.objects.values('status').annotate(count=Count('id'))
        
        context = {
            'stats': stats,
            'algorithm_stats': algorithm_stats,
            'job_status_stats': job_status_stats,
        }
        
        return render(request, 'admin/quantum_statistics.html', context)
    
    def quantum_monitoring(self, request):
        """量子计算监控"""
        from django.shortcuts import render
        from django.db.models import Count, Avg
        from django.utils import timezone
        from datetime import timedelta
        
        # 当前时间
        now = timezone.now()
        last_hour = now - timedelta(hours=1)
        
        # 监控数据
        monitoring_data = {
            'active_processors': QuantumProcessor.objects.filter(status='online').count(),
            'running_jobs': QuantumJob.objects.filter(status='running').count(),
            'recent_errors': QuantumError.objects.filter(created_at__gte=last_hour).count(),
            'avg_gate_fidelity': QuantumProcessor.objects.aggregate(avg_fidelity=Avg('gate_fidelity'))['avg_fidelity'],
            'avg_coherence_time': QuantumProcessor.objects.aggregate(avg_time=Avg('coherence_time'))['avg_time'],
        }
        
        # 最近的错误
        recent_errors = QuantumError.objects.select_related('processor').order_by('-created_at')[:10]
        
        # 处理器性能
        processor_performance = QuantumProcessor.objects.annotate(
            job_count=Count('quantumjob'),
            avg_execution_time=Avg('quantumjob__completed_at' - 'quantumjob__started_at')
        ).filter(job_count__gt=0)
        
        context = {
            'monitoring_data': monitoring_data,
            'recent_errors': recent_errors,
            'processor_performance': processor_performance,
        }
        
        return render(request, 'admin/quantum_monitoring.html', context)


# 注册管理界面
admin.site.register(QuantumProcessor, QuantumProcessorAdmin)
admin.site.register(QuantumAlgorithm, QuantumAlgorithmAdmin)
admin.site.register(QuantumCircuit, QuantumCircuitAdmin)
admin.site.register(QuantumJob, QuantumJobAdmin)
admin.site.register(QuantumGate, QuantumGateAdmin)
admin.site.register(QuantumState, QuantumStateAdmin)
admin.site.register(QuantumError, QuantumErrorAdmin)
admin.site.register(QuantumMetric, QuantumMetricAdmin)
admin.site.register(QuantumLog, QuantumLogAdmin)
