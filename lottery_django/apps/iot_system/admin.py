"""
物联网系统管理界面
"""
from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from django.utils.safestring import mark_safe
from .models import (
    IoTDevice, Sensor, SensorData, Actuator, ActuatorCommand,
    IoTGateway, DeviceGroup, DeviceGroupMember, IoTAlert, IoTMetric, IoTLog
)


@admin.register(IoTDevice)
class IoTDeviceAdmin(admin.ModelAdmin):
    """物联网设备管理"""
    list_display = [
        'name', 'device_type', 'owner', 'gateway', 'status', 'last_seen', 'created_at'
    ]
    list_filter = ['device_type', 'status', 'created_at', 'owner']
    search_fields = ['name', 'description', 'owner__username']
    readonly_fields = ['created_at', 'updated_at', 'last_seen', 'device_id']
    fieldsets = [
        ('基本信息', {
            'fields': ['name', 'description', 'owner', 'device_type']
        }),
        ('设备信息', {
            'fields': ['device_id', 'gateway', 'location', 'capabilities']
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
        return super().get_queryset(request).select_related('owner', 'gateway')


@admin.register(Sensor)
class SensorAdmin(admin.ModelAdmin):
    """传感器管理"""
    list_display = [
        'name', 'device', 'sensor_type', 'unit', 'threshold_min', 'threshold_max', 'created_at'
    ]
    list_filter = ['sensor_type', 'unit', 'created_at']
    search_fields = ['name', 'description', 'device__name']
    readonly_fields = ['created_at', 'updated_at']
    fieldsets = [
        ('基本信息', {
            'fields': ['name', 'description', 'device']
        }),
        ('传感器信息', {
            'fields': ['sensor_type', 'unit', 'sampling_rate']
        }),
        ('阈值设置', {
            'fields': ['threshold_min', 'threshold_max', 'threshold_enabled']
        }),
        ('时间信息', {
            'fields': ['created_at', 'updated_at'],
            'classes': ['collapse']
        })
    ]
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('device')


@admin.register(SensorData)
class SensorDataAdmin(admin.ModelAdmin):
    """传感器数据管理"""
    list_display = [
        'sensor', 'value', 'unit', 'timestamp'
    ]
    list_filter = ['timestamp', 'sensor__sensor_type']
    search_fields = ['sensor__name', 'sensor__device__name']
    readonly_fields = ['timestamp']
    fieldsets = [
        ('基本信息', {
            'fields': ['sensor', 'value', 'unit']
        }),
        ('数据信息', {
            'fields': ['timestamp', 'quality', 'metadata']
        })
    ]
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('sensor', 'sensor__device')


@admin.register(Actuator)
class ActuatorAdmin(admin.ModelAdmin):
    """执行器管理"""
    list_display = [
        'name', 'device', 'actuator_type', 'status', 'created_at'
    ]
    list_filter = ['actuator_type', 'status', 'created_at']
    search_fields = ['name', 'description', 'device__name']
    readonly_fields = ['created_at', 'updated_at']
    fieldsets = [
        ('基本信息', {
            'fields': ['name', 'description', 'device']
        }),
        ('执行器信息', {
            'fields': ['actuator_type', 'status', 'capabilities']
        }),
        ('时间信息', {
            'fields': ['created_at', 'updated_at'],
            'classes': ['collapse']
        })
    ]
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('device')


@admin.register(ActuatorCommand)
class ActuatorCommandAdmin(admin.ModelAdmin):
    """执行器命令管理"""
    list_display = [
        'actuator', 'command', 'status', 'created_at', 'executed_at'
    ]
    list_filter = ['command', 'status', 'created_at']
    search_fields = ['actuator__name', 'command', 'parameters']
    readonly_fields = ['created_at', 'updated_at', 'executed_at']
    fieldsets = [
        ('基本信息', {
            'fields': ['actuator', 'command', 'parameters']
        }),
        ('状态信息', {
            'fields': ['status', 'executed_at', 'result']
        }),
        ('时间信息', {
            'fields': ['created_at', 'updated_at'],
            'classes': ['collapse']
        })
    ]
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('actuator', 'actuator__device')


@admin.register(IoTGateway)
class IoTGatewayAdmin(admin.ModelAdmin):
    """物联网网关管理"""
    list_display = [
        'name', 'gateway_type', 'ip_address', 'port', 'status', 'last_seen', 'created_at'
    ]
    list_filter = ['gateway_type', 'status', 'created_at']
    search_fields = ['name', 'description', 'ip_address']
    readonly_fields = ['created_at', 'updated_at', 'last_seen']
    fieldsets = [
        ('基本信息', {
            'fields': ['name', 'description', 'gateway_type']
        }),
        ('网络信息', {
            'fields': ['ip_address', 'port', 'protocol']
        }),
        ('状态信息', {
            'fields': ['status', 'last_seen']
        }),
        ('时间信息', {
            'fields': ['created_at', 'updated_at'],
            'classes': ['collapse']
        })
    ]


@admin.register(DeviceGroup)
class DeviceGroupAdmin(admin.ModelAdmin):
    """设备组管理"""
    list_display = [
        'name', 'group_type', 'owner', 'device_count', 'created_at'
    ]
    list_filter = ['group_type', 'created_at', 'owner']
    search_fields = ['name', 'description', 'owner__username']
    readonly_fields = ['created_at', 'updated_at']
    fieldsets = [
        ('基本信息', {
            'fields': ['name', 'description', 'owner', 'group_type']
        }),
        ('组信息', {
            'fields': ['capabilities', 'rules']
        }),
        ('时间信息', {
            'fields': ['created_at', 'updated_at'],
            'classes': ['collapse']
        })
    ]
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('owner')
    
    def device_count(self, obj):
        return obj.members.count()
    device_count.short_description = '设备数量'


@admin.register(DeviceGroupMember)
class DeviceGroupMemberAdmin(admin.ModelAdmin):
    """设备组成员管理"""
    list_display = [
        'group', 'device', 'role', 'created_at'
    ]
    list_filter = ['role', 'created_at']
    search_fields = ['group__name', 'device__name']
    readonly_fields = ['created_at', 'updated_at']
    fieldsets = [
        ('基本信息', {
            'fields': ['group', 'device', 'role']
        }),
        ('时间信息', {
            'fields': ['created_at', 'updated_at'],
            'classes': ['collapse']
        })
    ]
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('group', 'device')


@admin.register(IoTAlert)
class IoTAlertAdmin(admin.ModelAdmin):
    """物联网告警管理"""
    list_display = [
        'device', 'sensor', 'alert_type', 'severity', 'status', 'created_at'
    ]
    list_filter = ['alert_type', 'severity', 'status', 'created_at']
    search_fields = ['message', 'device__name', 'sensor__name']
    readonly_fields = ['created_at', 'updated_at']
    fieldsets = [
        ('基本信息', {
            'fields': ['device', 'sensor', 'alert_type', 'severity']
        }),
        ('告警信息', {
            'fields': ['message', 'details', 'status']
        }),
        ('时间信息', {
            'fields': ['created_at', 'updated_at'],
            'classes': ['collapse']
        })
    ]
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('device', 'sensor')


@admin.register(IoTMetric)
class IoTMetricAdmin(admin.ModelAdmin):
    """物联网指标管理"""
    list_display = [
        'device', 'metric_name', 'value', 'timestamp'
    ]
    list_filter = ['metric_name', 'timestamp']
    search_fields = ['device__name', 'metric_name']
    readonly_fields = ['timestamp']
    fieldsets = [
        ('基本信息', {
            'fields': ['device', 'metric_name', 'value']
        }),
        ('时间信息', {
            'fields': ['timestamp']
        })
    ]
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('device')


@admin.register(IoTLog)
class IoTLogAdmin(admin.ModelAdmin):
    """物联网日志管理"""
    list_display = [
        'device', 'level', 'message', 'created_at'
    ]
    list_filter = ['level', 'created_at']
    search_fields = ['message', 'device__name']
    readonly_fields = ['created_at']
    fieldsets = [
        ('基本信息', {
            'fields': ['device', 'level', 'message']
        }),
        ('详细信息', {
            'fields': ['details', 'context']
        }),
        ('时间信息', {
            'fields': ['created_at']
        })
    ]
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('device')


# 自定义管理界面
class IoTAdminSite(admin.AdminSite):
    """物联网管理站点"""
    site_header = "物联网系统管理系统"
    site_title = "物联网管理"
    index_title = "物联网管理首页"
    
    def get_urls(self):
        from django.urls import path
        urls = super().get_urls()
        custom_urls = [
            path('iot-dashboard/', self.iot_dashboard, name='iot-dashboard'),
            path('iot-statistics/', self.iot_statistics, name='iot-statistics'),
            path('iot-monitoring/', self.iot_monitoring, name='iot-monitoring'),
        ]
        return custom_urls + urls
    
    def iot_dashboard(self, request):
        """物联网仪表板"""
        from django.shortcuts import render
        from django.db.models import Count, Avg
        
        # 统计信息
        stats = {
            'total_devices': IoTDevice.objects.count(),
            'total_sensors': Sensor.objects.count(),
            'total_actuators': Actuator.objects.count(),
            'total_gateways': IoTGateway.objects.count(),
            'total_groups': DeviceGroup.objects.count(),
            'active_devices': IoTDevice.objects.filter(status='online').count(),
            'active_sensors': Sensor.objects.filter(device__status='online').count(),
            'active_actuators': Actuator.objects.filter(device__status='online').count(),
        }
        
        # 最近的设备
        recent_devices = IoTDevice.objects.select_related('owner', 'gateway').order_by('-created_at')[:10]
        
        # 设备状态
        device_status = IoTDevice.objects.values('status').annotate(count=Count('id'))
        
        # 传感器类型统计
        sensor_type_stats = Sensor.objects.values('sensor_type').annotate(count=Count('id'))
        
        context = {
            'stats': stats,
            'recent_devices': recent_devices,
            'device_status': device_status,
            'sensor_type_stats': sensor_type_stats,
        }
        
        return render(request, 'admin/iot_dashboard.html', context)
    
    def iot_statistics(self, request):
        """物联网统计"""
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
            'data_points_24h': SensorData.objects.filter(timestamp__gte=last_24h).count(),
            'data_points_7d': SensorData.objects.filter(timestamp__gte=last_7d).count(),
            'data_points_30d': SensorData.objects.filter(timestamp__gte=last_30d).count(),
            'avg_data_value': SensorData.objects.filter(
                timestamp__gte=last_7d
            ).aggregate(avg=Avg('value'))['avg'],
            'active_alerts': IoTAlert.objects.filter(status='active').count(),
            'resolved_alerts': IoTAlert.objects.filter(status='resolved').count(),
        }
        
        # 按设备类型统计
        device_type_stats = IoTDevice.objects.values('device_type').annotate(count=Count('id'))
        
        # 按传感器类型统计
        sensor_type_stats = Sensor.objects.values('sensor_type').annotate(count=Count('id'))
        
        context = {
            'stats': stats,
            'device_type_stats': device_type_stats,
            'sensor_type_stats': sensor_type_stats,
        }
        
        return render(request, 'admin/iot_statistics.html', context)
    
    def iot_monitoring(self, request):
        """物联网监控"""
        from django.shortcuts import render
        from django.db.models import Count, Avg
        from django.utils import timezone
        from datetime import timedelta
        
        # 当前时间
        now = timezone.now()
        last_hour = now - timedelta(hours=1)
        
        # 监控数据
        monitoring_data = {
            'online_devices': IoTDevice.objects.filter(status='online').count(),
            'offline_devices': IoTDevice.objects.filter(status='offline').count(),
            'active_sensors': Sensor.objects.filter(device__status='online').count(),
            'active_actuators': Actuator.objects.filter(device__status='online').count(),
            'recent_alerts': IoTAlert.objects.filter(created_at__gte=last_hour).count(),
            'avg_data_rate': SensorData.objects.filter(
                timestamp__gte=last_hour
            ).count() / 60,  # 每分钟数据点
        }
        
        # 最近的告警
        recent_alerts = IoTAlert.objects.select_related('device', 'sensor').order_by('-created_at')[:10]
        
        # 设备性能
        device_performance = IoTDevice.objects.annotate(
            sensor_count=Count('sensor'),
            actuator_count=Count('actuator'),
            data_count=Count('sensordata')
        ).filter(sensor_count__gt=0)
        
        context = {
            'monitoring_data': monitoring_data,
            'recent_alerts': recent_alerts,
            'device_performance': device_performance,
        }
        
        return render(request, 'admin/iot_monitoring.html', context)


# 注册管理界面
admin.site.register(IoTDevice, IoTDeviceAdmin)
admin.site.register(Sensor, SensorAdmin)
admin.site.register(SensorData, SensorDataAdmin)
admin.site.register(Actuator, ActuatorAdmin)
admin.site.register(ActuatorCommand, ActuatorCommandAdmin)
admin.site.register(IoTGateway, IoTGatewayAdmin)
admin.site.register(DeviceGroup, DeviceGroupAdmin)
admin.site.register(DeviceGroupMember, DeviceGroupMemberAdmin)
admin.site.register(IoTAlert, IoTAlertAdmin)
admin.site.register(IoTMetric, IoTMetricAdmin)
admin.site.register(IoTLog, IoTLogAdmin)
