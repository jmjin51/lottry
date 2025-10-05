"""
传感器管理系统模型
"""
from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone
import uuid
import json

User = get_user_model()


class SensorNetwork(models.Model):
    """传感器网络"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200, verbose_name='网络名称')
    description = models.TextField(verbose_name='网络描述')
    
    # 网络信息
    network_type = models.CharField(max_length=50, verbose_name='网络类型', choices=[
        ('wifi', 'WiFi网络'),
        ('bluetooth', '蓝牙网络'),
        ('zigbee', 'Zigbee网络'),
        ('zwave', 'Z-Wave网络'),
        ('lora', 'LoRa网络'),
        ('nb_iot', 'NB-IoT网络'),
        ('cellular', '蜂窝网络'),
        ('ethernet', '以太网'),
        ('custom', '自定义网络'),
    ])
    
    # 网络配置
    config = models.JSONField(default=dict, verbose_name='网络配置')
    security_config = models.JSONField(default=dict, verbose_name='安全配置')
    
    # 网络状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('active', '活跃'),
        ('inactive', '非活跃'),
        ('maintenance', '维护中'),
        ('error', '错误'),
    ], default='active')
    
    # 网络统计
    sensor_count = models.IntegerField(default=0, verbose_name='传感器数量')
    data_points = models.BigIntegerField(default=0, verbose_name='数据点数量')
    last_activity = models.DateTimeField(null=True, blank=True, verbose_name='最后活动时间')
    
    # 时间信息
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    # 创建者
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_sensor_networks', verbose_name='创建者')
    
    class Meta:
        verbose_name = '传感器网络'
        verbose_name_plural = '传感器网络'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['network_type', 'status']),
            models.Index(fields=['status', 'last_activity']),
            models.Index(fields=['created_by', 'created_at']),
        ]


class SensorType(models.Model):
    """传感器类型"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200, verbose_name='传感器类型名称')
    description = models.TextField(verbose_name='传感器类型描述')
    
    # 类型信息
    category = models.CharField(max_length=50, verbose_name='分类', choices=[
        ('environmental', '环境传感器'),
        ('motion', '运动传感器'),
        ('biometric', '生物传感器'),
        ('chemical', '化学传感器'),
        ('optical', '光学传感器'),
        ('acoustic', '声学传感器'),
        ('magnetic', '磁场传感器'),
        ('electrical', '电学传感器'),
        ('mechanical', '力学传感器'),
        ('custom', '自定义传感器'),
    ])
    
    # 类型配置
    measurement_unit = models.CharField(max_length=20, verbose_name='测量单位')
    measurement_range = models.JSONField(default=dict, verbose_name='测量范围')
    accuracy = models.FloatField(verbose_name='精度')
    resolution = models.FloatField(verbose_name='分辨率')
    
    # 类型状态
    is_active = models.BooleanField(default=True, verbose_name='是否启用')
    is_standard = models.BooleanField(default=False, verbose_name='是否标准')
    
    # 时间信息
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '传感器类型'
        verbose_name_plural = '传感器类型'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['category', 'is_active']),
            models.Index(fields=['is_standard', 'is_active']),
        ]


class SensorDevice(models.Model):
    """传感器设备"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    network = models.ForeignKey(SensorNetwork, on_delete=models.CASCADE, related_name='sensor_devices')
    sensor_type = models.ForeignKey(SensorType, on_delete=models.CASCADE, related_name='sensor_devices')
    
    # 设备信息
    device_id = models.CharField(max_length=100, unique=True, verbose_name='设备ID')
    name = models.CharField(max_length=200, verbose_name='设备名称')
    description = models.TextField(verbose_name='设备描述')
    
    # 设备配置
    manufacturer = models.CharField(max_length=100, verbose_name='制造商')
    model = models.CharField(max_length=100, verbose_name='型号')
    serial_number = models.CharField(max_length=100, verbose_name='序列号')
    firmware_version = models.CharField(max_length=50, verbose_name='固件版本')
    
    # 设备状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('online', '在线'),
        ('offline', '离线'),
        ('maintenance', '维护中'),
        ('error', '错误'),
        ('sleeping', '休眠'),
    ], default='offline')
    
    # 设备位置
    location = models.CharField(max_length=200, verbose_name='位置')
    latitude = models.FloatField(null=True, blank=True, verbose_name='纬度')
    longitude = models.FloatField(null=True, blank=True, verbose_name='经度')
    altitude = models.FloatField(null=True, blank=True, verbose_name='海拔')
    
    # 设备配置
    config = models.JSONField(default=dict, verbose_name='设备配置')
    calibration_data = models.JSONField(default=dict, verbose_name='校准数据')
    
    # 设备统计
    data_count = models.BigIntegerField(default=0, verbose_name='数据数量')
    last_data_time = models.DateTimeField(null=True, blank=True, verbose_name='最后数据时间')
    
    # 时间信息
    last_seen = models.DateTimeField(null=True, blank=True, verbose_name='最后在线时间')
    registered_at = models.DateTimeField(auto_now_add=True, verbose_name='注册时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    # 创建者
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_sensor_devices', verbose_name='创建者')
    
    class Meta:
        verbose_name = '传感器设备'
        verbose_name_plural = '传感器设备'
        ordering = ['-registered_at']
        indexes = [
            models.Index(fields=['network', 'sensor_type']),
            models.Index(fields=['status', 'last_seen']),
            models.Index(fields=['created_by', 'registered_at']),
        ]


class SensorReading(models.Model):
    """传感器读数"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    device = models.ForeignKey(SensorDevice, on_delete=models.CASCADE, related_name='sensor_readings')
    
    # 读数信息
    value = models.FloatField(verbose_name='数值')
    unit = models.CharField(max_length=20, verbose_name='单位')
    quality = models.CharField(max_length=20, verbose_name='数据质量', choices=[
        ('excellent', '优秀'),
        ('good', '良好'),
        ('fair', '一般'),
        ('poor', '较差'),
        ('bad', '不良'),
        ('unknown', '未知'),
    ], default='good')
    
    # 读数标签
    tags = models.JSONField(default=dict, verbose_name='标签')
    metadata = models.JSONField(default=dict, verbose_name='元数据')
    
    # 时间信息
    timestamp = models.DateTimeField(auto_now_add=True, verbose_name='时间戳')
    
    class Meta:
        verbose_name = '传感器读数'
        verbose_name_plural = '传感器读数'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['device', 'timestamp']),
            models.Index(fields=['quality', 'timestamp']),
            models.Index(fields=['timestamp']),
        ]


class SensorThreshold(models.Model):
    """传感器阈值"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    device = models.ForeignKey(SensorDevice, on_delete=models.CASCADE, related_name='sensor_thresholds')
    
    # 阈值信息
    threshold_type = models.CharField(max_length=50, verbose_name='阈值类型', choices=[
        ('min', '最小值'),
        ('max', '最大值'),
        ('range', '范围'),
        ('deviation', '偏差'),
        ('trend', '趋势'),
        ('custom', '自定义'),
    ])
    
    # 阈值配置
    min_value = models.FloatField(null=True, blank=True, verbose_name='最小值')
    max_value = models.FloatField(null=True, blank=True, verbose_name='最大值')
    threshold_value = models.FloatField(null=True, blank=True, verbose_name='阈值')
    tolerance = models.FloatField(default=0, verbose_name='容差')
    
    # 阈值状态
    is_active = models.BooleanField(default=True, verbose_name='是否启用')
    alert_enabled = models.BooleanField(default=True, verbose_name='是否启用告警')
    
    # 阈值统计
    violation_count = models.IntegerField(default=0, verbose_name='违规次数')
    last_violation = models.DateTimeField(null=True, blank=True, verbose_name='最后违规时间')
    
    # 时间信息
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '传感器阈值'
        verbose_name_plural = '传感器阈值'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['device', 'threshold_type']),
            models.Index(fields=['is_active', 'alert_enabled']),
        ]


class SensorAlert(models.Model):
    """传感器告警"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    device = models.ForeignKey(SensorDevice, on_delete=models.CASCADE, related_name='sensor_alerts')
    threshold = models.ForeignKey(SensorThreshold, on_delete=models.CASCADE, related_name='sensor_alerts')
    
    # 告警信息
    alert_type = models.CharField(max_length=50, verbose_name='告警类型', choices=[
        ('threshold_exceeded', '阈值超限'),
        ('device_offline', '设备离线'),
        ('data_anomaly', '数据异常'),
        ('calibration_needed', '需要校准'),
        ('battery_low', '电量低'),
        ('maintenance_required', '需要维护'),
        ('communication_error', '通信错误'),
        ('custom', '自定义告警'),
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
    alert_data = models.JSONField(default=dict, verbose_name='告警数据')
    context = models.JSONField(default=dict, verbose_name='告警上下文')
    
    # 时间信息
    triggered_at = models.DateTimeField(auto_now_add=True, verbose_name='触发时间')
    acknowledged_at = models.DateTimeField(null=True, blank=True, verbose_name='确认时间')
    resolved_at = models.DateTimeField(null=True, blank=True, verbose_name='解决时间')
    
    # 处理人
    acknowledged_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='acknowledged_sensor_alerts', verbose_name='确认人')
    resolved_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='resolved_sensor_alerts', verbose_name='解决人')
    
    class Meta:
        verbose_name = '传感器告警'
        verbose_name_plural = '传感器告警'
        ordering = ['-triggered_at']
        indexes = [
            models.Index(fields=['device', 'alert_type']),
            models.Index(fields=['severity', 'status']),
            models.Index(fields=['triggered_at']),
        ]


class SensorCalibration(models.Model):
    """传感器校准"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    device = models.ForeignKey(SensorDevice, on_delete=models.CASCADE, related_name='sensor_calibrations')
    
    # 校准信息
    calibration_type = models.CharField(max_length=50, verbose_name='校准类型', choices=[
        ('zero', '零点校准'),
        ('span', '量程校准'),
        ('linearity', '线性校准'),
        ('temperature', '温度校准'),
        ('humidity', '湿度校准'),
        ('pressure', '压力校准'),
        ('full', '全量程校准'),
        ('custom', '自定义校准'),
    ])
    
    # 校准数据
    reference_value = models.FloatField(verbose_name='参考值')
    measured_value = models.FloatField(verbose_name='测量值')
    calibration_factor = models.FloatField(verbose_name='校准因子')
    offset = models.FloatField(verbose_name='偏移量')
    
    # 校准结果
    accuracy = models.FloatField(verbose_name='精度')
    precision = models.FloatField(verbose_name='精确度')
    drift = models.FloatField(verbose_name='漂移')
    
    # 校准状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('pending', '待校准'),
        ('in_progress', '校准中'),
        ('completed', '已完成'),
        ('failed', '失败'),
    ], default='pending')
    
    # 时间信息
    calibrated_at = models.DateTimeField(auto_now_add=True, verbose_name='校准时间')
    next_calibration = models.DateTimeField(null=True, blank=True, verbose_name='下次校准时间')
    
    # 校准人
    calibrated_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sensor_calibrations', verbose_name='校准人')
    
    class Meta:
        verbose_name = '传感器校准'
        verbose_name_plural = '传感器校准'
        ordering = ['-calibrated_at']
        indexes = [
            models.Index(fields=['device', 'calibration_type']),
            models.Index(fields=['status', 'calibrated_at']),
            models.Index(fields=['calibrated_by', 'calibrated_at']),
        ]


class SensorMaintenance(models.Model):
    """传感器维护"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    device = models.ForeignKey(SensorDevice, on_delete=models.CASCADE, related_name='sensor_maintenances')
    
    # 维护信息
    maintenance_type = models.CharField(max_length=50, verbose_name='维护类型', choices=[
        ('preventive', '预防性维护'),
        ('corrective', '纠正性维护'),
        ('predictive', '预测性维护'),
        ('emergency', '紧急维护'),
        ('routine', '例行维护'),
        ('upgrade', '升级维护'),
        ('replacement', '更换维护'),
        ('custom', '自定义维护'),
    ])
    
    # 维护内容
    title = models.CharField(max_length=200, verbose_name='维护标题')
    description = models.TextField(verbose_name='维护描述')
    tasks = models.JSONField(default=list, verbose_name='维护任务')
    
    # 维护状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('scheduled', '已安排'),
        ('in_progress', '进行中'),
        ('completed', '已完成'),
        ('cancelled', '已取消'),
        ('overdue', '逾期'),
    ], default='scheduled')
    
    # 维护结果
    result = models.TextField(null=True, blank=True, verbose_name='维护结果')
    notes = models.TextField(null=True, blank=True, verbose_name='维护备注')
    
    # 时间信息
    scheduled_at = models.DateTimeField(verbose_name='计划时间')
    started_at = models.DateTimeField(null=True, blank=True, verbose_name='开始时间')
    completed_at = models.DateTimeField(null=True, blank=True, verbose_name='完成时间')
    duration = models.FloatField(null=True, blank=True, verbose_name='维护时长(小时)')
    
    # 维护人
    assigned_to = models.ForeignKey(User, on_delete=models.CASCADE, related_name='assigned_maintenances', verbose_name='维护人')
    
    class Meta:
        verbose_name = '传感器维护'
        verbose_name_plural = '传感器维护'
        ordering = ['-scheduled_at']
        indexes = [
            models.Index(fields=['device', 'maintenance_type']),
            models.Index(fields=['status', 'scheduled_at']),
            models.Index(fields=['assigned_to', 'scheduled_at']),
        ]


class SensorMetric(models.Model):
    """传感器指标"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    device = models.ForeignKey(SensorDevice, on_delete=models.CASCADE, related_name='sensor_metrics')
    
    # 指标信息
    metric_name = models.CharField(max_length=100, verbose_name='指标名称')
    metric_value = models.FloatField(verbose_name='指标值')
    metric_unit = models.CharField(max_length=20, verbose_name='单位')
    
    # 指标类型
    metric_type = models.CharField(max_length=50, verbose_name='指标类型', choices=[
        ('data_quality', '数据质量'),
        ('accuracy', '准确率'),
        ('precision', '精确度'),
        ('availability', '可用性'),
        ('uptime', '运行时间'),
        ('error_rate', '错误率'),
        ('response_time', '响应时间'),
        ('throughput', '吞吐量'),
        ('custom', '自定义指标'),
    ])
    
    # 指标标签
    tags = models.JSONField(default=dict, verbose_name='标签')
    
    # 时间信息
    timestamp = models.DateTimeField(auto_now_add=True, verbose_name='时间戳')
    
    class Meta:
        verbose_name = '传感器指标'
        verbose_name_plural = '传感器指标'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['device', 'metric_name']),
            models.Index(fields=['metric_type', 'timestamp']),
            models.Index(fields=['timestamp']),
        ]


class SensorLog(models.Model):
    """传感器日志"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    device = models.ForeignKey(SensorDevice, on_delete=models.CASCADE, related_name='sensor_logs')
    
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
        verbose_name = '传感器日志'
        verbose_name_plural = '传感器日志'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['device', 'level']),
            models.Index(fields=['source', 'component']),
            models.Index(fields=['timestamp']),
        ]
