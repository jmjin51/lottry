"""
物联网系统模型
"""
from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone
import uuid
import json

User = get_user_model()


class IoTDevice(models.Model):
    """物联网设备"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200, verbose_name='设备名称')
    description = models.TextField(verbose_name='设备描述')
    
    # 设备信息
    device_id = models.CharField(max_length=100, unique=True, verbose_name='设备ID')
    device_type = models.CharField(max_length=50, verbose_name='设备类型', choices=[
        ('sensor', '传感器'),
        ('actuator', '执行器'),
        ('gateway', '网关'),
        ('controller', '控制器'),
        ('monitor', '监控器'),
        ('tracker', '追踪器'),
        ('camera', '摄像头'),
        ('custom', '自定义设备'),
    ])
    
    # 设备配置
    manufacturer = models.CharField(max_length=100, verbose_name='制造商')
    model = models.CharField(max_length=100, verbose_name='型号')
    firmware_version = models.CharField(max_length=50, verbose_name='固件版本')
    hardware_version = models.CharField(max_length=50, verbose_name='硬件版本')
    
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
    capabilities = models.JSONField(default=list, verbose_name='设备能力')
    
    # 时间信息
    last_seen = models.DateTimeField(null=True, blank=True, verbose_name='最后在线时间')
    registered_at = models.DateTimeField(auto_now_add=True, verbose_name='注册时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    # 创建者
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_devices', verbose_name='创建者')
    
    class Meta:
        verbose_name = '物联网设备'
        verbose_name_plural = '物联网设备'
        ordering = ['-registered_at']
        indexes = [
            models.Index(fields=['device_type', 'status']),
            models.Index(fields=['status', 'last_seen']),
            models.Index(fields=['created_by', 'registered_at']),
        ]


class Sensor(models.Model):
    """传感器"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    device = models.ForeignKey(IoTDevice, on_delete=models.CASCADE, related_name='sensors')
    
    # 传感器信息
    name = models.CharField(max_length=200, verbose_name='传感器名称')
    sensor_type = models.CharField(max_length=50, verbose_name='传感器类型', choices=[
        ('temperature', '温度传感器'),
        ('humidity', '湿度传感器'),
        ('pressure', '压力传感器'),
        ('light', '光照传感器'),
        ('motion', '运动传感器'),
        ('sound', '声音传感器'),
        ('vibration', '振动传感器'),
        ('gas', '气体传感器'),
        ('magnetic', '磁场传感器'),
        ('proximity', '接近传感器'),
        ('custom', '自定义传感器'),
    ])
    
    # 传感器配置
    unit = models.CharField(max_length=20, verbose_name='单位')
    min_value = models.FloatField(null=True, blank=True, verbose_name='最小值')
    max_value = models.FloatField(null=True, blank=True, verbose_name='最大值')
    precision = models.IntegerField(default=2, verbose_name='精度')
    
    # 传感器状态
    is_active = models.BooleanField(default=True, verbose_name='是否启用')
    calibration_data = models.JSONField(default=dict, verbose_name='校准数据')
    
    # 时间信息
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '传感器'
        verbose_name_plural = '传感器'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['device', 'sensor_type']),
            models.Index(fields=['is_active', 'sensor_type']),
        ]


class SensorData(models.Model):
    """传感器数据"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    sensor = models.ForeignKey(Sensor, on_delete=models.CASCADE, related_name='sensor_data')
    
    # 数据信息
    value = models.FloatField(verbose_name='数值')
    unit = models.CharField(max_length=20, verbose_name='单位')
    quality = models.CharField(max_length=20, verbose_name='数据质量', choices=[
        ('good', '良好'),
        ('warning', '警告'),
        ('bad', '不良'),
        ('unknown', '未知'),
    ], default='good')
    
    # 数据标签
    tags = models.JSONField(default=dict, verbose_name='标签')
    metadata = models.JSONField(default=dict, verbose_name='元数据')
    
    # 时间信息
    timestamp = models.DateTimeField(auto_now_add=True, verbose_name='时间戳')
    
    class Meta:
        verbose_name = '传感器数据'
        verbose_name_plural = '传感器数据'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['sensor', 'timestamp']),
            models.Index(fields=['quality', 'timestamp']),
            models.Index(fields=['timestamp']),
        ]


class Actuator(models.Model):
    """执行器"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    device = models.ForeignKey(IoTDevice, on_delete=models.CASCADE, related_name='actuators')
    
    # 执行器信息
    name = models.CharField(max_length=200, verbose_name='执行器名称')
    actuator_type = models.CharField(max_length=50, verbose_name='执行器类型', choices=[
        ('relay', '继电器'),
        ('motor', '电机'),
        ('valve', '阀门'),
        ('switch', '开关'),
        ('led', 'LED灯'),
        ('buzzer', '蜂鸣器'),
        ('servo', '舵机'),
        ('stepper', '步进电机'),
        ('pump', '泵'),
        ('fan', '风扇'),
        ('heater', '加热器'),
        ('cooler', '冷却器'),
        ('custom', '自定义执行器'),
    ])
    
    # 执行器配置
    control_type = models.CharField(max_length=20, verbose_name='控制类型', choices=[
        ('digital', '数字控制'),
        ('analog', '模拟控制'),
        ('pwm', 'PWM控制'),
        ('serial', '串口控制'),
        ('network', '网络控制'),
    ])
    
    # 执行器状态
    is_active = models.BooleanField(default=True, verbose_name='是否启用')
    current_state = models.JSONField(default=dict, verbose_name='当前状态')
    control_parameters = models.JSONField(default=dict, verbose_name='控制参数')
    
    # 时间信息
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '执行器'
        verbose_name_plural = '执行器'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['device', 'actuator_type']),
            models.Index(fields=['is_active', 'actuator_type']),
        ]


class ActuatorCommand(models.Model):
    """执行器命令"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    actuator = models.ForeignKey(Actuator, on_delete=models.CASCADE, related_name='commands')
    
    # 命令信息
    command_type = models.CharField(max_length=50, verbose_name='命令类型', choices=[
        ('turn_on', '开启'),
        ('turn_off', '关闭'),
        ('set_value', '设置值'),
        ('toggle', '切换'),
        ('reset', '重置'),
        ('calibrate', '校准'),
        ('custom', '自定义命令'),
    ])
    
    # 命令内容
    command_data = models.JSONField(default=dict, verbose_name='命令数据')
    parameters = models.JSONField(default=dict, verbose_name='参数')
    
    # 命令状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('pending', '待执行'),
        ('executing', '执行中'),
        ('completed', '已完成'),
        ('failed', '失败'),
        ('cancelled', '已取消'),
    ], default='pending')
    
    # 执行结果
    result = models.JSONField(default=dict, verbose_name='执行结果')
    error_message = models.TextField(null=True, blank=True, verbose_name='错误消息')
    
    # 时间信息
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    executed_at = models.DateTimeField(null=True, blank=True, verbose_name='执行时间')
    completed_at = models.DateTimeField(null=True, blank=True, verbose_name='完成时间')
    
    # 创建者
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_commands', verbose_name='创建者')
    
    class Meta:
        verbose_name = '执行器命令'
        verbose_name_plural = '执行器命令'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['actuator', 'command_type']),
            models.Index(fields=['status', 'created_at']),
            models.Index(fields=['created_by', 'created_at']),
        ]


class IoTGateway(models.Model):
    """物联网网关"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200, verbose_name='网关名称')
    description = models.TextField(verbose_name='网关描述')
    
    # 网关信息
    gateway_id = models.CharField(max_length=100, unique=True, verbose_name='网关ID')
    gateway_type = models.CharField(max_length=50, verbose_name='网关类型', choices=[
        ('wifi', 'WiFi网关'),
        ('ethernet', '以太网网关'),
        ('cellular', '蜂窝网关'),
        ('bluetooth', '蓝牙网关'),
        ('zigbee', 'Zigbee网关'),
        ('zwave', 'Z-Wave网关'),
        ('lora', 'LoRa网关'),
        ('nb_iot', 'NB-IoT网关'),
        ('custom', '自定义网关'),
    ])
    
    # 网关配置
    ip_address = models.GenericIPAddressField(null=True, blank=True, verbose_name='IP地址')
    mac_address = models.CharField(max_length=17, null=True, blank=True, verbose_name='MAC地址')
    port = models.IntegerField(default=8080, verbose_name='端口')
    protocol = models.CharField(max_length=20, verbose_name='协议', choices=[
        ('http', 'HTTP'),
        ('https', 'HTTPS'),
        ('mqtt', 'MQTT'),
        ('coap', 'CoAP'),
        ('websocket', 'WebSocket'),
        ('tcp', 'TCP'),
        ('udp', 'UDP'),
    ], default='http')
    
    # 网关状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('online', '在线'),
        ('offline', '离线'),
        ('maintenance', '维护中'),
        ('error', '错误'),
    ], default='offline')
    
    # 网关配置
    config = models.JSONField(default=dict, verbose_name='网关配置')
    capabilities = models.JSONField(default=list, verbose_name='网关能力')
    
    # 时间信息
    last_seen = models.DateTimeField(null=True, blank=True, verbose_name='最后在线时间')
    registered_at = models.DateTimeField(auto_now_add=True, verbose_name='注册时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    # 创建者
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_gateways', verbose_name='创建者')
    
    class Meta:
        verbose_name = '物联网网关'
        verbose_name_plural = '物联网网关'
        ordering = ['-registered_at']
        indexes = [
            models.Index(fields=['gateway_type', 'status']),
            models.Index(fields=['status', 'last_seen']),
            models.Index(fields=['created_by', 'registered_at']),
        ]


class DeviceGroup(models.Model):
    """设备组"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200, verbose_name='设备组名称')
    description = models.TextField(verbose_name='设备组描述')
    
    # 设备组配置
    group_type = models.CharField(max_length=50, verbose_name='设备组类型', choices=[
        ('location', '位置组'),
        ('function', '功能组'),
        ('type', '类型组'),
        ('custom', '自定义组'),
    ])
    
    # 设备组状态
    is_active = models.BooleanField(default=True, verbose_name='是否启用')
    is_public = models.BooleanField(default=False, verbose_name='是否公开')
    
    # 设备组配置
    config = models.JSONField(default=dict, verbose_name='设备组配置')
    rules = models.JSONField(default=list, verbose_name='设备组规则')
    
    # 时间信息
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    # 创建者
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_device_groups', verbose_name='创建者')
    
    class Meta:
        verbose_name = '设备组'
        verbose_name_plural = '设备组'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['group_type', 'is_active']),
            models.Index(fields=['is_public', 'created_at']),
            models.Index(fields=['created_by', 'created_at']),
        ]


class DeviceGroupMember(models.Model):
    """设备组成员"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    group = models.ForeignKey(DeviceGroup, on_delete=models.CASCADE, related_name='members')
    device = models.ForeignKey(IoTDevice, on_delete=models.CASCADE, related_name='group_memberships')
    
    # 成员信息
    role = models.CharField(max_length=20, verbose_name='角色', choices=[
        ('admin', '管理员'),
        ('member', '成员'),
        ('observer', '观察者'),
    ], default='member')
    
    # 时间信息
    joined_at = models.DateTimeField(auto_now_add=True, verbose_name='加入时间')
    
    class Meta:
        verbose_name = '设备组成员'
        verbose_name_plural = '设备组成员'
        ordering = ['-joined_at']
        unique_together = ['group', 'device']
        indexes = [
            models.Index(fields=['group', 'role']),
            models.Index(fields=['device', 'joined_at']),
        ]


class IoTAlert(models.Model):
    """物联网告警"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    device = models.ForeignKey(IoTDevice, on_delete=models.CASCADE, related_name='iot_alerts')
    
    # 告警信息
    alert_type = models.CharField(max_length=50, verbose_name='告警类型', choices=[
        ('device_offline', '设备离线'),
        ('sensor_anomaly', '传感器异常'),
        ('threshold_exceeded', '阈值超限'),
        ('communication_error', '通信错误'),
        ('battery_low', '电量低'),
        ('temperature_high', '温度过高'),
        ('humidity_high', '湿度过高'),
        ('pressure_abnormal', '压力异常'),
        ('motion_detected', '运动检测'),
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
    acknowledged_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='acknowledged_iot_alerts', verbose_name='确认人')
    resolved_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='resolved_iot_alerts', verbose_name='解决人')
    
    class Meta:
        verbose_name = '物联网告警'
        verbose_name_plural = '物联网告警'
        ordering = ['-triggered_at']
        indexes = [
            models.Index(fields=['device', 'alert_type']),
            models.Index(fields=['severity', 'status']),
            models.Index(fields=['triggered_at']),
        ]


class IoTMetric(models.Model):
    """物联网指标"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    device = models.ForeignKey(IoTDevice, on_delete=models.CASCADE, related_name='iot_metrics')
    
    # 指标信息
    metric_name = models.CharField(max_length=100, verbose_name='指标名称')
    metric_value = models.FloatField(verbose_name='指标值')
    metric_unit = models.CharField(max_length=20, verbose_name='单位')
    
    # 指标类型
    metric_type = models.CharField(max_length=50, verbose_name='指标类型', choices=[
        ('temperature', '温度'),
        ('humidity', '湿度'),
        ('pressure', '压力'),
        ('light', '光照'),
        ('motion', '运动'),
        ('sound', '声音'),
        ('vibration', '振动'),
        ('gas', '气体'),
        ('magnetic', '磁场'),
        ('proximity', '接近'),
        ('battery', '电量'),
        ('signal', '信号强度'),
        ('custom', '自定义指标'),
    ])
    
    # 指标标签
    tags = models.JSONField(default=dict, verbose_name='标签')
    
    # 时间信息
    timestamp = models.DateTimeField(auto_now_add=True, verbose_name='时间戳')
    
    class Meta:
        verbose_name = '物联网指标'
        verbose_name_plural = '物联网指标'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['device', 'metric_name']),
            models.Index(fields=['metric_type', 'timestamp']),
            models.Index(fields=['timestamp']),
        ]


class IoTLog(models.Model):
    """物联网日志"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    device = models.ForeignKey(IoTDevice, on_delete=models.CASCADE, related_name='iot_logs')
    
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
        verbose_name = '物联网日志'
        verbose_name_plural = '物联网日志'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['device', 'level']),
            models.Index(fields=['source', 'component']),
            models.Index(fields=['timestamp']),
        ]
