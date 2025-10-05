"""
权限管理模型
"""
from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils import timezone
import json


class PermissionGroup(models.Model):
    """权限组模型"""
    name = models.CharField(max_length=100, verbose_name='组名')
    description = models.TextField(blank=True, verbose_name='描述')
    rules = models.TextField(blank=True, verbose_name='权限规则', help_text='JSON格式的权限规则列表')
    status = models.CharField(
        max_length=20,
        choices=[('active', '启用'), ('inactive', '禁用')],
        default='active',
        verbose_name='状态'
    )
    is_super_admin = models.BooleanField(default=False, verbose_name='超级管理员')
    parent = models.ForeignKey(
        'self',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='children',
        verbose_name='父级组'
    )
    sort_order = models.IntegerField(default=0, verbose_name='排序')
    create_time = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    update_time = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        db_table = 'permission_group'
        verbose_name = '权限组'
        verbose_name_plural = '权限组'
        ordering = ['sort_order', 'id']
    
    def __str__(self):
        return self.name
    
    def get_rules_list(self):
        """获取权限规则列表"""
        if self.is_super_admin:
            return ['*']
        try:
            return json.loads(self.rules) if self.rules else []
        except json.JSONDecodeError:
            return []
    
    def set_rules_list(self, rules_list):
        """设置权限规则列表"""
        if '*' in rules_list:
            self.is_super_admin = True
            self.rules = '[]'
        else:
            self.is_super_admin = False
            self.rules = json.dumps(rules_list)
    
    def has_permission(self, permission_name):
        """检查是否有指定权限"""
        if self.is_super_admin:
            return True
        rules = self.get_rules_list()
        return permission_name in rules or '*' in rules


class PermissionRule(models.Model):
    """权限规则模型"""
    name = models.CharField(max_length=100, unique=True, verbose_name='规则名称')
    title = models.CharField(max_length=100, verbose_name='规则标题')
    description = models.TextField(blank=True, verbose_name='描述')
    module = models.CharField(max_length=50, verbose_name='模块')
    controller = models.CharField(max_length=50, verbose_name='控制器')
    action = models.CharField(max_length=50, verbose_name='动作')
    url = models.CharField(max_length=200, verbose_name='URL路径')
    method = models.CharField(
        max_length=10,
        choices=[
            ('GET', 'GET'),
            ('POST', 'POST'),
            ('PUT', 'PUT'),
            ('DELETE', 'DELETE'),
            ('PATCH', 'PATCH'),
            ('*', 'ALL')
        ],
        default='*',
        verbose_name='请求方法'
    )
    parent = models.ForeignKey(
        'self',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='children',
        verbose_name='父级规则'
    )
    level = models.IntegerField(default=1, verbose_name='层级')
    sort_order = models.IntegerField(default=0, verbose_name='排序')
    is_menu = models.BooleanField(default=False, verbose_name='是否菜单')
    icon = models.CharField(max_length=50, blank=True, verbose_name='图标')
    status = models.CharField(
        max_length=20,
        choices=[('active', '启用'), ('inactive', '禁用')],
        default='active',
        verbose_name='状态'
    )
    create_time = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    update_time = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        db_table = 'permission_rule'
        verbose_name = '权限规则'
        verbose_name_plural = '权限规则'
        ordering = ['level', 'sort_order', 'id']
    
    def __str__(self):
        return f"{self.title} ({self.name})"
    
    def get_full_path(self):
        """获取完整路径"""
        return f"{self.module}/{self.controller}/{self.action}"
    
    def get_menu_path(self):
        """获取菜单路径"""
        if self.is_menu:
            return self.url
        return None


class UserGroupAccess(models.Model):
    """用户组访问关系模型"""
    user = models.ForeignKey(
        'users.User',
        on_delete=models.CASCADE,
        verbose_name='用户'
    )
    group = models.ForeignKey(
        PermissionGroup,
        on_delete=models.CASCADE,
        verbose_name='权限组'
    )
    create_time = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    
    class Meta:
        db_table = 'user_group_access'
        verbose_name = '用户组关系'
        verbose_name_plural = '用户组关系'
        unique_together = ['user', 'group']
    
    def __str__(self):
        return f"{self.user.username} - {self.group.name}"


class UserPermission(models.Model):
    """用户权限模型"""
    user = models.ForeignKey(
        'users.User',
        on_delete=models.CASCADE,
        verbose_name='用户'
    )
    rule = models.ForeignKey(
        PermissionRule,
        on_delete=models.CASCADE,
        verbose_name='权限规则'
    )
    granted = models.BooleanField(default=True, verbose_name='是否授权')
    create_time = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    
    class Meta:
        db_table = 'user_permission'
        verbose_name = '用户权限'
        verbose_name_plural = '用户权限'
        unique_together = ['user', 'rule']
    
    def __str__(self):
        status = '授权' if self.granted else '拒绝'
        return f"{self.user.username} - {self.rule.title} ({status})"


class PermissionLog(models.Model):
    """权限日志模型"""
    user = models.ForeignKey(
        'users.User',
        on_delete=models.CASCADE,
        verbose_name='用户'
    )
    action = models.CharField(max_length=50, verbose_name='操作')
    resource = models.CharField(max_length=100, verbose_name='资源')
    result = models.CharField(
        max_length=20,
        choices=[('allow', '允许'), ('deny', '拒绝')],
        verbose_name='结果'
    )
    ip_address = models.GenericIPAddressField(verbose_name='IP地址')
    user_agent = models.TextField(verbose_name='用户代理')
    request_data = models.JSONField(null=True, blank=True, verbose_name='请求数据')
    create_time = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    
    class Meta:
        db_table = 'permission_log'
        verbose_name = '权限日志'
        verbose_name_plural = '权限日志'
        ordering = ['-create_time']
    
    def __str__(self):
        return f"{self.user.username} - {self.action} - {self.result}"
