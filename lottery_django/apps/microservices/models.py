"""
微服务架构模型
"""
from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone
import uuid
import json

User = get_user_model()


class Service(models.Model):
    """微服务"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100, verbose_name='服务名称')
    version = models.CharField(max_length=20, verbose_name='服务版本')
    description = models.TextField(verbose_name='服务描述')
    
    # 服务信息
    service_type = models.CharField(max_length=50, verbose_name='服务类型', choices=[
        ('api', 'API服务'),
        ('web', 'Web服务'),
        ('worker', '后台任务'),
        ('scheduler', '定时任务'),
        ('gateway', '网关服务'),
        ('database', '数据库服务'),
        ('cache', '缓存服务'),
        ('message', '消息服务'),
    ])
    
    # 服务配置
    config = models.JSONField(default=dict, verbose_name='服务配置')
    environment = models.CharField(max_length=20, verbose_name='环境', choices=[
        ('development', '开发环境'),
        ('staging', '测试环境'),
        ('production', '生产环境'),
    ], default='development')
    
    # 部署信息
    image = models.CharField(max_length=255, verbose_name='镜像')
    port = models.IntegerField(verbose_name='端口')
    replicas = models.IntegerField(default=1, verbose_name='副本数')
    
    # 资源限制
    cpu_limit = models.CharField(max_length=20, verbose_name='CPU限制')
    memory_limit = models.CharField(max_length=20, verbose_name='内存限制')
    storage_limit = models.CharField(max_length=20, verbose_name='存储限制')
    
    # 健康检查
    health_check_url = models.URLField(verbose_name='健康检查URL')
    health_check_interval = models.IntegerField(default=30, verbose_name='健康检查间隔(秒)')
    
    # 状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('running', '运行中'),
        ('stopped', '已停止'),
        ('starting', '启动中'),
        ('stopping', '停止中'),
        ('error', '错误'),
        ('unknown', '未知'),
    ], default='unknown')
    
    # 时间信息
    last_health_check = models.DateTimeField(null=True, blank=True, verbose_name='最后健康检查')
    started_at = models.DateTimeField(null=True, blank=True, verbose_name='启动时间')
    stopped_at = models.DateTimeField(null=True, blank=True, verbose_name='停止时间')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '微服务'
        verbose_name_plural = '微服务'
        unique_together = ['name', 'version', 'environment']
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['service_type', 'status']),
            models.Index(fields=['environment', 'status']),
        ]


class ServiceInstance(models.Model):
    """服务实例"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    service = models.ForeignKey(Service, on_delete=models.CASCADE, related_name='instances')
    
    # 实例信息
    instance_id = models.CharField(max_length=100, unique=True, verbose_name='实例ID')
    host = models.GenericIPAddressField(verbose_name='主机地址')
    port = models.IntegerField(verbose_name='端口')
    
    # 实例状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('running', '运行中'),
        ('stopped', '已停止'),
        ('starting', '启动中'),
        ('stopping', '停止中'),
        ('error', '错误'),
        ('unknown', '未知'),
    ], default='unknown')
    
    # 性能指标
    cpu_usage = models.FloatField(default=0, verbose_name='CPU使用率')
    memory_usage = models.FloatField(default=0, verbose_name='内存使用率')
    disk_usage = models.FloatField(default=0, verbose_name='磁盘使用率')
    
    # 网络指标
    requests_per_second = models.FloatField(default=0, verbose_name='每秒请求数')
    response_time = models.FloatField(default=0, verbose_name='响应时间(毫秒)')
    error_rate = models.FloatField(default=0, verbose_name='错误率')
    
    # 时间信息
    started_at = models.DateTimeField(auto_now_add=True, verbose_name='启动时间')
    last_heartbeat = models.DateTimeField(auto_now=True, verbose_name='最后心跳')
    
    class Meta:
        verbose_name = '服务实例'
        verbose_name_plural = '服务实例'
        ordering = ['-started_at']
        indexes = [
            models.Index(fields=['service', 'status']),
            models.Index(fields=['host', 'port']),
            models.Index(fields=['last_heartbeat']),
        ]


class ServiceDependency(models.Model):
    """服务依赖"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    service = models.ForeignKey(Service, on_delete=models.CASCADE, related_name='dependencies')
    depends_on = models.ForeignKey(Service, on_delete=models.CASCADE, related_name='dependents')
    
    # 依赖信息
    dependency_type = models.CharField(max_length=20, verbose_name='依赖类型', choices=[
        ('required', '必需'),
        ('optional', '可选'),
        ('conditional', '条件'),
    ], default='required')
    
    # 依赖配置
    config = models.JSONField(default=dict, verbose_name='依赖配置')
    timeout = models.IntegerField(default=30, verbose_name='超时时间(秒)')
    retry_count = models.IntegerField(default=3, verbose_name='重试次数')
    
    # 状态
    is_active = models.BooleanField(default=True, verbose_name='是否启用')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '服务依赖'
        verbose_name_plural = '服务依赖'
        unique_together = ['service', 'depends_on']
        indexes = [
            models.Index(fields=['service', 'dependency_type']),
            models.Index(fields=['depends_on', 'is_active']),
        ]


class ServiceCommunication(models.Model):
    """服务通信"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    source_service = models.ForeignKey(Service, on_delete=models.CASCADE, related_name='outgoing_communications')
    target_service = models.ForeignKey(Service, on_delete=models.CASCADE, related_name='incoming_communications')
    
    # 通信信息
    communication_type = models.CharField(max_length=20, verbose_name='通信类型', choices=[
        ('http', 'HTTP'),
        ('grpc', 'gRPC'),
        ('message', '消息队列'),
        ('database', '数据库'),
        ('cache', '缓存'),
    ])
    
    endpoint = models.CharField(max_length=255, verbose_name='端点')
    method = models.CharField(max_length=10, verbose_name='方法', choices=[
        ('GET', 'GET'),
        ('POST', 'POST'),
        ('PUT', 'PUT'),
        ('DELETE', 'DELETE'),
        ('PATCH', 'PATCH'),
    ])
    
    # 通信配置
    config = models.JSONField(default=dict, verbose_name='通信配置')
    timeout = models.IntegerField(default=30, verbose_name='超时时间(秒)')
    retry_count = models.IntegerField(default=3, verbose_name='重试次数')
    
    # 状态
    is_active = models.BooleanField(default=True, verbose_name='是否启用')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '服务通信'
        verbose_name_plural = '服务通信'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['source_service', 'target_service']),
            models.Index(fields=['communication_type', 'is_active']),
        ]


class ServiceLog(models.Model):
    """服务日志"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    service = models.ForeignKey(Service, on_delete=models.CASCADE, related_name='logs')
    instance = models.ForeignKey(ServiceInstance, on_delete=models.CASCADE, related_name='logs', null=True, blank=True)
    
    # 日志信息
    level = models.CharField(max_length=20, verbose_name='日志级别', choices=[
        ('debug', '调试'),
        ('info', '信息'),
        ('warning', '警告'),
        ('error', '错误'),
        ('critical', '严重'),
    ])
    
    message = models.TextField(verbose_name='日志消息')
    details = models.JSONField(default=dict, verbose_name='日志详情')
    
    # 请求信息
    request_id = models.CharField(max_length=100, null=True, blank=True, verbose_name='请求ID')
    user_id = models.CharField(max_length=100, null=True, blank=True, verbose_name='用户ID')
    ip_address = models.GenericIPAddressField(null=True, blank=True, verbose_name='IP地址')
    
    # 时间戳
    timestamp = models.DateTimeField(auto_now_add=True, verbose_name='时间戳')
    
    class Meta:
        verbose_name = '服务日志'
        verbose_name_plural = '服务日志'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['service', 'level']),
            models.Index(fields=['instance', 'timestamp']),
            models.Index(fields=['timestamp']),
        ]


class ServiceMetric(models.Model):
    """服务指标"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    service = models.ForeignKey(Service, on_delete=models.CASCADE, related_name='metrics')
    instance = models.ForeignKey(ServiceInstance, on_delete=models.CASCADE, related_name='metrics', null=True, blank=True)
    
    # 指标信息
    metric_name = models.CharField(max_length=100, verbose_name='指标名称')
    metric_value = models.FloatField(verbose_name='指标值')
    metric_unit = models.CharField(max_length=20, verbose_name='单位')
    
    # 指标类型
    metric_type = models.CharField(max_length=50, verbose_name='指标类型', choices=[
        ('counter', '计数器'),
        ('gauge', '仪表'),
        ('histogram', '直方图'),
        ('summary', '摘要'),
    ])
    
    # 标签
    tags = models.JSONField(default=dict, verbose_name='标签')
    
    # 时间戳
    timestamp = models.DateTimeField(auto_now_add=True, verbose_name='时间戳')
    
    class Meta:
        verbose_name = '服务指标'
        verbose_name_plural = '服务指标'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['service', 'metric_name']),
            models.Index(fields=['instance', 'timestamp']),
            models.Index(fields=['metric_type', 'timestamp']),
        ]


class ServiceAlert(models.Model):
    """服务告警"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    service = models.ForeignKey(Service, on_delete=models.CASCADE, related_name='alerts')
    instance = models.ForeignKey(ServiceInstance, on_delete=models.CASCADE, related_name='alerts', null=True, blank=True)
    
    # 告警信息
    alert_type = models.CharField(max_length=50, verbose_name='告警类型', choices=[
        ('cpu_high', 'CPU使用率高'),
        ('memory_high', '内存使用率高'),
        ('disk_high', '磁盘使用率高'),
        ('response_time_high', '响应时间高'),
        ('error_rate_high', '错误率高'),
        ('service_down', '服务宕机'),
        ('instance_down', '实例宕机'),
    ])
    
    alert_level = models.CharField(max_length=20, verbose_name='告警级别', choices=[
        ('info', '信息'),
        ('warning', '警告'),
        ('error', '错误'),
        ('critical', '严重'),
    ])
    
    # 告警内容
    title = models.CharField(max_length=200, verbose_name='告警标题')
    message = models.TextField(verbose_name='告警消息')
    details = models.JSONField(default=dict, verbose_name='告警详情')
    
    # 告警状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('active', '活跃'),
        ('acknowledged', '已确认'),
        ('resolved', '已解决'),
        ('suppressed', '已抑制'),
    ], default='active')
    
    # 时间信息
    triggered_at = models.DateTimeField(auto_now_add=True, verbose_name='触发时间')
    acknowledged_at = models.DateTimeField(null=True, blank=True, verbose_name='确认时间')
    resolved_at = models.DateTimeField(null=True, blank=True, verbose_name='解决时间')
    
    # 处理人
    acknowledged_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, verbose_name='确认人')
    resolved_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='resolved_alerts', verbose_name='解决人')
    
    class Meta:
        verbose_name = '服务告警'
        verbose_name_plural = '服务告警'
        ordering = ['-triggered_at']
        indexes = [
            models.Index(fields=['service', 'alert_type']),
            models.Index(fields=['status', 'triggered_at']),
            models.Index(fields=['alert_level', 'status']),
        ]
