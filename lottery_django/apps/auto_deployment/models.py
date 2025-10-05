"""
自动化部署系统模型
"""
from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone
import uuid
import json

User = get_user_model()


class DeploymentPipeline(models.Model):
    """部署管道"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200, verbose_name='管道名称')
    description = models.TextField(verbose_name='管道描述')
    
    # 管道配置
    pipeline_type = models.CharField(max_length=50, verbose_name='管道类型', choices=[
        ('ci_cd', 'CI/CD'),
        ('blue_green', '蓝绿部署'),
        ('rolling', '滚动更新'),
        ('canary', '金丝雀部署'),
        ('feature_flag', '功能开关'),
        ('custom', '自定义'),
    ])
    
    # 管道步骤
    stages = models.JSONField(default=list, verbose_name='部署阶段')
    triggers = models.JSONField(default=list, verbose_name='触发器')
    conditions = models.JSONField(default=dict, verbose_name='条件配置')
    
    # 管道状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('draft', '草稿'),
        ('active', '活跃'),
        ('paused', '已暂停'),
        ('archived', '已归档'),
    ], default='draft')
    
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
        verbose_name = '部署管道'
        verbose_name_plural = '部署管道'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['pipeline_type', 'status']),
            models.Index(fields=['status', 'success_rate']),
        ]


class DeploymentStage(models.Model):
    """部署阶段"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    pipeline = models.ForeignKey(DeploymentPipeline, on_delete=models.CASCADE, related_name='pipeline_stages')
    
    # 阶段信息
    name = models.CharField(max_length=200, verbose_name='阶段名称')
    description = models.TextField(verbose_name='阶段描述')
    stage_type = models.CharField(max_length=50, verbose_name='阶段类型', choices=[
        ('build', '构建'),
        ('test', '测试'),
        ('security_scan', '安全扫描'),
        ('deploy', '部署'),
        ('verify', '验证'),
        ('rollback', '回滚'),
        ('cleanup', '清理'),
    ])
    
    # 阶段配置
    config = models.JSONField(default=dict, verbose_name='阶段配置')
    scripts = models.JSONField(default=list, verbose_name='执行脚本')
    environment = models.JSONField(default=dict, verbose_name='环境配置')
    
    # 阶段顺序
    order = models.IntegerField(verbose_name='执行顺序')
    is_parallel = models.BooleanField(default=False, verbose_name='是否并行')
    depends_on = models.JSONField(default=list, verbose_name='依赖阶段')
    
    # 阶段状态
    is_active = models.BooleanField(default=True, verbose_name='是否启用')
    timeout = models.IntegerField(default=3600, verbose_name='超时时间(秒)')
    retry_count = models.IntegerField(default=3, verbose_name='重试次数')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '部署阶段'
        verbose_name_plural = '部署阶段'
        ordering = ['order']
        indexes = [
            models.Index(fields=['pipeline', 'stage_type']),
            models.Index(fields=['order', 'is_active']),
        ]


class DeploymentExecution(models.Model):
    """部署执行"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    pipeline = models.ForeignKey(DeploymentPipeline, on_delete=models.CASCADE, related_name='executions')
    
    # 执行信息
    execution_id = models.CharField(max_length=100, unique=True, verbose_name='执行ID')
    trigger_type = models.CharField(max_length=50, verbose_name='触发类型', choices=[
        ('manual', '手动触发'),
        ('schedule', '定时触发'),
        ('webhook', 'Webhook触发'),
        ('git_push', 'Git推送'),
        ('api_call', 'API调用'),
    ])
    
    # 执行配置
    environment = models.CharField(max_length=50, verbose_name='环境', choices=[
        ('development', '开发环境'),
        ('staging', '测试环境'),
        ('production', '生产环境'),
    ])
    
    # 执行状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('pending', '待执行'),
        ('running', '执行中'),
        ('completed', '已完成'),
        ('failed', '失败'),
        ('cancelled', '已取消'),
        ('paused', '已暂停'),
    ], default='pending')
    
    # 执行进度
    progress = models.FloatField(default=0, verbose_name='执行进度(%)')
    current_stage = models.CharField(max_length=100, null=True, blank=True, verbose_name='当前阶段')
    
    # 执行结果
    result = models.JSONField(default=dict, verbose_name='执行结果')
    logs = models.TextField(null=True, blank=True, verbose_name='执行日志')
    error_message = models.TextField(null=True, blank=True, verbose_name='错误消息')
    
    # 时间信息
    started_at = models.DateTimeField(null=True, blank=True, verbose_name='开始时间')
    completed_at = models.DateTimeField(null=True, blank=True, verbose_name='完成时间')
    duration = models.FloatField(null=True, blank=True, verbose_name='执行时长(秒)')
    
    # 执行人
    triggered_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='triggered_deployments', verbose_name='触发人')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '部署执行'
        verbose_name_plural = '部署执行'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['pipeline', 'status']),
            models.Index(fields=['environment', 'status']),
            models.Index(fields=['triggered_by', 'started_at']),
        ]


class DeploymentArtifact(models.Model):
    """部署制品"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    execution = models.ForeignKey(DeploymentExecution, on_delete=models.CASCADE, related_name='artifacts')
    
    # 制品信息
    name = models.CharField(max_length=200, verbose_name='制品名称')
    artifact_type = models.CharField(max_length=50, verbose_name='制品类型', choices=[
        ('docker_image', 'Docker镜像'),
        ('jar_file', 'JAR文件'),
        ('war_file', 'WAR文件'),
        ('zip_file', 'ZIP文件'),
        ('tar_file', 'TAR文件'),
        ('binary', '二进制文件'),
        ('config', '配置文件'),
    ])
    
    # 制品配置
    version = models.CharField(max_length=50, verbose_name='版本')
    tag = models.CharField(max_length=100, verbose_name='标签')
    registry = models.CharField(max_length=200, verbose_name='仓库地址')
    
    # 制品文件
    file_path = models.CharField(max_length=500, verbose_name='文件路径')
    file_size = models.BigIntegerField(verbose_name='文件大小(字节)')
    checksum = models.CharField(max_length=100, verbose_name='校验和')
    
    # 制品状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('building', '构建中'),
        ('ready', '就绪'),
        ('deployed', '已部署'),
        ('failed', '失败'),
    ], default='building')
    
    # 时间信息
    built_at = models.DateTimeField(null=True, blank=True, verbose_name='构建时间')
    deployed_at = models.DateTimeField(null=True, blank=True, verbose_name='部署时间')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '部署制品'
        verbose_name_plural = '部署制品'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['execution', 'artifact_type']),
            models.Index(fields=['version', 'tag']),
            models.Index(fields=['status', 'built_at']),
        ]


class DeploymentEnvironment(models.Model):
    """部署环境"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200, verbose_name='环境名称')
    description = models.TextField(verbose_name='环境描述')
    
    # 环境配置
    environment_type = models.CharField(max_length=50, verbose_name='环境类型', choices=[
        ('development', '开发环境'),
        ('staging', '测试环境'),
        ('production', '生产环境'),
        ('preview', '预览环境'),
        ('custom', '自定义环境'),
    ])
    
    # 环境信息
    host = models.CharField(max_length=200, verbose_name='主机地址')
    port = models.IntegerField(verbose_name='端口')
    protocol = models.CharField(max_length=10, verbose_name='协议', choices=[
        ('http', 'HTTP'),
        ('https', 'HTTPS'),
        ('ssh', 'SSH'),
        ('ftp', 'FTP'),
    ], default='http')
    
    # 环境配置
    config = models.JSONField(default=dict, verbose_name='环境配置')
    variables = models.JSONField(default=dict, verbose_name='环境变量')
    secrets = models.JSONField(default=dict, verbose_name='密钥配置')
    
    # 环境状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('active', '活跃'),
        ('inactive', '非活跃'),
        ('maintenance', '维护中'),
        ('error', '错误'),
    ], default='active')
    
    # 环境统计
    deployment_count = models.IntegerField(default=0, verbose_name='部署次数')
    last_deployment = models.DateTimeField(null=True, blank=True, verbose_name='最后部署时间')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '部署环境'
        verbose_name_plural = '部署环境'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['environment_type', 'status']),
            models.Index(fields=['host', 'port']),
        ]


class DeploymentRollback(models.Model):
    """部署回滚"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    execution = models.ForeignKey(DeploymentExecution, on_delete=models.CASCADE, related_name='rollbacks')
    
    # 回滚信息
    rollback_type = models.CharField(max_length=50, verbose_name='回滚类型', choices=[
        ('automatic', '自动回滚'),
        ('manual', '手动回滚'),
        ('partial', '部分回滚'),
        ('full', '完全回滚'),
    ])
    
    # 回滚原因
    reason = models.CharField(max_length=200, verbose_name='回滚原因')
    description = models.TextField(verbose_name='回滚描述')
    
    # 回滚状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('pending', '待回滚'),
        ('running', '回滚中'),
        ('completed', '已完成'),
        ('failed', '失败'),
    ], default='pending')
    
    # 回滚配置
    target_version = models.CharField(max_length=50, verbose_name='目标版本')
    rollback_config = models.JSONField(default=dict, verbose_name='回滚配置')
    
    # 回滚结果
    result = models.JSONField(default=dict, verbose_name='回滚结果')
    error_message = models.TextField(null=True, blank=True, verbose_name='错误消息')
    
    # 时间信息
    started_at = models.DateTimeField(null=True, blank=True, verbose_name='开始时间')
    completed_at = models.DateTimeField(null=True, blank=True, verbose_name='完成时间')
    duration = models.FloatField(null=True, blank=True, verbose_name='回滚时长(秒)')
    
    # 执行人
    executed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='executed_rollbacks', verbose_name='执行人')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '部署回滚'
        verbose_name_plural = '部署回滚'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['execution', 'rollback_type']),
            models.Index(fields=['status', 'started_at']),
        ]


class DeploymentNotification(models.Model):
    """部署通知"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    execution = models.ForeignKey(DeploymentExecution, on_delete=models.CASCADE, related_name='notifications')
    
    # 通知信息
    notification_type = models.CharField(max_length=50, verbose_name='通知类型', choices=[
        ('start', '开始通知'),
        ('progress', '进度通知'),
        ('success', '成功通知'),
        ('failure', '失败通知'),
        ('rollback', '回滚通知'),
    ])
    
    # 通知内容
    title = models.CharField(max_length=200, verbose_name='通知标题')
    message = models.TextField(verbose_name='通知消息')
    
    # 通知配置
    channels = models.JSONField(default=list, verbose_name='通知渠道')
    recipients = models.JSONField(default=list, verbose_name='接收人')
    
    # 通知状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('pending', '待发送'),
        ('sent', '已发送'),
        ('failed', '发送失败'),
    ], default='pending')
    
    # 时间信息
    sent_at = models.DateTimeField(null=True, blank=True, verbose_name='发送时间')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    
    class Meta:
        verbose_name = '部署通知'
        verbose_name_plural = '部署通知'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['execution', 'notification_type']),
            models.Index(fields=['status', 'sent_at']),
        ]


class DeploymentMetric(models.Model):
    """部署指标"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    execution = models.ForeignKey(DeploymentExecution, on_delete=models.CASCADE, related_name='metrics')
    
    # 指标信息
    metric_name = models.CharField(max_length=100, verbose_name='指标名称')
    metric_value = models.FloatField(verbose_name='指标值')
    metric_unit = models.CharField(max_length=20, verbose_name='单位')
    
    # 指标类型
    metric_type = models.CharField(max_length=50, verbose_name='指标类型', choices=[
        ('deployment_time', '部署时间'),
        ('build_time', '构建时间'),
        ('test_time', '测试时间'),
        ('success_rate', '成功率'),
        ('failure_rate', '失败率'),
        ('rollback_rate', '回滚率'),
        ('performance', '性能指标'),
        ('quality', '质量指标'),
    ])
    
    # 时间信息
    timestamp = models.DateTimeField(auto_now_add=True, verbose_name='时间戳')
    
    class Meta:
        verbose_name = '部署指标'
        verbose_name_plural = '部署指标'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['execution', 'metric_name']),
            models.Index(fields=['metric_type', 'timestamp']),
        ]
