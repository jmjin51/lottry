"""
API网关模型
"""
from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone
import uuid
import json

User = get_user_model()


class APIGateway(models.Model):
    """API网关"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100, verbose_name='网关名称')
    description = models.TextField(verbose_name='网关描述')
    
    # 网关配置
    host = models.CharField(max_length=255, verbose_name='主机地址')
    port = models.IntegerField(verbose_name='端口')
    protocol = models.CharField(max_length=10, verbose_name='协议', choices=[
        ('http', 'HTTP'),
        ('https', 'HTTPS'),
        ('ws', 'WebSocket'),
        ('wss', 'Secure WebSocket'),
    ], default='http')
    
    # 网关状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('active', '活跃'),
        ('inactive', '非活跃'),
        ('maintenance', '维护中'),
        ('error', '错误'),
    ], default='active')
    
    # 配置信息
    config = models.JSONField(default=dict, verbose_name='网关配置')
    ssl_config = models.JSONField(default=dict, verbose_name='SSL配置')
    
    # 性能配置
    max_connections = models.IntegerField(default=1000, verbose_name='最大连接数')
    timeout = models.IntegerField(default=30, verbose_name='超时时间(秒)')
    rate_limit = models.IntegerField(default=100, verbose_name='速率限制(请求/秒)')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = 'API网关'
        verbose_name_plural = 'API网关'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status']),
            models.Index(fields=['host', 'port']),
        ]


class APIRoute(models.Model):
    """API路由"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    gateway = models.ForeignKey(APIGateway, on_delete=models.CASCADE, related_name='routes')
    
    # 路由信息
    name = models.CharField(max_length=100, verbose_name='路由名称')
    path = models.CharField(max_length=255, verbose_name='路径')
    method = models.CharField(max_length=10, verbose_name='HTTP方法', choices=[
        ('GET', 'GET'),
        ('POST', 'POST'),
        ('PUT', 'PUT'),
        ('DELETE', 'DELETE'),
        ('PATCH', 'PATCH'),
        ('HEAD', 'HEAD'),
        ('OPTIONS', 'OPTIONS'),
        ('ALL', 'ALL'),
    ])
    
    # 目标服务
    target_service = models.CharField(max_length=100, verbose_name='目标服务')
    target_url = models.URLField(verbose_name='目标URL')
    
    # 路由配置
    config = models.JSONField(default=dict, verbose_name='路由配置')
    middleware = models.JSONField(default=list, verbose_name='中间件')
    
    # 路由规则
    priority = models.IntegerField(default=0, verbose_name='优先级')
    is_active = models.BooleanField(default=True, verbose_name='是否启用')
    
    # 性能配置
    timeout = models.IntegerField(default=30, verbose_name='超时时间(秒)')
    retry_count = models.IntegerField(default=3, verbose_name='重试次数')
    rate_limit = models.IntegerField(default=100, verbose_name='速率限制(请求/秒)')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = 'API路由'
        verbose_name_plural = 'API路由'
        ordering = ['-priority', '-created_at']
        indexes = [
            models.Index(fields=['gateway', 'path']),
            models.Index(fields=['method', 'is_active']),
            models.Index(fields=['target_service']),
        ]


class APIMiddleware(models.Model):
    """API中间件"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100, verbose_name='中间件名称')
    description = models.TextField(verbose_name='中间件描述')
    
    # 中间件类型
    middleware_type = models.CharField(max_length=50, verbose_name='中间件类型', choices=[
        ('authentication', '认证'),
        ('authorization', '授权'),
        ('rate_limiting', '速率限制'),
        ('logging', '日志记录'),
        ('monitoring', '监控'),
        ('caching', '缓存'),
        ('transformation', '数据转换'),
        ('validation', '数据验证'),
        ('security', '安全'),
        ('compression', '压缩'),
    ])
    
    # 中间件配置
    config = models.JSONField(default=dict, verbose_name='中间件配置')
    code = models.TextField(verbose_name='中间件代码')
    
    # 状态
    is_active = models.BooleanField(default=True, verbose_name='是否启用')
    is_global = models.BooleanField(default=False, verbose_name='是否全局')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = 'API中间件'
        verbose_name_plural = 'API中间件'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['middleware_type', 'is_active']),
            models.Index(fields=['is_global']),
        ]


class APIKey(models.Model):
    """API密钥"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100, verbose_name='密钥名称')
    key = models.CharField(max_length=100, unique=True, verbose_name='密钥值')
    secret = models.CharField(max_length=100, verbose_name='密钥密码')
    
    # 密钥信息
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='api_keys')
    permissions = models.JSONField(default=list, verbose_name='权限列表')
    
    # 使用限制
    rate_limit = models.IntegerField(default=1000, verbose_name='速率限制(请求/小时)')
    daily_limit = models.IntegerField(default=10000, verbose_name='每日限制')
    monthly_limit = models.IntegerField(default=300000, verbose_name='每月限制')
    
    # 时间限制
    expires_at = models.DateTimeField(null=True, blank=True, verbose_name='过期时间')
    last_used = models.DateTimeField(null=True, blank=True, verbose_name='最后使用时间')
    
    # 状态
    is_active = models.BooleanField(default=True, verbose_name='是否启用')
    is_revoked = models.BooleanField(default=False, verbose_name='是否撤销')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = 'API密钥'
        verbose_name_plural = 'API密钥'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['key', 'is_active']),
            models.Index(fields=['user', 'is_active']),
            models.Index(fields=['expires_at']),
        ]


class APIRequest(models.Model):
    """API请求"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    gateway = models.ForeignKey(APIGateway, on_delete=models.CASCADE, related_name='requests')
    route = models.ForeignKey(APIRoute, on_delete=models.CASCADE, related_name='requests')
    
    # 请求信息
    request_id = models.CharField(max_length=100, unique=True, verbose_name='请求ID')
    method = models.CharField(max_length=10, verbose_name='HTTP方法')
    path = models.CharField(max_length=500, verbose_name='请求路径')
    query_params = models.JSONField(default=dict, verbose_name='查询参数')
    headers = models.JSONField(default=dict, verbose_name='请求头')
    body = models.TextField(null=True, blank=True, verbose_name='请求体')
    
    # 客户端信息
    client_ip = models.GenericIPAddressField(verbose_name='客户端IP')
    user_agent = models.TextField(verbose_name='用户代理')
    api_key = models.ForeignKey(APIKey, on_delete=models.SET_NULL, null=True, blank=True, verbose_name='API密钥')
    
    # 响应信息
    status_code = models.IntegerField(verbose_name='状态码')
    response_headers = models.JSONField(default=dict, verbose_name='响应头')
    response_body = models.TextField(null=True, blank=True, verbose_name='响应体')
    
    # 性能信息
    response_time = models.FloatField(verbose_name='响应时间(毫秒)')
    request_size = models.IntegerField(verbose_name='请求大小(字节)')
    response_size = models.IntegerField(verbose_name='响应大小(字节)')
    
    # 时间戳
    timestamp = models.DateTimeField(auto_now_add=True, verbose_name='时间戳')
    
    class Meta:
        verbose_name = 'API请求'
        verbose_name_plural = 'API请求'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['gateway', 'timestamp']),
            models.Index(fields=['route', 'status_code']),
            models.Index(fields=['client_ip', 'timestamp']),
            models.Index(fields=['api_key', 'timestamp']),
        ]


class APIRateLimit(models.Model):
    """API速率限制"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    gateway = models.ForeignKey(APIGateway, on_delete=models.CASCADE, related_name='rate_limits')
    route = models.ForeignKey(APIRoute, on_delete=models.CASCADE, related_name='rate_limits', null=True, blank=True)
    
    # 限制配置
    name = models.CharField(max_length=100, verbose_name='限制名称')
    limit_type = models.CharField(max_length=20, verbose_name='限制类型', choices=[
        ('ip', 'IP地址'),
        ('user', '用户'),
        ('api_key', 'API密钥'),
        ('global', '全局'),
    ])
    
    # 限制规则
    limit_value = models.IntegerField(verbose_name='限制值')
    time_window = models.IntegerField(verbose_name='时间窗口(秒)')
    burst_limit = models.IntegerField(default=0, verbose_name='突发限制')
    
    # 限制条件
    conditions = models.JSONField(default=dict, verbose_name='限制条件')
    
    # 状态
    is_active = models.BooleanField(default=True, verbose_name='是否启用')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = 'API速率限制'
        verbose_name_plural = 'API速率限制'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['gateway', 'limit_type']),
            models.Index(fields=['route', 'is_active']),
        ]


class APIMonitoring(models.Model):
    """API监控"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    gateway = models.ForeignKey(APIGateway, on_delete=models.CASCADE, related_name='monitoring')
    
    # 监控指标
    metric_name = models.CharField(max_length=100, verbose_name='指标名称')
    metric_value = models.FloatField(verbose_name='指标值')
    metric_unit = models.CharField(max_length=20, verbose_name='单位')
    
    # 指标类型
    metric_type = models.CharField(max_length=50, verbose_name='指标类型', choices=[
        ('request_count', '请求数量'),
        ('response_time', '响应时间'),
        ('error_rate', '错误率'),
        ('throughput', '吞吐量'),
        ('active_connections', '活跃连接数'),
        ('cpu_usage', 'CPU使用率'),
        ('memory_usage', '内存使用率'),
    ])
    
    # 标签
    tags = models.JSONField(default=dict, verbose_name='标签')
    
    # 时间戳
    timestamp = models.DateTimeField(auto_now_add=True, verbose_name='时间戳')
    
    class Meta:
        verbose_name = 'API监控'
        verbose_name_plural = 'API监控'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['gateway', 'metric_name']),
            models.Index(fields=['metric_type', 'timestamp']),
        ]


class APILog(models.Model):
    """API日志"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    gateway = models.ForeignKey(APIGateway, on_delete=models.CASCADE, related_name='logs')
    request = models.ForeignKey(APIRequest, on_delete=models.CASCADE, related_name='logs')
    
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
    
    # 时间戳
    timestamp = models.DateTimeField(auto_now_add=True, verbose_name='时间戳')
    
    class Meta:
        verbose_name = 'API日志'
        verbose_name_plural = 'API日志'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['gateway', 'level']),
            models.Index(fields=['request', 'timestamp']),
        ]
