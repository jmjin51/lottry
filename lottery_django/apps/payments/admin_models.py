"""
管理员相关模型
"""
from django.db import models
from django.conf import settings
from django.contrib.auth import get_user_model
import uuid

User = get_user_model()


class AdminRole(models.Model):
    """管理员角色"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100, verbose_name='角色名称')
    description = models.TextField(blank=True, verbose_name='角色描述')
    permissions = models.JSONField(default=list, verbose_name='权限列表')
    is_active = models.BooleanField(default=True, verbose_name='是否启用')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')

    class Meta:
        verbose_name = '管理员角色'
        verbose_name_plural = '管理员角色'
        ordering = ['-created_at']

    def __str__(self):
        return self.name


class AdminUser(models.Model):
    """管理员用户"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, 
        on_delete=models.CASCADE, 
        related_name='payment_admin_profile',
        verbose_name='用户'
    )
    role = models.ForeignKey(
        AdminRole, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        related_name='admin_users',
        verbose_name='角色'
    )
    department = models.CharField(max_length=100, blank=True, verbose_name='部门')
    position = models.CharField(max_length=100, blank=True, verbose_name='职位')
    is_active = models.BooleanField(default=True, verbose_name='是否启用')
    last_login_ip = models.GenericIPAddressField(blank=True, null=True, verbose_name='最后登录IP')
    last_login_time = models.DateTimeField(blank=True, null=True, verbose_name='最后登录时间')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')

    class Meta:
        verbose_name = '管理员用户'
        verbose_name_plural = '管理员用户'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user.username} - {self.role.name if self.role else '无角色'}"

    def has_permission(self, permission):
        """检查是否有指定权限"""
        if not self.role or not self.is_active:
            return False
        return permission in self.role.permissions


class AdminLog(models.Model):
    """管理员操作日志"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    admin_user = models.ForeignKey(
        AdminUser, 
        on_delete=models.CASCADE, 
        related_name='logs',
        verbose_name='管理员'
    )
    action = models.CharField(max_length=100, verbose_name='操作类型')
    description = models.TextField(verbose_name='操作描述')
    target_type = models.CharField(max_length=100, blank=True, verbose_name='目标类型')
    target_id = models.CharField(max_length=100, blank=True, verbose_name='目标ID')
    ip_address = models.GenericIPAddressField(verbose_name='IP地址')
    user_agent = models.TextField(blank=True, verbose_name='用户代理')
    extra_data = models.JSONField(default=dict, verbose_name='额外数据')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')

    class Meta:
        verbose_name = '管理员日志'
        verbose_name_plural = '管理员日志'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.admin_user.user.username} - {self.action}"


class SystemConfig(models.Model):
    """系统配置"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    key = models.CharField(max_length=100, unique=True, verbose_name='配置键')
    value = models.TextField(verbose_name='配置值')
    description = models.TextField(blank=True, verbose_name='配置描述')
    category = models.CharField(max_length=50, default='general', verbose_name='配置分类')
    is_public = models.BooleanField(default=False, verbose_name='是否公开')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')

    class Meta:
        verbose_name = '系统配置'
        verbose_name_plural = '系统配置'
        ordering = ['category', 'key']

    def __str__(self):
        return f"{self.key} = {self.value}"


class SystemAnnouncement(models.Model):
    """系统公告"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField(max_length=200, verbose_name='公告标题')
    content = models.TextField(verbose_name='公告内容')
    announcement_type = models.CharField(
        max_length=50, 
        choices=[
            ('info', '信息'),
            ('warning', '警告'),
            ('error', '错误'),
            ('success', '成功'),
        ],
        default='info',
        verbose_name='公告类型'
    )
    priority = models.CharField(
        max_length=20,
        choices=[
            ('low', '低'),
            ('normal', '普通'),
            ('high', '高'),
            ('urgent', '紧急'),
        ],
        default='normal',
        verbose_name='优先级'
    )
    target_users = models.ManyToManyField(
        User, 
        blank=True, 
        related_name='announcements',
        verbose_name='目标用户'
    )
    is_active = models.BooleanField(default=True, verbose_name='是否启用')
    start_time = models.DateTimeField(verbose_name='开始时间')
    end_time = models.DateTimeField(blank=True, null=True, verbose_name='结束时间')
    created_by = models.ForeignKey(
        AdminUser, 
        on_delete=models.SET_NULL, 
        null=True,
        related_name='created_announcements',
        verbose_name='创建者'
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')

    class Meta:
        verbose_name = '系统公告'
        verbose_name_plural = '系统公告'
        ordering = ['-priority', '-created_at']

    def __str__(self):
        return self.title

    def is_valid(self):
        """检查公告是否在有效期内"""
        from django.utils import timezone
        now = timezone.now()
        if not self.is_active:
            return False
        if self.start_time > now:
            return False
        if self.end_time and self.end_time < now:
            return False
        return True


class AdminDashboard(models.Model):
    """管理员仪表板配置"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    admin_user = models.OneToOneField(
        AdminUser, 
        on_delete=models.CASCADE, 
        related_name='dashboard',
        verbose_name='管理员'
    )
    widgets = models.JSONField(default=list, verbose_name='组件配置')
    layout = models.JSONField(default=dict, verbose_name='布局配置')
    theme = models.CharField(max_length=50, default='default', verbose_name='主题')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')

    class Meta:
        verbose_name = '管理员仪表板'
        verbose_name_plural = '管理员仪表板'

    def __str__(self):
        return f"{self.admin_user.user.username} 的仪表板"
