"""
量子通信系统模型
"""
from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone
import uuid
import json

User = get_user_model()


class QuantumCommunication(models.Model):
    """量子通信"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200, verbose_name='通信名称')
    description = models.TextField(verbose_name='通信描述')
    
    # 通信信息
    communication_type = models.CharField(max_length=50, verbose_name='通信类型', choices=[
        ('quantum_teleportation', '量子隐形传态'),
        ('quantum_dense_coding', '量子密集编码'),
        ('quantum_superdense_coding', '量子超密集编码'),
        ('quantum_entanglement', '量子纠缠'),
        ('quantum_communication', '量子通信'),
        ('quantum_synchronization', '量子同步'),
        ('custom', '自定义通信'),
    ])
    
    # 通信配置
    source_node = models.CharField(max_length=100, verbose_name='源节点')
    destination_node = models.CharField(max_length=100, verbose_name='目标节点')
    communication_channel = models.CharField(max_length=100, verbose_name='通信信道')
    
    # 通信状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('initiated', '已发起'),
        ('established', '已建立'),
        ('active', '活跃'),
        ('completed', '已完成'),
        ('failed', '失败'),
        ('terminated', '已终止'),
    ], default='initiated')
    
    # 通信配置
    parameters = models.JSONField(default=dict, verbose_name='通信参数')
    security_config = models.JSONField(default=dict, verbose_name='安全配置')
    
    # 时间信息
    started_at = models.DateTimeField(auto_now_add=True, verbose_name='开始时间')
    established_at = models.DateTimeField(null=True, blank=True, verbose_name='建立时间')
    completed_at = models.DateTimeField(null=True, blank=True, verbose_name='完成时间')
    duration = models.FloatField(null=True, blank=True, verbose_name='通信时长(秒)')
    
    # 创建者
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_quantum_communications', verbose_name='创建者')
    
    class Meta:
        verbose_name = '量子通信'
        verbose_name_plural = '量子通信'
        ordering = ['-started_at']
        indexes = [
            models.Index(fields=['communication_type', 'status']),
            models.Index(fields=['status', 'started_at']),
            models.Index(fields=['created_by', 'started_at']),
        ]


class QuantumMessage(models.Model):
    """量子消息"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    communication = models.ForeignKey(QuantumCommunication, on_delete=models.CASCADE, related_name='quantum_messages')
    
    # 消息信息
    message_type = models.CharField(max_length=50, verbose_name='消息类型', choices=[
        ('quantum_state', '量子状态'),
        ('classical_data', '经典数据'),
        ('control_signal', '控制信号'),
        ('entanglement', '纠缠信息'),
        ('teleportation', '隐形传态信息'),
        ('custom', '自定义消息'),
    ])
    
    # 消息内容
    content = models.TextField(verbose_name='消息内容')
    quantum_state = models.JSONField(default=dict, verbose_name='量子状态')
    classical_data = models.JSONField(default=dict, verbose_name='经典数据')
    
    # 消息状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('pending', '待发送'),
        ('sent', '已发送'),
        ('received', '已接收'),
        ('processed', '已处理'),
        ('failed', '失败'),
    ], default='pending')
    
    # 消息配置
    priority = models.CharField(max_length=20, verbose_name='优先级', choices=[
        ('low', '低'),
        ('medium', '中'),
        ('high', '高'),
        ('critical', '严重'),
    ], default='medium')
    
    # 时间信息
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    sent_at = models.DateTimeField(null=True, blank=True, verbose_name='发送时间')
    received_at = models.DateTimeField(null=True, blank=True, verbose_name='接收时间')
    processed_at = models.DateTimeField(null=True, blank=True, verbose_name='处理时间')
    
    # 发送者
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sent_quantum_messages', verbose_name='发送者')
    
    class Meta:
        verbose_name = '量子消息'
        verbose_name_plural = '量子消息'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['communication', 'message_type']),
            models.Index(fields=['status', 'created_at']),
            models.Index(fields=['sender', 'created_at']),
        ]


class QuantumEntanglement(models.Model):
    """量子纠缠"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    communication = models.ForeignKey(QuantumCommunication, on_delete=models.CASCADE, related_name='quantum_entanglements')
    
    # 纠缠信息
    entanglement_type = models.CharField(max_length=50, verbose_name='纠缠类型', choices=[
        ('bell_state', '贝尔态'),
        ('ghz_state', 'GHZ态'),
        ('w_state', 'W态'),
        ('cluster_state', '簇态'),
        ('graph_state', '图态'),
        ('custom', '自定义纠缠'),
    ])
    
    # 纠缠配置
    qubit_count = models.IntegerField(verbose_name='量子比特数')
    entanglement_strength = models.FloatField(verbose_name='纠缠强度')
    coherence_time = models.FloatField(verbose_name='相干时间(微秒)')
    
    # 纠缠状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('created', '已创建'),
        ('distributed', '已分发'),
        ('active', '活跃'),
        ('decohered', '退相干'),
        ('destroyed', '已销毁'),
    ], default='created')
    
    # 纠缠数据
    entanglement_data = models.JSONField(default=dict, verbose_name='纠缠数据')
    measurement_results = models.JSONField(default=list, verbose_name='测量结果')
    
    # 时间信息
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    distributed_at = models.DateTimeField(null=True, blank=True, verbose_name='分发时间')
    destroyed_at = models.DateTimeField(null=True, blank=True, verbose_name='销毁时间')
    
    class Meta:
        verbose_name = '量子纠缠'
        verbose_name_plural = '量子纠缠'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['communication', 'entanglement_type']),
            models.Index(fields=['status', 'created_at']),
        ]


class QuantumTeleportation(models.Model):
    """量子隐形传态"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    communication = models.ForeignKey(QuantumCommunication, on_delete=models.CASCADE, related_name='quantum_teleportations')
    
    # 隐形传态信息
    teleportation_type = models.CharField(max_length=50, verbose_name='隐形传态类型', choices=[
        ('quantum_teleportation', '量子隐形传态'),
        ('classical_teleportation', '经典隐形传态'),
        ('hybrid_teleportation', '混合隐形传态'),
        ('custom', '自定义隐形传态'),
    ])
    
    # 隐形传态配置
    source_qubit = models.IntegerField(verbose_name='源量子比特')
    target_qubit = models.IntegerField(verbose_name='目标量子比特')
    fidelity = models.FloatField(verbose_name='保真度')
    
    # 隐形传态状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('initiated', '已发起'),
        ('in_progress', '进行中'),
        ('completed', '已完成'),
        ('failed', '失败'),
    ], default='initiated')
    
    # 隐形传态数据
    teleportation_data = models.JSONField(default=dict, verbose_name='隐形传态数据')
    measurement_results = models.JSONField(default=list, verbose_name='测量结果')
    
    # 时间信息
    started_at = models.DateTimeField(auto_now_add=True, verbose_name='开始时间')
    completed_at = models.DateTimeField(null=True, blank=True, verbose_name='完成时间')
    duration = models.FloatField(null=True, blank=True, verbose_name='隐形传态时长(秒)')
    
    class Meta:
        verbose_name = '量子隐形传态'
        verbose_name_plural = '量子隐形传态'
        ordering = ['-started_at']
        indexes = [
            models.Index(fields=['communication', 'teleportation_type']),
            models.Index(fields=['status', 'started_at']),
        ]


class QuantumSynchronization(models.Model):
    """量子同步"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    communication = models.ForeignKey(QuantumCommunication, on_delete=models.CASCADE, related_name='quantum_synchronizations')
    
    # 同步信息
    synchronization_type = models.CharField(max_length=50, verbose_name='同步类型', choices=[
        ('quantum_synchronization', '量子同步'),
        ('classical_synchronization', '经典同步'),
        ('hybrid_synchronization', '混合同步'),
        ('custom', '自定义同步'),
    ])
    
    # 同步配置
    synchronization_nodes = models.JSONField(default=list, verbose_name='同步节点')
    synchronization_algorithm = models.CharField(max_length=50, verbose_name='同步算法', choices=[
        ('consensus', '共识算法'),
        ('leader_election', '领导者选举'),
        ('clock_synchronization', '时钟同步'),
        ('custom', '自定义算法'),
    ])
    
    # 同步状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('initiated', '已发起'),
        ('synchronizing', '同步中'),
        ('synchronized', '已同步'),
        ('failed', '失败'),
    ], default='initiated')
    
    # 同步数据
    synchronization_data = models.JSONField(default=dict, verbose_name='同步数据')
    synchronization_metrics = models.JSONField(default=dict, verbose_name='同步指标')
    
    # 时间信息
    started_at = models.DateTimeField(auto_now_add=True, verbose_name='开始时间')
    synchronized_at = models.DateTimeField(null=True, blank=True, verbose_name='同步时间')
    duration = models.FloatField(null=True, blank=True, verbose_name='同步时长(秒)')
    
    class Meta:
        verbose_name = '量子同步'
        verbose_name_plural = '量子同步'
        ordering = ['-started_at']
        indexes = [
            models.Index(fields=['communication', 'synchronization_type']),
            models.Index(fields=['status', 'started_at']),
        ]


class QuantumSecurity(models.Model):
    """量子安全"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    communication = models.ForeignKey(QuantumCommunication, on_delete=models.CASCADE, related_name='quantum_security')
    
    # 安全信息
    security_type = models.CharField(max_length=50, verbose_name='安全类型', choices=[
        ('quantum_key_distribution', '量子密钥分发'),
        ('quantum_authentication', '量子认证'),
        ('quantum_encryption', '量子加密'),
        ('quantum_signature', '量子签名'),
        ('quantum_verification', '量子验证'),
        ('custom', '自定义安全'),
    ])
    
    # 安全配置
    security_level = models.CharField(max_length=20, verbose_name='安全级别', choices=[
        ('low', '低'),
        ('medium', '中'),
        ('high', '高'),
        ('critical', '严重'),
    ], default='medium')
    
    # 安全状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('active', '活跃'),
        ('violated', '违规'),
        ('compromised', '泄露'),
        ('secure', '安全'),
    ], default='active')
    
    # 安全数据
    security_data = models.JSONField(default=dict, verbose_name='安全数据')
    threat_level = models.CharField(max_length=20, verbose_name='威胁级别', choices=[
        ('low', '低'),
        ('medium', '中'),
        ('high', '高'),
        ('critical', '严重'),
    ], default='low')
    
    # 时间信息
    detected_at = models.DateTimeField(auto_now_add=True, verbose_name='检测时间')
    resolved_at = models.DateTimeField(null=True, blank=True, verbose_name='解决时间')
    
    class Meta:
        verbose_name = '量子安全'
        verbose_name_plural = '量子安全'
        ordering = ['-detected_at']
        indexes = [
            models.Index(fields=['communication', 'security_type']),
            models.Index(fields=['status', 'threat_level']),
            models.Index(fields=['detected_at']),
        ]


class QuantumMetric(models.Model):
    """量子指标"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    communication = models.ForeignKey(QuantumCommunication, on_delete=models.CASCADE, related_name='quantum_metrics')
    
    # 指标信息
    metric_name = models.CharField(max_length=100, verbose_name='指标名称')
    metric_value = models.FloatField(verbose_name='指标值')
    metric_unit = models.CharField(max_length=20, verbose_name='单位')
    
    # 指标类型
    metric_type = models.CharField(max_length=50, verbose_name='指标类型', choices=[
        ('fidelity', '保真度'),
        ('coherence_time', '相干时间'),
        ('entanglement_strength', '纠缠强度'),
        ('communication_rate', '通信速率'),
        ('error_rate', '错误率'),
        ('security_level', '安全级别'),
        ('custom', '自定义指标'),
    ])
    
    # 指标标签
    tags = models.JSONField(default=dict, verbose_name='标签')
    
    # 时间信息
    timestamp = models.DateTimeField(auto_now_add=True, verbose_name='时间戳')
    
    class Meta:
        verbose_name = '量子指标'
        verbose_name_plural = '量子指标'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['communication', 'metric_name']),
            models.Index(fields=['metric_type', 'timestamp']),
            models.Index(fields=['timestamp']),
        ]


class QuantumLog(models.Model):
    """量子日志"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    communication = models.ForeignKey(QuantumCommunication, on_delete=models.CASCADE, related_name='quantum_logs')
    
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
        verbose_name = '量子日志'
        verbose_name_plural = '量子日志'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['communication', 'level']),
            models.Index(fields=['source', 'component']),
            models.Index(fields=['timestamp']),
        ]
