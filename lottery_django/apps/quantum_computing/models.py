"""
量子计算系统模型
"""
from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone
import uuid
import json

User = get_user_model()


class QuantumProcessor(models.Model):
    """量子处理器"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200, verbose_name='处理器名称')
    description = models.TextField(verbose_name='处理器描述')
    
    # 处理器信息
    processor_id = models.CharField(max_length=100, unique=True, verbose_name='处理器ID')
    processor_type = models.CharField(max_length=50, verbose_name='处理器类型', choices=[
        ('superconducting', '超导量子处理器'),
        ('trapped_ion', '离子阱量子处理器'),
        ('topological', '拓扑量子处理器'),
        ('photonic', '光子量子处理器'),
        ('neutral_atom', '中性原子量子处理器'),
        ('diamond_nv', '金刚石NV中心'),
        ('silicon', '硅量子点'),
        ('custom', '自定义量子处理器'),
    ])
    
    # 处理器配置
    qubit_count = models.IntegerField(verbose_name='量子比特数量')
    coherence_time = models.FloatField(verbose_name='相干时间(微秒)')
    gate_fidelity = models.FloatField(verbose_name='门保真度(%)')
    connectivity = models.JSONField(default=dict, verbose_name='连接性')
    
    # 处理器状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('online', '在线'),
        ('offline', '离线'),
        ('maintenance', '维护中'),
        ('error', '错误'),
        ('calibrating', '校准中'),
    ], default='offline')
    
    # 处理器位置
    location = models.CharField(max_length=200, verbose_name='位置')
    latitude = models.FloatField(null=True, blank=True, verbose_name='纬度')
    longitude = models.FloatField(null=True, blank=True, verbose_name='经度')
    altitude = models.FloatField(null=True, blank=True, verbose_name='海拔')
    
    # 处理器配置
    config = models.JSONField(default=dict, verbose_name='处理器配置')
    capabilities = models.JSONField(default=list, verbose_name='处理器能力')
    
    # 时间信息
    last_seen = models.DateTimeField(null=True, blank=True, verbose_name='最后在线时间')
    registered_at = models.DateTimeField(auto_now_add=True, verbose_name='注册时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    # 创建者
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_quantum_processors', verbose_name='创建者')
    
    class Meta:
        verbose_name = '量子处理器'
        verbose_name_plural = '量子处理器'
        ordering = ['-registered_at']
        indexes = [
            models.Index(fields=['processor_type', 'status']),
            models.Index(fields=['status', 'last_seen']),
            models.Index(fields=['created_by', 'registered_at']),
        ]


class QuantumAlgorithm(models.Model):
    """量子算法"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200, verbose_name='算法名称')
    description = models.TextField(verbose_name='算法描述')
    
    # 算法信息
    algorithm_type = models.CharField(max_length=50, verbose_name='算法类型', choices=[
        ('optimization', '优化算法'),
        ('simulation', '模拟算法'),
        ('machine_learning', '机器学习算法'),
        ('cryptography', '密码学算法'),
        ('search', '搜索算法'),
        ('factorization', '分解算法'),
        ('chemistry', '化学算法'),
        ('physics', '物理算法'),
        ('custom', '自定义算法'),
    ])
    
    # 算法配置
    qubit_requirements = models.IntegerField(verbose_name='所需量子比特数')
    gate_count = models.IntegerField(verbose_name='门数量')
    depth = models.IntegerField(verbose_name='电路深度')
    complexity = models.CharField(max_length=20, verbose_name='复杂度', choices=[
        ('polynomial', '多项式'),
        ('exponential', '指数'),
        ('logarithmic', '对数'),
        ('linear', '线性'),
        ('quadratic', '二次'),
        ('custom', '自定义'),
    ])
    
    # 算法状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('draft', '草稿'),
        ('implemented', '已实现'),
        ('tested', '已测试'),
        ('deployed', '已部署'),
        ('deprecated', '已弃用'),
    ], default='draft')
    
    # 算法配置
    implementation = models.TextField(verbose_name='算法实现')
    parameters = models.JSONField(default=dict, verbose_name='算法参数')
    requirements = models.JSONField(default=dict, verbose_name='算法要求')
    
    # 时间信息
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    # 创建者
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_quantum_algorithms', verbose_name='创建者')
    
    class Meta:
        verbose_name = '量子算法'
        verbose_name_plural = '量子算法'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['algorithm_type', 'status']),
            models.Index(fields=['status', 'created_at']),
            models.Index(fields=['created_by', 'created_at']),
        ]


class QuantumCircuit(models.Model):
    """量子电路"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    algorithm = models.ForeignKey(QuantumAlgorithm, on_delete=models.CASCADE, related_name='quantum_circuits')
    processor = models.ForeignKey(QuantumProcessor, on_delete=models.CASCADE, related_name='quantum_circuits')
    
    # 电路信息
    name = models.CharField(max_length=200, verbose_name='电路名称')
    description = models.TextField(verbose_name='电路描述')
    
    # 电路配置
    qubit_count = models.IntegerField(verbose_name='量子比特数')
    gate_count = models.IntegerField(verbose_name='门数量')
    depth = models.IntegerField(verbose_name='电路深度')
    
    # 电路状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('draft', '草稿'),
        ('compiled', '已编译'),
        ('optimized', '已优化'),
        ('deployed', '已部署'),
        ('running', '运行中'),
        ('completed', '已完成'),
        ('failed', '失败'),
    ], default='draft')
    
    # 电路配置
    circuit_data = models.JSONField(default=dict, verbose_name='电路数据')
    gates = models.JSONField(default=list, verbose_name='门列表')
    measurements = models.JSONField(default=list, verbose_name='测量列表')
    
    # 时间信息
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '量子电路'
        verbose_name_plural = '量子电路'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['algorithm', 'processor']),
            models.Index(fields=['status', 'created_at']),
        ]


class QuantumJob(models.Model):
    """量子任务"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    circuit = models.ForeignKey(QuantumCircuit, on_delete=models.CASCADE, related_name='quantum_jobs')
    processor = models.ForeignKey(QuantumProcessor, on_delete=models.CASCADE, related_name='quantum_jobs')
    
    # 任务信息
    name = models.CharField(max_length=200, verbose_name='任务名称')
    description = models.TextField(verbose_name='任务描述')
    
    # 任务配置
    shots = models.IntegerField(default=1000, verbose_name='运行次数')
    parameters = models.JSONField(default=dict, verbose_name='任务参数')
    input_data = models.JSONField(default=dict, verbose_name='输入数据')
    
    # 任务状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('pending', '待处理'),
        ('queued', '排队中'),
        ('running', '运行中'),
        ('completed', '已完成'),
        ('failed', '失败'),
        ('cancelled', '已取消'),
    ], default='pending')
    
    # 任务结果
    result = models.JSONField(default=dict, verbose_name='任务结果')
    measurements = models.JSONField(default=list, verbose_name='测量结果')
    execution_time = models.FloatField(null=True, blank=True, verbose_name='执行时间(秒)')
    
    # 时间信息
    submitted_at = models.DateTimeField(auto_now_add=True, verbose_name='提交时间')
    started_at = models.DateTimeField(null=True, blank=True, verbose_name='开始时间')
    completed_at = models.DateTimeField(null=True, blank=True, verbose_name='完成时间')
    
    # 创建者
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_quantum_jobs', verbose_name='创建者')
    
    class Meta:
        verbose_name = '量子任务'
        verbose_name_plural = '量子任务'
        ordering = ['-submitted_at']
        indexes = [
            models.Index(fields=['circuit', 'processor']),
            models.Index(fields=['status', 'submitted_at']),
            models.Index(fields=['created_by', 'submitted_at']),
        ]


class QuantumGate(models.Model):
    """量子门"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100, verbose_name='门名称')
    description = models.TextField(verbose_name='门描述')
    
    # 门信息
    gate_type = models.CharField(max_length=50, verbose_name='门类型', choices=[
        ('single_qubit', '单量子比特门'),
        ('two_qubit', '双量子比特门'),
        ('multi_qubit', '多量子比特门'),
        ('measurement', '测量门'),
        ('custom', '自定义门'),
    ])
    
    # 门配置
    qubit_count = models.IntegerField(verbose_name='量子比特数')
    parameters = models.JSONField(default=dict, verbose_name='门参数')
    matrix = models.JSONField(default=dict, verbose_name='门矩阵')
    
    # 门状态
    is_active = models.BooleanField(default=True, verbose_name='是否启用')
    is_standard = models.BooleanField(default=False, verbose_name='是否标准')
    
    # 时间信息
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '量子门'
        verbose_name_plural = '量子门'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['gate_type', 'is_active']),
            models.Index(fields=['is_standard', 'is_active']),
        ]


class QuantumState(models.Model):
    """量子状态"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    job = models.ForeignKey(QuantumJob, on_delete=models.CASCADE, related_name='quantum_states')
    
    # 状态信息
    state_type = models.CharField(max_length=50, verbose_name='状态类型', choices=[
        ('initial', '初始状态'),
        ('intermediate', '中间状态'),
        ('final', '最终状态'),
        ('measurement', '测量状态'),
        ('custom', '自定义状态'),
    ])
    
    # 状态数据
    state_vector = models.JSONField(default=dict, verbose_name='状态向量')
    density_matrix = models.JSONField(default=dict, verbose_name='密度矩阵')
    probabilities = models.JSONField(default=dict, verbose_name='概率分布')
    
    # 状态质量
    fidelity = models.FloatField(null=True, blank=True, verbose_name='保真度')
    purity = models.FloatField(null=True, blank=True, verbose_name='纯度')
    entanglement = models.FloatField(null=True, blank=True, verbose_name='纠缠度')
    
    # 时间信息
    timestamp = models.DateTimeField(auto_now_add=True, verbose_name='时间戳')
    
    class Meta:
        verbose_name = '量子状态'
        verbose_name_plural = '量子状态'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['job', 'state_type']),
            models.Index(fields=['timestamp']),
        ]


class QuantumError(models.Model):
    """量子错误"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    processor = models.ForeignKey(QuantumProcessor, on_delete=models.CASCADE, related_name='quantum_errors')
    
    # 错误信息
    error_type = models.CharField(max_length=50, verbose_name='错误类型', choices=[
        ('decoherence', '退相干'),
        ('gate_error', '门错误'),
        ('readout_error', '读出错误'),
        ('crosstalk', '串扰'),
        ('calibration_error', '校准错误'),
        ('hardware_error', '硬件错误'),
        ('software_error', '软件错误'),
        ('custom', '自定义错误'),
    ])
    
    # 错误内容
    title = models.CharField(max_length=200, verbose_name='错误标题')
    message = models.TextField(verbose_name='错误消息')
    severity = models.CharField(max_length=20, verbose_name='严重程度', choices=[
        ('low', '低'),
        ('medium', '中'),
        ('high', '高'),
        ('critical', '严重'),
    ], default='medium')
    
    # 错误状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('active', '活跃'),
        ('acknowledged', '已确认'),
        ('resolved', '已解决'),
        ('suppressed', '已抑制'),
    ], default='active')
    
    # 错误数据
    error_data = models.JSONField(default=dict, verbose_name='错误数据')
    context = models.JSONField(default=dict, verbose_name='错误上下文')
    
    # 时间信息
    triggered_at = models.DateTimeField(auto_now_add=True, verbose_name='触发时间')
    acknowledged_at = models.DateTimeField(null=True, blank=True, verbose_name='确认时间')
    resolved_at = models.DateTimeField(null=True, blank=True, verbose_name='解决时间')
    
    # 处理人
    acknowledged_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='acknowledged_quantum_errors', verbose_name='确认人')
    resolved_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='resolved_quantum_errors', verbose_name='解决人')
    
    class Meta:
        verbose_name = '量子错误'
        verbose_name_plural = '量子错误'
        ordering = ['-triggered_at']
        indexes = [
            models.Index(fields=['processor', 'error_type']),
            models.Index(fields=['severity', 'status']),
            models.Index(fields=['triggered_at']),
        ]


class QuantumMetric(models.Model):
    """量子指标"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    processor = models.ForeignKey(QuantumProcessor, on_delete=models.CASCADE, related_name='quantum_metrics')
    
    # 指标信息
    metric_name = models.CharField(max_length=100, verbose_name='指标名称')
    metric_value = models.FloatField(verbose_name='指标值')
    metric_unit = models.CharField(max_length=20, verbose_name='单位')
    
    # 指标类型
    metric_type = models.CharField(max_length=50, verbose_name='指标类型', choices=[
        ('fidelity', '保真度'),
        ('coherence_time', '相干时间'),
        ('gate_fidelity', '门保真度'),
        ('readout_fidelity', '读出保真度'),
        ('crosstalk', '串扰'),
        ('noise', '噪声'),
        ('temperature', '温度'),
        ('magnetic_field', '磁场'),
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
            models.Index(fields=['processor', 'metric_name']),
            models.Index(fields=['metric_type', 'timestamp']),
            models.Index(fields=['timestamp']),
        ]


class QuantumLog(models.Model):
    """量子日志"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    processor = models.ForeignKey(QuantumProcessor, on_delete=models.CASCADE, related_name='quantum_logs')
    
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
            models.Index(fields=['processor', 'level']),
            models.Index(fields=['source', 'component']),
            models.Index(fields=['timestamp']),
        ]
