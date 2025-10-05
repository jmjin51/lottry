"""
物联网系统序列化器
"""
from rest_framework import serializers
from .models import (
    IoTDevice, Sensor, SensorData, Actuator, ActuatorCommand,
    IoTGateway, DeviceGroup, DeviceGroupMember, IoTAlert, IoTMetric, IoTLog
)


class IoTDeviceSerializer(serializers.ModelSerializer):
    """物联网设备序列化器"""
    owner_username = serializers.CharField(source='owner.username', read_only=True)
    gateway_name = serializers.CharField(source='gateway.name', read_only=True)
    
    class Meta:
        model = IoTDevice
        fields = '__all__'
        read_only_fields = ('created_at', 'updated_at', 'last_seen', 'device_id')
    
    def validate_device_type(self, value):
        """验证设备类型"""
        valid_types = ['sensor', 'actuator', 'gateway', 'controller', 'monitor']
        if value not in valid_types:
            raise serializers.ValidationError(f"设备类型必须是以下之一: {', '.join(valid_types)}")
        return value
    
    def validate_status(self, value):
        """验证设备状态"""
        valid_statuses = ['online', 'offline', 'maintenance', 'error', 'unknown']
        if value not in valid_statuses:
            raise serializers.ValidationError(f"设备状态必须是以下之一: {', '.join(valid_statuses)}")
        return value


class SensorSerializer(serializers.ModelSerializer):
    """传感器序列化器"""
    device_name = serializers.CharField(source='device.name', read_only=True)
    
    class Meta:
        model = Sensor
        fields = '__all__'
        read_only_fields = ('created_at', 'updated_at')
    
    def validate_sensor_type(self, value):
        """验证传感器类型"""
        valid_types = ['temperature', 'humidity', 'pressure', 'light', 'motion', 'sound', 'vibration', 'gas', 'custom']
        if value not in valid_types:
            raise serializers.ValidationError(f"传感器类型必须是以下之一: {', '.join(valid_types)}")
        return value
    
    def validate_unit(self, value):
        """验证单位"""
        valid_units = ['celsius', 'fahrenheit', 'percent', 'pascal', 'lux', 'decibel', 'hertz', 'ppm', 'custom']
        if value not in valid_units:
            raise serializers.ValidationError(f"单位必须是以下之一: {', '.join(valid_units)}")
        return value


class SensorDataSerializer(serializers.ModelSerializer):
    """传感器数据序列化器"""
    sensor_name = serializers.CharField(source='sensor.name', read_only=True)
    sensor_type = serializers.CharField(source='sensor.sensor_type', read_only=True)
    
    class Meta:
        model = SensorData
        fields = '__all__'
        read_only_fields = ('timestamp',)
    
    def validate_value(self, value):
        """验证数据值"""
        if value is None:
            raise serializers.ValidationError("数据值不能为空")
        return value


class ActuatorSerializer(serializers.ModelSerializer):
    """执行器序列化器"""
    device_name = serializers.CharField(source='device.name', read_only=True)
    
    class Meta:
        model = Actuator
        fields = '__all__'
        read_only_fields = ('created_at', 'updated_at')
    
    def validate_actuator_type(self, value):
        """验证执行器类型"""
        valid_types = ['relay', 'motor', 'valve', 'switch', 'pump', 'fan', 'heater', 'cooler', 'custom']
        if value not in valid_types:
            raise serializers.ValidationError(f"执行器类型必须是以下之一: {', '.join(valid_types)}")
        return value
    
    def validate_status(self, value):
        """验证执行器状态"""
        valid_statuses = ['on', 'off', 'running', 'stopped', 'error', 'maintenance']
        if value not in valid_statuses:
            raise serializers.ValidationError(f"执行器状态必须是以下之一: {', '.join(valid_statuses)}")
        return value


class ActuatorCommandSerializer(serializers.ModelSerializer):
    """执行器命令序列化器"""
    actuator_name = serializers.CharField(source='actuator.name', read_only=True)
    
    class Meta:
        model = ActuatorCommand
        fields = '__all__'
        read_only_fields = ('created_at', 'updated_at', 'executed_at')
    
    def validate_command(self, value):
        """验证命令"""
        valid_commands = ['on', 'off', 'start', 'stop', 'set_value', 'reset', 'calibrate', 'custom']
        if value not in valid_commands:
            raise serializers.ValidationError(f"命令必须是以下之一: {', '.join(valid_commands)}")
        return value
    
    def validate_status(self, value):
        """验证命令状态"""
        valid_statuses = ['pending', 'executing', 'completed', 'failed', 'cancelled']
        if value not in valid_statuses:
            raise serializers.ValidationError(f"命令状态必须是以下之一: {', '.join(valid_statuses)}")
        return value


class IoTGatewaySerializer(serializers.ModelSerializer):
    """物联网网关序列化器"""
    
    class Meta:
        model = IoTGateway
        fields = '__all__'
        read_only_fields = ('created_at', 'updated_at', 'last_seen')
    
    def validate_gateway_type(self, value):
        """验证网关类型"""
        valid_types = ['wifi', 'ethernet', 'cellular', 'lora', 'zigbee', 'bluetooth', 'custom']
        if value not in valid_types:
            raise serializers.ValidationError(f"网关类型必须是以下之一: {', '.join(valid_types)}")
        return value


class DeviceGroupSerializer(serializers.ModelSerializer):
    """设备组序列化器"""
    owner_username = serializers.CharField(source='owner.username', read_only=True)
    device_count = serializers.SerializerMethodField()
    
    class Meta:
        model = DeviceGroup
        fields = '__all__'
        read_only_fields = ('created_at', 'updated_at')
    
    def get_device_count(self, obj):
        """获取设备数量"""
        return obj.members.count()


class DeviceGroupMemberSerializer(serializers.ModelSerializer):
    """设备组成员序列化器"""
    group_name = serializers.CharField(source='group.name', read_only=True)
    device_name = serializers.CharField(source='device.name', read_only=True)
    
    class Meta:
        model = DeviceGroupMember
        fields = '__all__'
        read_only_fields = ('created_at', 'updated_at')


class IoTAlertSerializer(serializers.ModelSerializer):
    """物联网告警序列化器"""
    device_name = serializers.CharField(source='device.name', read_only=True)
    sensor_name = serializers.CharField(source='sensor.name', read_only=True)
    
    class Meta:
        model = IoTAlert
        fields = '__all__'
        read_only_fields = ('created_at', 'updated_at')
    
    def validate_alert_type(self, value):
        """验证告警类型"""
        valid_types = ['threshold_exceeded', 'device_offline', 'sensor_error', 'actuator_failure', 'network_error', 'custom']
        if value not in valid_types:
            raise serializers.ValidationError(f"告警类型必须是以下之一: {', '.join(valid_types)}")
        return value
    
    def validate_severity(self, value):
        """验证严重程度"""
        valid_severities = ['low', 'medium', 'high', 'critical']
        if value not in valid_severities:
            raise serializers.ValidationError(f"严重程度必须是以下之一: {', '.join(valid_severities)}")
        return value
    
    def validate_status(self, value):
        """验证告警状态"""
        valid_statuses = ['active', 'acknowledged', 'resolved', 'suppressed']
        if value not in valid_statuses:
            raise serializers.ValidationError(f"告警状态必须是以下之一: {', '.join(valid_statuses)}")
        return value


class IoTMetricSerializer(serializers.ModelSerializer):
    """物联网指标序列化器"""
    device_name = serializers.CharField(source='device.name', read_only=True)
    
    class Meta:
        model = IoTMetric
        fields = '__all__'
        read_only_fields = ('timestamp',)


class IoTLogSerializer(serializers.ModelSerializer):
    """物联网日志序列化器"""
    device_name = serializers.CharField(source='device.name', read_only=True)
    
    class Meta:
        model = IoTLog
        fields = '__all__'
        read_only_fields = ('created_at',)
    
    def validate_level(self, value):
        """验证日志级别"""
        valid_levels = ['debug', 'info', 'warning', 'error', 'critical']
        if value not in valid_levels:
            raise serializers.ValidationError(f"日志级别必须是以下之一: {', '.join(valid_levels)}")
        return value


# 创建和更新序列化器
class IoTDeviceCreateSerializer(serializers.ModelSerializer):
    """物联网设备创建序列化器"""
    
    class Meta:
        model = IoTDevice
        fields = ['name', 'description', 'device_type', 'gateway', 'location', 'capabilities', 'status']
    
    def create(self, validated_data):
        validated_data['owner'] = self.context['request'].user
        return super().create(validated_data)


class SensorCreateSerializer(serializers.ModelSerializer):
    """传感器创建序列化器"""
    
    class Meta:
        model = Sensor
        fields = ['name', 'description', 'device', 'sensor_type', 'unit', 'threshold_min', 'threshold_max', 'sampling_rate']
    
    def validate_device(self, value):
        """验证设备是否属于当前用户"""
        if value.owner != self.context['request'].user:
            raise serializers.ValidationError("您没有权限在此设备上添加传感器")
        return value


class ActuatorCreateSerializer(serializers.ModelSerializer):
    """执行器创建序列化器"""
    
    class Meta:
        model = Actuator
        fields = ['name', 'description', 'device', 'actuator_type', 'status', 'capabilities']
    
    def validate_device(self, value):
        """验证设备是否属于当前用户"""
        if value.owner != self.context['request'].user:
            raise serializers.ValidationError("您没有权限在此设备上添加执行器")
        return value


class DeviceGroupCreateSerializer(serializers.ModelSerializer):
    """设备组创建序列化器"""
    
    class Meta:
        model = DeviceGroup
        fields = ['name', 'description', 'group_type', 'capabilities']
    
    def create(self, validated_data):
        validated_data['owner'] = self.context['request'].user
        return super().create(validated_data)


# 统计序列化器
class IoTDeviceStatsSerializer(serializers.Serializer):
    """物联网设备统计序列化器"""
    device_id = serializers.UUIDField()
    device_name = serializers.CharField()
    device_type = serializers.CharField()
    status = serializers.CharField()
    total_sensors = serializers.IntegerField()
    total_actuators = serializers.IntegerField()
    total_data_points = serializers.IntegerField()
    last_activity = serializers.DateTimeField()


class SensorDataStatsSerializer(serializers.Serializer):
    """传感器数据统计序列化器"""
    sensor_id = serializers.UUIDField()
    sensor_name = serializers.CharField()
    sensor_type = serializers.CharField()
    total_readings = serializers.IntegerField()
    average_value = serializers.FloatField()
    min_value = serializers.FloatField()
    max_value = serializers.FloatField()
    last_reading = serializers.DateTimeField()


class IoTAlertStatsSerializer(serializers.Serializer):
    """物联网告警统计序列化器"""
    total_alerts = serializers.IntegerField()
    active_alerts = serializers.IntegerField()
    resolved_alerts = serializers.IntegerField()
    critical_alerts = serializers.IntegerField()
    alerts_by_type = serializers.DictField()
    alerts_by_severity = serializers.DictField()
