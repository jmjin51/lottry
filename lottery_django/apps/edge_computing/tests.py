"""
边缘计算测试用例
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
    EdgeNode, EdgeApplication, EdgeTask, EdgeModel, EdgeData,
    EdgeNetwork, EdgeConnection, EdgeMetric, EdgeLog
)

User = get_user_model()


class EdgeComputingTestCase(TestCase):
    """边缘计算基础测试"""
    
    def setUp(self):
        """设置测试数据"""
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        self.client = Client()
        
        # 创建边缘节点
        self.node = EdgeNode.objects.create(
            name='Test Edge Node',
            description='Test edge node',
            owner=self.user,
            node_type='compute',
            ip_address='192.168.1.100',
            port=8080,
            protocol='http',
            cpu_cores=4,
            memory_gb=8,
            storage_gb=100,
            capabilities=['compute', 'storage'],
            status='online'
        )
        
        # 创建边缘应用
        self.application = EdgeApplication.objects.create(
            name='Test Application',
            description='Test edge application',
            node=self.node,
            deployment_type='container',
            source_path='/app',
            port=3000,
            environment={'ENV': 'production'},
            status='running'
        )
        
        # 创建边缘任务
        self.task = EdgeTask.objects.create(
            name='Test Task',
            description='Test edge task',
            created_by=self.user,
            task_type='computation',
            assigned_node=self.node,
            parameters={'param1': 'value1'},
            requirements={'cpu': 2, 'memory': 4},
            priority='normal'
        )
        
        # 创建边缘模型
        self.model = EdgeModel.objects.create(
            name='Test Model',
            description='Test edge model',
            node=self.node,
            model_type='ml',
            version='1.0.0',
            model_data={'weights': 'test_weights'},
            config={'input_size': 784, 'output_size': 10},
            status='deployed'
        )
        
        # 创建边缘数据
        self.data = EdgeData.objects.create(
            name='Test Data',
            description='Test edge data',
            node=self.node,
            data_type='training',
            raw_data={'data': 'test_data'},
            processed_data={'processed': 'test_processed'},
            processing_type='batch',
            status='processed'
        )
        
        # 创建边缘网络
        self.network = EdgeNetwork.objects.create(
            name='Test Network',
            description='Test edge network',
            owner=self.user,
            network_type='mesh',
            topology={'nodes': ['node1', 'node2']},
            capabilities=['routing', 'load_balancing'],
            rules={'rule1': 'value1'}
        )
    
    def test_edge_node_creation(self):
        """测试边缘节点创建"""
        self.assertEqual(self.node.name, 'Test Edge Node')
        self.assertEqual(self.node.node_type, 'compute')
        self.assertEqual(self.node.owner, self.user)
        self.assertEqual(self.node.ip_address, '192.168.1.100')
        self.assertEqual(self.node.cpu_cores, 4)
        self.assertEqual(self.node.memory_gb, 8)
        self.assertEqual(self.node.status, 'online')
    
    def test_edge_application_creation(self):
        """测试边缘应用创建"""
        self.assertEqual(self.application.name, 'Test Application')
        self.assertEqual(self.application.node, self.node)
        self.assertEqual(self.application.deployment_type, 'container')
        self.assertEqual(self.application.port, 3000)
        self.assertEqual(self.application.status, 'running')
    
    def test_edge_task_creation(self):
        """测试边缘任务创建"""
        self.assertEqual(self.task.name, 'Test Task')
        self.assertEqual(self.task.task_type, 'computation')
        self.assertEqual(self.task.created_by, self.user)
        self.assertEqual(self.task.assigned_node, self.node)
        self.assertEqual(self.task.priority, 'normal')
        self.assertEqual(self.task.status, 'pending')
    
    def test_edge_model_creation(self):
        """测试边缘模型创建"""
        self.assertEqual(self.model.name, 'Test Model')
        self.assertEqual(self.model.node, self.node)
        self.assertEqual(self.model.model_type, 'ml')
        self.assertEqual(self.model.version, '1.0.0')
        self.assertEqual(self.model.status, 'deployed')
    
    def test_edge_data_creation(self):
        """测试边缘数据创建"""
        self.assertEqual(self.data.name, 'Test Data')
        self.assertEqual(self.data.node, self.node)
        self.assertEqual(self.data.data_type, 'training')
        self.assertEqual(self.data.processing_type, 'batch')
        self.assertEqual(self.data.status, 'processed')
    
    def test_edge_network_creation(self):
        """测试边缘网络创建"""
        self.assertEqual(self.network.name, 'Test Network')
        self.assertEqual(self.network.network_type, 'mesh')
        self.assertEqual(self.network.owner, self.user)
        self.assertEqual(self.network.capabilities, ['routing', 'load_balancing'])
    
    def test_edge_connection_creation(self):
        """测试边缘连接创建"""
        connection = EdgeConnection.objects.create(
            network=self.network,
            node=self.node,
            from_node=self.node,
            connection_type='wifi',
            bandwidth=1000,
            latency=5.0,
            protocol='tcp'
        )
        
        self.assertEqual(connection.network, self.network)
        self.assertEqual(connection.node, self.node)
        self.assertEqual(connection.from_node, self.node)
        self.assertEqual(connection.connection_type, 'wifi')
        self.assertEqual(connection.bandwidth, 1000)
        self.assertEqual(connection.latency, 5.0)
    
    def test_edge_metric_creation(self):
        """测试边缘指标创建"""
        metric = EdgeMetric.objects.create(
            node=self.node,
            metric_name='cpu_usage',
            value=75.5
        )
        
        self.assertEqual(metric.node, self.node)
        self.assertEqual(metric.metric_name, 'cpu_usage')
        self.assertEqual(metric.value, 75.5)
    
    def test_edge_log_creation(self):
        """测试边缘日志创建"""
        log = EdgeLog.objects.create(
            node=self.node,
            level='info',
            message='Test edge log',
            details={'operation': 'task_execution'}
        )
        
        self.assertEqual(log.node, self.node)
        self.assertEqual(log.level, 'info')
        self.assertEqual(log.message, 'Test edge log')


class EdgeComputingAPITestCase(APITestCase):
    """边缘计算API测试"""
    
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
        self.node = EdgeNode.objects.create(
            name='Test Edge Node',
            owner=self.user,
            node_type='compute',
            ip_address='192.168.1.100',
            port=8080,
            status='online'
        )
        
        self.application = EdgeApplication.objects.create(
            name='Test Application',
            node=self.node,
            deployment_type='container',
            status='running'
        )
        
        self.task = EdgeTask.objects.create(
            name='Test Task',
            created_by=self.user,
            task_type='computation',
            assigned_node=self.node,
            status='pending'
        )
        
        self.model = EdgeModel.objects.create(
            name='Test Model',
            node=self.node,
            model_type='ml',
            status='deployed'
        )
        
        self.data = EdgeData.objects.create(
            name='Test Data',
            node=self.node,
            data_type='training',
            status='processed'
        )
        
        self.network = EdgeNetwork.objects.create(
            name='Test Network',
            owner=self.user,
            network_type='mesh'
        )
    
    def test_edge_node_list_api(self):
        """测试边缘节点列表API"""
        url = reverse('edge_computing:edge_node_list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('results', response.data)
    
    def test_edge_node_create_api(self):
        """测试边缘节点创建API"""
        url = reverse('edge_computing:edge_node_create')
        data = {
            'name': 'New Edge Node',
            'description': 'New edge node',
            'node_type': 'storage',
            'ip_address': '192.168.1.200',
            'port': 9090,
            'cpu_cores': 8,
            'memory_gb': 16,
            'storage_gb': 200,
            'status': 'online'
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(EdgeNode.objects.count(), 2)
    
    def test_edge_application_list_api(self):
        """测试边缘应用列表API"""
        url = reverse('edge_computing:edge_application_list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('results', response.data)
    
    def test_edge_application_create_api(self):
        """测试边缘应用创建API"""
        url = reverse('edge_computing:edge_application_create')
        data = {
            'name': 'New Application',
            'description': 'New edge application',
            'node': self.node.id,
            'deployment_type': 'vm',
            'source_path': '/new_app',
            'port': 4000,
            'environment': {'ENV': 'development'},
            'status': 'running'
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(EdgeApplication.objects.count(), 2)
    
    def test_edge_task_list_api(self):
        """测试边缘任务列表API"""
        url = reverse('edge_computing:edge_task_list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('results', response.data)
    
    def test_edge_task_create_api(self):
        """测试边缘任务创建API"""
        url = reverse('edge_computing:edge_task_create')
        data = {
            'name': 'New Task',
            'description': 'New edge task',
            'task_type': 'inference',
            'assigned_node': self.node.id,
            'parameters': {'param1': 'value1'},
            'requirements': {'cpu': 4, 'memory': 8},
            'priority': 'high'
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(EdgeTask.objects.count(), 2)
    
    def test_edge_model_list_api(self):
        """测试边缘模型列表API"""
        url = reverse('edge_computing:edge_model_list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('results', response.data)
    
    def test_edge_model_create_api(self):
        """测试边缘模型创建API"""
        url = reverse('edge_computing:edge_model_create')
        data = {
            'name': 'New Model',
            'description': 'New edge model',
            'node': self.node.id,
            'model_type': 'dl',
            'version': '2.0.0',
            'model_data': {'weights': 'new_weights'},
            'config': {'input_size': 1024, 'output_size': 20},
            'status': 'deployed'
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(EdgeModel.objects.count(), 2)
    
    def test_edge_data_list_api(self):
        """测试边缘数据列表API"""
        url = reverse('edge_computing:edge_data_list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('results', response.data)
    
    def test_edge_data_create_api(self):
        """测试边缘数据创建API"""
        url = reverse('edge_computing:edge_data_create')
        data = {
            'name': 'New Data',
            'description': 'New edge data',
            'node': self.node.id,
            'data_type': 'inference',
            'raw_data': {'data': 'new_data'},
            'processed_data': {'processed': 'new_processed'},
            'processing_type': 'stream',
            'status': 'processing'
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(EdgeData.objects.count(), 2)
    
    def test_edge_network_list_api(self):
        """测试边缘网络列表API"""
        url = reverse('edge_computing:edge_network_list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('results', response.data)
    
    def test_edge_network_create_api(self):
        """测试边缘网络创建API"""
        url = reverse('edge_computing:edge_network_create')
        data = {
            'name': 'New Network',
            'description': 'New edge network',
            'network_type': 'star',
            'topology': {'nodes': ['node1', 'node2', 'node3']},
            'capabilities': ['routing', 'load_balancing', 'fault_tolerance'],
            'rules': {'rule1': 'value1', 'rule2': 'value2'}
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(EdgeNetwork.objects.count(), 2)
    
    def test_edge_task_execute_api(self):
        """测试边缘任务执行API"""
        url = reverse('edge_computing:edge_task_execute', kwargs={'task_id': self.task.id})
        response = self.client.post(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['status'], 'running')
    
    def test_edge_task_cancel_api(self):
        """测试边缘任务取消API"""
        self.task.status = 'running'
        self.task.save()
        
        url = reverse('edge_computing:edge_task_cancel', kwargs={'task_id': self.task.id})
        response = self.client.post(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['status'], 'cancelled')
    
    def test_edge_task_result_api(self):
        """测试边缘任务结果API"""
        self.task.status = 'completed'
        self.task.result = {'output': 'test_result'}
        self.task.save()
        
        url = reverse('edge_computing:edge_task_result', kwargs={'task_id': self.task.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('result', response.data)
    
    def test_edge_node_status_api(self):
        """测试边缘节点状态API"""
        url = reverse('edge_computing:edge_node_status', kwargs={'node_id': self.node.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('status', response.data)
    
    def test_edge_application_status_api(self):
        """测试边缘应用状态API"""
        url = reverse('edge_computing:edge_application_status', kwargs={'application_id': self.application.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('status', response.data)
    
    def test_edge_model_status_api(self):
        """测试边缘模型状态API"""
        url = reverse('edge_computing:edge_model_status', kwargs={'model_id': self.model.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('status', response.data)
    
    def test_edge_data_status_api(self):
        """测试边缘数据状态API"""
        url = reverse('edge_computing:edge_data_status', kwargs={'data_id': self.data.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('status', response.data)
    
    def test_edge_node_health_api(self):
        """测试边缘节点健康检查API"""
        url = reverse('edge_computing:edge_node_health', kwargs={'node_id': self.node.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('health', response.data)
    
    def test_edge_application_health_api(self):
        """测试边缘应用健康检查API"""
        url = reverse('edge_computing:edge_application_health', kwargs={'application_id': self.application.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('health', response.data)
    
    def test_edge_model_health_api(self):
        """测试边缘模型健康检查API"""
        url = reverse('edge_computing:edge_model_health', kwargs={'model_id': self.model.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('health', response.data)
    
    def test_edge_data_health_api(self):
        """测试边缘数据健康检查API"""
        url = reverse('edge_computing:edge_data_health', kwargs={'data_id': self.data.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('health', response.data)
    
    def test_edge_node_monitoring_api(self):
        """测试边缘节点监控API"""
        url = reverse('edge_computing:edge_node_monitoring', kwargs={'node_id': self.node.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('monitoring', response.data)
    
    def test_edge_application_monitoring_api(self):
        """测试边缘应用监控API"""
        url = reverse('edge_computing:edge_application_monitoring', kwargs={'application_id': self.application.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('monitoring', response.data)
    
    def test_edge_model_monitoring_api(self):
        """测试边缘模型监控API"""
        url = reverse('edge_computing:edge_model_monitoring', kwargs={'model_id': self.model.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('monitoring', response.data)
    
    def test_edge_data_monitoring_api(self):
        """测试边缘数据监控API"""
        url = reverse('edge_computing:edge_data_monitoring', kwargs={'data_id': self.data.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('monitoring', response.data)
    
    def test_edge_node_analytics_api(self):
        """测试边缘节点分析API"""
        url = reverse('edge_computing:edge_node_analytics', kwargs={'node_id': self.node.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('analytics', response.data)
    
    def test_edge_application_analytics_api(self):
        """测试边缘应用分析API"""
        url = reverse('edge_computing:edge_application_analytics', kwargs={'application_id': self.application.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('analytics', response.data)
    
    def test_edge_model_analytics_api(self):
        """测试边缘模型分析API"""
        url = reverse('edge_computing:edge_model_analytics', kwargs={'model_id': self.model.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('analytics', response.data)
    
    def test_edge_data_analytics_api(self):
        """测试边缘数据分析API"""
        url = reverse('edge_computing:edge_data_analytics', kwargs={'data_id': self.data.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('analytics', response.data)
    
    def test_edge_node_optimization_api(self):
        """测试边缘节点优化API"""
        url = reverse('edge_computing:edge_node_optimization', kwargs={'node_id': self.node.id})
        data = {
            'optimization_type': 'performance',
            'parameters': {'param1': 'value1'}
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('optimization', response.data)
    
    def test_edge_application_optimization_api(self):
        """测试边缘应用优化API"""
        url = reverse('edge_computing:edge_application_optimization', kwargs={'application_id': self.application.id})
        data = {
            'optimization_type': 'efficiency',
            'parameters': {'param1': 'value1'}
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('optimization', response.data)
    
    def test_edge_model_optimization_api(self):
        """测试边缘模型优化API"""
        url = reverse('edge_computing:edge_model_optimization', kwargs={'model_id': self.model.id})
        data = {
            'optimization_type': 'accuracy',
            'parameters': {'param1': 'value1'}
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('optimization', response.data)
    
    def test_edge_data_optimization_api(self):
        """测试边缘数据优化API"""
        url = reverse('edge_computing:edge_data_optimization', kwargs={'data_id': self.data.id})
        data = {
            'optimization_type': 'compression',
            'parameters': {'param1': 'value1'}
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('optimization', response.data)
    
    def test_edge_node_troubleshooting_api(self):
        """测试边缘节点故障排除API"""
        url = reverse('edge_computing:edge_node_troubleshooting', kwargs={'node_id': self.node.id})
        data = {
            'issue_type': 'performance',
            'parameters': {'param1': 'value1'}
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('troubleshooting', response.data)
    
    def test_edge_application_troubleshooting_api(self):
        """测试边缘应用故障排除API"""
        url = reverse('edge_computing:edge_application_troubleshooting', kwargs={'application_id': self.application.id})
        data = {
            'issue_type': 'deployment',
            'parameters': {'param1': 'value1'}
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('troubleshooting', response.data)
    
    def test_edge_model_troubleshooting_api(self):
        """测试边缘模型故障排除API"""
        url = reverse('edge_computing:edge_model_troubleshooting', kwargs={'model_id': self.model.id})
        data = {
            'issue_type': 'inference',
            'parameters': {'param1': 'value1'}
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('troubleshooting', response.data)
    
    def test_edge_data_troubleshooting_api(self):
        """测试边缘数据故障排除API"""
        url = reverse('edge_computing:edge_data_troubleshooting', kwargs={'data_id': self.data.id})
        data = {
            'issue_type': 'processing',
            'parameters': {'param1': 'value1'}
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('troubleshooting', response.data)
    
    def test_edge_node_maintenance_api(self):
        """测试边缘节点维护API"""
        url = reverse('edge_computing:edge_node_maintenance', kwargs={'node_id': self.node.id})
        data = {
            'maintenance_type': 'routine',
            'parameters': {'param1': 'value1'}
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('maintenance', response.data)
    
    def test_edge_application_maintenance_api(self):
        """测试边缘应用维护API"""
        url = reverse('edge_computing:edge_application_maintenance', kwargs={'application_id': self.application.id})
        data = {
            'maintenance_type': 'update',
            'parameters': {'param1': 'value1'}
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('maintenance', response.data)
    
    def test_edge_model_maintenance_api(self):
        """测试边缘模型维护API"""
        url = reverse('edge_computing:edge_model_maintenance', kwargs={'model_id': self.model.id})
        data = {
            'maintenance_type': 'retraining',
            'parameters': {'param1': 'value1'}
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('maintenance', response.data)
    
    def test_edge_data_maintenance_api(self):
        """测试边缘数据维护API"""
        url = reverse('edge_computing:edge_data_maintenance', kwargs={'data_id': self.data.id})
        data = {
            'maintenance_type': 'cleanup',
            'parameters': {'param1': 'value1'}
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('maintenance', response.data)
    
    def test_edge_node_backup_api(self):
        """测试边缘节点备份API"""
        url = reverse('edge_computing:edge_node_backup', kwargs={'node_id': self.node.id})
        data = {
            'backup_type': 'full',
            'parameters': {'param1': 'value1'}
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('backup', response.data)
    
    def test_edge_application_backup_api(self):
        """测试边缘应用备份API"""
        url = reverse('edge_computing:edge_application_backup', kwargs={'application_id': self.application.id})
        data = {
            'backup_type': 'full',
            'parameters': {'param1': 'value1'}
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('backup', response.data)
    
    def test_edge_model_backup_api(self):
        """测试边缘模型备份API"""
        url = reverse('edge_computing:edge_model_backup', kwargs={'model_id': self.model.id})
        data = {
            'backup_type': 'full',
            'parameters': {'param1': 'value1'}
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('backup', response.data)
    
    def test_edge_data_backup_api(self):
        """测试边缘数据备份API"""
        url = reverse('edge_computing:edge_data_backup', kwargs={'data_id': self.data.id})
        data = {
            'backup_type': 'full',
            'parameters': {'param1': 'value1'}
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('backup', response.data)
    
    def test_edge_node_restore_api(self):
        """测试边缘节点恢复API"""
        url = reverse('edge_computing:edge_node_restore', kwargs={'node_id': self.node.id})
        data = {
            'restore_type': 'full',
            'parameters': {'param1': 'value1'}
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('restore', response.data)
    
    def test_edge_application_restore_api(self):
        """测试边缘应用恢复API"""
        url = reverse('edge_computing:edge_application_restore', kwargs={'application_id': self.application.id})
        data = {
            'restore_type': 'full',
            'parameters': {'param1': 'value1'}
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('restore', response.data)
    
    def test_edge_model_restore_api(self):
        """测试边缘模型恢复API"""
        url = reverse('edge_computing:edge_model_restore', kwargs={'model_id': self.model.id})
        data = {
            'restore_type': 'full',
            'parameters': {'param1': 'value1'}
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('restore', response.data)
    
    def test_edge_data_restore_api(self):
        """测试边缘数据恢复API"""
        url = reverse('edge_computing:edge_data_restore', kwargs={'data_id': self.data.id})
        data = {
            'restore_type': 'full',
            'parameters': {'param1': 'value1'}
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('restore', response.data)
    
    def test_edge_node_update_api(self):
        """测试边缘节点更新API"""
        url = reverse('edge_computing:edge_node_update', kwargs={'node_id': self.node.id})
        data = {
            'name': 'Updated Edge Node',
            'description': 'Updated edge node',
            'cpu_cores': 8,
            'memory_gb': 16,
            'storage_gb': 200
        }
        response = self.client.put(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['name'], 'Updated Edge Node')
    
    def test_edge_application_update_api(self):
        """测试边缘应用更新API"""
        url = reverse('edge_computing:edge_application_update', kwargs={'application_id': self.application.id})
        data = {
            'name': 'Updated Application',
            'description': 'Updated edge application',
            'port': 4000,
            'environment': {'ENV': 'production'}
        }
        response = self.client.put(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['name'], 'Updated Application')
    
    def test_edge_task_update_api(self):
        """测试边缘任务更新API"""
        url = reverse('edge_computing:edge_task_update', kwargs={'task_id': self.task.id})
        data = {
            'name': 'Updated Task',
            'description': 'Updated edge task',
            'priority': 'high',
            'parameters': {'param1': 'updated_value1'}
        }
        response = self.client.put(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['name'], 'Updated Task')
    
    def test_edge_model_update_api(self):
        """测试边缘模型更新API"""
        url = reverse('edge_computing:edge_model_update', kwargs={'model_id': self.model.id})
        data = {
            'name': 'Updated Model',
            'description': 'Updated edge model',
            'version': '2.0.0',
            'config': {'input_size': 1024, 'output_size': 20}
        }
        response = self.client.put(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['name'], 'Updated Model')
    
    def test_edge_data_update_api(self):
        """测试边缘数据更新API"""
        url = reverse('edge_computing:edge_data_update', kwargs={'data_id': self.data.id})
        data = {
            'name': 'Updated Data',
            'description': 'Updated edge data',
            'data_type': 'inference',
            'processing_type': 'stream'
        }
        response = self.client.put(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['name'], 'Updated Data')
    
    def test_edge_network_update_api(self):
        """测试边缘网络更新API"""
        url = reverse('edge_computing:edge_network_update', kwargs={'network_id': self.network.id})
        data = {
            'name': 'Updated Network',
            'description': 'Updated edge network',
            'network_type': 'star',
            'capabilities': ['routing', 'load_balancing', 'fault_tolerance']
        }
        response = self.client.put(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['name'], 'Updated Network')
    
    def test_edge_node_delete_api(self):
        """测试边缘节点删除API"""
        url = reverse('edge_computing:edge_node_delete', kwargs={'node_id': self.node.id})
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(EdgeNode.objects.count(), 0)
    
    def test_edge_application_delete_api(self):
        """测试边缘应用删除API"""
        url = reverse('edge_computing:edge_application_delete', kwargs={'application_id': self.application.id})
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(EdgeApplication.objects.count(), 0)
    
    def test_edge_task_delete_api(self):
        """测试边缘任务删除API"""
        url = reverse('edge_computing:edge_task_delete', kwargs={'task_id': self.task.id})
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(EdgeTask.objects.count(), 0)
    
    def test_edge_model_delete_api(self):
        """测试边缘模型删除API"""
        url = reverse('edge_computing:edge_model_delete', kwargs={'model_id': self.model.id})
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(EdgeModel.objects.count(), 0)
    
    def test_edge_data_delete_api(self):
        """测试边缘数据删除API"""
        url = reverse('edge_computing:edge_data_delete', kwargs={'data_id': self.data.id})
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(EdgeData.objects.count(), 0)
    
    def test_edge_network_delete_api(self):
        """测试边缘网络删除API"""
        url = reverse('edge_computing:edge_network_delete', kwargs={'network_id': self.network.id})
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(EdgeNetwork.objects.count(), 0)
