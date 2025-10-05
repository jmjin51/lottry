"""
后台管理系统数据模型
"""
from django.db import models
from django.conf import settings
from django.utils import timezone
from django.contrib.auth import get_user_model
import uuid

User = get_user_model()


class AdminUser(models.Model):
    """后台管理员用户模型"""
    
    ROLE_CHOICES = [
        ('super_admin', '超级管理员'),
        ('admin', '管理员'),
        ('operator', '操作员'),
        ('auditor', '审计员'),
    ]
    
    STATUS_CHOICES = [
        ('active', '活跃'),
        ('inactive', '非活跃'),
        ('suspended', '暂停'),
        ('deleted', '已删除'),
    ]
    
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='admin_profile', verbose_name='用户')
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='operator', verbose_name='角色')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active', verbose_name='状态')
    
    # 权限设置
    permissions = models.JSONField(default=dict, verbose_name='权限配置')
    
    # 登录信息
    last_login_ip = models.GenericIPAddressField(null=True, blank=True, verbose_name='最后登录IP')
    last_login_time = models.DateTimeField(null=True, blank=True, verbose_name='最后登录时间')
    login_count = models.PositiveIntegerField(default=0, verbose_name='登录次数')
    
    # 操作限制
    max_operations_per_day = models.PositiveIntegerField(default=1000, verbose_name='每日最大操作数')
    current_daily_operations = models.PositiveIntegerField(default=0, verbose_name='今日操作数')
    
    # 时间信息
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        db_table = 'admin_users'
        verbose_name = '后台管理员'
        verbose_name_plural = '后台管理员'
        indexes = [
            models.Index(fields=['role', 'status']),
            models.Index(fields=['status', 'created_at']),
        ]
    
    def __str__(self):
        return f"{self.user.username} - {self.get_role_display()}"
    
    def has_permission(self, permission):
        """检查是否有指定权限"""
        if self.role == 'super_admin':
            return True
        return permission in self.permissions.get('allowed', [])
    
    def can_operate(self):
        """检查是否可以执行操作"""
        return (self.status == 'active' and 
                self.current_daily_operations < self.max_operations_per_day)
    
    def increment_operations(self):
        """增加操作计数"""
        self.current_daily_operations += 1
        self.save(update_fields=['current_daily_operations'])


class AdminLog(models.Model):
    """后台操作日志模型"""
    
    ACTION_CHOICES = [
        ('login', '登录'),
        ('logout', '登出'),
        ('create', '创建'),
        ('update', '更新'),
        ('delete', '删除'),
        ('view', '查看'),
        ('export', '导出'),
        ('import', '导入'),
        ('approve', '审批'),
        ('reject', '拒绝'),
    ]
    
    MODULE_CHOICES = [
        ('user', '用户管理'),
        ('group_buying', '合买管理'),
        ('betting', '投注管理'),
        ('payment', '支付管理'),
        ('agent', '代理商管理'),
        ('system', '系统设置'),
        ('security', '安全管理'),
        ('statistics', '统计分析'),
    ]
    
    admin_user = models.ForeignKey(AdminUser, on_delete=models.CASCADE, related_name='logs', verbose_name='管理员')
    action = models.CharField(max_length=20, choices=ACTION_CHOICES, verbose_name='操作类型')
    module = models.CharField(max_length=20, choices=MODULE_CHOICES, verbose_name='模块')
    description = models.TextField(verbose_name='操作描述')
    
    # 操作对象信息
    target_type = models.CharField(max_length=100, blank=True, verbose_name='目标类型')
    target_id = models.CharField(max_length=100, blank=True, verbose_name='目标ID')
    target_name = models.CharField(max_length=200, blank=True, verbose_name='目标名称')
    
    # 操作结果
    success = models.BooleanField(default=True, verbose_name='操作成功')
    error_message = models.TextField(blank=True, verbose_name='错误信息')
    
    # 请求信息
    ip_address = models.GenericIPAddressField(verbose_name='IP地址')
    user_agent = models.TextField(blank=True, verbose_name='用户代理')
    request_data = models.JSONField(default=dict, verbose_name='请求数据')
    
    # 时间信息
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='操作时间')
    
    class Meta:
        db_table = 'admin_logs'
        verbose_name = '后台操作日志'
        verbose_name_plural = '后台操作日志'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['admin_user', 'created_at']),
            models.Index(fields=['action', 'module']),
            models.Index(fields=['target_type', 'target_id']),
            models.Index(fields=['success', 'created_at']),
            models.Index(fields=['ip_address', 'created_at']),
        ]
    
    def __str__(self):
        return f"{self.admin_user.user.username} - {self.get_action_display()} - {self.description}"


class AdminPermission(models.Model):
    """后台权限模型"""
    
    PERMISSION_TYPES = [
        ('module', '模块权限'),
        ('action', '操作权限'),
        ('data', '数据权限'),
    ]
    
    name = models.CharField(max_length=100, unique=True, verbose_name='权限名称')
    code = models.CharField(max_length=100, unique=True, verbose_name='权限代码')
    permission_type = models.CharField(max_length=20, choices=PERMISSION_TYPES, verbose_name='权限类型')
    module = models.CharField(max_length=50, verbose_name='所属模块')
    description = models.TextField(blank=True, verbose_name='权限描述')
    
    # 权限配置
    is_active = models.BooleanField(default=True, verbose_name='是否启用')
    sort_order = models.PositiveIntegerField(default=0, verbose_name='排序')
    
    # 时间信息
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        db_table = 'admin_permissions'
        verbose_name = '后台权限'
        verbose_name_plural = '后台权限'
        ordering = ['module', 'sort_order', 'name']
        indexes = [
            models.Index(fields=['module', 'is_active']),
            models.Index(fields=['permission_type', 'is_active']),
        ]
    
    def __str__(self):
        return f"{self.name} ({self.code})"


class AdminMenu(models.Model):
    """后台菜单模型"""
    
    MENU_TYPES = [
        ('menu', '菜单'),
        ('button', '按钮'),
        ('link', '链接'),
    ]
    
    name = models.CharField(max_length=100, verbose_name='菜单名称')
    code = models.CharField(max_length=100, unique=True, verbose_name='菜单代码')
    menu_type = models.CharField(max_length=20, choices=MENU_TYPES, default='menu', verbose_name='菜单类型')
    
    # 菜单配置
    parent = models.ForeignKey('self', on_delete=models.CASCADE, null=True, blank=True, related_name='children', verbose_name='父菜单')
    path = models.CharField(max_length=200, blank=True, verbose_name='路径')
    component = models.CharField(max_length=200, blank=True, verbose_name='组件')
    icon = models.CharField(max_length=100, blank=True, verbose_name='图标')
    
    # 权限配置
    permission = models.ForeignKey(AdminPermission, on_delete=models.SET_NULL, null=True, blank=True, verbose_name='所需权限')
    
    # 显示配置
    is_active = models.BooleanField(default=True, verbose_name='是否启用')
    is_visible = models.BooleanField(default=True, verbose_name='是否可见')
    sort_order = models.PositiveIntegerField(default=0, verbose_name='排序')
    
    # 时间信息
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        db_table = 'admin_menus'
        verbose_name = '后台菜单'
        verbose_name_plural = '后台菜单'
        ordering = ['sort_order', 'name']
        indexes = [
            models.Index(fields=['parent', 'is_active']),
            models.Index(fields=['menu_type', 'is_active']),
        ]
    
    def __str__(self):
        return f"{self.name} ({self.code})"


class SystemConfig(models.Model):
    """系统配置模型"""
    
    CONFIG_TYPES = [
        ('string', '字符串'),
        ('number', '数字'),
        ('boolean', '布尔值'),
        ('json', 'JSON'),
        ('text', '文本'),
    ]
    
    CATEGORIES = [
        ('system', '系统设置'),
        ('security', '安全设置'),
        ('business', '业务设置'),
        ('ui', '界面设置'),
        ('notification', '通知设置'),
    ]
    
    key = models.CharField(max_length=100, unique=True, verbose_name='配置键')
    name = models.CharField(max_length=200, verbose_name='配置名称')
    value = models.TextField(verbose_name='配置值')
    config_type = models.CharField(max_length=20, choices=CONFIG_TYPES, default='string', verbose_name='配置类型')
    category = models.CharField(max_length=20, choices=CATEGORIES, default='system', verbose_name='配置分类')
    
    # 配置描述
    description = models.TextField(blank=True, verbose_name='配置描述')
    default_value = models.TextField(blank=True, verbose_name='默认值')
    
    # 配置限制
    is_required = models.BooleanField(default=False, verbose_name='是否必需')
    is_editable = models.BooleanField(default=True, verbose_name='是否可编辑')
    validation_rule = models.CharField(max_length=500, blank=True, verbose_name='验证规则')
    
    # 时间信息
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    updated_by = models.ForeignKey(AdminUser, on_delete=models.SET_NULL, null=True, blank=True, verbose_name='更新人')
    
    class Meta:
        db_table = 'system_configs'
        verbose_name = '系统配置'
        verbose_name_plural = '系统配置'
        ordering = ['category', 'key']
        indexes = [
            models.Index(fields=['category', 'is_editable']),
            models.Index(fields=['key']),
        ]
    
    def __str__(self):
        return f"{self.name} ({self.key})"
    
    def get_typed_value(self):
        """获取类型化的配置值"""
        if self.config_type == 'boolean':
            return self.value.lower() in ('true', '1', 'yes', 'on')
        elif self.config_type == 'number':
            try:
                return float(self.value) if '.' in self.value else int(self.value)
            except ValueError:
                return 0
        elif self.config_type == 'json':
            try:
                import json
                return json.loads(self.value)
            except (json.JSONDecodeError, TypeError):
                return {}
        else:
            return self.value


class AdminNotification(models.Model):
    """后台通知模型"""
    
    NOTIFICATION_TYPES = [
        ('info', '信息'),
        ('warning', '警告'),
        ('error', '错误'),
        ('success', '成功'),
    ]
    
    PRIORITY_CHOICES = [
        ('low', '低'),
        ('normal', '普通'),
        ('high', '高'),
        ('urgent', '紧急'),
    ]
    
    title = models.CharField(max_length=200, verbose_name='通知标题')
    content = models.TextField(verbose_name='通知内容')
    notification_type = models.CharField(max_length=20, choices=NOTIFICATION_TYPES, default='info', verbose_name='通知类型')
    priority = models.CharField(max_length=20, choices=PRIORITY_CHOICES, default='normal', verbose_name='优先级')
    
    # 接收者
    recipient = models.ForeignKey(AdminUser, on_delete=models.CASCADE, related_name='notifications', verbose_name='接收者')
    
    # 通知状态
    is_read = models.BooleanField(default=False, verbose_name='是否已读')
    read_at = models.DateTimeField(null=True, blank=True, verbose_name='阅读时间')
    
    # 关联信息
    related_type = models.CharField(max_length=100, blank=True, verbose_name='关联类型')
    related_id = models.CharField(max_length=100, blank=True, verbose_name='关联ID')
    
    # 时间信息
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    expires_at = models.DateTimeField(null=True, blank=True, verbose_name='过期时间')
    
    class Meta:
        db_table = 'admin_notifications'
        verbose_name = '后台通知'
        verbose_name_plural = '后台通知'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['recipient', 'is_read']),
            models.Index(fields=['notification_type', 'priority']),
            models.Index(fields=['created_at']),
        ]
    
    def __str__(self):
        return f"{self.title} - {self.recipient.user.username}"
    
    def mark_as_read(self):
        """标记为已读"""
        if not self.is_read:
            self.is_read = True
            self.read_at = timezone.now()
            self.save(update_fields=['is_read', 'read_at'])


class AdminDashboard(models.Model):
    """后台仪表板配置模型"""
    
    WIDGET_TYPES = [
        ('chart', '图表'),
        ('table', '表格'),
        ('card', '卡片'),
        ('list', '列表'),
        ('map', '地图'),
    ]
    
    name = models.CharField(max_length=100, verbose_name='组件名称')
    widget_type = models.CharField(max_length=20, choices=WIDGET_TYPES, verbose_name='组件类型')
    config = models.JSONField(default=dict, verbose_name='组件配置')
    
    # 显示配置
    is_active = models.BooleanField(default=True, verbose_name='是否启用')
    sort_order = models.PositiveIntegerField(default=0, verbose_name='排序')
    
    # 权限配置
    required_permission = models.ForeignKey(AdminPermission, on_delete=models.SET_NULL, null=True, blank=True, verbose_name='所需权限')
    
    # 时间信息
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        db_table = 'admin_dashboards'
        verbose_name = '后台仪表板'
        verbose_name_plural = '后台仪表板'
        ordering = ['sort_order', 'name']
        indexes = [
            models.Index(fields=['widget_type', 'is_active']),
        ]
    
    def __str__(self):
        return f"{self.name} ({self.get_widget_type_display()})"
