"""
设备管理系统模型
"""
from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone
import uuid
import json

User = get_user_model()


class DeviceCategory(models.Model):
    """设备分类"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200, verbose_name='分类名称')
    description = models.TextField(verbose_name='分类描述')
    
    # 分类信息
    category_type = models.CharField(max_length=50, verbose_name='分类类型', choices=[
        ('hardware', '硬件设备'),
        ('software', '软件设备'),
        ('network', '网络设备'),
        ('storage', '存储设备'),
        ('computing', '计算设备'),
        ('sensor', '传感器设备'),
        ('actuator', '执行器设备'),
        ('gateway', '网关设备'),
        ('custom', '自定义设备'),
    ])
    
    # 分类配置
    config = models.JSONField(default=dict, verbose_name='分类配置')
    attributes = models.JSONField(default=list, verbose_name='属性列表')
    
    # 分类状态
    is_active = models.BooleanField(default=True, verbose_name='是否启用')
    is_standard = models.BooleanField(default=False, verbose_name='是否标准')
    
    # 时间信息
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '设备分类'
        verbose_name_plural = '设备分类'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['category_type', 'is_active']),
            models.Index(fields=['is_standard', 'is_active']),
        ]


class DeviceModel(models.Model):
    """设备型号"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    category = models.ForeignKey(DeviceCategory, on_delete=models.CASCADE, related_name='device_models')
    
    # 型号信息
    name = models.CharField(max_length=200, verbose_name='型号名称')
    description = models.TextField(verbose_name='型号描述')
    model_number = models.CharField(max_length=100, verbose_name='型号编号')
    
    # 制造商信息
    manufacturer = models.CharField(max_length=100, verbose_name='制造商')
    brand = models.CharField(max_length=100, verbose_name='品牌')
    
    # 型号配置
    specifications = models.JSONField(default=dict, verbose_name='规格参数')
    capabilities = models.JSONField(default=list, verbose_name='设备能力')
    requirements = models.JSONField(default=dict, verbose_name='系统要求')
    
    # 型号状态
    is_active = models.BooleanField(default=True, verbose_name='是否启用')
    is_standard = models.BooleanField(default=False, verbose_name='是否标准')
    
    # 时间信息
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '设备型号'
        verbose_name_plural = '设备型号'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['category', 'manufacturer']),
            models.Index(fields=['is_active', 'is_standard']),
        ]


class Device(models.Model):
    """设备"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    category = models.ForeignKey(DeviceCategory, on_delete=models.CASCADE, related_name='devices')
    model = models.ForeignKey(DeviceModel, on_delete=models.CASCADE, related_name='devices')
    
    # 设备信息
    name = models.CharField(max_length=200, verbose_name='设备名称')
    description = models.TextField(verbose_name='设备描述')
    device_id = models.CharField(max_length=100, unique=True, verbose_name='设备ID')
    serial_number = models.CharField(max_length=100, verbose_name='序列号')
    
    # 设备配置
    config = models.JSONField(default=dict, verbose_name='设备配置')
    attributes = models.JSONField(default=dict, verbose_name='设备属性')
    
    # 设备状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('active', '活跃'),
        ('inactive', '非活跃'),
        ('maintenance', '维护中'),
        ('error', '错误'),
        ('retired', '已退役'),
    ], default='active')
    
    # 设备位置
    location = models.CharField(max_length=200, verbose_name='位置')
    latitude = models.FloatField(null=True, blank=True, verbose_name='纬度')
    longitude = models.FloatField(null=True, blank=True, verbose_name='经度')
    altitude = models.FloatField(null=True, blank=True, verbose_name='海拔')
    
    # 设备统计
    usage_count = models.IntegerField(default=0, verbose_name='使用次数')
    last_used = models.DateTimeField(null=True, blank=True, verbose_name='最后使用时间')
    
    # 时间信息
    purchased_at = models.DateTimeField(null=True, blank=True, verbose_name='购买时间')
    installed_at = models.DateTimeField(null=True, blank=True, verbose_name='安装时间')
    last_maintenance = models.DateTimeField(null=True, blank=True, verbose_name='最后维护时间')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    # 创建者
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_devices', verbose_name='创建者')
    
    class Meta:
        verbose_name = '设备'
        verbose_name_plural = '设备'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['category', 'model']),
            models.Index(fields=['status', 'last_used']),
            models.Index(fields=['created_by', 'created_at']),
        ]


class DeviceAttribute(models.Model):
    """设备属性"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    device = models.ForeignKey(Device, on_delete=models.CASCADE, related_name='device_attributes')
    
    # 属性信息
    name = models.CharField(max_length=100, verbose_name='属性名称')
    value = models.TextField(verbose_name='属性值')
    data_type = models.CharField(max_length=20, verbose_name='数据类型', choices=[
        ('string', '字符串'),
        ('integer', '整数'),
        ('float', '浮点数'),
        ('boolean', '布尔值'),
        ('json', 'JSON'),
        ('date', '日期'),
        ('datetime', '日期时间'),
    ])
    
    # 属性配置
    is_required = models.BooleanField(default=False, verbose_name='是否必需')
    is_readonly = models.BooleanField(default=False, verbose_name='是否只读')
    is_public = models.BooleanField(default=True, verbose_name='是否公开')
    
    # 时间信息
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '设备属性'
        verbose_name_plural = '设备属性'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['device', 'name']),
            models.Index(fields=['is_required', 'is_public']),
        ]


class DeviceStatus(models.Model):
    """设备状态"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    device = models.ForeignKey(Device, on_delete=models.CASCADE, related_name='device_statuses')
    
    # 状态信息
    status_type = models.CharField(max_length=50, verbose_name='状态类型', choices=[
        ('operational', '运行状态'),
        ('performance', '性能状态'),
        ('health', '健康状态'),
        ('security', '安全状态'),
        ('network', '网络状态'),
        ('power', '电源状态'),
        ('temperature', '温度状态'),
        ('custom', '自定义状态'),
    ])
    
    # 状态数据
    status_value = models.CharField(max_length=100, verbose_name='状态值')
    status_data = models.JSONField(default=dict, verbose_name='状态数据')
    
    # 状态质量
    quality = models.CharField(max_length=20, verbose_name='状态质量', choices=[
        ('excellent', '优秀'),
        ('good', '良好'),
        ('fair', '一般'),
        ('poor', '较差'),
        ('bad', '不良'),
        ('unknown', '未知'),
    ], default='good')
    
    # 时间信息
    timestamp = models.DateTimeField(auto_now_add=True, verbose_name='时间戳')
    
    class Meta:
        verbose_name = '设备状态'
        verbose_name_plural = '设备状态'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['device', 'status_type']),
            models.Index(fields=['quality', 'timestamp']),
            models.Index(fields=['timestamp']),
        ]


class DeviceMaintenance(models.Model):
    """设备维护"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    device = models.ForeignKey(Device, on_delete=models.CASCADE, related_name='device_maintenances')
    
    # 维护信息
    maintenance_type = models.CharField(max_length=50, verbose_name='维护类型', choices=[
        ('preventive', '预防性维护'),
        ('corrective', '纠正性维护'),
        ('predictive', '预测性维护'),
        ('emergency', '紧急维护'),
        ('routine', '例行维护'),
        ('upgrade', '升级维护'),
        ('replacement', '更换维护'),
        ('inspection', '检查维护'),
        ('cleaning', '清洁维护'),
        ('calibration', '校准维护'),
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
    recommendations = models.TextField(null=True, blank=True, verbose_name='维护建议')
    
    # 时间信息
    scheduled_at = models.DateTimeField(verbose_name='计划时间')
    started_at = models.DateTimeField(null=True, blank=True, verbose_name='开始时间')
    completed_at = models.DateTimeField(null=True, blank=True, verbose_name='完成时间')
    duration = models.FloatField(null=True, blank=True, verbose_name='维护时长(小时)')
    
    # 维护人
    assigned_to = models.ForeignKey(User, on_delete=models.CASCADE, related_name='assigned_maintenances', verbose_name='维护人')
    
    class Meta:
        verbose_name = '设备维护'
        verbose_name_plural = '设备维护'
        ordering = ['-scheduled_at']
        indexes = [
            models.Index(fields=['device', 'maintenance_type']),
            models.Index(fields=['status', 'scheduled_at']),
            models.Index(fields=['assigned_to', 'scheduled_at']),
        ]


class DeviceAlert(models.Model):
    """设备告警"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    device = models.ForeignKey(Device, on_delete=models.CASCADE, related_name='device_alerts')
    
    # 告警信息
    alert_type = models.CharField(max_length=50, verbose_name='告警类型', choices=[
        ('device_offline', '设备离线'),
        ('performance_degradation', '性能下降'),
        ('hardware_failure', '硬件故障'),
        ('software_error', '软件错误'),
        ('network_issue', '网络问题'),
        ('power_issue', '电源问题'),
        ('temperature_high', '温度过高'),
        ('maintenance_due', '维护到期'),
        ('security_breach', '安全漏洞'),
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
    acknowledged_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='acknowledged_device_alerts', verbose_name='确认人')
    resolved_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='resolved_device_alerts', verbose_name='解决人')
    
    class Meta:
        verbose_name = '设备告警'
        verbose_name_plural = '设备告警'
        ordering = ['-triggered_at']
        indexes = [
            models.Index(fields=['device', 'alert_type']),
            models.Index(fields=['severity', 'status']),
            models.Index(fields=['triggered_at']),
        ]


class DeviceUsage(models.Model):
    """设备使用"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    device = models.ForeignKey(Device, on_delete=models.CASCADE, related_name='device_usages')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='device_usages')
    
    # 使用信息
    usage_type = models.CharField(max_length=50, verbose_name='使用类型', choices=[
        ('checkout', '借出'),
        ('return', '归还'),
        ('reservation', '预约'),
        ('maintenance', '维护'),
        ('testing', '测试'),
        ('training', '培训'),
        ('custom', '自定义使用'),
    ])
    
    # 使用内容
    purpose = models.CharField(max_length=200, verbose_name='使用目的')
    description = models.TextField(verbose_name='使用描述')
    
    # 使用状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('active', '活跃'),
        ('completed', '已完成'),
        ('cancelled', '已取消'),
        ('overdue', '逾期'),
    ], default='active')
    
    # 时间信息
    started_at = models.DateTimeField(verbose_name='开始时间')
    ended_at = models.DateTimeField(null=True, blank=True, verbose_name='结束时间')
    duration = models.FloatField(null=True, blank=True, verbose_name='使用时长(小时)')
    
    # 使用结果
    result = models.TextField(null=True, blank=True, verbose_name='使用结果')
    notes = models.TextField(null=True, blank=True, verbose_name='使用备注')
    
    class Meta:
        verbose_name = '设备使用'
        verbose_name_plural = '设备使用'
        ordering = ['-started_at']
        indexes = [
            models.Index(fields=['device', 'user']),
            models.Index(fields=['usage_type', 'status']),
            models.Index(fields=['started_at', 'ended_at']),
        ]


class DeviceMetric(models.Model):
    """设备指标"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    device = models.ForeignKey(Device, on_delete=models.CASCADE, related_name='device_metrics')
    
    # 指标信息
    metric_name = models.CharField(max_length=100, verbose_name='指标名称')
    metric_value = models.FloatField(verbose_name='指标值')
    metric_unit = models.CharField(max_length=20, verbose_name='单位')
    
    # 指标类型
    metric_type = models.CharField(max_length=50, verbose_name='指标类型', choices=[
        ('performance', '性能指标'),
        ('usage', '使用指标'),
        ('health', '健康指标'),
        ('security', '安全指标'),
        ('network', '网络指标'),
        ('power', '电源指标'),
        ('temperature', '温度指标'),
        ('custom', '自定义指标'),
    ])
    
    # 指标标签
    tags = models.JSONField(default=dict, verbose_name='标签')
    
    # 时间信息
    timestamp = models.DateTimeField(auto_now_add=True, verbose_name='时间戳')
    
    class Meta:
        verbose_name = '设备指标'
        verbose_name_plural = '设备指标'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['device', 'metric_name']),
            models.Index(fields=['metric_type', 'timestamp']),
            models.Index(fields=['timestamp']),
        ]


class DeviceLog(models.Model):
    """设备日志"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    device = models.ForeignKey(Device, on_delete=models.CASCADE, related_name='device_logs')
    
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
        verbose_name = '设备日志'
        verbose_name_plural = '设备日志'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['device', 'level']),
            models.Index(fields=['source', 'component']),
            models.Index(fields=['timestamp']),
        ]
