"""
监控模块数据模型
"""
from django.db import models
from django.conf import settings


class ErrorLog(models.Model):
    """错误日志模型"""
    
    ERROR_TYPES = [
        ('exception', '异常'),
        ('validation_error', '验证错误'),
        ('permission_error', '权限错误'),
        ('database_error', '数据库错误'),
        ('network_error', '网络错误'),
        ('timeout_error', '超时错误'),
        ('business_error', '业务错误'),
        ('system_error', '系统错误'),
    ]
    
    SEVERITY_LEVELS = [
        ('low', '低'),
        ('medium', '中'),
        ('high', '高'),
        ('critical', '严重'),
    ]
    
    error_type = models.CharField(max_length=50, choices=ERROR_TYPES, verbose_name='错误类型')
    severity = models.CharField(max_length=20, choices=SEVERITY_LEVELS, verbose_name='严重程度')
    error_message = models.TextField(verbose_name='错误信息')
    error_traceback = models.TextField(blank=True, verbose_name='错误堆栈')
    request_path = models.CharField(max_length=500, blank=True, verbose_name='请求路径')
    request_method = models.CharField(max_length=10, blank=True, verbose_name='请求方法')
    user_id = models.IntegerField(null=True, blank=True, verbose_name='用户ID')
    ip_address = models.GenericIPAddressField(null=True, blank=True, verbose_name='IP地址')
    user_agent = models.TextField(blank=True, verbose_name='用户代理')
    request_data = models.JSONField(null=True, blank=True, verbose_name='请求数据')
    response_status = models.IntegerField(null=True, blank=True, verbose_name='响应状态')
    additional_info = models.JSONField(null=True, blank=True, verbose_name='附加信息')
    timestamp = models.DateTimeField(auto_now_add=True, verbose_name='时间戳')
    resolved = models.BooleanField(default=False, verbose_name='是否已解决')
    resolved_at = models.DateTimeField(null=True, blank=True, verbose_name='解决时间')
    resolved_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, 
                                   null=True, blank=True, verbose_name='解决人')
    
    class Meta:
        db_table = 'error_logs'
        verbose_name = '错误日志'
        verbose_name_plural = '错误日志'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['error_type', 'timestamp']),
            models.Index(fields=['severity', 'timestamp']),
            models.Index(fields=['user_id', 'timestamp']),
            models.Index(fields=['ip_address', 'timestamp']),
            models.Index(fields=['resolved', 'timestamp']),
        ]
    
    def __str__(self):
        return f"{self.error_type} - {self.error_message[:50]} - {self.timestamp}"


class LogEntry(models.Model):
    """日志条目模型"""
    
    LOG_LEVELS = [
        ('DEBUG', '调试'),
        ('INFO', '信息'),
        ('WARNING', '警告'),
        ('ERROR', '错误'),
        ('CRITICAL', '严重'),
    ]
    
    LOG_CATEGORIES = [
        ('system', '系统'),
        ('application', '应用'),
        ('database', '数据库'),
        ('cache', '缓存'),
        ('api', 'API'),
        ('security', '安全'),
        ('performance', '性能'),
        ('business', '业务'),
    ]
    
    level = models.CharField(max_length=20, choices=LOG_LEVELS, verbose_name='日志级别')
    category = models.CharField(max_length=20, choices=LOG_CATEGORIES, verbose_name='日志分类')
    message = models.TextField(verbose_name='日志消息')
    module = models.CharField(max_length=100, blank=True, verbose_name='模块')
    function = models.CharField(max_length=100, blank=True, verbose_name='函数')
    line_number = models.IntegerField(null=True, blank=True, verbose_name='行号')
    user_id = models.IntegerField(null=True, blank=True, verbose_name='用户ID')
    ip_address = models.GenericIPAddressField(null=True, blank=True, verbose_name='IP地址')
    request_path = models.CharField(max_length=500, blank=True, verbose_name='请求路径')
    request_method = models.CharField(max_length=10, blank=True, verbose_name='请求方法')
    extra_data = models.JSONField(null=True, blank=True, verbose_name='额外数据')
    timestamp = models.DateTimeField(auto_now_add=True, verbose_name='时间戳')
    
    class Meta:
        db_table = 'log_entries'
        verbose_name = '日志条目'
        verbose_name_plural = '日志条目'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['level', 'timestamp']),
            models.Index(fields=['category', 'timestamp']),
            models.Index(fields=['user_id', 'timestamp']),
            models.Index(fields=['ip_address', 'timestamp']),
            models.Index(fields=['module', 'timestamp']),
        ]
    
    def __str__(self):
        return f"{self.level} - {self.category} - {self.message[:50]} - {self.timestamp}"