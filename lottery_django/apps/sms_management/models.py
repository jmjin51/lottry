"""
短信管理模型
"""
from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone
import uuid

User = get_user_model()


class SMSConfig(models.Model):
    """短信配置"""
    CONFIG_TYPES = [
        ('aliyun', '阿里云短信'),
        ('tencent', '腾讯云短信'),
        ('huawei', '华为云短信'),
        ('custom', '自定义接口'),
    ]
    
    STATUS_CHOICES = [
        ('active', '启用'),
        ('inactive', '禁用'),
        ('testing', '测试中'),
    ]
    
    config_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False, verbose_name='配置ID')
    config_name = models.CharField(max_length=100, unique=True, verbose_name='配置名称')
    config_type = models.CharField(max_length=20, choices=CONFIG_TYPES, verbose_name='配置类型')
    provider_name = models.CharField(max_length=100, verbose_name='服务商名称')
    
    # 配置参数
    access_key = models.CharField(max_length=200, verbose_name='Access Key')
    secret_key = models.CharField(max_length=200, verbose_name='Secret Key')
    region = models.CharField(max_length=50, blank=True, verbose_name='区域')
    endpoint = models.URLField(blank=True, verbose_name='接口地址')
    
    # 短信参数
    sign_name = models.CharField(max_length=50, verbose_name='短信签名')
    template_code = models.CharField(max_length=50, blank=True, verbose_name='默认模板代码')
    
    # 限制参数
    daily_limit = models.IntegerField(default=1000, verbose_name='日发送限制')
    rate_limit = models.IntegerField(default=100, verbose_name='频率限制(条/分钟)')
    
    # 状态
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active', verbose_name='状态')
    is_default = models.BooleanField(default=False, verbose_name='是否默认')
    
    # 统计信息
    total_sent = models.IntegerField(default=0, verbose_name='总发送量')
    success_count = models.IntegerField(default=0, verbose_name='成功数量')
    failure_count = models.IntegerField(default=0, verbose_name='失败数量')
    
    # 时间戳
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, verbose_name='创建人')
    
    class Meta:
        db_table = 'sms_config'
        verbose_name = '短信配置'
        verbose_name_plural = '短信配置'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.config_name} ({self.get_config_type_display()})"


class SMSTemplateVariable(models.Model):
    """短信模板变量"""
    VARIABLE_TYPES = [
        ('text', '文本'),
        ('number', '数字'),
        ('date', '日期'),
        ('time', '时间'),
        ('datetime', '日期时间'),
        ('url', '链接'),
        ('phone', '手机号'),
        ('email', '邮箱'),
    ]
    
    variable_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False, verbose_name='变量ID')
    variable_name = models.CharField(max_length=50, unique=True, verbose_name='变量名称')
    variable_code = models.CharField(max_length=50, unique=True, verbose_name='变量代码')
    variable_type = models.CharField(max_length=20, choices=VARIABLE_TYPES, verbose_name='变量类型')
    default_value = models.CharField(max_length=200, blank=True, verbose_name='默认值')
    description = models.TextField(blank=True, verbose_name='变量描述')
    example_value = models.CharField(max_length=200, blank=True, verbose_name='示例值')
    
    # 验证规则
    is_required = models.BooleanField(default=False, verbose_name='是否必填')
    min_length = models.IntegerField(null=True, blank=True, verbose_name='最小长度')
    max_length = models.IntegerField(null=True, blank=True, verbose_name='最大长度')
    regex_pattern = models.CharField(max_length=500, blank=True, verbose_name='正则表达式')
    
    # 状态
    is_active = models.BooleanField(default=True, verbose_name='是否启用')
    
    # 时间戳
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, verbose_name='创建人')
    
    class Meta:
        db_table = 'sms_template_variable'
        verbose_name = '短信模板变量'
        verbose_name_plural = '短信模板变量'
        ordering = ['variable_name']
    
    def __str__(self):
        return f"{self.variable_name} ({self.variable_code})"


class SMSTemplate(models.Model):
    """短信模板"""
    TEMPLATE_TYPES = [
        ('verification', '验证码'),
        ('notification', '通知'),
        ('marketing', '营销'),
        ('reminder', '提醒'),
        ('custom', '自定义'),
    ]
    
    STATUS_CHOICES = [
        ('draft', '草稿'),
        ('pending', '待审核'),
        ('approved', '已审核'),
        ('rejected', '已拒绝'),
        ('active', '启用'),
        ('inactive', '禁用'),
    ]
    
    template_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False, verbose_name='模板ID')
    template_name = models.CharField(max_length=100, verbose_name='模板名称')
    template_code = models.CharField(max_length=50, unique=True, verbose_name='模板代码')
    template_type = models.CharField(max_length=20, choices=TEMPLATE_TYPES, verbose_name='模板类型')
    
    # 模板内容
    template_content = models.TextField(verbose_name='模板内容')
    template_variables = models.ManyToManyField(SMSTemplateVariable, blank=True, verbose_name='模板变量')
    
    # 配置关联
    sms_config = models.ForeignKey(SMSConfig, on_delete=models.CASCADE, verbose_name='短信配置')
    
    # 状态
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='draft', verbose_name='状态')
    is_default = models.BooleanField(default=False, verbose_name='是否默认')
    
    # 审核信息
    audit_status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='draft', verbose_name='审核状态')
    audit_comment = models.TextField(blank=True, verbose_name='审核意见')
    audited_at = models.DateTimeField(null=True, blank=True, verbose_name='审核时间')
    audited_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='audited_templates', verbose_name='审核人')
    
    # 统计信息
    total_sent = models.IntegerField(default=0, verbose_name='总发送量')
    success_count = models.IntegerField(default=0, verbose_name='成功数量')
    failure_count = models.IntegerField(default=0, verbose_name='失败数量')
    
    # 时间戳
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, verbose_name='创建人')
    
    class Meta:
        db_table = 'sms_template'
        verbose_name = '短信模板'
        verbose_name_plural = '短信模板'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.template_name} ({self.template_code})"


class SMSSendRecord(models.Model):
    """短信发送记录"""
    SEND_STATUS = [
        ('pending', '待发送'),
        ('sending', '发送中'),
        ('success', '发送成功'),
        ('failed', '发送失败'),
        ('timeout', '发送超时'),
    ]
    
    record_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False, verbose_name='记录ID')
    
    # 发送信息
    phone_number = models.CharField(max_length=20, verbose_name='手机号')
    template = models.ForeignKey(SMSTemplate, on_delete=models.CASCADE, verbose_name='短信模板')
    sms_config = models.ForeignKey(SMSConfig, on_delete=models.CASCADE, verbose_name='短信配置')
    
    # 内容
    content = models.TextField(verbose_name='发送内容')
    variables = models.JSONField(default=dict, blank=True, verbose_name='模板变量')
    
    # 状态
    status = models.CharField(max_length=20, choices=SEND_STATUS, default='pending', verbose_name='发送状态')
    error_message = models.TextField(blank=True, verbose_name='错误信息')
    
    # 服务商信息
    provider_message_id = models.CharField(max_length=100, blank=True, verbose_name='服务商消息ID')
    provider_response = models.JSONField(default=dict, blank=True, verbose_name='服务商响应')
    
    # 时间戳
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    sent_at = models.DateTimeField(null=True, blank=True, verbose_name='发送时间')
    completed_at = models.DateTimeField(null=True, blank=True, verbose_name='完成时间')
    
    # 发送人
    sent_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, verbose_name='发送人')
    
    class Meta:
        db_table = 'sms_send_record'
        verbose_name = '短信发送记录'
        verbose_name_plural = '短信发送记录'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['phone_number', 'created_at']),
            models.Index(fields=['status', 'created_at']),
            models.Index(fields=['template', 'created_at']),
        ]
    
    def __str__(self):
        return f"{self.phone_number} - {self.template.template_name} ({self.get_status_display()})"


class SMSBlacklist(models.Model):
    """短信黑名单"""
    BLACKLIST_TYPES = [
        ('phone', '手机号'),
        ('ip', 'IP地址'),
        ('user', '用户'),
    ]
    
    blacklist_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False, verbose_name='黑名单ID')
    blacklist_type = models.CharField(max_length=20, choices=BLACKLIST_TYPES, verbose_name='黑名单类型')
    blacklist_value = models.CharField(max_length=100, verbose_name='黑名单值')
    reason = models.TextField(verbose_name='加入原因')
    
    # 时间信息
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    expires_at = models.DateTimeField(null=True, blank=True, verbose_name='过期时间')
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, verbose_name='创建人')
    
    class Meta:
        db_table = 'sms_blacklist'
        verbose_name = '短信黑名单'
        verbose_name_plural = '短信黑名单'
        ordering = ['-created_at']
        unique_together = ['blacklist_type', 'blacklist_value']
    
    def __str__(self):
        return f"{self.get_blacklist_type_display()}: {self.blacklist_value}"