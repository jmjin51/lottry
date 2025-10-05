"""
智能运维系统模型
"""
from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone
import uuid
import json

User = get_user_model()


class IntelligentOpsSystem(models.Model):
    """智能运维系统"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200, verbose_name='系统名称')
    description = models.TextField(verbose_name='系统描述')
    
    # 系统配置
    system_type = models.CharField(max_length=50, verbose_name='系统类型', choices=[
        ('monitoring', '监控系统'),
        ('deployment', '部署系统'),
        ('backup', '备份系统'),
        ('security', '安全系统'),
        ('performance', '性能系统'),
        ('comprehensive', '综合系统'),
    ])
    
    # 系统状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('active', '活跃'),
        ('inactive', '非活跃'),
        ('maintenance', '维护中'),
        ('error', '错误'),
    ], default='active')
    
    # 系统配置
    config = models.JSONField(default=dict, verbose_name='系统配置')
    capabilities = models.JSONField(default=list, verbose_name='系统能力')
    
    # 性能指标
    uptime = models.FloatField(default=0, verbose_name='运行时间(小时)')
    efficiency = models.FloatField(default=0, verbose_name='效率分数')
    automation_rate = models.FloatField(default=0, verbose_name='自动化率')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '智能运维系统'
        verbose_name_plural = '智能运维系统'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['system_type', 'status']),
            models.Index(fields=['status', 'efficiency']),
        ]


class OpsTask(models.Model):
    """运维任务"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    system = models.ForeignKey(IntelligentOpsSystem, on_delete=models.CASCADE, related_name='tasks')
    
    # 任务信息
    name = models.CharField(max_length=200, verbose_name='任务名称')
    description = models.TextField(verbose_name='任务描述')
    task_type = models.CharField(max_length=50, verbose_name='任务类型', choices=[
        ('deployment', '部署任务'),
        ('backup', '备份任务'),
        ('monitoring', '监控任务'),
        ('maintenance', '维护任务'),
        ('security', '安全任务'),
        ('performance', '性能任务'),
        ('custom', '自定义任务'),
    ])
    
    # 任务配置
    config = models.JSONField(default=dict, verbose_name='任务配置')
    parameters = models.JSONField(default=dict, verbose_name='任务参数')
    schedule = models.JSONField(default=dict, verbose_name='调度配置')
    
    # 任务状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('pending', '待执行'),
        ('running', '执行中'),
        ('completed', '已完成'),
        ('failed', '失败'),
        ('cancelled', '已取消'),
        ('paused', '已暂停'),
    ], default='pending')
    
    # 执行信息
    priority = models.IntegerField(default=0, verbose_name='优先级')
    timeout = models.IntegerField(default=3600, verbose_name='超时时间(秒)')
    retry_count = models.IntegerField(default=3, verbose_name='重试次数')
    
    # 时间信息
    scheduled_at = models.DateTimeField(verbose_name='计划执行时间')
    started_at = models.DateTimeField(null=True, blank=True, verbose_name='开始时间')
    completed_at = models.DateTimeField(null=True, blank=True, verbose_name='完成时间')
    duration = models.FloatField(null=True, blank=True, verbose_name='执行时长(秒)')
    
    # 结果信息
    result = models.JSONField(default=dict, verbose_name='执行结果')
    error_message = models.TextField(null=True, blank=True, verbose_name='错误消息')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '运维任务'
        verbose_name_plural = '运维任务'
        ordering = ['-scheduled_at']
        indexes = [
            models.Index(fields=['system', 'task_type']),
            models.Index(fields=['status', 'priority']),
            models.Index(fields=['scheduled_at', 'status']),
        ]


class OpsWorkflow(models.Model):
    """运维工作流"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200, verbose_name='工作流名称')
    description = models.TextField(verbose_name='工作流描述')
    
    # 工作流配置
    steps = models.JSONField(default=list, verbose_name='工作流步骤')
    conditions = models.JSONField(default=dict, verbose_name='条件配置')
    triggers = models.JSONField(default=list, verbose_name='触发器')
    
    # 工作流状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('draft', '草稿'),
        ('active', '活跃'),
        ('paused', '已暂停'),
        ('archived', '已归档'),
    ], default='draft')
    
    # 执行信息
    execution_count = models.IntegerField(default=0, verbose_name='执行次数')
    success_count = models.IntegerField(default=0, verbose_name='成功次数')
    failure_count = models.IntegerField(default=0, verbose_name='失败次数')
    success_rate = models.FloatField(default=0, verbose_name='成功率')
    
    # 时间信息
    last_executed = models.DateTimeField(null=True, blank=True, verbose_name='最后执行时间')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '运维工作流'
        verbose_name_plural = '运维工作流'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status', 'success_rate']),
            models.Index(fields=['last_executed']),
        ]


class OpsAlert(models.Model):
    """运维告警"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    system = models.ForeignKey(IntelligentOpsSystem, on_delete=models.CASCADE, related_name='alerts')
    
    # 告警信息
    alert_type = models.CharField(max_length=50, verbose_name='告警类型', choices=[
        ('system_down', '系统宕机'),
        ('high_cpu', 'CPU使用率高'),
        ('high_memory', '内存使用率高'),
        ('disk_full', '磁盘空间不足'),
        ('network_error', '网络错误'),
        ('service_error', '服务错误'),
        ('security_breach', '安全漏洞'),
        ('performance_degradation', '性能下降'),
    ])
    
    # 告警内容
    title = models.CharField(max_length=200, verbose_name='告警标题')
    message = models.TextField(verbose_name='告警消息')
    severity = models.CharField(max_length=20, verbose_name='严重程度', choices=[
        ('low', '低'),
        ('medium', '中'),
        ('high', '高'),
        ('critical', '严重'),
    ], default='medium')
    
    # 告警状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('active', '活跃'),
        ('acknowledged', '已确认'),
        ('resolved', '已解决'),
        ('suppressed', '已抑制'),
    ], default='active')
    
    # 告警数据
    metrics = models.JSONField(default=dict, verbose_name='告警指标')
    context = models.JSONField(default=dict, verbose_name='告警上下文')
    
    # 时间信息
    triggered_at = models.DateTimeField(auto_now_add=True, verbose_name='触发时间')
    acknowledged_at = models.DateTimeField(null=True, blank=True, verbose_name='确认时间')
    resolved_at = models.DateTimeField(null=True, blank=True, verbose_name='解决时间')
    
    # 处理人
    acknowledged_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='acknowledged_alerts', verbose_name='确认人')
    resolved_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='resolved_alerts', verbose_name='解决人')
    
    class Meta:
        verbose_name = '运维告警'
        verbose_name_plural = '运维告警'
        ordering = ['-triggered_at']
        indexes = [
            models.Index(fields=['system', 'alert_type']),
            models.Index(fields=['severity', 'status']),
            models.Index(fields=['triggered_at']),
        ]


class OpsAutomation(models.Model):
    """运维自动化"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200, verbose_name='自动化名称')
    description = models.TextField(verbose_name='自动化描述')
    
    # 自动化配置
    automation_type = models.CharField(max_length=50, verbose_name='自动化类型', choices=[
        ('auto_scaling', '自动扩缩容'),
        ('auto_healing', '自动修复'),
        ('auto_backup', '自动备份'),
        ('auto_deployment', '自动部署'),
        ('auto_monitoring', '自动监控'),
        ('auto_security', '自动安全'),
        ('auto_optimization', '自动优化'),
    ])
    
    # 自动化规则
    rules = models.JSONField(default=list, verbose_name='自动化规则')
    conditions = models.JSONField(default=dict, verbose_name='触发条件')
    actions = models.JSONField(default=list, verbose_name='执行动作')
    
    # 自动化状态
    is_active = models.BooleanField(default=True, verbose_name='是否启用')
    is_enabled = models.BooleanField(default=True, verbose_name='是否启用')
    
    # 执行统计
    execution_count = models.IntegerField(default=0, verbose_name='执行次数')
    success_count = models.IntegerField(default=0, verbose_name='成功次数')
    failure_count = models.IntegerField(default=0, verbose_name='失败次数')
    success_rate = models.FloatField(default=0, verbose_name='成功率')
    
    # 时间信息
    last_executed = models.DateTimeField(null=True, blank=True, verbose_name='最后执行时间')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '运维自动化'
        verbose_name_plural = '运维自动化'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['automation_type', 'is_active']),
            models.Index(fields=['is_enabled', 'success_rate']),
        ]


class OpsMetric(models.Model):
    """运维指标"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    system = models.ForeignKey(IntelligentOpsSystem, on_delete=models.CASCADE, related_name='metrics')
    
    # 指标信息
    metric_name = models.CharField(max_length=100, verbose_name='指标名称')
    metric_value = models.FloatField(verbose_name='指标值')
    metric_unit = models.CharField(max_length=20, verbose_name='单位')
    
    # 指标类型
    metric_type = models.CharField(max_length=50, verbose_name='指标类型', choices=[
        ('system', '系统指标'),
        ('application', '应用指标'),
        ('network', '网络指标'),
        ('database', '数据库指标'),
        ('security', '安全指标'),
        ('performance', '性能指标'),
        ('business', '业务指标'),
    ])
    
    # 指标标签
    tags = models.JSONField(default=dict, verbose_name='标签')
    
    # 时间信息
    timestamp = models.DateTimeField(auto_now_add=True, verbose_name='时间戳')
    
    class Meta:
        verbose_name = '运维指标'
        verbose_name_plural = '运维指标'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['system', 'metric_name']),
            models.Index(fields=['metric_type', 'timestamp']),
            models.Index(fields=['timestamp']),
        ]


class OpsLog(models.Model):
    """运维日志"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    system = models.ForeignKey(IntelligentOpsSystem, on_delete=models.CASCADE, related_name='logs')
    
    # 日志信息
    level = models.CharField(max_length=20, verbose_name='日志级别', choices=[
        ('debug', '调试'),
        ('info', '信息'),
        ('warning', '警告'),
        ('error', '错误'),
        ('critical', '严重'),
    ])
    
    # 日志内容
    message = models.TextField(verbose_name='日志消息')
    details = models.JSONField(default=dict, verbose_name='日志详情')
    
    # 日志来源
    source = models.CharField(max_length=100, verbose_name='日志来源')
    component = models.CharField(max_length=100, verbose_name='组件')
    
    # 时间信息
    timestamp = models.DateTimeField(auto_now_add=True, verbose_name='时间戳')
    
    class Meta:
        verbose_name = '运维日志'
        verbose_name_plural = '运维日志'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['system', 'level']),
            models.Index(fields=['source', 'component']),
            models.Index(fields=['timestamp']),
        ]


class OpsIncident(models.Model):
    """运维事件"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    system = models.ForeignKey(IntelligentOpsSystem, on_delete=models.CASCADE, related_name='incidents')
    
    # 事件信息
    incident_type = models.CharField(max_length=50, verbose_name='事件类型', choices=[
        ('outage', '服务中断'),
        ('performance', '性能问题'),
        ('security', '安全问题'),
        ('data_loss', '数据丢失'),
        ('configuration', '配置问题'),
        ('dependency', '依赖问题'),
        ('user_error', '用户错误'),
        ('unknown', '未知问题'),
    ])
    
    # 事件内容
    title = models.CharField(max_length=200, verbose_name='事件标题')
    description = models.TextField(verbose_name='事件描述')
    impact = models.CharField(max_length=20, verbose_name='影响程度', choices=[
        ('low', '低'),
        ('medium', '中'),
        ('high', '高'),
        ('critical', '严重'),
    ], default='medium')
    
    # 事件状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('open', '开放'),
        ('investigating', '调查中'),
        ('identified', '已识别'),
        ('monitoring', '监控中'),
        ('resolved', '已解决'),
        ('closed', '已关闭'),
    ], default='open')
    
    # 事件数据
    affected_services = models.JSONField(default=list, verbose_name='受影响服务')
    root_cause = models.TextField(null=True, blank=True, verbose_name='根本原因')
    resolution = models.TextField(null=True, blank=True, verbose_name='解决方案')
    
    # 时间信息
    started_at = models.DateTimeField(verbose_name='开始时间')
    resolved_at = models.DateTimeField(null=True, blank=True, verbose_name='解决时间')
    duration = models.FloatField(null=True, blank=True, verbose_name='持续时间(分钟)')
    
    # 处理人
    assigned_to = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='assigned_incidents', verbose_name='负责人')
    resolved_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='resolved_incidents', verbose_name='解决人')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '运维事件'
        verbose_name_plural = '运维事件'
        ordering = ['-started_at']
        indexes = [
            models.Index(fields=['system', 'incident_type']),
            models.Index(fields=['status', 'impact']),
            models.Index(fields=['started_at', 'resolved_at']),
        ]


class OpsKnowledgeBase(models.Model):
    """运维知识库"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField(max_length=200, verbose_name='知识标题')
    description = models.TextField(verbose_name='知识描述')
    
    # 知识分类
    category = models.CharField(max_length=50, verbose_name='知识分类', choices=[
        ('troubleshooting', '故障排除'),
        ('deployment', '部署指南'),
        ('monitoring', '监控配置'),
        ('security', '安全配置'),
        ('performance', '性能优化'),
        ('backup', '备份恢复'),
        ('maintenance', '维护指南'),
        ('best_practices', '最佳实践'),
    ])
    
    # 知识内容
    content = models.TextField(verbose_name='知识内容')
    tags = models.JSONField(default=list, verbose_name='标签')
    
    # 知识状态
    is_public = models.BooleanField(default=True, verbose_name='是否公开')
    is_verified = models.BooleanField(default=False, verbose_name='是否验证')
    
    # 使用统计
    view_count = models.IntegerField(default=0, verbose_name='浏览次数')
    helpful_count = models.IntegerField(default=0, verbose_name='有用次数')
    not_helpful_count = models.IntegerField(default=0, verbose_name='无用次数')
    
    # 创建者
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_knowledge')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '运维知识库'
        verbose_name_plural = '运维知识库'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['category', 'is_public']),
            models.Index(fields=['created_by', 'is_verified']),
            models.Index(fields=['view_count']),
        ]
