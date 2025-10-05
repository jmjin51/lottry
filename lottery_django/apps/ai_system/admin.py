"""
AI系统管理界面
"""
from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from django.utils.safestring import mark_safe
from .models import (
    AIModel, Dataset, Prediction, TrainingJob, Experiment,
    ModelVersion, ModelEvaluation, ModelDeployment, AIMetric, AILog
)


@admin.register(AIModel)
class AIModelAdmin(admin.ModelAdmin):
    """AI模型管理"""
    list_display = [
        'name', 'model_type', 'framework', 'version', 'created_by', 'created_at'
    ]
    list_filter = ['model_type', 'framework', 'created_at', 'created_by']
    search_fields = ['name', 'description', 'created_by__username']
    readonly_fields = ['created_at', 'updated_at']
    fieldsets = [
        ('基本信息', {
            'fields': ['name', 'description', 'created_by', 'model_type']
        }),
        ('模型信息', {
            'fields': ['framework', 'architecture', 'parameters', 'version']
        }),
        ('时间信息', {
            'fields': ['created_at', 'updated_at'],
            'classes': ['collapse']
        })
    ]
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('created_by')


@admin.register(Dataset)
class DatasetAdmin(admin.ModelAdmin):
    """数据集管理"""
    list_display = [
        'name', 'dataset_type', 'size', 'created_by', 'created_at'
    ]
    list_filter = ['dataset_type', 'created_at', 'created_by']
    search_fields = ['name', 'description', 'created_by__username']
    readonly_fields = ['created_at', 'updated_at']
    fieldsets = [
        ('基本信息', {
            'fields': ['name', 'description', 'created_by', 'dataset_type']
        }),
        ('数据集信息', {
            'fields': ['size', 'features', 'target_column', 'data_source']
        }),
        ('时间信息', {
            'fields': ['created_at', 'updated_at'],
            'classes': ['collapse']
        })
    ]
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('created_by')


@admin.register(Prediction)
class PredictionAdmin(admin.ModelAdmin):
    """预测管理"""
    list_display = [
        'model', 'prediction_type', 'created_by', 'created_at'
    ]
    list_filter = ['prediction_type', 'created_at', 'created_by']
    search_fields = ['model__name', 'created_by__username']
    readonly_fields = ['created_at', 'updated_at']
    fieldsets = [
        ('基本信息', {
            'fields': ['model', 'created_by', 'prediction_type']
        }),
        ('预测信息', {
            'fields': ['input_data', 'output_data', 'parameters']
        }),
        ('时间信息', {
            'fields': ['created_at', 'updated_at'],
            'classes': ['collapse']
        })
    ]
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('model', 'created_by')


@admin.register(TrainingJob)
class TrainingJobAdmin(admin.ModelAdmin):
    """训练任务管理"""
    list_display = [
        'name', 'model', 'dataset', 'status', 'epochs', 'batch_size', 'created_by', 'created_at'
    ]
    list_filter = ['status', 'created_at', 'created_by']
    search_fields = ['name', 'description', 'created_by__username']
    readonly_fields = ['created_at', 'updated_at', 'started_at', 'completed_at']
    fieldsets = [
        ('基本信息', {
            'fields': ['name', 'description', 'created_by', 'model', 'dataset']
        }),
        ('训练参数', {
            'fields': ['epochs', 'batch_size', 'learning_rate', 'optimizer', 'loss_function', 'metrics']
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
        return super().get_queryset(request).select_related('model', 'dataset', 'created_by')


@admin.register(Experiment)
class ExperimentAdmin(admin.ModelAdmin):
    """实验管理"""
    list_display = [
        'name', 'experiment_type', 'created_by', 'created_at'
    ]
    list_filter = ['experiment_type', 'created_at', 'created_by']
    search_fields = ['name', 'description', 'created_by__username']
    readonly_fields = ['created_at', 'updated_at']
    fieldsets = [
        ('基本信息', {
            'fields': ['name', 'description', 'created_by', 'experiment_type']
        }),
        ('实验信息', {
            'fields': ['parameters', 'metrics', 'baseline_model']
        }),
        ('时间信息', {
            'fields': ['created_at', 'updated_at'],
            'classes': ['collapse']
        })
    ]
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('created_by')


@admin.register(ModelVersion)
class ModelVersionAdmin(admin.ModelAdmin):
    """模型版本管理"""
    list_display = [
        'model', 'version', 'created_at'
    ]
    list_filter = ['created_at']
    search_fields = ['model__name', 'version']
    readonly_fields = ['created_at', 'updated_at']
    fieldsets = [
        ('基本信息', {
            'fields': ['model', 'version']
        }),
        ('版本信息', {
            'fields': ['model_data', 'config', 'changelog']
        }),
        ('时间信息', {
            'fields': ['created_at', 'updated_at'],
            'classes': ['collapse']
        })
    ]
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('model')


@admin.register(ModelEvaluation)
class ModelEvaluationAdmin(admin.ModelAdmin):
    """模型评估管理"""
    list_display = [
        'model', 'dataset', 'metric_name', 'value', 'created_at'
    ]
    list_filter = ['metric_name', 'created_at']
    search_fields = ['model__name', 'dataset__name']
    readonly_fields = ['created_at', 'updated_at']
    fieldsets = [
        ('基本信息', {
            'fields': ['model', 'dataset', 'metric_name']
        }),
        ('评估信息', {
            'fields': ['value', 'details', 'parameters']
        }),
        ('时间信息', {
            'fields': ['created_at', 'updated_at'],
            'classes': ['collapse']
        })
    ]
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('model', 'dataset')


@admin.register(ModelDeployment)
class ModelDeploymentAdmin(admin.ModelAdmin):
    """模型部署管理"""
    list_display = [
        'model', 'deployment_type', 'status', 'created_at'
    ]
    list_filter = ['deployment_type', 'status', 'created_at']
    search_fields = ['model__name', 'endpoint_url']
    readonly_fields = ['created_at', 'updated_at', 'deployed_at']
    fieldsets = [
        ('基本信息', {
            'fields': ['model', 'deployment_type']
        }),
        ('部署信息', {
            'fields': ['endpoint_url', 'config', 'status']
        }),
        ('时间信息', {
            'fields': ['created_at', 'updated_at', 'deployed_at'],
            'classes': ['collapse']
        })
    ]
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('model')


@admin.register(AIMetric)
class AIMetricAdmin(admin.ModelAdmin):
    """AI指标管理"""
    list_display = [
        'model', 'metric_name', 'value', 'timestamp'
    ]
    list_filter = ['metric_name', 'timestamp']
    search_fields = ['model__name', 'metric_name']
    readonly_fields = ['timestamp']
    fieldsets = [
        ('基本信息', {
            'fields': ['model', 'metric_name', 'value']
        }),
        ('时间信息', {
            'fields': ['timestamp']
        })
    ]
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('model')


@admin.register(AILog)
class AILogAdmin(admin.ModelAdmin):
    """AI日志管理"""
    list_display = [
        'model', 'level', 'message', 'created_at'
    ]
    list_filter = ['level', 'created_at']
    search_fields = ['message', 'model__name']
    readonly_fields = ['created_at']
    fieldsets = [
        ('基本信息', {
            'fields': ['model', 'level', 'message']
        }),
        ('详细信息', {
            'fields': ['details', 'context']
        }),
        ('时间信息', {
            'fields': ['created_at']
        })
    ]
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('model')


# 自定义管理界面
class AIAdminSite(admin.AdminSite):
    """AI管理站点"""
    site_header = "AI系统管理系统"
    site_title = "AI管理"
    index_title = "AI管理首页"
    
    def get_urls(self):
        from django.urls import path
        urls = super().get_urls()
        custom_urls = [
            path('ai-dashboard/', self.ai_dashboard, name='ai-dashboard'),
            path('ai-statistics/', self.ai_statistics, name='ai-statistics'),
            path('ai-monitoring/', self.ai_monitoring, name='ai-monitoring'),
        ]
        return custom_urls + urls
    
    def ai_dashboard(self, request):
        """AI仪表板"""
        from django.shortcuts import render
        from django.db.models import Count, Avg
        
        # 统计信息
        stats = {
            'total_models': AIModel.objects.count(),
            'total_datasets': Dataset.objects.count(),
            'total_predictions': Prediction.objects.count(),
            'total_training_jobs': TrainingJob.objects.count(),
            'total_experiments': Experiment.objects.count(),
            'active_models': AIModel.objects.filter(is_active=True).count(),
            'running_training_jobs': TrainingJob.objects.filter(status='running').count(),
            'deployed_models': ModelDeployment.objects.filter(status='deployed').count(),
        }
        
        # 最近的模型
        recent_models = AIModel.objects.select_related('created_by').order_by('-created_at')[:10]
        
        # 模型类型统计
        model_type_stats = AIModel.objects.values('model_type').annotate(count=Count('id'))
        
        # 训练任务状态
        training_job_status = TrainingJob.objects.values('status').annotate(count=Count('id'))
        
        context = {
            'stats': stats,
            'recent_models': recent_models,
            'model_type_stats': model_type_stats,
            'training_job_status': training_job_status,
        }
        
        return render(request, 'admin/ai_dashboard.html', context)
    
    def ai_statistics(self, request):
        """AI统计"""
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
            'predictions_24h': Prediction.objects.filter(created_at__gte=last_24h).count(),
            'predictions_7d': Prediction.objects.filter(created_at__gte=last_7d).count(),
            'predictions_30d': Prediction.objects.filter(created_at__gte=last_30d).count(),
            'avg_accuracy': ModelEvaluation.objects.filter(
                metric_name='accuracy'
            ).aggregate(avg=Avg('value'))['avg'],
            'success_rate': TrainingJob.objects.filter(
                created_at__gte=last_7d
            ).aggregate(
                success_rate=Count('id', filter=Q(status='completed')) / Count('id') * 100
            )['success_rate'],
        }
        
        # 按类型统计模型
        model_type_stats = AIModel.objects.values('model_type').annotate(count=Count('id'))
        
        # 按状态统计训练任务
        training_job_status_stats = TrainingJob.objects.values('status').annotate(count=Count('id'))
        
        context = {
            'stats': stats,
            'model_type_stats': model_type_stats,
            'training_job_status_stats': training_job_status_stats,
        }
        
        return render(request, 'admin/ai_statistics.html', context)
    
    def ai_monitoring(self, request):
        """AI监控"""
        from django.shortcuts import render
        from django.db.models import Count, Avg
        from django.utils import timezone
        from datetime import timedelta
        
        # 当前时间
        now = timezone.now()
        last_hour = now - timedelta(hours=1)
        
        # 监控数据
        monitoring_data = {
            'active_models': AIModel.objects.filter(is_active=True).count(),
            'running_training_jobs': TrainingJob.objects.filter(status='running').count(),
            'deployed_models': ModelDeployment.objects.filter(status='deployed').count(),
            'recent_predictions': Prediction.objects.filter(created_at__gte=last_hour).count(),
            'recent_errors': AILog.objects.filter(
                level='error', created_at__gte=last_hour
            ).count(),
            'avg_prediction_time': Prediction.objects.filter(
                created_at__gte=last_hour
            ).aggregate(avg=Avg('execution_time'))['avg'],
        }
        
        # 最近的错误
        recent_errors = AILog.objects.filter(level='error').order_by('-created_at')[:10]
        
        # 模型性能
        model_performance = AIModel.objects.annotate(
            prediction_count=Count('prediction'),
            training_job_count=Count('trainingjob'),
            avg_accuracy=Avg('modelevaluation__value', filter=Q(modelevaluation__metric_name='accuracy'))
        ).filter(prediction_count__gt=0)
        
        context = {
            'monitoring_data': monitoring_data,
            'recent_errors': recent_errors,
            'model_performance': model_performance,
        }
        
        return render(request, 'admin/ai_monitoring.html', context)


# 注册管理界面
admin.site.register(AIModel, AIModelAdmin)
admin.site.register(Dataset, DatasetAdmin)
admin.site.register(Prediction, PredictionAdmin)
admin.site.register(TrainingJob, TrainingJobAdmin)
admin.site.register(Experiment, ExperimentAdmin)
admin.site.register(ModelVersion, ModelVersionAdmin)
admin.site.register(ModelEvaluation, ModelEvaluationAdmin)
admin.site.register(ModelDeployment, ModelDeploymentAdmin)
admin.site.register(AIMetric, AIMetricAdmin)
admin.site.register(AILog, AILogAdmin)
