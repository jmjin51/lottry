"""
量子计算测试用例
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
    QuantumProcessor, QuantumAlgorithm, QuantumCircuit, QuantumJob,
    QuantumGate, QuantumState, QuantumError, QuantumMetric, QuantumLog
)

User = get_user_model()


class QuantumComputingTestCase(TestCase):
    """量子计算基础测试"""
    
    def setUp(self):
        """设置测试数据"""
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        self.client = Client()
        
        # 创建量子处理器
        self.processor = QuantumProcessor.objects.create(
            name='Test Quantum Processor',
            description='Test quantum processor for testing',
            created_by=self.user,
            qubit_count=5,
            coherence_time=100.0,
            gate_fidelity=0.99,
            status='online'
        )
        
        # 创建量子算法
        self.algorithm = QuantumAlgorithm.objects.create(
            name='Test Algorithm',
            description='Test quantum algorithm',
            created_by=self.user,
            algorithm_type='optimization',
            version='1.0.0',
            parameters={'param1': 'value1'},
            code='def test_algorithm(): pass'
        )
        
        # 创建量子电路
        self.circuit = QuantumCircuit.objects.create(
            name='Test Circuit',
            description='Test quantum circuit',
            algorithm=self.algorithm,
            processor=self.processor,
            qubit_count=3,
            depth=5,
            gates=['H', 'CNOT', 'X'],
            circuit_data={'gates': ['H', 'CNOT', 'X']}
        )
    
    def test_quantum_processor_creation(self):
        """测试量子处理器创建"""
        self.assertEqual(self.processor.name, 'Test Quantum Processor')
        self.assertEqual(self.processor.qubit_count, 5)
        self.assertEqual(self.processor.status, 'online')
        self.assertTrue(self.processor.is_active)
    
    def test_quantum_algorithm_creation(self):
        """测试量子算法创建"""
        self.assertEqual(self.algorithm.name, 'Test Algorithm')
        self.assertEqual(self.algorithm.algorithm_type, 'optimization')
        self.assertEqual(self.algorithm.version, '1.0.0')
    
    def test_quantum_circuit_creation(self):
        """测试量子电路创建"""
        self.assertEqual(self.circuit.name, 'Test Circuit')
        self.assertEqual(self.circuit.qubit_count, 3)
        self.assertEqual(self.circuit.depth, 5)
        self.assertEqual(self.circuit.algorithm, self.algorithm)
        self.assertEqual(self.circuit.processor, self.processor)
    
    def test_quantum_job_creation(self):
        """测试量子任务创建"""
        job = QuantumJob.objects.create(
            name='Test Job',
            description='Test quantum job',
            created_by=self.user,
            circuit=self.circuit,
            processor=self.processor,
            shots=1000,
            parameters={'param1': 'value1'},
            priority='normal'
        )
        
        self.assertEqual(job.name, 'Test Job')
        self.assertEqual(job.shots, 1000)
        self.assertEqual(job.status, 'pending')
        self.assertEqual(job.circuit, self.circuit)
        self.assertEqual(job.processor, self.processor)
    
    def test_quantum_gate_creation(self):
        """测试量子门创建"""
        gate = QuantumGate.objects.create(
            name='Test Gate',
            description='Test quantum gate',
            gate_type='single_qubit',
            qubits=[0],
            parameters={'angle': 1.57},
            matrix=[[1, 0], [0, 1]]
        )
        
        self.assertEqual(gate.name, 'Test Gate')
        self.assertEqual(gate.gate_type, 'single_qubit')
        self.assertEqual(gate.qubits, [0])
    
    def test_quantum_state_creation(self):
        """测试量子状态创建"""
        job = QuantumJob.objects.create(
            name='Test Job',
            created_by=self.user,
            circuit=self.circuit,
            processor=self.processor,
            shots=1000
        )
        
        state = QuantumState.objects.create(
            job=job,
            qubit_count=3,
            state_vector=[0.707, 0, 0, 0.707],
            measurement_results={'00': 500, '11': 500}
        )
        
        self.assertEqual(state.job, job)
        self.assertEqual(state.qubit_count, 3)
        self.assertEqual(len(state.state_vector), 4)
    
    def test_quantum_error_creation(self):
        """测试量子错误创建"""
        error = QuantumError.objects.create(
            processor=self.processor,
            error_type='gate_error',
            severity='warning',
            message='Test quantum error',
            details={'error_code': 'QE001'}
        )
        
        self.assertEqual(error.processor, self.processor)
        self.assertEqual(error.error_type, 'gate_error')
        self.assertEqual(error.severity, 'warning')
    
    def test_quantum_metric_creation(self):
        """测试量子指标创建"""
        metric = QuantumMetric.objects.create(
            processor=self.processor,
            metric_name='gate_fidelity',
            value=0.99
        )
        
        self.assertEqual(metric.processor, self.processor)
        self.assertEqual(metric.metric_name, 'gate_fidelity')
        self.assertEqual(metric.value, 0.99)
    
    def test_quantum_log_creation(self):
        """测试量子日志创建"""
        log = QuantumLog.objects.create(
            processor=self.processor,
            level='info',
            message='Test quantum log',
            details={'operation': 'gate_application'}
        )
        
        self.assertEqual(log.processor, self.processor)
        self.assertEqual(log.level, 'info')
        self.assertEqual(log.message, 'Test quantum log')


class QuantumComputingAPITestCase(APITestCase):
    """量子计算API测试"""
    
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
        self.processor = QuantumProcessor.objects.create(
            name='Test Processor',
            created_by=self.user,
            qubit_count=5,
            status='online'
        )
        
        self.algorithm = QuantumAlgorithm.objects.create(
            name='Test Algorithm',
            created_by=self.user,
            algorithm_type='optimization'
        )
        
        self.circuit = QuantumCircuit.objects.create(
            name='Test Circuit',
            algorithm=self.algorithm,
            processor=self.processor,
            qubit_count=3
        )
    
    def test_quantum_processor_list_api(self):
        """测试量子处理器列表API"""
        url = reverse('quantum_computing:quantum_processor_list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('results', response.data)
    
    def test_quantum_processor_create_api(self):
        """测试量子处理器创建API"""
        url = reverse('quantum_computing:quantum_processor_create')
        data = {
            'name': 'New Processor',
            'description': 'New quantum processor',
            'qubit_count': 10,
            'coherence_time': 200.0,
            'gate_fidelity': 0.995,
            'status': 'online'
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(QuantumProcessor.objects.count(), 2)
    
    def test_quantum_algorithm_list_api(self):
        """测试量子算法列表API"""
        url = reverse('quantum_computing:quantum_algorithm_list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('results', response.data)
    
    def test_quantum_algorithm_create_api(self):
        """测试量子算法创建API"""
        url = reverse('quantum_computing:quantum_algorithm_create')
        data = {
            'name': 'New Algorithm',
            'description': 'New quantum algorithm',
            'algorithm_type': 'machine_learning',
            'version': '2.0.0',
            'parameters': {'param1': 'value1'},
            'code': 'def new_algorithm(): pass'
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(QuantumAlgorithm.objects.count(), 2)
    
    def test_quantum_circuit_list_api(self):
        """测试量子电路列表API"""
        url = reverse('quantum_computing:quantum_circuit_list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('results', response.data)
    
    def test_quantum_circuit_create_api(self):
        """测试量子电路创建API"""
        url = reverse('quantum_computing:quantum_circuit_create')
        data = {
            'name': 'New Circuit',
            'description': 'New quantum circuit',
            'algorithm': self.algorithm.id,
            'processor': self.processor.id,
            'qubit_count': 5,
            'depth': 10,
            'gates': ['H', 'CNOT', 'X', 'Y'],
            'circuit_data': {'gates': ['H', 'CNOT', 'X', 'Y']}
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(QuantumCircuit.objects.count(), 2)
    
    def test_quantum_job_list_api(self):
        """测试量子任务列表API"""
        url = reverse('quantum_computing:quantum_job_list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('results', response.data)
    
    def test_quantum_job_create_api(self):
        """测试量子任务创建API"""
        url = reverse('quantum_computing:quantum_job_create')
        data = {
            'name': 'New Job',
            'description': 'New quantum job',
            'circuit': self.circuit.id,
            'processor': self.processor.id,
            'shots': 2000,
            'parameters': {'param1': 'value1'},
            'priority': 'high'
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(QuantumJob.objects.count(), 1)
    
    def test_quantum_job_execute_api(self):
        """测试量子任务执行API"""
        job = QuantumJob.objects.create(
            name='Test Job',
            created_by=self.user,
            circuit=self.circuit,
            processor=self.processor,
            shots=1000
        )
        
        url = reverse('quantum_computing:quantum_job_execute', kwargs={'job_id': job.id})
        response = self.client.post(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['status'], 'running')
    
    def test_quantum_job_cancel_api(self):
        """测试量子任务取消API"""
        job = QuantumJob.objects.create(
            name='Test Job',
            created_by=self.user,
            circuit=self.circuit,
            processor=self.processor,
            shots=1000,
            status='running'
        )
        
        url = reverse('quantum_computing:quantum_job_cancel', kwargs={'job_id': job.id})
        response = self.client.post(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['status'], 'cancelled')
    
    def test_quantum_job_result_api(self):
        """测试量子任务结果API"""
        job = QuantumJob.objects.create(
            name='Test Job',
            created_by=self.user,
            circuit=self.circuit,
            processor=self.processor,
            shots=1000,
            status='completed'
        )
        
        url = reverse('quantum_computing:quantum_job_result', kwargs={'job_id': job.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('result', response.data)
    
    def test_quantum_processor_status_api(self):
        """测试量子处理器状态API"""
        url = reverse('quantum_computing:quantum_processor_status', kwargs={'processor_id': self.processor.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('status', response.data)
    
    def test_quantum_processor_metrics_api(self):
        """测试量子处理器指标API"""
        url = reverse('quantum_computing:quantum_processor_metrics', kwargs={'processor_id': self.processor.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('metrics', response.data)
    
    def test_quantum_algorithm_execute_api(self):
        """测试量子算法执行API"""
        url = reverse('quantum_computing:quantum_algorithm_execute', kwargs={'algorithm_id': self.algorithm.id})
        data = {
            'processor': self.processor.id,
            'shots': 1000,
            'parameters': {'param1': 'value1'}
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('job_id', response.data)
    
    def test_quantum_circuit_simulate_api(self):
        """测试量子电路模拟API"""
        url = reverse('quantum_computing:quantum_circuit_simulate', kwargs={'circuit_id': self.circuit.id})
        data = {
            'shots': 1000,
            'parameters': {'param1': 'value1'}
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('result', response.data)
    
    def test_quantum_processor_health_api(self):
        """测试量子处理器健康检查API"""
        url = reverse('quantum_computing:quantum_processor_health', kwargs={'processor_id': self.processor.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('health', response.data)
    
    def test_quantum_system_status_api(self):
        """测试量子系统状态API"""
        url = reverse('quantum_computing:quantum_system_status')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('status', response.data)
    
    def test_quantum_system_metrics_api(self):
        """测试量子系统指标API"""
        url = reverse('quantum_computing:quantum_system_metrics')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('metrics', response.data)
    
    def test_quantum_processor_management_api(self):
        """测试量子处理器管理API"""
        url = reverse('quantum_computing:quantum_processor_management', kwargs={'processor_id': self.processor.id})
        data = {
            'action': 'start',
            'parameters': {'param1': 'value1'}
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('status', response.data)
    
    def test_quantum_job_management_api(self):
        """测试量子任务管理API"""
        job = QuantumJob.objects.create(
            name='Test Job',
            created_by=self.user,
            circuit=self.circuit,
            processor=self.processor,
            shots=1000
        )
        
        url = reverse('quantum_computing:quantum_job_management', kwargs={'job_id': job.id})
        data = {
            'action': 'pause',
            'parameters': {'param1': 'value1'}
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('status', response.data)
    
    def test_quantum_algorithm_management_api(self):
        """测试量子算法管理API"""
        url = reverse('quantum_computing:quantum_algorithm_management', kwargs={'algorithm_id': self.algorithm.id})
        data = {
            'action': 'validate',
            'parameters': {'param1': 'value1'}
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('status', response.data)
    
    def test_quantum_circuit_management_api(self):
        """测试量子电路管理API"""
        url = reverse('quantum_computing:quantum_circuit_management', kwargs={'circuit_id': self.circuit.id})
        data = {
            'action': 'optimize',
            'parameters': {'param1': 'value1'}
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('status', response.data)
    
    def test_quantum_processor_monitoring_api(self):
        """测试量子处理器监控API"""
        url = reverse('quantum_computing:quantum_processor_monitoring', kwargs={'processor_id': self.processor.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('monitoring', response.data)
    
    def test_quantum_job_monitoring_api(self):
        """测试量子任务监控API"""
        job = QuantumJob.objects.create(
            name='Test Job',
            created_by=self.user,
            circuit=self.circuit,
            processor=self.processor,
            shots=1000
        )
        
        url = reverse('quantum_computing:quantum_job_monitoring', kwargs={'job_id': job.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('monitoring', response.data)
    
    def test_quantum_system_monitoring_api(self):
        """测试量子系统监控API"""
        url = reverse('quantum_computing:quantum_system_monitoring')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('monitoring', response.data)
    
    def test_quantum_processor_analytics_api(self):
        """测试量子处理器分析API"""
        url = reverse('quantum_computing:quantum_processor_analytics', kwargs={'processor_id': self.processor.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('analytics', response.data)
    
    def test_quantum_job_analytics_api(self):
        """测试量子任务分析API"""
        job = QuantumJob.objects.create(
            name='Test Job',
            created_by=self.user,
            circuit=self.circuit,
            processor=self.processor,
            shots=1000
        )
        
        url = reverse('quantum_computing:quantum_job_analytics', kwargs={'job_id': job.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('analytics', response.data)
    
    def test_quantum_system_analytics_api(self):
        """测试量子系统分析API"""
        url = reverse('quantum_computing:quantum_system_analytics')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('analytics', response.data)
    
    def test_quantum_processor_optimization_api(self):
        """测试量子处理器优化API"""
        url = reverse('quantum_computing:quantum_processor_optimization', kwargs={'processor_id': self.processor.id})
        data = {
            'optimization_type': 'performance',
            'parameters': {'param1': 'value1'}
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('optimization', response.data)
    
    def test_quantum_job_optimization_api(self):
        """测试量子任务优化API"""
        job = QuantumJob.objects.create(
            name='Test Job',
            created_by=self.user,
            circuit=self.circuit,
            processor=self.processor,
            shots=1000
        )
        
        url = reverse('quantum_computing:quantum_job_optimization', kwargs={'job_id': job.id})
        data = {
            'optimization_type': 'efficiency',
            'parameters': {'param1': 'value1'}
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('optimization', response.data)
    
    def test_quantum_system_optimization_api(self):
        """测试量子系统优化API"""
        url = reverse('quantum_computing:quantum_system_optimization')
        data = {
            'optimization_type': 'resource',
            'parameters': {'param1': 'value1'}
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('optimization', response.data)
    
    def test_quantum_processor_troubleshooting_api(self):
        """测试量子处理器故障排除API"""
        url = reverse('quantum_computing:quantum_processor_troubleshooting', kwargs={'processor_id': self.processor.id})
        data = {
            'issue_type': 'performance',
            'parameters': {'param1': 'value1'}
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('troubleshooting', response.data)
    
    def test_quantum_job_troubleshooting_api(self):
        """测试量子任务故障排除API"""
        job = QuantumJob.objects.create(
            name='Test Job',
            created_by=self.user,
            circuit=self.circuit,
            processor=self.processor,
            shots=1000
        )
        
        url = reverse('quantum_computing:quantum_job_troubleshooting', kwargs={'job_id': job.id})
        data = {
            'issue_type': 'execution',
            'parameters': {'param1': 'value1'}
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('troubleshooting', response.data)
    
    def test_quantum_system_troubleshooting_api(self):
        """测试量子系统故障排除API"""
        url = reverse('quantum_computing:quantum_system_troubleshooting')
        data = {
            'issue_type': 'system',
            'parameters': {'param1': 'value1'}
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('troubleshooting', response.data)
    
    def test_quantum_processor_maintenance_api(self):
        """测试量子处理器维护API"""
        url = reverse('quantum_computing:quantum_processor_maintenance', kwargs={'processor_id': self.processor.id})
        data = {
            'maintenance_type': 'routine',
            'parameters': {'param1': 'value1'}
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('maintenance', response.data)
    
    def test_quantum_system_maintenance_api(self):
        """测试量子系统维护API"""
        url = reverse('quantum_computing:quantum_system_maintenance')
        data = {
            'maintenance_type': 'system',
            'parameters': {'param1': 'value1'}
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('maintenance', response.data)
    
    def test_quantum_processor_backup_api(self):
        """测试量子处理器备份API"""
        url = reverse('quantum_computing:quantum_processor_backup', kwargs={'processor_id': self.processor.id})
        data = {
            'backup_type': 'full',
            'parameters': {'param1': 'value1'}
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('backup', response.data)
    
    def test_quantum_system_backup_api(self):
        """测试量子系统备份API"""
        url = reverse('quantum_computing:quantum_system_backup')
        data = {
            'backup_type': 'system',
            'parameters': {'param1': 'value1'}
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('backup', response.data)
    
    def test_quantum_processor_restore_api(self):
        """测试量子处理器恢复API"""
        url = reverse('quantum_computing:quantum_processor_restore', kwargs={'processor_id': self.processor.id})
        data = {
            'restore_type': 'full',
            'parameters': {'param1': 'value1'}
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('restore', response.data)
    
    def test_quantum_system_restore_api(self):
        """测试量子系统恢复API"""
        url = reverse('quantum_computing:quantum_system_restore')
        data = {
            'restore_type': 'system',
            'parameters': {'param1': 'value1'}
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('restore', response.data)
    
    def test_quantum_processor_update_api(self):
        """测试量子处理器更新API"""
        url = reverse('quantum_computing:quantum_processor_update', kwargs={'processor_id': self.processor.id})
        data = {
            'name': 'Updated Processor',
            'description': 'Updated quantum processor',
            'qubit_count': 10,
            'coherence_time': 200.0,
            'gate_fidelity': 0.995
        }
        response = self.client.put(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['name'], 'Updated Processor')
    
    def test_quantum_algorithm_update_api(self):
        """测试量子算法更新API"""
        url = reverse('quantum_computing:quantum_algorithm_update', kwargs={'algorithm_id': self.algorithm.id})
        data = {
            'name': 'Updated Algorithm',
            'description': 'Updated quantum algorithm',
            'version': '2.0.0',
            'parameters': {'param1': 'updated_value1'}
        }
        response = self.client.put(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['name'], 'Updated Algorithm')
    
    def test_quantum_circuit_update_api(self):
        """测试量子电路更新API"""
        url = reverse('quantum_computing:quantum_circuit_update', kwargs={'circuit_id': self.circuit.id})
        data = {
            'name': 'Updated Circuit',
            'description': 'Updated quantum circuit',
            'qubit_count': 5,
            'depth': 10,
            'gates': ['H', 'CNOT', 'X', 'Y', 'Z']
        }
        response = self.client.put(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['name'], 'Updated Circuit')
    
    def test_quantum_job_update_api(self):
        """测试量子任务更新API"""
        job = QuantumJob.objects.create(
            name='Test Job',
            created_by=self.user,
            circuit=self.circuit,
            processor=self.processor,
            shots=1000
        )
        
        url = reverse('quantum_computing:quantum_job_update', kwargs={'job_id': job.id})
        data = {
            'name': 'Updated Job',
            'description': 'Updated quantum job',
            'shots': 2000,
            'priority': 'high'
        }
        response = self.client.put(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['name'], 'Updated Job')
    
    def test_quantum_processor_delete_api(self):
        """测试量子处理器删除API"""
        url = reverse('quantum_computing:quantum_processor_delete', kwargs={'processor_id': self.processor.id})
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(QuantumProcessor.objects.count(), 0)
    
    def test_quantum_algorithm_delete_api(self):
        """测试量子算法删除API"""
        url = reverse('quantum_computing:quantum_algorithm_delete', kwargs={'algorithm_id': self.algorithm.id})
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(QuantumAlgorithm.objects.count(), 0)
    
    def test_quantum_circuit_delete_api(self):
        """测试量子电路删除API"""
        url = reverse('quantum_computing:quantum_circuit_delete', kwargs={'circuit_id': self.circuit.id})
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(QuantumCircuit.objects.count(), 0)
    
    def test_quantum_job_delete_api(self):
        """测试量子任务删除API"""
        job = QuantumJob.objects.create(
            name='Test Job',
            created_by=self.user,
            circuit=self.circuit,
            processor=self.processor,
            shots=1000
        )
        
        url = reverse('quantum_computing:quantum_job_delete', kwargs={'job_id': job.id})
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(QuantumJob.objects.count(), 0)
