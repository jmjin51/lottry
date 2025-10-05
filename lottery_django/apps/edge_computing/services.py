"""
边缘计算服务层
提供边缘计算节点管理和任务调度业务逻辑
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

import kubernetes
from kubernetes import client, config
import docker
from docker import DockerClient
import requests

from .models import (
    EdgeNode, EdgeApplication, EdgeTask, EdgeModel, EdgeData,
    EdgeNetwork, EdgeConnection, EdgeMetric, EdgeLog
)

User = get_user_model()
logger = logging.getLogger(__name__)


class EdgeComputingService:
    """边缘计算服务"""
    
    def __init__(self):
        self.k8s_client = None
        self.docker_client = None
        self._initialize_clients()
    
    def _initialize_clients(self):
        """初始化客户端"""
        try:
            # 初始化Kubernetes客户端
            try:
                config.load_incluster_config()
            except:
                config.load_kube_config()
            
            self.k8s_client = client.ApiClient()
            
            # 初始化Docker客户端
            self.docker_client = DockerClient(base_url='unix://var/run/docker.sock')
            
        except Exception as e:
            logger.error(f"初始化客户端失败: {e}")
    
    def register_edge_node(self, user: User, node_data: Dict[str, Any]) -> EdgeNode:
        """注册边缘节点"""
        try:
            with transaction.atomic():
                node = EdgeNode.objects.create(
                    owner=user,
                    **node_data
                )
                
                # 验证节点连接
                self._validate_node_connection(node)
                
                # 记录日志
                self._log_node_event(node, 'registered', f"边缘节点 {node.name} 注册成功")
                
                return node
        except Exception as e:
            logger.error(f"注册边缘节点失败: {e}")
            raise ValidationError(f"注册边缘节点失败: {e}")
    
    def _validate_node_connection(self, node: EdgeNode):
        """验证节点连接"""
        try:
            # 检查节点是否可达
            response = requests.get(f"http://{node.ip_address}:{node.port}/health", timeout=5)
            if response.status_code == 200:
                node.status = 'online'
                node.last_seen = timezone.now()
                node.save()
            else:
                node.status = 'offline'
                node.save()
                
        except Exception as e:
            logger.error(f"验证节点连接失败: {e}")
            node.status = 'offline'
            node.save()
    
    def deploy_edge_application(self, node: EdgeNode, app_data: Dict[str, Any]) -> EdgeApplication:
        """部署边缘应用"""
        try:
            with transaction.atomic():
                app = EdgeApplication.objects.create(
                    node=node,
                    **app_data
                )
                
                # 部署应用到节点
                self._deploy_to_node(node, app)
                
                # 记录日志
                self._log_application_event(app, 'deployed', f"边缘应用 {app.name} 部署成功")
                
                return app
        except Exception as e:
            logger.error(f"部署边缘应用失败: {e}")
            raise ValidationError(f"部署边缘应用失败: {e}")
    
    def _deploy_to_node(self, node: EdgeNode, app: EdgeApplication):
        """部署应用到节点"""
        try:
            if app.deployment_type == 'docker':
                self._deploy_docker_container(node, app)
            elif app.deployment_type == 'kubernetes':
                self._deploy_kubernetes_pod(node, app)
            else:
                raise ValidationError(f"不支持的部署类型: {app.deployment_type}")
                
        except Exception as e:
            logger.error(f"部署应用到节点失败: {e}")
            raise ValidationError(f"部署应用到节点失败: {e}")
    
    def _deploy_docker_container(self, node: EdgeNode, app: EdgeApplication):
        """部署Docker容器"""
        try:
            # 构建Docker镜像
            image = self.docker_client.images.build(
                path=app.source_path,
                tag=f"{app.name}:{app.version}"
            )
            
            # 运行容器
            container = self.docker_client.containers.run(
                image=f"{app.name}:{app.version}",
                name=app.name,
                ports={app.port: app.port},
                environment=app.environment,
                detach=True
            )
            
            # 更新应用状态
            app.status = 'running'
            app.container_id = container.id
            app.save()
            
        except Exception as e:
            logger.error(f"部署Docker容器失败: {e}")
            raise ValidationError(f"部署Docker容器失败: {e}")
    
    def _deploy_kubernetes_pod(self, node: EdgeNode, app: EdgeApplication):
        """部署Kubernetes Pod"""
        try:
            # 创建Pod配置
            pod_manifest = {
                "apiVersion": "v1",
                "kind": "Pod",
                "metadata": {
                    "name": app.name,
                    "labels": {
                        "app": app.name,
                        "version": app.version
                    }
                },
                "spec": {
                    "containers": [{
                        "name": app.name,
                        "image": f"{app.name}:{app.version}",
                        "ports": [{"containerPort": app.port}],
                        "env": [
                            {"name": k, "value": v} 
                            for k, v in app.environment.items()
                        ]
                    }]
                }
            }
            
            # 创建Pod
            v1 = client.CoreV1Api(self.k8s_client)
            response = v1.create_namespaced_pod(
                namespace="default",
                body=pod_manifest
            )
            
            # 更新应用状态
            app.status = 'running'
            app.pod_name = response.metadata.name
            app.save()
            
        except Exception as e:
            logger.error(f"部署Kubernetes Pod失败: {e}")
            raise ValidationError(f"部署Kubernetes Pod失败: {e}")
    
    def create_edge_task(self, user: User, task_data: Dict[str, Any]) -> EdgeTask:
        """创建边缘任务"""
        try:
            with transaction.atomic():
                task = EdgeTask.objects.create(
                    created_by=user,
                    **task_data
                )
                
                # 调度任务到边缘节点
                self._schedule_task(task)
                
                # 记录日志
                self._log_task_event(task, 'created', f"边缘任务 {task.name} 创建成功")
                
                return task
        except Exception as e:
            logger.error(f"创建边缘任务失败: {e}")
            raise ValidationError(f"创建边缘任务失败: {e}")
    
    def _schedule_task(self, task: EdgeTask):
        """调度任务到边缘节点"""
        try:
            # 选择最适合的边缘节点
            best_node = self._select_best_node(task)
            
            if not best_node:
                raise ValidationError("没有可用的边缘节点")
            
            # 分配任务到节点
            task.assigned_node = best_node
            task.status = 'scheduled'
            task.save()
            
            # 发送任务到节点
            self._send_task_to_node(best_node, task)
            
        except Exception as e:
            logger.error(f"调度任务失败: {e}")
            raise ValidationError(f"调度任务失败: {e}")
    
    def _select_best_node(self, task: EdgeTask) -> Optional[EdgeNode]:
        """选择最适合的边缘节点"""
        try:
            # 获取所有在线节点
            available_nodes = EdgeNode.objects.filter(
                status='online',
                capabilities__contains=task.required_capabilities
            )
            
            if not available_nodes:
                return None
            
            # 简单的负载均衡算法
            # 这里可以根据CPU、内存、网络延迟等因素进行优化
            best_node = None
            min_load = float('inf')
            
            for node in available_nodes:
                # 计算节点负载
                load = self._calculate_node_load(node)
                if load < min_load:
                    min_load = load
                    best_node = node
            
            return best_node
            
        except Exception as e:
            logger.error(f"选择最佳节点失败: {e}")
            return None
    
    def _calculate_node_load(self, node: EdgeNode) -> float:
        """计算节点负载"""
        try:
            # 获取节点指标
            metrics = EdgeMetric.objects.filter(
                node=node,
                metric_name='cpu_usage'
            ).order_by('-timestamp')[:10]
            
            if metrics:
                avg_cpu = sum(m.metric_value for m in metrics) / len(metrics)
                return avg_cpu
            else:
                return 0.0
                
        except Exception as e:
            logger.error(f"计算节点负载失败: {e}")
            return 0.0
    
    def _send_task_to_node(self, node: EdgeNode, task: EdgeTask):
        """发送任务到节点"""
        try:
            # 构建任务数据
            task_data = {
                'task_id': str(task.id),
                'name': task.name,
                'type': task.task_type,
                'parameters': task.parameters,
                'requirements': task.requirements
            }
            
            # 发送HTTP请求到节点
            response = requests.post(
                f"http://{node.ip_address}:{node.port}/tasks",
                json=task_data,
                timeout=30
            )
            
            if response.status_code == 200:
                task.status = 'running'
                task.started_at = timezone.now()
                task.save()
            else:
                task.status = 'failed'
                task.save()
                
        except Exception as e:
            logger.error(f"发送任务到节点失败: {e}")
            task.status = 'failed'
            task.save()
    
    def deploy_edge_model(self, node: EdgeNode, model_data: Dict[str, Any]) -> EdgeModel:
        """部署边缘模型"""
        try:
            with transaction.atomic():
                model = EdgeModel.objects.create(
                    node=node,
                    **model_data
                )
                
                # 部署模型到节点
                self._deploy_model_to_node(node, model)
                
                # 记录日志
                self._log_model_event(model, 'deployed', f"边缘模型 {model.name} 部署成功")
                
                return model
        except Exception as e:
            logger.error(f"部署边缘模型失败: {e}")
            raise ValidationError(f"部署边缘模型失败: {e}")
    
    def _deploy_model_to_node(self, node: EdgeNode, model: EdgeModel):
        """部署模型到节点"""
        try:
            # 构建模型部署数据
            deployment_data = {
                'model_id': str(model.id),
                'name': model.name,
                'type': model.model_type,
                'version': model.version,
                'model_data': model.model_data,
                'config': model.config
            }
            
            # 发送模型到节点
            response = requests.post(
                f"http://{node.ip_address}:{node.port}/models",
                json=deployment_data,
                timeout=60
            )
            
            if response.status_code == 200:
                model.status = 'deployed'
                model.save()
            else:
                model.status = 'failed'
                model.save()
                
        except Exception as e:
            logger.error(f"部署模型到节点失败: {e}")
            model.status = 'failed'
            model.save()
    
    def process_edge_data(self, node: EdgeNode, data: Dict[str, Any]) -> EdgeData:
        """处理边缘数据"""
        try:
            with transaction.atomic():
                edge_data = EdgeData.objects.create(
                    node=node,
                    **data
                )
                
                # 处理数据
                processed_data = self._process_data_on_node(node, edge_data)
                
                # 更新处理结果
                edge_data.processed_data = processed_data
                edge_data.status = 'processed'
                edge_data.save()
                
                return edge_data
                
        except Exception as e:
            logger.error(f"处理边缘数据失败: {e}")
            raise ValidationError(f"处理边缘数据失败: {e}")
    
    def _process_data_on_node(self, node: EdgeNode, data: EdgeData) -> Dict[str, Any]:
        """在节点上处理数据"""
        try:
            # 发送数据到节点进行处理
            response = requests.post(
                f"http://{node.ip_address}:{node.port}/process",
                json={
                    'data_id': str(data.id),
                    'data': data.raw_data,
                    'processing_type': data.processing_type
                },
                timeout=30
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                return {'error': 'Processing failed'}
                
        except Exception as e:
            logger.error(f"在节点上处理数据失败: {e}")
            return {'error': str(e)}
    
    def create_edge_network(self, user: User, network_data: Dict[str, Any]) -> EdgeNetwork:
        """创建边缘网络"""
        try:
            with transaction.atomic():
                network = EdgeNetwork.objects.create(
                    owner=user,
                    **network_data
                )
                
                # 记录日志
                self._log_network_event(network, 'created', f"边缘网络 {network.name} 创建成功")
                
                return network
        except Exception as e:
            logger.error(f"创建边缘网络失败: {e}")
            raise ValidationError(f"创建边缘网络失败: {e}")
    
    def add_node_to_network(self, network: EdgeNetwork, node: EdgeNode) -> EdgeConnection:
        """将节点添加到网络"""
        try:
            with transaction.atomic():
                connection = EdgeConnection.objects.create(
                    network=network,
                    node=node
                )
                
                # 记录日志
                self._log_network_event(network, 'node_added', f"节点 {node.name} 添加到网络 {network.name}")
                
                return connection
        except Exception as e:
            logger.error(f"添加节点到网络失败: {e}")
            raise ValidationError(f"添加节点到网络失败: {e}")
    
    def get_node_metrics(self, node: EdgeNode) -> Dict[str, Any]:
        """获取节点指标"""
        try:
            metrics = EdgeMetric.objects.filter(node=node).order_by('-timestamp')[:100]
            
            return {
                'node_id': str(node.id),
                'node_name': node.name,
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
            logger.error(f"获取节点指标失败: {e}")
            return {'error': str(e)}
    
    def get_network_topology(self, network: EdgeNetwork) -> Dict[str, Any]:
        """获取网络拓扑"""
        try:
            connections = EdgeConnection.objects.filter(network=network)
            
            topology = {
                'network_id': str(network.id),
                'network_name': network.name,
                'nodes': [],
                'connections': []
            }
            
            for connection in connections:
                node = connection.node
                topology['nodes'].append({
                    'id': str(node.id),
                    'name': node.name,
                    'ip_address': node.ip_address,
                    'status': node.status,
                    'capabilities': node.capabilities
                })
                
                topology['connections'].append({
                    'from': str(connection.from_node.id) if connection.from_node else None,
                    'to': str(node.id),
                    'connection_type': connection.connection_type,
                    'bandwidth': connection.bandwidth,
                    'latency': connection.latency
                })
            
            return topology
            
        except Exception as e:
            logger.error(f"获取网络拓扑失败: {e}")
            return {'error': str(e)}
    
    def _log_node_event(self, node: EdgeNode, event: str, message: str) -> None:
        """记录节点事件日志"""
        try:
            EdgeLog.objects.create(
                node=node,
                level='info',
                message=message,
                source='edge_service',
                component='node'
            )
        except Exception as e:
            logger.error(f"记录节点事件日志失败: {e}")
    
    def _log_application_event(self, app: EdgeApplication, event: str, message: str) -> None:
        """记录应用事件日志"""
        try:
            EdgeLog.objects.create(
                node=app.node,
                level='info',
                message=message,
                source='edge_service',
                component='application'
            )
        except Exception as e:
            logger.error(f"记录应用事件日志失败: {e}")
    
    def _log_task_event(self, task: EdgeTask, event: str, message: str) -> None:
        """记录任务事件日志"""
        try:
            EdgeLog.objects.create(
                node=task.assigned_node,
                level='info',
                message=message,
                source='edge_service',
                component='task'
            )
        except Exception as e:
            logger.error(f"记录任务事件日志失败: {e}")
    
    def _log_model_event(self, model: EdgeModel, event: str, message: str) -> None:
        """记录模型事件日志"""
        try:
            EdgeLog.objects.create(
                node=model.node,
                level='info',
                message=message,
                source='edge_service',
                component='model'
            )
        except Exception as e:
            logger.error(f"记录模型事件日志失败: {e}")
    
    def _log_network_event(self, network: EdgeNetwork, event: str, message: str) -> None:
        """记录网络事件日志"""
        try:
            EdgeLog.objects.create(
                node=None,
                level='info',
                message=message,
                source='edge_service',
                component='network'
            )
        except Exception as e:
            logger.error(f"记录网络事件日志失败: {e}")


# 创建服务实例
edge_computing_service = EdgeComputingService()
