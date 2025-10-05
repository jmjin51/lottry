"""
量子加密系统模型
"""
from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone
import uuid
import json

User = get_user_model()


class QuantumKey(models.Model):
    """量子密钥"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200, verbose_name='密钥名称')
    description = models.TextField(verbose_name='密钥描述')
    
    # 密钥信息
    key_type = models.CharField(max_length=50, verbose_name='密钥类型', choices=[
        ('bb84', 'BB84协议'),
        ('e91', 'E91协议'),
        ('sarg04', 'SARG04协议'),
        ('coherent', '相干态协议'),
        ('squeezed', '压缩态协议'),
        ('continuous_variable', '连续变量协议'),
        ('discrete_variable', '离散变量协议'),
        ('custom', '自定义协议'),
    ])
    
    # 密钥配置
    key_length = models.IntegerField(verbose_name='密钥长度(比特)')
    key_data = models.TextField(verbose_name='密钥数据')
    key_hash = models.CharField(max_length=64, verbose_name='密钥哈希')
    
    # 密钥状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('generated', '已生成'),
        ('distributed', '已分发'),
        ('used', '已使用'),
        ('expired', '已过期'),
        ('revoked', '已撤销'),
    ], default='generated')
    
    # 密钥配置
    parameters = models.JSONField(default=dict, verbose_name='密钥参数')
    security_level = models.CharField(max_length=20, verbose_name='安全级别', choices=[
        ('low', '低'),
        ('medium', '中'),
        ('high', '高'),
        ('critical', '严重'),
    ], default='medium')
    
    # 时间信息
    generated_at = models.DateTimeField(auto_now_add=True, verbose_name='生成时间')
    expires_at = models.DateTimeField(null=True, blank=True, verbose_name='过期时间')
    used_at = models.DateTimeField(null=True, blank=True, verbose_name='使用时间')
    
    # 创建者
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_quantum_keys', verbose_name='创建者')
    
    class Meta:
        verbose_name = '量子密钥'
        verbose_name_plural = '量子密钥'
        ordering = ['-generated_at']
        indexes = [
            models.Index(fields=['key_type', 'status']),
            models.Index(fields=['status', 'generated_at']),
            models.Index(fields=['created_by', 'generated_at']),
        ]


class QuantumChannel(models.Model):
    """量子信道"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200, verbose_name='信道名称')
    description = models.TextField(verbose_name='信道描述')
    
    # 信道信息
    channel_type = models.CharField(max_length=50, verbose_name='信道类型', choices=[
        ('fiber', '光纤信道'),
        ('free_space', '自由空间信道'),
        ('satellite', '卫星信道'),
        ('underwater', '水下信道'),
        ('terrestrial', '地面信道'),
        ('custom', '自定义信道'),
    ])
    
    # 信道配置
    source_location = models.CharField(max_length=200, verbose_name='源位置')
    destination_location = models.CharField(max_length=200, verbose_name='目标位置')
    distance = models.FloatField(verbose_name='距离(公里)')
    attenuation = models.FloatField(verbose_name='衰减(dB)')
    
    # 信道状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('active', '活跃'),
        ('inactive', '非活跃'),
        ('maintenance', '维护中'),
        ('error', '错误'),
    ], default='active')
    
    # 信道配置
    config = models.JSONField(default=dict, verbose_name='信道配置')
    capabilities = models.JSONField(default=list, verbose_name='信道能力')
    
    # 时间信息
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    # 创建者
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_quantum_channels', verbose_name='创建者')
    
    class Meta:
        verbose_name = '量子信道'
        verbose_name_plural = '量子信道'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['channel_type', 'status']),
            models.Index(fields=['status', 'created_at']),
            models.Index(fields=['created_by', 'created_at']),
        ]


class QuantumProtocol(models.Model):
    """量子协议"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200, verbose_name='协议名称')
    description = models.TextField(verbose_name='协议描述')
    
    # 协议信息
    protocol_type = models.CharField(max_length=50, verbose_name='协议类型', choices=[
        ('key_distribution', '密钥分发'),
        ('key_agreement', '密钥协商'),
        ('secure_communication', '安全通信'),
        ('quantum_teleportation', '量子隐形传态'),
        ('quantum_dense_coding', '量子密集编码'),
        ('quantum_authentication', '量子认证'),
        ('quantum_signature', '量子签名'),
        ('custom', '自定义协议'),
    ])
    
    # 协议配置
    protocol_version = models.CharField(max_length=20, verbose_name='协议版本')
    security_parameters = models.JSONField(default=dict, verbose_name='安全参数')
    performance_metrics = models.JSONField(default=dict, verbose_name='性能指标')
    
    # 协议状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('draft', '草稿'),
        ('implemented', '已实现'),
        ('tested', '已测试'),
        ('deployed', '已部署'),
        ('deprecated', '已弃用'),
    ], default='draft')
    
    # 协议配置
    implementation = models.TextField(verbose_name='协议实现')
    parameters = models.JSONField(default=dict, verbose_name='协议参数')
    requirements = models.JSONField(default=dict, verbose_name='协议要求')
    
    # 时间信息
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    # 创建者
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_quantum_protocols', verbose_name='创建者')
    
    class Meta:
        verbose_name = '量子协议'
        verbose_name_plural = '量子协议'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['protocol_type', 'status']),
            models.Index(fields=['status', 'created_at']),
            models.Index(fields=['created_by', 'created_at']),
        ]


class QuantumSession(models.Model):
    """量子会话"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    protocol = models.ForeignKey(QuantumProtocol, on_delete=models.CASCADE, related_name='quantum_sessions')
    channel = models.ForeignKey(QuantumChannel, on_delete=models.CASCADE, related_name='quantum_sessions')
    
    # 会话信息
    session_id = models.CharField(max_length=100, unique=True, verbose_name='会话ID')
    session_type = models.CharField(max_length=50, verbose_name='会话类型', choices=[
        ('key_distribution', '密钥分发'),
        ('secure_communication', '安全通信'),
        ('quantum_teleportation', '量子隐形传态'),
        ('quantum_authentication', '量子认证'),
        ('custom', '自定义会话'),
    ])
    
    # 会话配置
    participants = models.JSONField(default=list, verbose_name='参与者')
    session_parameters = models.JSONField(default=dict, verbose_name='会话参数')
    security_level = models.CharField(max_length=20, verbose_name='安全级别', choices=[
        ('low', '低'),
        ('medium', '中'),
        ('high', '高'),
        ('critical', '严重'),
    ], default='medium')
    
    # 会话状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('initiated', '已发起'),
        ('established', '已建立'),
        ('active', '活跃'),
        ('completed', '已完成'),
        ('failed', '失败'),
        ('terminated', '已终止'),
    ], default='initiated')
    
    # 会话结果
    result = models.JSONField(default=dict, verbose_name='会话结果')
    performance_metrics = models.JSONField(default=dict, verbose_name='性能指标')
    
    # 时间信息
    started_at = models.DateTimeField(auto_now_add=True, verbose_name='开始时间')
    established_at = models.DateTimeField(null=True, blank=True, verbose_name='建立时间')
    completed_at = models.DateTimeField(null=True, blank=True, verbose_name='完成时间')
    duration = models.FloatField(null=True, blank=True, verbose_name='会话时长(秒)')
    
    # 创建者
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_quantum_sessions', verbose_name='创建者')
    
    class Meta:
        verbose_name = '量子会话'
        verbose_name_plural = '量子会话'
        ordering = ['-started_at']
        indexes = [
            models.Index(fields=['protocol', 'channel']),
            models.Index(fields=['status', 'started_at']),
            models.Index(fields=['created_by', 'started_at']),
        ]


class QuantumMessage(models.Model):
    """量子消息"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    session = models.ForeignKey(QuantumSession, on_delete=models.CASCADE, related_name='quantum_messages')
    
    # 消息信息
    message_type = models.CharField(max_length=50, verbose_name='消息类型', choices=[
        ('key_exchange', '密钥交换'),
        ('encrypted_data', '加密数据'),
        ('quantum_state', '量子状态'),
        ('control_signal', '控制信号'),
        ('authentication', '认证消息'),
        ('custom', '自定义消息'),
    ])
    
    # 消息内容
    content = models.TextField(verbose_name='消息内容')
    encrypted_content = models.TextField(null=True, blank=True, verbose_name='加密内容')
    message_hash = models.CharField(max_length=64, verbose_name='消息哈希')
    
    # 消息状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('pending', '待发送'),
        ('sent', '已发送'),
        ('received', '已接收'),
        ('processed', '已处理'),
        ('failed', '失败'),
    ], default='pending')
    
    # 消息配置
    parameters = models.JSONField(default=dict, verbose_name='消息参数')
    metadata = models.JSONField(default=dict, verbose_name='消息元数据')
    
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
            models.Index(fields=['session', 'message_type']),
            models.Index(fields=['status', 'created_at']),
            models.Index(fields=['sender', 'created_at']),
        ]


class QuantumSecurity(models.Model):
    """量子安全"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    session = models.ForeignKey(QuantumSession, on_delete=models.CASCADE, related_name='quantum_security')
    
    # 安全信息
    security_type = models.CharField(max_length=50, verbose_name='安全类型', choices=[
        ('eavesdropping_detection', '窃听检测'),
        ('key_validation', '密钥验证'),
        ('integrity_check', '完整性检查'),
        ('authentication', '认证'),
        ('authorization', '授权'),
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
            models.Index(fields=['session', 'security_type']),
            models.Index(fields=['status', 'threat_level']),
            models.Index(fields=['detected_at']),
        ]


class QuantumAttack(models.Model):
    """量子攻击"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    session = models.ForeignKey(QuantumSession, on_delete=models.CASCADE, related_name='quantum_attacks')
    
    # 攻击信息
    attack_type = models.CharField(max_length=50, verbose_name='攻击类型', choices=[
        ('eavesdropping', '窃听攻击'),
        ('intercept_resend', '拦截重发攻击'),
        ('photon_number_splitting', '光子数分离攻击'),
        ('trojan_horse', '木马攻击'),
        ('man_in_the_middle', '中间人攻击'),
        ('denial_of_service', '拒绝服务攻击'),
        ('custom', '自定义攻击'),
    ])
    
    # 攻击内容
    title = models.CharField(max_length=200, verbose_name='攻击标题')
    description = models.TextField(verbose_name='攻击描述')
    severity = models.CharField(max_length=20, verbose_name='严重程度', choices=[
        ('low', '低'),
        ('medium', '中'),
        ('high', '高'),
        ('critical', '严重'),
    ], default='medium')
    
    # 攻击状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('detected', '已检测'),
        ('analyzed', '已分析'),
        ('mitigated', '已缓解'),
        ('blocked', '已阻止'),
        ('ongoing', '进行中'),
    ], default='detected')
    
    # 攻击数据
    attack_data = models.JSONField(default=dict, verbose_name='攻击数据')
    countermeasures = models.JSONField(default=list, verbose_name='应对措施')
    
    # 时间信息
    detected_at = models.DateTimeField(auto_now_add=True, verbose_name='检测时间')
    mitigated_at = models.DateTimeField(null=True, blank=True, verbose_name='缓解时间')
    blocked_at = models.DateTimeField(null=True, blank=True, verbose_name='阻止时间')
    
    class Meta:
        verbose_name = '量子攻击'
        verbose_name_plural = '量子攻击'
        ordering = ['-detected_at']
        indexes = [
            models.Index(fields=['session', 'attack_type']),
            models.Index(fields=['severity', 'status']),
            models.Index(fields=['detected_at']),
        ]


class QuantumMetric(models.Model):
    """量子指标"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    session = models.ForeignKey(QuantumSession, on_delete=models.CASCADE, related_name='quantum_metrics')
    
    # 指标信息
    metric_name = models.CharField(max_length=100, verbose_name='指标名称')
    metric_value = models.FloatField(verbose_name='指标值')
    metric_unit = models.CharField(max_length=20, verbose_name='单位')
    
    # 指标类型
    metric_type = models.CharField(max_length=50, verbose_name='指标类型', choices=[
        ('key_rate', '密钥率'),
        ('error_rate', '错误率'),
        ('security_level', '安全级别'),
        ('channel_loss', '信道损耗'),
        ('noise_level', '噪声级别'),
        ('fidelity', '保真度'),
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
            models.Index(fields=['session', 'metric_name']),
            models.Index(fields=['metric_type', 'timestamp']),
            models.Index(fields=['timestamp']),
        ]


class QuantumLog(models.Model):
    """量子日志"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    session = models.ForeignKey(QuantumSession, on_delete=models.CASCADE, related_name='quantum_logs')
    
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
            models.Index(fields=['session', 'level']),
            models.Index(fields=['source', 'component']),
            models.Index(fields=['timestamp']),
        ]
