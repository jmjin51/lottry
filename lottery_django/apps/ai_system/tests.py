"""
AI系统测试用例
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
    AIModel, Dataset, Prediction, TrainingJob, Experiment,
    ModelVersion, ModelEvaluation, ModelDeployment, AIMetric, AILog
)

User = get_user_model()


class AISystemTestCase(TestCase):
    """AI系统基础测试"""
    
    def setUp(self):
        """设置测试数据"""
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        self.client = Client()
        
        # 创建AI模型
        self.model = AIModel.objects.create(
            name='Test AI Model',
            description='Test AI model',
            created_by=self.user,
            model_type='classification',
            framework='tensorflow',
            architecture='cnn',
            parameters={'layers': 3, 'neurons': 128},
            version='1.0.0'
        )
        
        # 创建数据集
        self.dataset = Dataset.objects.create(
            name='Test Dataset',
            description='Test dataset',
            created_by=self.user,
            dataset_type='image',
            size=1000,
            features=['pixel1', 'pixel2', 'pixel3'],
            target_column='label',
            data_source='local'
        )
        
        # 创建训练任务
        self.training_job = TrainingJob.objects.create(
            name='Test Training Job',
            description='Test training job',
            created_by=self.user,
            model=self.model,
            dataset=self.dataset,
            epochs=10,
            batch_size=32,
            learning_rate=0.001,
            optimizer='adam',
            loss_function='categorical_crossentropy',
            metrics=['accuracy', 'precision', 'recall'],
            status='pending'
        )
        
        # 创建实验
        self.experiment = Experiment.objects.create(
            name='Test Experiment',
            description='Test experiment',
            created_by=self.user,
            experiment_type='hyperparameter_tuning',
            parameters={'param1': 'value1'},
            metrics={'accuracy': 0.95, 'loss': 0.05},
            baseline_model=self.model
        )
        
        # 创建模型版本
        self.model_version = ModelVersion.objects.create(
            model=self.model,
            version='2.0.0',
            model_data={'weights': 'test_weights'},
            config={'input_size': 784, 'output_size': 10},
            changelog='Updated model with better performance'
        )
        
        # 创建模型评估
        self.model_evaluation = ModelEvaluation.objects.create(
            model=self.model,
            dataset=self.dataset,
            metric_name='accuracy',
            value=0.95,
            details={'precision': 0.94, 'recall': 0.96},
            parameters={'test_size': 0.2}
        )
        
        # 创建模型部署
        self.model_deployment = ModelDeployment.objects.create(
            model=self.model,
            deployment_type='api',
            endpoint_url='https://api.example.com/predict',
            config={'timeout': 30, 'max_requests': 1000},
            status='deployed'
        )
    
    def test_ai_model_creation(self):
        """测试AI模型创建"""
        self.assertEqual(self.model.name, 'Test AI Model')
        self.assertEqual(self.model.model_type, 'classification')
        self.assertEqual(self.model.created_by, self.user)
        self.assertEqual(self.model.framework, 'tensorflow')
        self.assertEqual(self.model.architecture, 'cnn')
        self.assertEqual(self.model.version, '1.0.0')
    
    def test_dataset_creation(self):
        """测试数据集创建"""
        self.assertEqual(self.dataset.name, 'Test Dataset')
        self.assertEqual(self.dataset.dataset_type, 'image')
        self.assertEqual(self.dataset.created_by, self.user)
        self.assertEqual(self.dataset.size, 1000)
        self.assertEqual(self.dataset.target_column, 'label')
    
    def test_training_job_creation(self):
        """测试训练任务创建"""
        self.assertEqual(self.training_job.name, 'Test Training Job')
        self.assertEqual(self.training_job.model, self.model)
        self.assertEqual(self.training_job.dataset, self.dataset)
        self.assertEqual(self.training_job.epochs, 10)
        self.assertEqual(self.training_job.batch_size, 32)
        self.assertEqual(self.training_job.status, 'pending')
    
    def test_experiment_creation(self):
        """测试实验创建"""
        self.assertEqual(self.experiment.name, 'Test Experiment')
        self.assertEqual(self.experiment.experiment_type, 'hyperparameter_tuning')
        self.assertEqual(self.experiment.created_by, self.user)
        self.assertEqual(self.experiment.baseline_model, self.model)
    
    def test_model_version_creation(self):
        """测试模型版本创建"""
        self.assertEqual(self.model_version.model, self.model)
        self.assertEqual(self.model_version.version, '2.0.0')
        self.assertEqual(self.model_version.changelog, 'Updated model with better performance')
    
    def test_model_evaluation_creation(self):
        """测试模型评估创建"""
        self.assertEqual(self.model_evaluation.model, self.model)
        self.assertEqual(self.model_evaluation.dataset, self.dataset)
        self.assertEqual(self.model_evaluation.metric_name, 'accuracy')
        self.assertEqual(self.model_evaluation.value, 0.95)
    
    def test_model_deployment_creation(self):
        """测试模型部署创建"""
        self.assertEqual(self.model_deployment.model, self.model)
        self.assertEqual(self.model_deployment.deployment_type, 'api')
        self.assertEqual(self.model_deployment.endpoint_url, 'https://api.example.com/predict')
        self.assertEqual(self.model_deployment.status, 'deployed')
    
    def test_prediction_creation(self):
        """测试预测创建"""
        prediction = Prediction.objects.create(
            model=self.model,
            created_by=self.user,
            prediction_type='classification',
            input_data={'feature1': 1.0, 'feature2': 2.0},
            output_data={'class': 'A', 'probability': 0.95},
            parameters={'threshold': 0.5}
        )
        
        self.assertEqual(prediction.model, self.model)
        self.assertEqual(prediction.prediction_type, 'classification')
        self.assertEqual(prediction.created_by, self.user)
    
    def test_ai_metric_creation(self):
        """测试AI指标创建"""
        metric = AIMetric.objects.create(
            model=self.model,
            metric_name='accuracy',
            value=0.95
        )
        
        self.assertEqual(metric.model, self.model)
        self.assertEqual(metric.metric_name, 'accuracy')
        self.assertEqual(metric.value, 0.95)
    
    def test_ai_log_creation(self):
        """测试AI日志创建"""
        log = AILog.objects.create(
            model=self.model,
            level='info',
            message='Test AI log',
            details={'operation': 'training'}
        )
        
        self.assertEqual(log.model, self.model)
        self.assertEqual(log.level, 'info')
        self.assertEqual(log.message, 'Test AI log')


class AISystemAPITestCase(APITestCase):
    """AI系统API测试"""
    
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
        self.model = AIModel.objects.create(
            name='Test AI Model',
            created_by=self.user,
            model_type='classification',
            framework='tensorflow',
            status='active'
        )
        
        self.dataset = Dataset.objects.create(
            name='Test Dataset',
            created_by=self.user,
            dataset_type='image',
            size=1000
        )
        
        self.training_job = TrainingJob.objects.create(
            name='Test Training Job',
            created_by=self.user,
            model=self.model,
            dataset=self.dataset,
            status='pending'
        )
        
        self.experiment = Experiment.objects.create(
            name='Test Experiment',
            created_by=self.user,
            experiment_type='hyperparameter_tuning'
        )
        
        self.model_version = ModelVersion.objects.create(
            model=self.model,
            version='1.0.0'
        )
        
        self.model_evaluation = ModelEvaluation.objects.create(
            model=self.model,
            dataset=self.dataset,
            metric_name='accuracy',
            value=0.95
        )
        
        self.model_deployment = ModelDeployment.objects.create(
            model=self.model,
            deployment_type='api',
            status='deployed'
        )
    
    def test_ai_model_list_api(self):
        """测试AI模型列表API"""
        url = reverse('ai_system:ai_model_list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('results', response.data)
    
    def test_ai_model_create_api(self):
        """测试AI模型创建API"""
        url = reverse('ai_system:ai_model_create')
        data = {
            'name': 'New AI Model',
            'description': 'New AI model',
            'model_type': 'regression',
            'framework': 'pytorch',
            'architecture': 'rnn',
            'parameters': {'layers': 2, 'neurons': 64},
            'version': '1.0.0'
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(AIModel.objects.count(), 2)
    
    def test_dataset_list_api(self):
        """测试数据集列表API"""
        url = reverse('ai_system:dataset_list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('results', response.data)
    
    def test_dataset_create_api(self):
        """测试数据集创建API"""
        url = reverse('ai_system:dataset_create')
        data = {
            'name': 'New Dataset',
            'description': 'New dataset',
            'dataset_type': 'text',
            'size': 2000,
            'features': ['feature1', 'feature2'],
            'target_column': 'target',
            'data_source': 'remote'
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Dataset.objects.count(), 2)
    
    def test_training_job_list_api(self):
        """测试训练任务列表API"""
        url = reverse('ai_system:training_job_list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('results', response.data)
    
    def test_training_job_create_api(self):
        """测试训练任务创建API"""
        url = reverse('ai_system:training_job_create')
        data = {
            'name': 'New Training Job',
            'description': 'New training job',
            'model': self.model.id,
            'dataset': self.dataset.id,
            'epochs': 20,
            'batch_size': 64,
            'learning_rate': 0.01,
            'optimizer': 'sgd',
            'loss_function': 'mse',
            'metrics': ['mae', 'mse']
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(TrainingJob.objects.count(), 2)
    
    def test_experiment_list_api(self):
        """测试实验列表API"""
        url = reverse('ai_system:experiment_list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('results', response.data)
    
    def test_experiment_create_api(self):
        """测试实验创建API"""
        url = reverse('ai_system:experiment_create')
        data = {
            'name': 'New Experiment',
            'description': 'New experiment',
            'experiment_type': 'model_comparison',
            'parameters': {'param1': 'value1'},
            'metrics': {'accuracy': 0.96, 'loss': 0.04},
            'baseline_model': self.model.id
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Experiment.objects.count(), 2)
    
    def test_model_version_list_api(self):
        """测试模型版本列表API"""
        url = reverse('ai_system:model_version_list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('results', response.data)
    
    def test_model_version_create_api(self):
        """测试模型版本创建API"""
        url = reverse('ai_system:model_version_create')
        data = {
            'model': self.model.id,
            'version': '2.0.0',
            'model_data': {'weights': 'new_weights'},
            'config': {'input_size': 1024, 'output_size': 20},
            'changelog': 'Updated model with better performance'
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(ModelVersion.objects.count(), 2)
    
    def test_model_evaluation_list_api(self):
        """测试模型评估列表API"""
        url = reverse('ai_system:model_evaluation_list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('results', response.data)
    
    def test_model_evaluation_create_api(self):
        """测试模型评估创建API"""
        url = reverse('ai_system:model_evaluation_create')
        data = {
            'model': self.model.id,
            'dataset': self.dataset.id,
            'metric_name': 'precision',
            'value': 0.94,
            'details': {'recall': 0.96, 'f1': 0.95},
            'parameters': {'test_size': 0.3}
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(ModelEvaluation.objects.count(), 2)
    
    def test_model_deployment_list_api(self):
        """测试模型部署列表API"""
        url = reverse('ai_system:model_deployment_list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('results', response.data)
    
    def test_model_deployment_create_api(self):
        """测试模型部署创建API"""
        url = reverse('ai_system:model_deployment_create')
        data = {
            'model': self.model.id,
            'deployment_type': 'edge',
            'endpoint_url': 'https://edge.example.com/predict',
            'config': {'timeout': 60, 'max_requests': 500},
            'status': 'deployed'
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(ModelDeployment.objects.count(), 2)
    
    def test_prediction_list_api(self):
        """测试预测列表API"""
        url = reverse('ai_system:prediction_list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('results', response.data)
    
    def test_prediction_create_api(self):
        """测试预测创建API"""
        url = reverse('ai_system:prediction_create')
        data = {
            'model': self.model.id,
            'prediction_type': 'regression',
            'input_data': {'feature1': 1.5, 'feature2': 2.5},
            'output_data': {'prediction': 3.0, 'confidence': 0.9},
            'parameters': {'threshold': 0.8}
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Prediction.objects.count(), 1)
    
    def test_training_job_start_api(self):
        """测试训练任务开始API"""
        url = reverse('ai_system:training_job_start', kwargs={'job_id': self.training_job.id})
        response = self.client.post(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['status'], 'running')
    
    def test_training_job_stop_api(self):
        """测试训练任务停止API"""
        self.training_job.status = 'running'
        self.training_job.save()
        
        url = reverse('ai_system:training_job_stop', kwargs={'job_id': self.training_job.id})
        response = self.client.post(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['status'], 'stopped')
    
    def test_training_job_result_api(self):
        """测试训练任务结果API"""
        self.training_job.status = 'completed'
        self.training_job.result = {'accuracy': 0.95, 'loss': 0.05}
        self.training_job.save()
        
        url = reverse('ai_system:training_job_result', kwargs={'job_id': self.training_job.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('result', response.data)
    
    def test_model_deployment_predict_api(self):
        """测试模型部署预测API"""
        url = reverse('ai_system:model_deployment_predict', kwargs={'deployment_id': self.model_deployment.id})
        data = {
            'input_data': {'feature1': 1.0, 'feature2': 2.0},
            'parameters': {'threshold': 0.5}
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('prediction', response.data)
    
    def test_model_deployment_status_api(self):
        """测试模型部署状态API"""
        url = reverse('ai_system:model_deployment_status', kwargs={'deployment_id': self.model_deployment.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('status', response.data)
    
    def test_model_deployment_metrics_api(self):
        """测试模型部署指标API"""
        url = reverse('ai_system:model_deployment_metrics', kwargs={'deployment_id': self.model_deployment.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('metrics', response.data)
    
    def test_model_deployment_logs_api(self):
        """测试模型部署日志API"""
        url = reverse('ai_system:model_deployment_logs', kwargs={'deployment_id': self.model_deployment.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('logs', response.data)
    
    def test_model_deployment_health_api(self):
        """测试模型部署健康检查API"""
        url = reverse('ai_system:model_deployment_health', kwargs={'deployment_id': self.model_deployment.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('health', response.data)
    
    def test_model_deployment_monitoring_api(self):
        """测试模型部署监控API"""
        url = reverse('ai_system:model_deployment_monitoring', kwargs={'deployment_id': self.model_deployment.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('monitoring', response.data)
    
    def test_model_deployment_analytics_api(self):
        """测试模型部署分析API"""
        url = reverse('ai_system:model_deployment_analytics', kwargs={'deployment_id': self.model_deployment.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('analytics', response.data)
    
    def test_model_deployment_optimization_api(self):
        """测试模型部署优化API"""
        url = reverse('ai_system:model_deployment_optimization', kwargs={'deployment_id': self.model_deployment.id})
        data = {
            'optimization_type': 'performance',
            'parameters': {'param1': 'value1'}
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('optimization', response.data)
    
    def test_model_deployment_troubleshooting_api(self):
        """测试模型部署故障排除API"""
        url = reverse('ai_system:model_deployment_troubleshooting', kwargs={'deployment_id': self.model_deployment.id})
        data = {
            'issue_type': 'performance',
            'parameters': {'param1': 'value1'}
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('troubleshooting', response.data)
    
    def test_model_deployment_maintenance_api(self):
        """测试模型部署维护API"""
        url = reverse('ai_system:model_deployment_maintenance', kwargs={'deployment_id': self.model_deployment.id})
        data = {
            'maintenance_type': 'update',
            'parameters': {'param1': 'value1'}
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('maintenance', response.data)
    
    def test_model_deployment_backup_api(self):
        """测试模型部署备份API"""
        url = reverse('ai_system:model_deployment_backup', kwargs={'deployment_id': self.model_deployment.id})
        data = {
            'backup_type': 'full',
            'parameters': {'param1': 'value1'}
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('backup', response.data)
    
    def test_model_deployment_restore_api(self):
        """测试模型部署恢复API"""
        url = reverse('ai_system:model_deployment_restore', kwargs={'deployment_id': self.model_deployment.id})
        data = {
            'restore_type': 'full',
            'parameters': {'param1': 'value1'}
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('restore', response.data)
    
    def test_ai_model_update_api(self):
        """测试AI模型更新API"""
        url = reverse('ai_system:ai_model_update', kwargs={'model_id': self.model.id})
        data = {
            'name': 'Updated AI Model',
            'description': 'Updated AI model',
            'framework': 'pytorch',
            'architecture': 'transformer',
            'parameters': {'layers': 4, 'neurons': 256}
        }
        response = self.client.put(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['name'], 'Updated AI Model')
    
    def test_dataset_update_api(self):
        """测试数据集更新API"""
        url = reverse('ai_system:dataset_update', kwargs={'dataset_id': self.dataset.id})
        data = {
            'name': 'Updated Dataset',
            'description': 'Updated dataset',
            'size': 2000,
            'features': ['feature1', 'feature2', 'feature3']
        }
        response = self.client.put(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['name'], 'Updated Dataset')
    
    def test_training_job_update_api(self):
        """测试训练任务更新API"""
        url = reverse('ai_system:training_job_update', kwargs={'job_id': self.training_job.id})
        data = {
            'name': 'Updated Training Job',
            'description': 'Updated training job',
            'epochs': 20,
            'batch_size': 64,
            'learning_rate': 0.01
        }
        response = self.client.put(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['name'], 'Updated Training Job')
    
    def test_experiment_update_api(self):
        """测试实验更新API"""
        url = reverse('ai_system:experiment_update', kwargs={'experiment_id': self.experiment.id})
        data = {
            'name': 'Updated Experiment',
            'description': 'Updated experiment',
            'parameters': {'param1': 'updated_value1'},
            'metrics': {'accuracy': 0.97, 'loss': 0.03}
        }
        response = self.client.put(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['name'], 'Updated Experiment')
    
    def test_model_version_update_api(self):
        """测试模型版本更新API"""
        url = reverse('ai_system:model_version_update', kwargs={'version_id': self.model_version.id})
        data = {
            'version': '2.0.0',
            'model_data': {'weights': 'updated_weights'},
            'config': {'input_size': 1024, 'output_size': 20},
            'changelog': 'Updated model with better performance'
        }
        response = self.client.put(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['version'], '2.0.0')
    
    def test_model_evaluation_update_api(self):
        """测试模型评估更新API"""
        url = reverse('ai_system:model_evaluation_update', kwargs={'evaluation_id': self.model_evaluation.id})
        data = {
            'metric_name': 'f1_score',
            'value': 0.96,
            'details': {'precision': 0.95, 'recall': 0.97}
        }
        response = self.client.put(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['metric_name'], 'f1_score')
    
    def test_model_deployment_update_api(self):
        """测试模型部署更新API"""
        url = reverse('ai_system:model_deployment_update', kwargs={'deployment_id': self.model_deployment.id})
        data = {
            'deployment_type': 'edge',
            'endpoint_url': 'https://edge.example.com/predict',
            'config': {'timeout': 60, 'max_requests': 500}
        }
        response = self.client.put(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['deployment_type'], 'edge')
    
    def test_ai_model_delete_api(self):
        """测试AI模型删除API"""
        url = reverse('ai_system:ai_model_delete', kwargs={'model_id': self.model.id})
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(AIModel.objects.count(), 0)
    
    def test_dataset_delete_api(self):
        """测试数据集删除API"""
        url = reverse('ai_system:dataset_delete', kwargs={'dataset_id': self.dataset.id})
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(Dataset.objects.count(), 0)
    
    def test_training_job_delete_api(self):
        """测试训练任务删除API"""
        url = reverse('ai_system:training_job_delete', kwargs={'job_id': self.training_job.id})
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(TrainingJob.objects.count(), 0)
    
    def test_experiment_delete_api(self):
        """测试实验删除API"""
        url = reverse('ai_system:experiment_delete', kwargs={'experiment_id': self.experiment.id})
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(Experiment.objects.count(), 0)
    
    def test_model_version_delete_api(self):
        """测试模型版本删除API"""
        url = reverse('ai_system:model_version_delete', kwargs={'version_id': self.model_version.id})
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(ModelVersion.objects.count(), 0)
    
    def test_model_evaluation_delete_api(self):
        """测试模型评估删除API"""
        url = reverse('ai_system:model_evaluation_delete', kwargs={'evaluation_id': self.model_evaluation.id})
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(ModelEvaluation.objects.count(), 0)
    
    def test_model_deployment_delete_api(self):
        """测试模型部署删除API"""
        url = reverse('ai_system:model_deployment_delete', kwargs={'deployment_id': self.model_deployment.id})
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(ModelDeployment.objects.count(), 0)
