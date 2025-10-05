"""
故障自愈系统模型
"""
from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone
import uuid
import json

User = get_user_model()


class SelfHealingSystem(models.Model):
    """自愈系统"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200, verbose_name='自愈系统名称')
    description = models.TextField(verbose_name='自愈系统描述')
    
    # 系统配置
    system_type = models.CharField(max_length=50, verbose_name='系统类型', choices=[
        ('application', '应用自愈'),
        ('infrastructure', '基础设施自愈'),
        ('database', '数据库自愈'),
        ('network', '网络自愈'),
        ('security', '安全自愈'),
        ('performance', '性能自愈'),
        ('comprehensive', '综合自愈'),
    ])
    
    # 自愈配置
    config = models.JSONField(default=dict, verbose_name='自愈配置')
    rules = models.JSONField(default=list, verbose_name='自愈规则')
    actions = models.JSONField(default=list, verbose_name='自愈动作')
    
    # 系统状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('active', '活跃'),
        ('inactive', '非活跃'),
        ('maintenance', '维护中'),
        ('error', '错误'),
    ], default='active')
    
    # 自愈统计
    healing_count = models.IntegerField(default=0, verbose_name='自愈次数')
    success_count = models.IntegerField(default=0, verbose_name='成功次数')
    failure_count = models.IntegerField(default=0, verbose_name='失败次数')
    success_rate = models.FloatField(default=0, verbose_name='成功率')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '自愈系统'
        verbose_name_plural = '自愈系统'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['system_type', 'status']),
            models.Index(fields=['status', 'success_rate']),
        ]


class HealingRule(models.Model):
    """自愈规则"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    system = models.ForeignKey(SelfHealingSystem, on_delete=models.CASCADE, related_name='healing_rules')
    
    # 规则信息
    name = models.CharField(max_length=200, verbose_name='规则名称')
    description = models.TextField(verbose_name='规则描述')
    rule_type = models.CharField(max_length=50, verbose_name='规则类型', choices=[
        ('threshold', '阈值规则'),
        ('pattern', '模式规则'),
        ('anomaly', '异常规则'),
        ('dependency', '依赖规则'),
        ('performance', '性能规则'),
        ('security', '安全规则'),
        ('custom', '自定义规则'),
    ])
    
    # 规则条件
    conditions = models.JSONField(default=dict, verbose_name='规则条件')
    triggers = models.JSONField(default=list, verbose_name='触发器')
    filters = models.JSONField(default=dict, verbose_name='过滤器')
    
    # 规则动作
    actions = models.JSONField(default=list, verbose_name='执行动作')
    recovery_plan = models.JSONField(default=dict, verbose_name='恢复计划')
    
    # 规则状态
    is_active = models.BooleanField(default=True, verbose_name='是否启用')
    priority = models.IntegerField(default=0, verbose_name='优先级')
    
    # 规则统计
    trigger_count = models.IntegerField(default=0, verbose_name='触发次数')
    success_count = models.IntegerField(default=0, verbose_name='成功次数')
    failure_count = models.IntegerField(default=0, verbose_name='失败次数')
    success_rate = models.FloatField(default=0, verbose_name='成功率')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '自愈规则'
        verbose_name_plural = '自愈规则'
        ordering = ['-priority', '-created_at']
        indexes = [
            models.Index(fields=['system', 'rule_type']),
            models.Index(fields=['is_active', 'priority']),
        ]


class HealingAction(models.Model):
    """自愈动作"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    rule = models.ForeignKey(HealingRule, on_delete=models.CASCADE, related_name='healing_actions')
    
    # 动作信息
    name = models.CharField(max_length=200, verbose_name='动作名称')
    description = models.TextField(verbose_name='动作描述')
    action_type = models.CharField(max_length=50, verbose_name='动作类型', choices=[
        ('restart', '重启服务'),
        ('scale', '扩缩容'),
        ('failover', '故障转移'),
        ('rollback', '回滚'),
        ('cleanup', '清理'),
        ('repair', '修复'),
        ('optimize', '优化'),
        ('custom', '自定义'),
    ])
    
    # 动作配置
    config = models.JSONField(default=dict, verbose_name='动作配置')
    parameters = models.JSONField(default=dict, verbose_name='动作参数')
    timeout = models.IntegerField(default=300, verbose_name='超时时间(秒)')
    retry_count = models.IntegerField(default=3, verbose_name='重试次数')
    
    # 动作状态
    is_active = models.BooleanField(default=True, verbose_name='是否启用')
    is_automatic = models.BooleanField(default=True, verbose_name='是否自动执行')
    
    # 执行统计
    execution_count = models.IntegerField(default=0, verbose_name='执行次数')
    success_count = models.IntegerField(default=0, verbose_name='成功次数')
    failure_count = models.IntegerField(default=0, verbose_name='失败次数')
    success_rate = models.FloatField(default=0, verbose_name='成功率')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '自愈动作'
        verbose_name_plural = '自愈动作'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['rule', 'action_type']),
            models.Index(fields=['is_active', 'is_automatic']),
        ]


class HealingExecution(models.Model):
    """自愈执行"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    system = models.ForeignKey(SelfHealingSystem, on_delete=models.CASCADE, related_name='healing_executions')
    rule = models.ForeignKey(HealingRule, on_delete=models.CASCADE, related_name='rule_executions')
    action = models.ForeignKey(HealingAction, on_delete=models.CASCADE, related_name='action_executions')
    
    # 执行信息
    execution_id = models.CharField(max_length=100, unique=True, verbose_name='执行ID')
    trigger_type = models.CharField(max_length=50, verbose_name='触发类型', choices=[
        ('automatic', '自动触发'),
        ('manual', '手动触发'),
        ('scheduled', '定时触发'),
        ('api', 'API触发'),
    ])
    
    # 执行状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('pending', '待执行'),
        ('running', '执行中'),
        ('completed', '已完成'),
        ('failed', '失败'),
        ('cancelled', '已取消'),
        ('timeout', '超时'),
    ], default='pending')
    
    # 执行进度
    progress = models.FloatField(default=0, verbose_name='执行进度(%)')
    current_step = models.CharField(max_length=100, null=True, blank=True, verbose_name='当前步骤')
    
    # 执行结果
    result = models.JSONField(default=dict, verbose_name='执行结果')
    logs = models.TextField(null=True, blank=True, verbose_name='执行日志')
    error_message = models.TextField(null=True, blank=True, verbose_name='错误消息')
    
    # 时间信息
    started_at = models.DateTimeField(null=True, blank=True, verbose_name='开始时间')
    completed_at = models.DateTimeField(null=True, blank=True, verbose_name='完成时间')
    duration = models.FloatField(null=True, blank=True, verbose_name='执行时长(秒)')
    
    # 执行人
    triggered_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='triggered_healings', verbose_name='触发人')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '自愈执行'
        verbose_name_plural = '自愈执行'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['system', 'rule', 'action']),
            models.Index(fields=['status', 'started_at']),
            models.Index(fields=['triggered_by', 'trigger_type']),
        ]


class HealingIncident(models.Model):
    """自愈事件"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    system = models.ForeignKey(SelfHealingSystem, on_delete=models.CASCADE, related_name='healing_incidents')
    
    # 事件信息
    incident_type = models.CharField(max_length=50, verbose_name='事件类型', choices=[
        ('service_down', '服务宕机'),
        ('performance_degradation', '性能下降'),
        ('resource_exhaustion', '资源耗尽'),
        ('network_issue', '网络问题'),
        ('database_issue', '数据库问题'),
        ('security_breach', '安全漏洞'),
        ('configuration_error', '配置错误'),
        ('dependency_failure', '依赖失败'),
    ])
    
    # 事件内容
    title = models.CharField(max_length=200, verbose_name='事件标题')
    description = models.TextField(verbose_name='事件描述')
    severity = models.CharField(max_length=20, verbose_name='严重程度', choices=[
        ('low', '低'),
        ('medium', '中'),
        ('high', '高'),
        ('critical', '严重'),
    ], default='medium')
    
    # 事件状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('detected', '已检测'),
        ('analyzing', '分析中'),
        ('healing', '自愈中'),
        ('resolved', '已解决'),
        ('failed', '自愈失败'),
        ('escalated', '已升级'),
    ], default='detected')
    
    # 事件数据
    affected_services = models.JSONField(default=list, verbose_name='受影响服务')
    root_cause = models.TextField(null=True, blank=True, verbose_name='根本原因')
    healing_actions = models.JSONField(default=list, verbose_name='自愈动作')
    
    # 时间信息
    detected_at = models.DateTimeField(auto_now_add=True, verbose_name='检测时间')
    resolved_at = models.DateTimeField(null=True, blank=True, verbose_name='解决时间')
    duration = models.FloatField(null=True, blank=True, verbose_name='持续时间(分钟)')
    
    # 处理人
    assigned_to = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='assigned_incidents', verbose_name='负责人')
    resolved_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='resolved_incidents', verbose_name='解决人')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '自愈事件'
        verbose_name_plural = '自愈事件'
        ordering = ['-detected_at']
        indexes = [
            models.Index(fields=['system', 'incident_type']),
            models.Index(fields=['severity', 'status']),
            models.Index(fields=['detected_at', 'resolved_at']),
        ]


class HealingMetric(models.Model):
    """自愈指标"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    system = models.ForeignKey(SelfHealingSystem, on_delete=models.CASCADE, related_name='healing_metrics')
    
    # 指标信息
    metric_name = models.CharField(max_length=100, verbose_name='指标名称')
    metric_value = models.FloatField(verbose_name='指标值')
    metric_unit = models.CharField(max_length=20, verbose_name='单位')
    
    # 指标类型
    metric_type = models.CharField(max_length=50, verbose_name='指标类型', choices=[
        ('healing_time', '自愈时间'),
        ('success_rate', '成功率'),
        ('failure_rate', '失败率'),
        ('response_time', '响应时间'),
        ('recovery_time', '恢复时间'),
        ('incident_count', '事件数量'),
        ('healing_count', '自愈次数'),
        ('escalation_count', '升级次数'),
    ])
    
    # 指标标签
    tags = models.JSONField(default=dict, verbose_name='标签')
    
    # 时间信息
    timestamp = models.DateTimeField(auto_now_add=True, verbose_name='时间戳')
    
    class Meta:
        verbose_name = '自愈指标'
        verbose_name_plural = '自愈指标'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['system', 'metric_name']),
            models.Index(fields=['metric_type', 'timestamp']),
            models.Index(fields=['timestamp']),
        ]


class HealingLog(models.Model):
    """自愈日志"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    system = models.ForeignKey(SelfHealingSystem, on_delete=models.CASCADE, related_name='healing_logs')
    execution = models.ForeignKey(HealingExecution, on_delete=models.CASCADE, related_name='execution_logs', null=True, blank=True)
    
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
        verbose_name = '自愈日志'
        verbose_name_plural = '自愈日志'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['system', 'level']),
            models.Index(fields=['source', 'component']),
            models.Index(fields=['timestamp']),
        ]


class HealingKnowledge(models.Model):
    """自愈知识库"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField(max_length=200, verbose_name='知识标题')
    description = models.TextField(verbose_name='知识描述')
    
    # 知识分类
    category = models.CharField(max_length=50, verbose_name='知识分类', choices=[
        ('troubleshooting', '故障排除'),
        ('healing_procedures', '自愈流程'),
        ('best_practices', '最佳实践'),
        ('common_issues', '常见问题'),
        ('recovery_plans', '恢复计划'),
        ('prevention', '预防措施'),
        ('optimization', '优化建议'),
        ('lessons_learned', '经验教训'),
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
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_healing_knowledge')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '自愈知识库'
        verbose_name_plural = '自愈知识库'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['category', 'is_public']),
            models.Index(fields=['created_by', 'is_verified']),
            models.Index(fields=['view_count']),
        ]
