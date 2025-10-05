"""
服务网格模型
"""
from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone
import uuid
import json

User = get_user_model()


class ServiceMesh(models.Model):
    """服务网格"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100, verbose_name='网格名称')
    description = models.TextField(verbose_name='网格描述')
    
    # 网格配置
    mesh_type = models.CharField(max_length=50, verbose_name='网格类型', choices=[
        ('istio', 'Istio'),
        ('linkerd', 'Linkerd'),
        ('consul', 'Consul Connect'),
        ('kuma', 'Kuma'),
        ('custom', '自定义'),
    ])
    
    # 网络配置
    network_name = models.CharField(max_length=100, verbose_name='网络名称')
    cidr = models.CharField(max_length=20, verbose_name='CIDR')
    dns_servers = models.JSONField(default=list, verbose_name='DNS服务器')
    
    # 网格状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('active', '活跃'),
        ('inactive', '非活跃'),
        ('maintenance', '维护中'),
        ('error', '错误'),
    ], default='active')
    
    # 配置信息
    config = models.JSONField(default=dict, verbose_name='网格配置')
    security_config = models.JSONField(default=dict, verbose_name='安全配置')
    monitoring_config = models.JSONField(default=dict, verbose_name='监控配置')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '服务网格'
        verbose_name_plural = '服务网格'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['mesh_type', 'status']),
            models.Index(fields=['network_name']),
        ]


class ServiceNode(models.Model):
    """服务节点"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    mesh = models.ForeignKey(ServiceMesh, on_delete=models.CASCADE, related_name='nodes')
    
    # 节点信息
    name = models.CharField(max_length=100, verbose_name='节点名称')
    node_id = models.CharField(max_length=100, unique=True, verbose_name='节点ID')
    host = models.GenericIPAddressField(verbose_name='主机地址')
    port = models.IntegerField(verbose_name='端口')
    
    # 节点类型
    node_type = models.CharField(max_length=20, verbose_name='节点类型', choices=[
        ('control_plane', '控制平面'),
        ('data_plane', '数据平面'),
        ('ingress', '入口'),
        ('egress', '出口'),
        ('sidecar', '边车'),
    ])
    
    # 节点配置
    config = models.JSONField(default=dict, verbose_name='节点配置')
    resources = models.JSONField(default=dict, verbose_name='资源配置')
    
    # 节点状态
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
    network_usage = models.FloatField(default=0, verbose_name='网络使用率')
    
    # 时间信息
    started_at = models.DateTimeField(auto_now_add=True, verbose_name='启动时间')
    last_heartbeat = models.DateTimeField(auto_now=True, verbose_name='最后心跳')
    
    class Meta:
        verbose_name = '服务节点'
        verbose_name_plural = '服务节点'
        ordering = ['-started_at']
        indexes = [
            models.Index(fields=['mesh', 'node_type']),
            models.Index(fields=['host', 'port']),
            models.Index(fields=['status', 'last_heartbeat']),
        ]


class ServicePolicy(models.Model):
    """服务策略"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    mesh = models.ForeignKey(ServiceMesh, on_delete=models.CASCADE, related_name='policies')
    
    # 策略信息
    name = models.CharField(max_length=100, verbose_name='策略名称')
    policy_type = models.CharField(max_length=50, verbose_name='策略类型', choices=[
        ('traffic_management', '流量管理'),
        ('security', '安全策略'),
        ('observability', '可观测性'),
        ('resilience', '弹性策略'),
        ('routing', '路由策略'),
        ('load_balancing', '负载均衡'),
    ])
    
    # 策略配置
    config = models.JSONField(default=dict, verbose_name='策略配置')
    rules = models.JSONField(default=list, verbose_name='策略规则')
    
    # 适用范围
    source_services = models.JSONField(default=list, verbose_name='源服务')
    target_services = models.JSONField(default=list, verbose_name='目标服务')
    
    # 策略状态
    is_active = models.BooleanField(default=True, verbose_name='是否启用')
    priority = models.IntegerField(default=0, verbose_name='优先级')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '服务策略'
        verbose_name_plural = '服务策略'
        ordering = ['-priority', '-created_at']
        indexes = [
            models.Index(fields=['mesh', 'policy_type']),
            models.Index(fields=['is_active', 'priority']),
        ]


class ServiceTraffic(models.Model):
    """服务流量"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    mesh = models.ForeignKey(ServiceMesh, on_delete=models.CASCADE, related_name='traffic')
    
    # 流量信息
    source_service = models.CharField(max_length=100, verbose_name='源服务')
    target_service = models.CharField(max_length=100, verbose_name='目标服务')
    protocol = models.CharField(max_length=10, verbose_name='协议', choices=[
        ('http', 'HTTP'),
        ('https', 'HTTPS'),
        ('grpc', 'gRPC'),
        ('tcp', 'TCP'),
        ('udp', 'UDP'),
    ])
    
    # 流量统计
    request_count = models.BigIntegerField(default=0, verbose_name='请求数量')
    success_count = models.BigIntegerField(default=0, verbose_name='成功数量')
    error_count = models.BigIntegerField(default=0, verbose_name='错误数量')
    
    # 性能指标
    avg_response_time = models.FloatField(default=0, verbose_name='平均响应时间(毫秒)')
    max_response_time = models.FloatField(default=0, verbose_name='最大响应时间(毫秒)')
    min_response_time = models.FloatField(default=0, verbose_name='最小响应时间(毫秒)')
    
    # 流量限制
    rate_limit = models.IntegerField(default=0, verbose_name='速率限制(请求/秒)')
    bandwidth_limit = models.IntegerField(default=0, verbose_name='带宽限制(字节/秒)')
    
    # 时间信息
    start_time = models.DateTimeField(verbose_name='开始时间')
    end_time = models.DateTimeField(verbose_name='结束时间')
    
    class Meta:
        verbose_name = '服务流量'
        verbose_name_plural = '服务流量'
        ordering = ['-start_time']
        indexes = [
            models.Index(fields=['mesh', 'source_service']),
            models.Index(fields=['target_service', 'start_time']),
            models.Index(fields=['protocol', 'start_time']),
        ]


class ServiceSecurity(models.Model):
    """服务安全"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    mesh = models.ForeignKey(ServiceMesh, on_delete=models.CASCADE, related_name='security')
    
    # 安全信息
    service_name = models.CharField(max_length=100, verbose_name='服务名称')
    security_type = models.CharField(max_length=50, verbose_name='安全类型', choices=[
        ('authentication', '认证'),
        ('authorization', '授权'),
        ('encryption', '加密'),
        ('mTLS', '双向TLS'),
        ('jwt', 'JWT令牌'),
        ('oauth', 'OAuth'),
        ('rbac', '基于角色的访问控制'),
    ])
    
    # 安全配置
    config = models.JSONField(default=dict, verbose_name='安全配置')
    certificates = models.JSONField(default=dict, verbose_name='证书配置')
    policies = models.JSONField(default=list, verbose_name='安全策略')
    
    # 安全状态
    is_enabled = models.BooleanField(default=True, verbose_name='是否启用')
    is_verified = models.BooleanField(default=False, verbose_name='是否已验证')
    
    # 时间信息
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '服务安全'
        verbose_name_plural = '服务安全'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['mesh', 'service_name']),
            models.Index(fields=['security_type', 'is_enabled']),
        ]


class ServiceObservability(models.Model):
    """服务可观测性"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    mesh = models.ForeignKey(ServiceMesh, on_delete=models.CASCADE, related_name='observability')
    
    # 可观测性信息
    service_name = models.CharField(max_length=100, verbose_name='服务名称')
    observability_type = models.CharField(max_length=50, verbose_name='可观测性类型', choices=[
        ('metrics', '指标'),
        ('logs', '日志'),
        ('traces', '链路追踪'),
        ('health_checks', '健康检查'),
        ('dashboards', '仪表板'),
        ('alerts', '告警'),
    ])
    
    # 配置信息
    config = models.JSONField(default=dict, verbose_name='可观测性配置')
    exporters = models.JSONField(default=list, verbose_name='导出器')
    collectors = models.JSONField(default=list, verbose_name='收集器')
    
    # 数据源
    data_sources = models.JSONField(default=list, verbose_name='数据源')
    retention_policy = models.JSONField(default=dict, verbose_name='保留策略')
    
    # 状态
    is_enabled = models.BooleanField(default=True, verbose_name='是否启用')
    is_healthy = models.BooleanField(default=True, verbose_name='是否健康')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '服务可观测性'
        verbose_name_plural = '服务可观测性'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['mesh', 'service_name']),
            models.Index(fields=['observability_type', 'is_enabled']),
        ]


class ServiceResilience(models.Model):
    """服务弹性"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    mesh = models.ForeignKey(ServiceMesh, on_delete=models.CASCADE, related_name='resilience')
    
    # 弹性信息
    service_name = models.CharField(max_length=100, verbose_name='服务名称')
    resilience_type = models.CharField(max_length=50, verbose_name='弹性类型', choices=[
        ('circuit_breaker', '熔断器'),
        ('retry', '重试'),
        ('timeout', '超时'),
        ('bulkhead', '舱壁'),
        ('rate_limiting', '速率限制'),
        ('load_shedding', '负载卸载'),
    ])
    
    # 弹性配置
    config = models.JSONField(default=dict, verbose_name='弹性配置')
    thresholds = models.JSONField(default=dict, verbose_name='阈值配置')
    fallback_config = models.JSONField(default=dict, verbose_name='降级配置')
    
    # 状态
    is_enabled = models.BooleanField(default=True, verbose_name='是否启用')
    is_triggered = models.BooleanField(default=False, verbose_name='是否触发')
    
    # 统计信息
    trigger_count = models.IntegerField(default=0, verbose_name='触发次数')
    last_triggered = models.DateTimeField(null=True, blank=True, verbose_name='最后触发时间')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '服务弹性'
        verbose_name_plural = '服务弹性'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['mesh', 'service_name']),
            models.Index(fields=['resilience_type', 'is_enabled']),
        ]


class ServiceMeshEvent(models.Model):
    """服务网格事件"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    mesh = models.ForeignKey(ServiceMesh, on_delete=models.CASCADE, related_name='events')
    
    # 事件信息
    event_type = models.CharField(max_length=50, verbose_name='事件类型', choices=[
        ('service_discovered', '服务发现'),
        ('service_updated', '服务更新'),
        ('service_removed', '服务移除'),
        ('policy_applied', '策略应用'),
        ('policy_removed', '策略移除'),
        ('traffic_routed', '流量路由'),
        ('security_violation', '安全违规'),
        ('resilience_triggered', '弹性触发'),
        ('node_joined', '节点加入'),
        ('node_left', '节点离开'),
    ])
    
    # 事件内容
    title = models.CharField(max_length=200, verbose_name='事件标题')
    message = models.TextField(verbose_name='事件消息')
    details = models.JSONField(default=dict, verbose_name='事件详情')
    
    # 事件级别
    level = models.CharField(max_length=20, verbose_name='事件级别', choices=[
        ('info', '信息'),
        ('warning', '警告'),
        ('error', '错误'),
        ('critical', '严重'),
    ], default='info')
    
    # 时间戳
    timestamp = models.DateTimeField(auto_now_add=True, verbose_name='时间戳')
    
    class Meta:
        verbose_name = '服务网格事件'
        verbose_name_plural = '服务网格事件'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['mesh', 'event_type']),
            models.Index(fields=['level', 'timestamp']),
        ]
