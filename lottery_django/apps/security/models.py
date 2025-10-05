"""
安全模型
"""
from django.db import models
from django.conf import settings
from django.utils import timezone
import uuid
import hashlib


class SecurityEvent(models.Model):
    """安全事件模型"""
    
    EVENT_TYPES = [
        ('login_success', '登录成功'),
        ('login_failed', '登录失败'),
        ('logout', '登出'),
        ('password_change', '密码修改'),
        ('permission_denied', '权限拒绝'),
        ('suspicious_activity', '可疑活动'),
        ('data_access', '数据访问'),
        ('data_modification', '数据修改'),
        ('system_error', '系统错误'),
        ('security_violation', '安全违规'),
    ]
    
    SEVERITY_LEVELS = [
        ('low', '低'),
        ('medium', '中'),
        ('high', '高'),
        ('critical', '严重'),
    ]
    
    event_type = models.CharField(max_length=50, choices=EVENT_TYPES, verbose_name='事件类型')
    severity = models.CharField(max_length=20, choices=SEVERITY_LEVELS, verbose_name='严重程度')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, verbose_name='用户')
    ip_address = models.GenericIPAddressField(verbose_name='IP地址')
    user_agent = models.TextField(blank=True, verbose_name='用户代理')
    request_path = models.CharField(max_length=500, verbose_name='请求路径')
    request_method = models.CharField(max_length=10, verbose_name='请求方法')
    request_data = models.JSONField(null=True, blank=True, verbose_name='请求数据')
    response_status = models.IntegerField(null=True, blank=True, verbose_name='响应状态')
    error_message = models.TextField(blank=True, verbose_name='错误信息')
    additional_info = models.JSONField(null=True, blank=True, verbose_name='附加信息')
    timestamp = models.DateTimeField(auto_now_add=True, verbose_name='时间戳')
    session_id = models.CharField(max_length=100, blank=True, verbose_name='会话ID')
    
    class Meta:
        db_table = 'security_events'
        verbose_name = '安全事件'
        verbose_name_plural = '安全事件'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['event_type', 'timestamp']),
            models.Index(fields=['user', 'timestamp']),
            models.Index(fields=['ip_address', 'timestamp']),
            models.Index(fields=['severity', 'timestamp']),
        ]
    
    def __str__(self):
        return f"{self.event_type} - {self.user or 'Anonymous'} - {self.timestamp}"


class SecurityAuditLog(models.Model):
    """安全审计日志"""
    
    ACTION_TYPES = [
        ('create', '创建'),
        ('read', '读取'),
        ('update', '更新'),
        ('delete', '删除'),
        ('export', '导出'),
        ('import', '导入'),
        ('login', '登录'),
        ('logout', '登出'),
        ('permission_change', '权限变更'),
        ('role_change', '角色变更'),
    ]
    
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, verbose_name='用户')
    action = models.CharField(max_length=50, choices=ACTION_TYPES, verbose_name='操作类型')
    resource_type = models.CharField(max_length=100, verbose_name='资源类型')
    resource_id = models.CharField(max_length=100, blank=True, verbose_name='资源ID')
    old_values = models.JSONField(null=True, blank=True, verbose_name='旧值')
    new_values = models.JSONField(null=True, blank=True, verbose_name='新值')
    ip_address = models.GenericIPAddressField(verbose_name='IP地址')
    user_agent = models.TextField(blank=True, verbose_name='用户代理')
    timestamp = models.DateTimeField(auto_now_add=True, verbose_name='时间戳')
    session_id = models.CharField(max_length=100, blank=True, verbose_name='会话ID')
    additional_info = models.JSONField(null=True, blank=True, verbose_name='附加信息')
    
    class Meta:
        db_table = 'security_audit_logs'
        verbose_name = '安全审计日志'
        verbose_name_plural = '安全审计日志'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['user', 'timestamp']),
            models.Index(fields=['action', 'timestamp']),
            models.Index(fields=['resource_type', 'timestamp']),
            models.Index(fields=['ip_address', 'timestamp']),
        ]
    
    def __str__(self):
        return f"{self.action} {self.resource_type} - {self.user or 'Anonymous'} - {self.timestamp}"


class SecurityViolation(models.Model):
    """安全违规记录"""
    
    VIOLATION_TYPES = [
        ('unauthorized_access', '未授权访问'),
        ('privilege_escalation', '权限提升'),
        ('data_breach', '数据泄露'),
        ('sql_injection', 'SQL注入'),
        ('xss_attack', 'XSS攻击'),
        ('csrf_attack', 'CSRF攻击'),
        ('brute_force', '暴力破解'),
        ('rate_limit_exceeded', '频率限制超限'),
        ('suspicious_pattern', '可疑模式'),
        ('malicious_file', '恶意文件'),
    ]
    
    SEVERITY_LEVELS = [
        ('low', '低'),
        ('medium', '中'),
        ('high', '高'),
        ('critical', '严重'),
    ]
    
    violation_type = models.CharField(max_length=50, choices=VIOLATION_TYPES, verbose_name='违规类型')
    severity = models.CharField(max_length=20, choices=SEVERITY_LEVELS, verbose_name='严重程度')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, verbose_name='用户')
    ip_address = models.GenericIPAddressField(verbose_name='IP地址')
    user_agent = models.TextField(blank=True, verbose_name='用户代理')
    request_path = models.CharField(max_length=500, verbose_name='请求路径')
    request_method = models.CharField(max_length=10, verbose_name='请求方法')
    violation_data = models.JSONField(null=True, blank=True, verbose_name='违规数据')
    description = models.TextField(verbose_name='描述')
    is_blocked = models.BooleanField(default=False, verbose_name='是否已阻止')
    block_duration = models.IntegerField(default=3600, verbose_name='阻止时长(秒)')
    timestamp = models.DateTimeField(auto_now_add=True, verbose_name='时间戳')
    resolved_at = models.DateTimeField(null=True, blank=True, verbose_name='解决时间')
    resolved_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, 
                                   related_name='resolved_violations', verbose_name='解决人')
    
    class Meta:
        db_table = 'security_violations'
        verbose_name = '安全违规'
        verbose_name_plural = '安全违规'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['violation_type', 'timestamp']),
            models.Index(fields=['severity', 'timestamp']),
            models.Index(fields=['ip_address', 'timestamp']),
            models.Index(fields=['is_blocked', 'timestamp']),
        ]
    
    def __str__(self):
        return f"{self.violation_type} - {self.ip_address} - {self.timestamp}"


class UserLoginDevice(models.Model):
    """用户登录设备模型"""
    
    DEVICE_TYPES = [
        ('mobile', '手机'),
        ('tablet', '平板'),
        ('desktop', '桌面'),
        ('laptop', '笔记本'),
        ('tv', '电视'),
        ('watch', '手表'),
        ('other', '其他'),
    ]
    
    STATUS_CHOICES = [
        ('active', '活跃'),
        ('inactive', '非活跃'),
        ('blocked', '已阻止'),
        ('suspicious', '可疑'),
    ]
    
    TRUST_LEVELS = [
        ('trusted', '信任'),
        ('unknown', '未知'),
        ('suspicious', '可疑'),
        ('blocked', '已阻止'),
    ]
    
    # 基本信息
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='login_devices', verbose_name='用户')
    
    # 设备指纹
    device_fingerprint = models.CharField(max_length=64, unique=True, verbose_name='设备指纹')
    device_hash = models.CharField(max_length=64, verbose_name='设备哈希')
    
    # 设备信息
    device_name = models.CharField(max_length=200, verbose_name='设备名称')
    device_type = models.CharField(max_length=20, choices=DEVICE_TYPES, verbose_name='设备类型')
    device_model = models.CharField(max_length=200, blank=True, verbose_name='设备型号')
    device_os = models.CharField(max_length=100, blank=True, verbose_name='操作系统')
    device_browser = models.CharField(max_length=100, blank=True, verbose_name='浏览器')
    device_version = models.CharField(max_length=100, blank=True, verbose_name='设备版本')
    
    # 设备特征
    screen_resolution = models.CharField(max_length=50, blank=True, verbose_name='屏幕分辨率')
    timezone = models.CharField(max_length=50, blank=True, verbose_name='时区')
    language = models.CharField(max_length=10, blank=True, verbose_name='语言')
    user_agent = models.TextField(verbose_name='用户代理')
    
    # 网络信息
    ip_address = models.GenericIPAddressField(verbose_name='IP地址')
    country = models.CharField(max_length=100, blank=True, verbose_name='国家')
    region = models.CharField(max_length=100, blank=True, verbose_name='地区')
    city = models.CharField(max_length=100, blank=True, verbose_name='城市')
    
    # 状态管理
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active', verbose_name='状态')
    trust_level = models.CharField(max_length=20, choices=TRUST_LEVELS, default='unknown', verbose_name='信任级别')
    is_trusted = models.BooleanField(default=False, verbose_name='是否信任')
    is_primary = models.BooleanField(default=False, verbose_name='是否主设备')
    
    # 安全信息
    last_login = models.DateTimeField(null=True, blank=True, verbose_name='最后登录时间')
    login_count = models.PositiveIntegerField(default=0, verbose_name='登录次数')
    failed_attempts = models.PositiveIntegerField(default=0, verbose_name='失败次数')
    last_failed_attempt = models.DateTimeField(null=True, blank=True, verbose_name='最后失败时间')
    
    # 设备配置
    device_config = models.JSONField(default=dict, verbose_name='设备配置')
    security_settings = models.JSONField(default=dict, verbose_name='安全设置')
    
    # 时间信息
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    last_seen = models.DateTimeField(null=True, blank=True, verbose_name='最后活跃时间')
    
    class Meta:
        db_table = 'user_login_devices'
        verbose_name = '用户登录设备'
        verbose_name_plural = '用户登录设备'
        ordering = ['-last_login']
        indexes = [
            models.Index(fields=['user', 'status']),
            models.Index(fields=['device_fingerprint']),
            models.Index(fields=['device_type', 'status']),
            models.Index(fields=['trust_level', 'is_trusted']),
            models.Index(fields=['last_login']),
            models.Index(fields=['created_at']),
        ]
        unique_together = ['user', 'device_fingerprint']
    
    def __str__(self):
        return f"{self.user.username} - {self.device_name} ({self.device_type})"
    
    def generate_device_fingerprint(self, user_agent, screen_resolution, timezone, language):
        """生成设备指纹"""
        fingerprint_data = f"{user_agent}|{screen_resolution}|{timezone}|{language}"
        return hashlib.sha256(fingerprint_data.encode()).hexdigest()
    
    def update_last_login(self):
        """更新最后登录时间"""
        self.last_login = timezone.now()
        self.last_seen = timezone.now()
        self.login_count += 1
        self.save(update_fields=['last_login', 'last_seen', 'login_count'])
    
    def increment_failed_attempts(self):
        """增加失败次数"""
        self.failed_attempts += 1
        self.last_failed_attempt = timezone.now()
        self.save(update_fields=['failed_attempts', 'last_failed_attempt'])
    
    def reset_failed_attempts(self):
        """重置失败次数"""
        self.failed_attempts = 0
        self.last_failed_attempt = None
        self.save(update_fields=['failed_attempts', 'last_failed_attempt'])
    
    def is_device_trusted(self):
        """检查设备是否被信任"""
        return self.is_trusted and self.status == 'active'
    
    def can_login(self):
        """检查设备是否可以登录"""
        return self.status == 'active' and self.trust_level != 'blocked'
    
    def get_device_info(self):
        """获取设备信息"""
        return {
            'device_name': self.device_name,
            'device_type': self.device_type,
            'device_os': self.device_os,
            'device_browser': self.device_browser,
            'screen_resolution': self.screen_resolution,
            'last_login': self.last_login,
            'login_count': self.login_count,
            'is_trusted': self.is_trusted,
            'trust_level': self.trust_level,
        }