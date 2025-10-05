"""
多租户系统模型
"""
from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone
import uuid
import json

User = get_user_model()


class Tenant(models.Model):
    """租户"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200, verbose_name='租户名称')
    slug = models.SlugField(unique=True, verbose_name='租户标识')
    description = models.TextField(verbose_name='租户描述')
    
    # 租户信息
    domain = models.CharField(max_length=255, verbose_name='域名')
    subdomain = models.CharField(max_length=100, verbose_name='子域名')
    logo = models.ImageField(upload_to='tenant_logos/', null=True, blank=True, verbose_name='Logo')
    
    # 联系信息
    contact_email = models.EmailField(verbose_name='联系邮箱')
    contact_phone = models.CharField(max_length=20, verbose_name='联系电话')
    address = models.TextField(verbose_name='地址')
    
    # 配置信息
    settings = models.JSONField(default=dict, verbose_name='租户设置')
    theme_config = models.JSONField(default=dict, verbose_name='主题配置')
    feature_flags = models.JSONField(default=dict, verbose_name='功能开关')
    
    # 订阅信息
    plan = models.CharField(max_length=50, verbose_name='订阅计划', choices=[
        ('free', '免费版'),
        ('basic', '基础版'),
        ('professional', '专业版'),
        ('enterprise', '企业版'),
    ], default='free')
    
    # 限制配置
    max_users = models.IntegerField(default=10, verbose_name='最大用户数')
    max_storage = models.BigIntegerField(default=1024*1024*1024, verbose_name='最大存储空间(字节)')
    max_api_calls = models.IntegerField(default=1000, verbose_name='最大API调用数')
    
    # 状态
    is_active = models.BooleanField(default=True, verbose_name='是否启用')
    is_suspended = models.BooleanField(default=False, verbose_name='是否暂停')
    is_trial = models.BooleanField(default=True, verbose_name='是否试用')
    
    # 时间信息
    trial_start = models.DateTimeField(auto_now_add=True, verbose_name='试用开始时间')
    trial_end = models.DateTimeField(null=True, blank=True, verbose_name='试用结束时间')
    subscription_start = models.DateTimeField(null=True, blank=True, verbose_name='订阅开始时间')
    subscription_end = models.DateTimeField(null=True, blank=True, verbose_name='订阅结束时间')
    
    # 创建者
    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name='owned_tenants')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '租户'
        verbose_name_plural = '租户'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['slug']),
            models.Index(fields=['domain']),
            models.Index(fields=['is_active', 'is_suspended']),
        ]


class TenantUser(models.Model):
    """租户用户"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name='tenant_users')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='tenant_memberships')
    
    # 角色权限
    role = models.CharField(max_length=50, verbose_name='角色', choices=[
        ('owner', '所有者'),
        ('admin', '管理员'),
        ('manager', '经理'),
        ('user', '普通用户'),
        ('viewer', '访客'),
    ], default='user')
    
    permissions = models.JSONField(default=list, verbose_name='权限列表')
    
    # 状态
    is_active = models.BooleanField(default=True, verbose_name='是否启用')
    is_invited = models.BooleanField(default=False, verbose_name='是否邀请中')
    
    # 时间信息
    joined_at = models.DateTimeField(auto_now_add=True, verbose_name='加入时间')
    last_active = models.DateTimeField(null=True, blank=True, verbose_name='最后活跃时间')
    
    class Meta:
        verbose_name = '租户用户'
        verbose_name_plural = '租户用户'
        unique_together = ['tenant', 'user']
        indexes = [
            models.Index(fields=['tenant', 'role']),
            models.Index(fields=['user', 'is_active']),
        ]


class TenantInvitation(models.Model):
    """租户邀请"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name='invitations')
    invited_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sent_invitations')
    
    # 邀请信息
    email = models.EmailField(verbose_name='邀请邮箱')
    role = models.CharField(max_length=50, verbose_name='邀请角色', choices=[
        ('admin', '管理员'),
        ('manager', '经理'),
        ('user', '普通用户'),
        ('viewer', '访客'),
    ])
    
    # 邀请状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('pending', '待接受'),
        ('accepted', '已接受'),
        ('declined', '已拒绝'),
        ('expired', '已过期'),
    ], default='pending')
    
    # 邀请内容
    message = models.TextField(null=True, blank=True, verbose_name='邀请消息')
    permissions = models.JSONField(default=list, verbose_name='权限列表')
    
    # 时间信息
    sent_at = models.DateTimeField(auto_now_add=True, verbose_name='发送时间')
    expires_at = models.DateTimeField(verbose_name='过期时间')
    responded_at = models.DateTimeField(null=True, blank=True, verbose_name='响应时间')
    
    class Meta:
        verbose_name = '租户邀请'
        verbose_name_plural = '租户邀请'
        ordering = ['-sent_at']
        indexes = [
            models.Index(fields=['email', 'status']),
            models.Index(fields=['tenant', 'status']),
        ]


class TenantResource(models.Model):
    """租户资源"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name='resources')
    
    # 资源信息
    resource_type = models.CharField(max_length=50, verbose_name='资源类型', choices=[
        ('database', '数据库'),
        ('storage', '存储'),
        ('api', 'API'),
        ('service', '服务'),
        ('file', '文件'),
    ])
    
    name = models.CharField(max_length=200, verbose_name='资源名称')
    description = models.TextField(verbose_name='资源描述')
    
    # 资源配置
    config = models.JSONField(default=dict, verbose_name='资源配置')
    limits = models.JSONField(default=dict, verbose_name='资源限制')
    
    # 使用情况
    usage = models.JSONField(default=dict, verbose_name='使用情况')
    quota = models.JSONField(default=dict, verbose_name='配额信息')
    
    # 状态
    is_active = models.BooleanField(default=True, verbose_name='是否启用')
    is_shared = models.BooleanField(default=False, verbose_name='是否共享')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '租户资源'
        verbose_name_plural = '租户资源'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['tenant', 'resource_type']),
            models.Index(fields=['is_active', 'is_shared']),
        ]


class TenantBilling(models.Model):
    """租户计费"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name='billing_records')
    
    # 计费信息
    billing_period = models.CharField(max_length=20, verbose_name='计费周期', choices=[
        ('monthly', '月度'),
        ('quarterly', '季度'),
        ('yearly', '年度'),
    ])
    
    amount = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='金额')
    currency = models.CharField(max_length=3, default='USD', verbose_name='货币')
    
    # 计费详情
    base_amount = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='基础费用')
    usage_amount = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='使用费用')
    tax_amount = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='税费')
    discount_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name='折扣金额')
    
    # 状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('pending', '待支付'),
        ('paid', '已支付'),
        ('failed', '支付失败'),
        ('refunded', '已退款'),
    ], default='pending')
    
    # 时间信息
    period_start = models.DateTimeField(verbose_name='周期开始')
    period_end = models.DateTimeField(verbose_name='周期结束')
    due_date = models.DateTimeField(verbose_name='到期日期')
    paid_at = models.DateTimeField(null=True, blank=True, verbose_name='支付时间')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '租户计费'
        verbose_name_plural = '租户计费'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['tenant', 'status']),
            models.Index(fields=['billing_period', 'due_date']),
        ]


class TenantActivity(models.Model):
    """租户活动"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name='activities')
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='tenant_activities')
    
    # 活动信息
    activity_type = models.CharField(max_length=50, verbose_name='活动类型', choices=[
        ('user_login', '用户登录'),
        ('user_logout', '用户登出'),
        ('data_created', '数据创建'),
        ('data_updated', '数据更新'),
        ('data_deleted', '数据删除'),
        ('api_call', 'API调用'),
        ('file_upload', '文件上传'),
        ('file_download', '文件下载'),
        ('system_config', '系统配置'),
        ('user_management', '用户管理'),
    ])
    
    description = models.TextField(verbose_name='活动描述')
    details = models.JSONField(default=dict, verbose_name='活动详情')
    
    # 请求信息
    ip_address = models.GenericIPAddressField(verbose_name='IP地址')
    user_agent = models.TextField(verbose_name='用户代理')
    request_path = models.CharField(max_length=500, verbose_name='请求路径')
    
    # 时间戳
    timestamp = models.DateTimeField(auto_now_add=True, verbose_name='时间戳')
    
    class Meta:
        verbose_name = '租户活动'
        verbose_name_plural = '租户活动'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['tenant', 'activity_type']),
            models.Index(fields=['user', 'timestamp']),
            models.Index(fields=['timestamp']),
        ]


class TenantSetting(models.Model):
    """租户设置"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name='settings')
    
    # 设置信息
    key = models.CharField(max_length=100, verbose_name='设置键')
    value = models.TextField(verbose_name='设置值')
    value_type = models.CharField(max_length=20, verbose_name='值类型', choices=[
        ('string', '字符串'),
        ('integer', '整数'),
        ('boolean', '布尔值'),
        ('json', 'JSON'),
    ], default='string')
    
    # 设置分类
    category = models.CharField(max_length=50, verbose_name='设置分类', choices=[
        ('general', '常规'),
        ('security', '安全'),
        ('billing', '计费'),
        ('integration', '集成'),
        ('notification', '通知'),
        ('appearance', '外观'),
    ])
    
    # 设置描述
    description = models.TextField(verbose_name='设置描述')
    is_public = models.BooleanField(default=False, verbose_name='是否公开')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '租户设置'
        verbose_name_plural = '租户设置'
        unique_together = ['tenant', 'key']
        indexes = [
            models.Index(fields=['tenant', 'category']),
            models.Index(fields=['key', 'is_public']),
        ]
