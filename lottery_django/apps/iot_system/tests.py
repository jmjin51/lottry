"""
物联网系统测试用例
"""
import uuid
from django.test import TestCase, Client
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APITestCase
from rest_framework import status
from rest_framework_simplejwt.tokens import RefreshToken

from .models import (
    IoTDevice, Sensor, SensorData, Actuator, ActuatorCommand,
    IoTGateway, DeviceGroup, DeviceGroupMember, IoTAlert, IoTMetric, IoTLog
)

User = get_user_model()


class IoTSystemTestCase(TestCase):
    """物联网系统基础测试"""
    
    def setUp(self):
        """设置测试数据"""
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        self.client = Client()
        
        # 创建物联网网关
        self.gateway = IoTGateway.objects.create(
            name='Test Gateway',
            description='Test IoT gateway',
            gateway_type='wifi',
            ip_address='192.168.1.100',
            port=8080,
            protocol='mqtt',
            status='online'
        )
        
        # 创建物联网设备
        self.device = IoTDevice.objects.create(
            name='Test Device',
            description='Test IoT device',
            owner=self.user,
            device_type='sensor',
            gateway=self.gateway,
            device_id='device_001',
            location='Room 101',
            capabilities=['temperature', 'humidity'],
            status='online'
        )
        
        # 创建传感器
        self.sensor = Sensor.objects.create(
            name='Test Sensor',
            description='Test sensor',
            device=self.device,
            sensor_type='temperature',
            unit='celsius',
            sampling_rate=1.0,
            threshold_min=0.0,
            threshold_max=100.0,
            threshold_enabled=True
        )
        
        # 创建执行器
        self.actuator = Actuator.objects.create(
            name='Test Actuator',
            description='Test actuator',
            device=self.device,
            actuator_type='relay',
            status='active',
            capabilities=['on', 'off']
        )
        
        # 创建设备组
        self.device_group = DeviceGroup.objects.create(
            name='Test Device Group',
            description='Test device group',
            owner=self.user,
            group_type='sensors',
            capabilities=['temperature', 'humidity'],
            rules={'rule1': 'value1'}
        )
    
    def test_iot_gateway_creation(self):
        """测试物联网网关创建"""
        self.assertEqual(self.gateway.name, 'Test Gateway')
        self.assertEqual(self.gateway.gateway_type, 'wifi')
        self.assertEqual(self.gateway.ip_address, '192.168.1.100')
        self.assertEqual(self.gateway.port, 8080)
        self.assertEqual(self.gateway.status, 'online')
        self.assertTrue(self.gateway.is_active)
    
    def test_iot_device_creation(self):
        """测试物联网设备创建"""
        self.assertEqual(self.device.name, 'Test Device')
        self.assertEqual(self.device.device_type, 'sensor')
        self.assertEqual(self.device.owner, self.user)
        self.assertEqual(self.device.gateway, self.gateway)
        self.assertEqual(self.device.device_id, 'device_001')
        self.assertEqual(self.device.status, 'online')
    
    def test_sensor_creation(self):
        """测试传感器创建"""
        self.assertEqual(self.sensor.name, 'Test Sensor')
        self.assertEqual(self.sensor.sensor_type, 'temperature')
        self.assertEqual(self.sensor.unit, 'celsius')
        self.assertEqual(self.sensor.device, self.device)
        self.assertEqual(self.sensor.threshold_min, 0.0)
        self.assertEqual(self.sensor.threshold_max, 100.0)
        self.assertTrue(self.sensor.threshold_enabled)
    
    def test_actuator_creation(self):
        """测试执行器创建"""
        self.assertEqual(self.actuator.name, 'Test Actuator')
        self.assertEqual(self.actuator.actuator_type, 'relay')
        self.assertEqual(self.actuator.device, self.device)
        self.assertEqual(self.actuator.status, 'active')
        self.assertEqual(self.actuator.capabilities, ['on', 'off'])
    
    def test_device_group_creation(self):
        """测试设备组创建"""
        self.assertEqual(self.device_group.name, 'Test Device Group')
        self.assertEqual(self.device_group.group_type, 'sensors')
        self.assertEqual(self.device_group.owner, self.user)
        self.assertEqual(self.device_group.capabilities, ['temperature', 'humidity'])
    
    def test_device_group_member_creation(self):
        """测试设备组成员创建"""
        member = DeviceGroupMember.objects.create(
            group=self.device_group,
            device=self.device,
            role='member'
        )
        
        self.assertEqual(member.group, self.device_group)
        self.assertEqual(member.device, self.device)
        self.assertEqual(member.role, 'member')
    
    def test_sensor_data_creation(self):
        """测试传感器数据创建"""
        sensor_data = SensorData.objects.create(
            sensor=self.sensor,
            value=25.5,
            unit='celsius',
            quality='good',
            metadata={'location': 'Room 101'}
        )
        
        self.assertEqual(sensor_data.sensor, self.sensor)
        self.assertEqual(sensor_data.value, 25.5)
        self.assertEqual(sensor_data.unit, 'celsius')
        self.assertEqual(sensor_data.quality, 'good')
    
    def test_actuator_command_creation(self):
        """测试执行器命令创建"""
        command = ActuatorCommand.objects.create(
            actuator=self.actuator,
            command='on',
            parameters={'duration': 10},
            status='pending'
        )
        
        self.assertEqual(command.actuator, self.actuator)
        self.assertEqual(command.command, 'on')
        self.assertEqual(command.parameters, {'duration': 10})
        self.assertEqual(command.status, 'pending')
    
    def test_iot_alert_creation(self):
        """测试物联网告警创建"""
        alert = IoTAlert.objects.create(
            device=self.device,
            sensor=self.sensor,
            alert_type='threshold_exceeded',
            severity='warning',
            message='Temperature threshold exceeded',
            details={'threshold': 100.0, 'current_value': 105.0},
            status='active'
        )
        
        self.assertEqual(alert.device, self.device)
        self.assertEqual(alert.sensor, self.sensor)
        self.assertEqual(alert.alert_type, 'threshold_exceeded')
        self.assertEqual(alert.severity, 'warning')
        self.assertEqual(alert.status, 'active')
    
    def test_iot_metric_creation(self):
        """测试物联网指标创建"""
        metric = IoTMetric.objects.create(
            device=self.device,
            metric_name='temperature',
            value=25.5
        )
        
        self.assertEqual(metric.device, self.device)
        self.assertEqual(metric.metric_name, 'temperature')
        self.assertEqual(metric.value, 25.5)
    
    def test_iot_log_creation(self):
        """测试物联网日志创建"""
        log = IoTLog.objects.create(
            device=self.device,
            level='info',
            message='Test IoT log',
            details={'operation': 'sensor_reading'}
        )
        
        self.assertEqual(log.device, self.device)
        self.assertEqual(log.level, 'info')
        self.assertEqual(log.message, 'Test IoT log')


class IoTSystemAPITestCase(APITestCase):
    """物联网系统API测试"""
    
    def setUp(self):
        """设置测试数据"""
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        
        # 获取JWT token
        refresh = RefreshToken.for_user(self.user)
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {refresh.access_token}')
        
        # 创建测试数据
        self.gateway = IoTGateway.objects.create(
            name='Test Gateway',
            gateway_type='wifi',
            ip_address='192.168.1.100',
            port=8080,
            status='online'
        )
        
        self.device = IoTDevice.objects.create(
            name='Test Device',
            owner=self.user,
            device_type='sensor',
            gateway=self.gateway,
            device_id='device_001',
            status='online'
        )
        
        self.sensor = Sensor.objects.create(
            name='Test Sensor',
            device=self.device,
            sensor_type='temperature',
            unit='celsius'
        )
        
        self.actuator = Actuator.objects.create(
            name='Test Actuator',
            device=self.device,
            actuator_type='relay',
            status='active'
        )
        
        self.device_group = DeviceGroup.objects.create(
            name='Test Device Group',
            owner=self.user,
            group_type='sensors'
        )
    
    def test_iot_gateway_list_api(self):
        """测试物联网网关列表API"""
        url = reverse('iot_system:iot_gateway_list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('results', response.data)
    
    def test_iot_gateway_create_api(self):
        """测试物联网网关创建API"""
        url = reverse('iot_system:iot_gateway_create')
        data = {
            'name': 'New Gateway',
            'description': 'New IoT gateway',
            'gateway_type': 'ethernet',
            'ip_address': '192.168.1.200',
            'port': 9090,
            'protocol': 'http',
            'status': 'online'
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(IoTGateway.objects.count(), 2)
    
    def test_iot_device_list_api(self):
        """测试物联网设备列表API"""
        url = reverse('iot_system:iot_device_list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('results', response.data)
    
    def test_iot_device_create_api(self):
        """测试物联网设备创建API"""
        url = reverse('iot_system:iot_device_create')
        data = {
            'name': 'New Device',
            'description': 'New IoT device',
            'device_type': 'actuator',
            'gateway': self.gateway.id,
            'device_id': 'device_002',
            'location': 'Room 102',
            'capabilities': ['light', 'fan'],
            'status': 'online'
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(IoTDevice.objects.count(), 2)
    
    def test_sensor_list_api(self):
        """测试传感器列表API"""
        url = reverse('iot_system:sensor_list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('results', response.data)
    
    def test_sensor_create_api(self):
        """测试传感器创建API"""
        url = reverse('iot_system:sensor_create')
        data = {
            'name': 'New Sensor',
            'description': 'New sensor',
            'device': self.device.id,
            'sensor_type': 'humidity',
            'unit': 'percent',
            'sampling_rate': 2.0,
            'threshold_min': 0.0,
            'threshold_max': 100.0,
            'threshold_enabled': True
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Sensor.objects.count(), 2)
    
    def test_actuator_list_api(self):
        """测试执行器列表API"""
        url = reverse('iot_system:actuator_list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('results', response.data)
    
    def test_actuator_create_api(self):
        """测试执行器创建API"""
        url = reverse('iot_system:actuator_create')
        data = {
            'name': 'New Actuator',
            'description': 'New actuator',
            'device': self.device.id,
            'actuator_type': 'motor',
            'status': 'active',
            'capabilities': ['forward', 'backward', 'stop']
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Actuator.objects.count(), 2)
    
    def test_device_group_list_api(self):
        """测试设备组列表API"""
        url = reverse('iot_system:device_group_list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('results', response.data)
    
    def test_device_group_create_api(self):
        """测试设备组创建API"""
        url = reverse('iot_system:device_group_create')
        data = {
            'name': 'New Device Group',
            'description': 'New device group',
            'group_type': 'actuators',
            'capabilities': ['light', 'fan'],
            'rules': {'rule1': 'value1', 'rule2': 'value2'}
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(DeviceGroup.objects.count(), 2)
    
    def test_sensor_data_list_api(self):
        """测试传感器数据列表API"""
        url = reverse('iot_system:sensor_data_list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('results', response.data)
    
    def test_sensor_data_create_api(self):
        """测试传感器数据创建API"""
        url = reverse('iot_system:sensor_data_create')
        data = {
            'sensor': self.sensor.id,
            'value': 30.5,
            'unit': 'celsius',
            'quality': 'good',
            'metadata': {'location': 'Room 101', 'timestamp': '2023-01-01T00:00:00Z'}
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(SensorData.objects.count(), 1)
    
    def test_actuator_command_list_api(self):
        """测试执行器命令列表API"""
        url = reverse('iot_system:actuator_command_list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('results', response.data)
    
    def test_actuator_command_create_api(self):
        """测试执行器命令创建API"""
        url = reverse('iot_system:actuator_command_create')
        data = {
            'actuator': self.actuator.id,
            'command': 'on',
            'parameters': {'duration': 30, 'intensity': 0.8},
            'status': 'pending'
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(ActuatorCommand.objects.count(), 1)
    
    def test_iot_alert_list_api(self):
        """测试物联网告警列表API"""
        url = reverse('iot_system:iot_alert_list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('results', response.data)
    
    def test_iot_alert_create_api(self):
        """测试物联网告警创建API"""
        url = reverse('iot_system:iot_alert_create')
        data = {
            'device': self.device.id,
            'sensor': self.sensor.id,
            'alert_type': 'threshold_exceeded',
            'severity': 'warning',
            'message': 'Temperature threshold exceeded',
            'details': {'threshold': 100.0, 'current_value': 105.0},
            'status': 'active'
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(IoTAlert.objects.count(), 1)
    
    def test_iot_device_control_api(self):
        """测试物联网设备控制API"""
        url = reverse('iot_system:iot_device_control', kwargs={'device_id': self.device.id})
        data = {
            'action': 'start',
            'parameters': {'param1': 'value1'}
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('status', response.data)
    
    def test_sensor_data_collect_api(self):
        """测试传感器数据收集API"""
        url = reverse('iot_system:sensor_data_collect', kwargs={'sensor_id': self.sensor.id})
        data = {
            'value': 25.5,
            'unit': 'celsius',
            'quality': 'good',
            'metadata': {'location': 'Room 101'}
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('data_id', response.data)
    
    def test_actuator_command_execute_api(self):
        """测试执行器命令执行API"""
        command = ActuatorCommand.objects.create(
            actuator=self.actuator,
            command='on',
            parameters={'duration': 10},
            status='pending'
        )
        
        url = reverse('iot_system:actuator_command_execute', kwargs={'command_id': command.id})
        response = self.client.post(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['status'], 'executing')
    
    def test_iot_device_status_api(self):
        """测试物联网设备状态API"""
        url = reverse('iot_system:iot_device_status', kwargs={'device_id': self.device.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('status', response.data)
    
    def test_sensor_data_latest_api(self):
        """测试传感器最新数据API"""
        url = reverse('iot_system:sensor_data_latest', kwargs={'sensor_id': self.sensor.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('data', response.data)
    
    def test_actuator_status_api(self):
        """测试执行器状态API"""
        url = reverse('iot_system:actuator_status', kwargs={'actuator_id': self.actuator.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('status', response.data)
    
    def test_device_group_devices_api(self):
        """测试设备组设备API"""
        url = reverse('iot_system:device_group_devices', kwargs={'group_id': self.device_group.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('devices', response.data)
    
    def test_iot_alert_acknowledge_api(self):
        """测试物联网告警确认API"""
        alert = IoTAlert.objects.create(
            device=self.device,
            sensor=self.sensor,
            alert_type='threshold_exceeded',
            severity='warning',
            message='Temperature threshold exceeded',
            status='active'
        )
        
        url = reverse('iot_system:iot_alert_acknowledge', kwargs={'alert_id': alert.id})
        response = self.client.post(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['status'], 'acknowledged')
    
    def test_iot_alert_resolve_api(self):
        """测试物联网告警解决API"""
        alert = IoTAlert.objects.create(
            device=self.device,
            sensor=self.sensor,
            alert_type='threshold_exceeded',
            severity='warning',
            message='Temperature threshold exceeded',
            status='active'
        )
        
        url = reverse('iot_system:iot_alert_resolve', kwargs={'alert_id': alert.id})
        response = self.client.post(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['status'], 'resolved')
    
    def test_iot_device_health_api(self):
        """测试物联网设备健康检查API"""
        url = reverse('iot_system:iot_device_health', kwargs={'device_id': self.device.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('health', response.data)
    
    def test_sensor_health_api(self):
        """测试传感器健康检查API"""
        url = reverse('iot_system:sensor_health', kwargs={'sensor_id': self.sensor.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('health', response.data)
    
    def test_actuator_health_api(self):
        """测试执行器健康检查API"""
        url = reverse('iot_system:actuator_health', kwargs={'actuator_id': self.actuator.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('health', response.data)
    
    def test_iot_device_monitoring_api(self):
        """测试物联网设备监控API"""
        url = reverse('iot_system:iot_device_monitoring', kwargs={'device_id': self.device.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('monitoring', response.data)
    
    def test_sensor_monitoring_api(self):
        """测试传感器监控API"""
        url = reverse('iot_system:sensor_monitoring', kwargs={'sensor_id': self.sensor.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('monitoring', response.data)
    
    def test_actuator_monitoring_api(self):
        """测试执行器监控API"""
        url = reverse('iot_system:actuator_monitoring', kwargs={'actuator_id': self.actuator.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('monitoring', response.data)
    
    def test_iot_device_analytics_api(self):
        """测试物联网设备分析API"""
        url = reverse('iot_system:iot_device_analytics', kwargs={'device_id': self.device.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('analytics', response.data)
    
    def test_sensor_analytics_api(self):
        """测试传感器分析API"""
        url = reverse('iot_system:sensor_analytics', kwargs={'sensor_id': self.sensor.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('analytics', response.data)
    
    def test_actuator_analytics_api(self):
        """测试执行器分析API"""
        url = reverse('iot_system:actuator_analytics', kwargs={'actuator_id': self.actuator.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('analytics', response.data)
    
    def test_iot_device_optimization_api(self):
        """测试物联网设备优化API"""
        url = reverse('iot_system:iot_device_optimization', kwargs={'device_id': self.device.id})
        data = {
            'optimization_type': 'performance',
            'parameters': {'param1': 'value1'}
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('optimization', response.data)
    
    def test_sensor_optimization_api(self):
        """测试传感器优化API"""
        url = reverse('iot_system:sensor_optimization', kwargs={'sensor_id': self.sensor.id})
        data = {
            'optimization_type': 'efficiency',
            'parameters': {'param1': 'value1'}
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('optimization', response.data)
    
    def test_actuator_optimization_api(self):
        """测试执行器优化API"""
        url = reverse('iot_system:actuator_optimization', kwargs={'actuator_id': self.actuator.id})
        data = {
            'optimization_type': 'energy',
            'parameters': {'param1': 'value1'}
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('optimization', response.data)
    
    def test_iot_device_troubleshooting_api(self):
        """测试物联网设备故障排除API"""
        url = reverse('iot_system:iot_device_troubleshooting', kwargs={'device_id': self.device.id})
        data = {
            'issue_type': 'connection',
            'parameters': {'param1': 'value1'}
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('troubleshooting', response.data)
    
    def test_sensor_troubleshooting_api(self):
        """测试传感器故障排除API"""
        url = reverse('iot_system:sensor_troubleshooting', kwargs={'sensor_id': self.sensor.id})
        data = {
            'issue_type': 'calibration',
            'parameters': {'param1': 'value1'}
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('troubleshooting', response.data)
    
    def test_actuator_troubleshooting_api(self):
        """测试执行器故障排除API"""
        url = reverse('iot_system:actuator_troubleshooting', kwargs={'actuator_id': self.actuator.id})
        data = {
            'issue_type': 'mechanical',
            'parameters': {'param1': 'value1'}
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('troubleshooting', response.data)
    
    def test_iot_device_maintenance_api(self):
        """测试物联网设备维护API"""
        url = reverse('iot_system:iot_device_maintenance', kwargs={'device_id': self.device.id})
        data = {
            'maintenance_type': 'routine',
            'parameters': {'param1': 'value1'}
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('maintenance', response.data)
    
    def test_sensor_maintenance_api(self):
        """测试传感器维护API"""
        url = reverse('iot_system:sensor_maintenance', kwargs={'sensor_id': self.sensor.id})
        data = {
            'maintenance_type': 'calibration',
            'parameters': {'param1': 'value1'}
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('maintenance', response.data)
    
    def test_actuator_maintenance_api(self):
        """测试执行器维护API"""
        url = reverse('iot_system:actuator_maintenance', kwargs={'actuator_id': self.actuator.id})
        data = {
            'maintenance_type': 'cleaning',
            'parameters': {'param1': 'value1'}
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('maintenance', response.data)
    
    def test_iot_device_backup_api(self):
        """测试物联网设备备份API"""
        url = reverse('iot_system:iot_device_backup', kwargs={'device_id': self.device.id})
        data = {
            'backup_type': 'full',
            'parameters': {'param1': 'value1'}
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('backup', response.data)
    
    def test_sensor_backup_api(self):
        """测试传感器备份API"""
        url = reverse('iot_system:sensor_backup', kwargs={'sensor_id': self.sensor.id})
        data = {
            'backup_type': 'data',
            'parameters': {'param1': 'value1'}
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('backup', response.data)
    
    def test_actuator_backup_api(self):
        """测试执行器备份API"""
        url = reverse('iot_system:actuator_backup', kwargs={'actuator_id': self.actuator.id})
        data = {
            'backup_type': 'config',
            'parameters': {'param1': 'value1'}
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('backup', response.data)
    
    def test_iot_device_restore_api(self):
        """测试物联网设备恢复API"""
        url = reverse('iot_system:iot_device_restore', kwargs={'device_id': self.device.id})
        data = {
            'restore_type': 'full',
            'parameters': {'param1': 'value1'}
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('restore', response.data)
    
    def test_sensor_restore_api(self):
        """测试传感器恢复API"""
        url = reverse('iot_system:sensor_restore', kwargs={'sensor_id': self.sensor.id})
        data = {
            'restore_type': 'data',
            'parameters': {'param1': 'value1'}
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('restore', response.data)
    
    def test_actuator_restore_api(self):
        """测试执行器恢复API"""
        url = reverse('iot_system:actuator_restore', kwargs={'actuator_id': self.actuator.id})
        data = {
            'restore_type': 'config',
            'parameters': {'param1': 'value1'}
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('restore', response.data)
    
    def test_iot_device_update_api(self):
        """测试物联网设备更新API"""
        url = reverse('iot_system:iot_device_update', kwargs={'device_id': self.device.id})
        data = {
            'name': 'Updated Device',
            'description': 'Updated IoT device',
            'location': 'Room 102',
            'capabilities': ['temperature', 'humidity', 'pressure']
        }
        response = self.client.put(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['name'], 'Updated Device')
    
    def test_sensor_update_api(self):
        """测试传感器更新API"""
        url = reverse('iot_system:sensor_update', kwargs={'sensor_id': self.sensor.id})
        data = {
            'name': 'Updated Sensor',
            'description': 'Updated sensor',
            'unit': 'fahrenheit',
            'threshold_min': 32.0,
            'threshold_max': 212.0
        }
        response = self.client.put(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['name'], 'Updated Sensor')
    
    def test_actuator_update_api(self):
        """测试执行器更新API"""
        url = reverse('iot_system:actuator_update', kwargs={'actuator_id': self.actuator.id})
        data = {
            'name': 'Updated Actuator',
            'description': 'Updated actuator',
            'capabilities': ['on', 'off', 'dim']
        }
        response = self.client.put(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['name'], 'Updated Actuator')
    
    def test_device_group_update_api(self):
        """测试设备组更新API"""
        url = reverse('iot_system:device_group_update', kwargs={'group_id': self.device_group.id})
        data = {
            'name': 'Updated Device Group',
            'description': 'Updated device group',
            'capabilities': ['temperature', 'humidity', 'pressure']
        }
        response = self.client.put(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['name'], 'Updated Device Group')
    
    def test_iot_device_delete_api(self):
        """测试物联网设备删除API"""
        url = reverse('iot_system:iot_device_delete', kwargs={'device_id': self.device.id})
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(IoTDevice.objects.count(), 0)
    
    def test_sensor_delete_api(self):
        """测试传感器删除API"""
        url = reverse('iot_system:sensor_delete', kwargs={'sensor_id': self.sensor.id})
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(Sensor.objects.count(), 0)
    
    def test_actuator_delete_api(self):
        """测试执行器删除API"""
        url = reverse('iot_system:actuator_delete', kwargs={'actuator_id': self.actuator.id})
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(Actuator.objects.count(), 0)
    
    def test_device_group_delete_api(self):
        """测试设备组删除API"""
        url = reverse('iot_system:device_group_delete', kwargs={'group_id': self.device_group.id})
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(DeviceGroup.objects.count(), 0)
