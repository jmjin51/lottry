"""
物联网系统服务层
提供物联网设备管理和数据处理业务逻辑
"""
import logging
import uuid
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timedelta
from decimal import Decimal
import json

from django.db import transaction
from django.utils import timezone
from django.core.exceptions import ValidationError
from django.contrib.auth import get_user_model

import paho.mqtt.client as mqtt
from influxdb_client import InfluxDBClient, Point
from influxdb_client.client.write_api import SYNCHRONOUS
import redis

from .models import (
    IoTDevice, Sensor, SensorData, Actuator, ActuatorCommand,
    IoTGateway, DeviceGroup, DeviceGroupMember, IoTAlert, IoTMetric, IoTLog
)

User = get_user_model()
logger = logging.getLogger(__name__)


class IoTService:
    """物联网服务"""
    
    def __init__(self):
        self.mqtt_client = None
        self.influx_client = None
        self.redis_client = None
        self._initialize_connections()
    
    def _initialize_connections(self):
        """初始化连接"""
        try:
            # 初始化MQTT客户端
            self.mqtt_client = mqtt.Client()
            self.mqtt_client.on_connect = self._on_mqtt_connect
            self.mqtt_client.on_message = self._on_mqtt_message
            self.mqtt_client.on_disconnect = self._on_mqtt_disconnect
            
            # 初始化InfluxDB客户端
            self.influx_client = InfluxDBClient(
                url="http://localhost:8086",
                token="your-token-here",
                org="your-org"
            )
            
            # 初始化Redis客户端
            self.redis_client = redis.Redis(host='localhost', port=6379, db=0)
            
        except Exception as e:
            logger.error(f"初始化连接失败: {e}")
    
    def _on_mqtt_connect(self, client, userdata, flags, rc):
        """MQTT连接回调"""
        if rc == 0:
            logger.info("MQTT连接成功")
            # 订阅所有设备主题
            client.subscribe("iot/devices/+/data")
            client.subscribe("iot/devices/+/status")
        else:
            logger.error(f"MQTT连接失败: {rc}")
    
    def _on_mqtt_message(self, client, userdata, msg):
        """MQTT消息回调"""
        try:
            topic = msg.topic
            payload = json.loads(msg.payload.decode())
            
            # 解析设备ID
            device_id = topic.split('/')[2]
            
            # 处理传感器数据
            if 'data' in topic:
                self._process_sensor_data(device_id, payload)
            elif 'status' in topic:
                self._process_device_status(device_id, payload)
                
        except Exception as e:
            logger.error(f"处理MQTT消息失败: {e}")
    
    def _on_mqtt_disconnect(self, client, userdata, rc):
        """MQTT断开连接回调"""
        logger.warning(f"MQTT连接断开: {rc}")
    
    def _process_sensor_data(self, device_id: str, data: Dict[str, Any]):
        """处理传感器数据"""
        try:
            device = IoTDevice.objects.get(device_id=device_id)
            
            # 保存到数据库
            for sensor in device.sensors.all():
                if sensor.sensor_type in data:
                    SensorData.objects.create(
                        sensor=sensor,
                        value=data[sensor.sensor_type],
                        timestamp=timezone.now(),
                        metadata=data.get('metadata', {})
                    )
            
            # 保存到InfluxDB
            self._save_to_influxdb(device_id, data)
            
            # 检查告警条件
            self._check_alerts(device, data)
            
        except Exception as e:
            logger.error(f"处理传感器数据失败: {e}")
    
    def _process_device_status(self, device_id: str, status: Dict[str, Any]):
        """处理设备状态"""
        try:
            device = IoTDevice.objects.get(device_id=device_id)
            
            # 更新设备状态
            device.status = status.get('status', 'unknown')
            device.last_seen = timezone.now()
            device.save()
            
            # 记录日志
            self._log_device_event(device, 'status_update', f"设备状态更新: {status}")
            
        except Exception as e:
            logger.error(f"处理设备状态失败: {e}")
    
    def _save_to_influxdb(self, device_id: str, data: Dict[str, Any]):
        """保存数据到InfluxDB"""
        try:
            write_api = self.influx_client.write_api(write_options=SYNCHRONOUS)
            
            for sensor_type, value in data.items():
                if isinstance(value, (int, float)):
                    point = Point("sensor_data") \
                        .tag("device_id", device_id) \
                        .tag("sensor_type", sensor_type) \
                        .field("value", value) \
                        .time(timezone.now())
                    
                    write_api.write(bucket="iot_data", record=point)
                    
        except Exception as e:
            logger.error(f"保存到InfluxDB失败: {e}")
    
    def _check_alerts(self, device: IoTDevice, data: Dict[str, Any]):
        """检查告警条件"""
        try:
            for sensor in device.sensors.all():
                if sensor.sensor_type in data:
                    value = data[sensor.sensor_type]
                    
                    # 检查阈值
                    if hasattr(sensor, 'threshold_min') and value < sensor.threshold_min:
                        self._create_alert(device, sensor, 'low_threshold', 
                                         f"传感器 {sensor.name} 值过低: {value}")
                    elif hasattr(sensor, 'threshold_max') and value > sensor.threshold_max:
                        self._create_alert(device, sensor, 'high_threshold', 
                                         f"传感器 {sensor.name} 值过高: {value}")
                        
        except Exception as e:
            logger.error(f"检查告警条件失败: {e}")
    
    def _create_alert(self, device: IoTDevice, sensor: Sensor, alert_type: str, message: str):
        """创建告警"""
        try:
            alert = IoTAlert.objects.create(
                device=device,
                sensor=sensor,
                alert_type=alert_type,
                title=f"设备 {device.name} 告警",
                message=message,
                severity='medium',
                status='active'
            )
            
            # 发送通知（这里可以集成邮件、短信等通知方式）
            self._send_alert_notification(alert)
            
        except Exception as e:
            logger.error(f"创建告警失败: {e}")
    
    def _send_alert_notification(self, alert: IoTAlert):
        """发送告警通知"""
        try:
            # 这里可以集成各种通知方式
            # 例如：邮件、短信、微信、钉钉等
            logger.info(f"发送告警通知: {alert.message}")
            
        except Exception as e:
            logger.error(f"发送告警通知失败: {e}")
    
    def register_device(self, user: User, device_data: Dict[str, Any]) -> IoTDevice:
        """注册物联网设备"""
        try:
            with transaction.atomic():
                device = IoTDevice.objects.create(
                    owner=user,
                    **device_data
                )
                
                # 连接到MQTT
                self._connect_device_to_mqtt(device)
                
                # 记录日志
                self._log_device_event(device, 'registered', f"设备 {device.name} 注册成功")
                
                return device
        except Exception as e:
            logger.error(f"注册设备失败: {e}")
            raise ValidationError(f"注册设备失败: {e}")
    
    def _connect_device_to_mqtt(self, device: IoTDevice):
        """连接设备到MQTT"""
        try:
            if not self.mqtt_client.is_connected():
                self.mqtt_client.connect("localhost", 1883, 60)
                self.mqtt_client.loop_start()
            
            # 订阅设备主题
            self.mqtt_client.subscribe(f"iot/devices/{device.device_id}/data")
            self.mqtt_client.subscribe(f"iot/devices/{device.device_id}/status")
            
        except Exception as e:
            logger.error(f"连接设备到MQTT失败: {e}")
    
    def add_sensor_to_device(self, device: IoTDevice, sensor_data: Dict[str, Any]) -> Sensor:
        """为设备添加传感器"""
        try:
            with transaction.atomic():
                sensor = Sensor.objects.create(
                    device=device,
                    **sensor_data
                )
                
                # 记录日志
                self._log_sensor_event(sensor, 'added', f"传感器 {sensor.name} 添加成功")
                
                return sensor
        except Exception as e:
            logger.error(f"添加传感器失败: {e}")
            raise ValidationError(f"添加传感器失败: {e}")
    
    def add_actuator_to_device(self, device: IoTDevice, actuator_data: Dict[str, Any]) -> Actuator:
        """为设备添加执行器"""
        try:
            with transaction.atomic():
                actuator = Actuator.objects.create(
                    device=device,
                    **actuator_data
                )
                
                # 记录日志
                self._log_actuator_event(actuator, 'added', f"执行器 {actuator.name} 添加成功")
                
                return actuator
        except Exception as e:
            logger.error(f"添加执行器失败: {e}")
            raise ValidationError(f"添加执行器失败: {e}")
    
    def send_actuator_command(self, actuator: Actuator, command: str, parameters: Dict[str, Any]) -> ActuatorCommand:
        """发送执行器命令"""
        try:
            with transaction.atomic():
                command_obj = ActuatorCommand.objects.create(
                    actuator=actuator,
                    command=command,
                    parameters=parameters,
                    status='pending'
                )
                
                # 通过MQTT发送命令
                self._send_mqtt_command(actuator.device.device_id, command, parameters)
                
                # 记录日志
                self._log_actuator_event(actuator, 'command_sent', f"执行器命令发送: {command}")
                
                return command_obj
        except Exception as e:
            logger.error(f"发送执行器命令失败: {e}")
            raise ValidationError(f"发送执行器命令失败: {e}")
    
    def _send_mqtt_command(self, device_id: str, command: str, parameters: Dict[str, Any]):
        """通过MQTT发送命令"""
        try:
            topic = f"iot/devices/{device_id}/commands"
            payload = {
                'command': command,
                'parameters': parameters,
                'timestamp': timezone.now().isoformat()
            }
            
            self.mqtt_client.publish(topic, json.dumps(payload))
            
        except Exception as e:
            logger.error(f"发送MQTT命令失败: {e}")
    
    def get_device_data(self, device: IoTDevice, start_time: datetime, end_time: datetime) -> List[Dict[str, Any]]:
        """获取设备数据"""
        try:
            data = []
            
            for sensor in device.sensors.all():
                sensor_data = SensorData.objects.filter(
                    sensor=sensor,
                    timestamp__range=[start_time, end_time]
                ).order_by('timestamp')
                
                for data_point in sensor_data:
                    data.append({
                        'sensor_type': sensor.sensor_type,
                        'value': data_point.value,
                        'timestamp': data_point.timestamp,
                        'metadata': data_point.metadata
                    })
            
            return data
            
        except Exception as e:
            logger.error(f"获取设备数据失败: {e}")
            return []
    
    def get_device_metrics(self, device: IoTDevice) -> Dict[str, Any]:
        """获取设备指标"""
        try:
            metrics = IoTMetric.objects.filter(device=device).order_by('-timestamp')[:100]
            
            return {
                'device_id': str(device.id),
                'device_name': device.name,
                'metrics': [
                    {
                        'name': metric.metric_name,
                        'value': metric.metric_value,
                        'unit': metric.metric_unit,
                        'timestamp': metric.timestamp
                    }
                    for metric in metrics
                ]
            }
        except Exception as e:
            logger.error(f"获取设备指标失败: {e}")
            return {'error': str(e)}
    
    def create_device_group(self, user: User, group_data: Dict[str, Any]) -> DeviceGroup:
        """创建设备组"""
        try:
            with transaction.atomic():
                group = DeviceGroup.objects.create(
                    owner=user,
                    **group_data
                )
                
                # 记录日志
                self._log_group_event(group, 'created', f"设备组 {group.name} 创建成功")
                
                return group
        except Exception as e:
            logger.error(f"创建设备组失败: {e}")
            raise ValidationError(f"创建设备组失败: {e}")
    
    def add_device_to_group(self, group: DeviceGroup, device: IoTDevice) -> DeviceGroupMember:
        """将设备添加到组"""
        try:
            with transaction.atomic():
                member = DeviceGroupMember.objects.create(
                    group=group,
                    device=device
                )
                
                # 记录日志
                self._log_group_event(group, 'device_added', f"设备 {device.name} 添加到组 {group.name}")
                
                return member
        except Exception as e:
            logger.error(f"添加设备到组失败: {e}")
            raise ValidationError(f"添加设备到组失败: {e}")
    
    def get_group_devices(self, group: DeviceGroup) -> List[IoTDevice]:
        """获取组内设备"""
        try:
            return [member.device for member in group.members.all()]
        except Exception as e:
            logger.error(f"获取组内设备失败: {e}")
            return []
    
    def batch_control_devices(self, devices: List[IoTDevice], command: str, parameters: Dict[str, Any]) -> List[ActuatorCommand]:
        """批量控制设备"""
        try:
            commands = []
            
            for device in devices:
                for actuator in device.actuators.all():
                    command_obj = self.send_actuator_command(actuator, command, parameters)
                    commands.append(command_obj)
            
            return commands
            
        except Exception as e:
            logger.error(f"批量控制设备失败: {e}")
            raise ValidationError(f"批量控制设备失败: {e}")
    
    def _log_device_event(self, device: IoTDevice, event: str, message: str) -> None:
        """记录设备事件日志"""
        try:
            IoTLog.objects.create(
                device=device,
                level='info',
                message=message,
                source='iot_service',
                component='device'
            )
        except Exception as e:
            logger.error(f"记录设备事件日志失败: {e}")
    
    def _log_sensor_event(self, sensor: Sensor, event: str, message: str) -> None:
        """记录传感器事件日志"""
        try:
            IoTLog.objects.create(
                device=sensor.device,
                level='info',
                message=message,
                source='iot_service',
                component='sensor'
            )
        except Exception as e:
            logger.error(f"记录传感器事件日志失败: {e}")
    
    def _log_actuator_event(self, actuator: Actuator, event: str, message: str) -> None:
        """记录执行器事件日志"""
        try:
            IoTLog.objects.create(
                device=actuator.device,
                level='info',
                message=message,
                source='iot_service',
                component='actuator'
            )
        except Exception as e:
            logger.error(f"记录执行器事件日志失败: {e}")
    
    def _log_group_event(self, group: DeviceGroup, event: str, message: str) -> None:
        """记录设备组事件日志"""
        try:
            IoTLog.objects.create(
                device=None,
                level='info',
                message=message,
                source='iot_service',
                component='group'
            )
        except Exception as e:
            logger.error(f"记录设备组事件日志失败: {e}")


# 创建服务实例
iot_service = IoTService()
