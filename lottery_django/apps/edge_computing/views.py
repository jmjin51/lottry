"""
边缘计算API视图
提供边缘计算节点管理和任务调度相关的REST API接口
"""
import logging
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
from decimal import Decimal

from django.db import transaction
from django.utils import timezone
from django.core.exceptions import ValidationError
from django.contrib.auth import get_user_model
from rest_framework import status, permissions
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.pagination import PageNumberPagination

from .models import (
    EdgeNode, EdgeApplication, EdgeTask, EdgeModel, EdgeData,
    EdgeNetwork, EdgeConnection, EdgeMetric, EdgeLog
)
from .services import edge_computing_service
from .serializers import (
    EdgeNodeSerializer, EdgeApplicationSerializer, EdgeTaskSerializer, EdgeModelSerializer,
    EdgeDataSerializer, EdgeNetworkSerializer, EdgeConnectionSerializer,
    EdgeMetricSerializer, EdgeLogSerializer
)

User = get_user_model()
logger = logging.getLogger(__name__)


class EdgeNodeView(APIView):
    """边缘节点API视图"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """获取边缘节点列表"""
        try:
            nodes = EdgeNode.objects.filter(owner=request.user)
            serializer = EdgeNodeSerializer(nodes, many=True)
            return Response({
                'code': 200,
                'message': '获取边缘节点列表成功',
                'data': serializer.data
            })
        except Exception as e:
            logger.error(f"获取边缘节点列表失败: {e}")
            return Response({
                'code': 500,
                'message': f'获取边缘节点列表失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def post(self, request):
        """注册边缘节点"""
        try:
            node_data = request.data
            node = edge_computing_service.register_edge_node(request.user, node_data)
            serializer = EdgeNodeSerializer(node)
            return Response({
                'code': 200,
                'message': '边缘节点注册成功',
                'data': serializer.data
            })
        except ValidationError as e:
            return Response({
                'code': 400,
                'message': f'注册边缘节点失败: {str(e)}'
            }, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            logger.error(f"注册边缘节点失败: {e}")
            return Response({
                'code': 500,
                'message': f'注册边缘节点失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class EdgeNodeDetailView(APIView):
    """边缘节点详情API视图"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request, node_id):
        """获取边缘节点详情"""
        try:
            node = EdgeNode.objects.get(id=node_id, owner=request.user)
            serializer = EdgeNodeSerializer(node)
            return Response({
                'code': 200,
                'message': '获取边缘节点详情成功',
                'data': serializer.data
            })
        except EdgeNode.DoesNotExist:
            return Response({
                'code': 404,
                'message': '边缘节点不存在'
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            logger.error(f"获取边缘节点详情失败: {e}")
            return Response({
                'code': 500,
                'message': f'获取边缘节点详情失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def put(self, request, node_id):
        """更新边缘节点"""
        try:
            node = EdgeNode.objects.get(id=node_id, owner=request.user)
            serializer = EdgeNodeSerializer(node, data=request.data, partial=True)
            if serializer.is_valid():
                serializer.save()
                return Response({
                    'code': 200,
                    'message': '边缘节点更新成功',
                    'data': serializer.data
                })
            else:
                return Response({
                    'code': 400,
                    'message': f'更新边缘节点失败: {serializer.errors}'
                }, status=status.HTTP_400_BAD_REQUEST)
        except EdgeNode.DoesNotExist:
            return Response({
                'code': 404,
                'message': '边缘节点不存在'
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            logger.error(f"更新边缘节点失败: {e}")
            return Response({
                'code': 500,
                'message': f'更新边缘节点失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def delete(self, request, node_id):
        """删除边缘节点"""
        try:
            node = EdgeNode.objects.get(id=node_id, owner=request.user)
            node.delete()
            return Response({
                'code': 200,
                'message': '边缘节点删除成功'
            })
        except EdgeNode.DoesNotExist:
            return Response({
                'code': 404,
                'message': '边缘节点不存在'
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            logger.error(f"删除边缘节点失败: {e}")
            return Response({
                'code': 500,
                'message': f'删除边缘节点失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class EdgeApplicationView(APIView):
    """边缘应用API视图"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """获取边缘应用列表"""
        try:
            applications = EdgeApplication.objects.filter(node__owner=request.user)
            serializer = EdgeApplicationSerializer(applications, many=True)
            return Response({
                'code': 200,
                'message': '获取边缘应用列表成功',
                'data': serializer.data
            })
        except Exception as e:
            logger.error(f"获取边缘应用列表失败: {e}")
            return Response({
                'code': 500,
                'message': f'获取边缘应用列表失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def post(self, request):
        """部署边缘应用"""
        try:
            app_data = request.data
            node_id = app_data.get('node_id')
            
            node = EdgeNode.objects.get(id=node_id, owner=request.user)
            application = edge_computing_service.deploy_edge_application(node, app_data)
            serializer = EdgeApplicationSerializer(application)
            return Response({
                'code': 200,
                'message': '边缘应用部署成功',
                'data': serializer.data
            })
        except EdgeNode.DoesNotExist:
            return Response({
                'code': 404,
                'message': '边缘节点不存在'
            }, status=status.HTTP_404_NOT_FOUND)
        except ValidationError as e:
            return Response({
                'code': 400,
                'message': f'部署边缘应用失败: {str(e)}'
            }, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            logger.error(f"部署边缘应用失败: {e}")
            return Response({
                'code': 500,
                'message': f'部署边缘应用失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class EdgeTaskView(APIView):
    """边缘任务API视图"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """获取边缘任务列表"""
        try:
            tasks = EdgeTask.objects.filter(created_by=request.user)
            serializer = EdgeTaskSerializer(tasks, many=True)
            return Response({
                'code': 200,
                'message': '获取边缘任务列表成功',
                'data': serializer.data
            })
        except Exception as e:
            logger.error(f"获取边缘任务列表失败: {e}")
            return Response({
                'code': 500,
                'message': f'获取边缘任务列表失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def post(self, request):
        """创建边缘任务"""
        try:
            task_data = request.data
            task = edge_computing_service.create_edge_task(request.user, task_data)
            serializer = EdgeTaskSerializer(task)
            return Response({
                'code': 200,
                'message': '边缘任务创建成功',
                'data': serializer.data
            })
        except ValidationError as e:
            return Response({
                'code': 400,
                'message': f'创建边缘任务失败: {str(e)}'
            }, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            logger.error(f"创建边缘任务失败: {e}")
            return Response({
                'code': 500,
                'message': f'创建边缘任务失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class EdgeModelView(APIView):
    """边缘模型API视图"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """获取边缘模型列表"""
        try:
            models = EdgeModel.objects.filter(node__owner=request.user)
            serializer = EdgeModelSerializer(models, many=True)
            return Response({
                'code': 200,
                'message': '获取边缘模型列表成功',
                'data': serializer.data
            })
        except Exception as e:
            logger.error(f"获取边缘模型列表失败: {e}")
            return Response({
                'code': 500,
                'message': f'获取边缘模型列表失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def post(self, request):
        """部署边缘模型"""
        try:
            model_data = request.data
            node_id = model_data.get('node_id')
            
            node = EdgeNode.objects.get(id=node_id, owner=request.user)
            model = edge_computing_service.deploy_edge_model(node, model_data)
            serializer = EdgeModelSerializer(model)
            return Response({
                'code': 200,
                'message': '边缘模型部署成功',
                'data': serializer.data
            })
        except EdgeNode.DoesNotExist:
            return Response({
                'code': 404,
                'message': '边缘节点不存在'
            }, status=status.HTTP_404_NOT_FOUND)
        except ValidationError as e:
            return Response({
                'code': 400,
                'message': f'部署边缘模型失败: {str(e)}'
            }, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            logger.error(f"部署边缘模型失败: {e}")
            return Response({
                'code': 500,
                'message': f'部署边缘模型失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class EdgeDataView(APIView):
    """边缘数据API视图"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """获取边缘数据列表"""
        try:
            data_objects = EdgeData.objects.filter(node__owner=request.user)
            serializer = EdgeDataSerializer(data_objects, many=True)
            return Response({
                'code': 200,
                'message': '获取边缘数据列表成功',
                'data': serializer.data
            })
        except Exception as e:
            logger.error(f"获取边缘数据列表失败: {e}")
            return Response({
                'code': 500,
                'message': f'获取边缘数据列表失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def post(self, request):
        """处理边缘数据"""
        try:
            data_info = request.data
            node_id = data_info.get('node_id')
            
            node = EdgeNode.objects.get(id=node_id, owner=request.user)
            edge_data = edge_computing_service.process_edge_data(node, data_info)
            serializer = EdgeDataSerializer(edge_data)
            return Response({
                'code': 200,
                'message': '边缘数据处理成功',
                'data': serializer.data
            })
        except EdgeNode.DoesNotExist:
            return Response({
                'code': 404,
                'message': '边缘节点不存在'
            }, status=status.HTTP_404_NOT_FOUND)
        except ValidationError as e:
            return Response({
                'code': 400,
                'message': f'处理边缘数据失败: {str(e)}'
            }, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            logger.error(f"处理边缘数据失败: {e}")
            return Response({
                'code': 500,
                'message': f'处理边缘数据失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class EdgeNetworkView(APIView):
    """边缘网络API视图"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """获取边缘网络列表"""
        try:
            networks = EdgeNetwork.objects.filter(owner=request.user)
            serializer = EdgeNetworkSerializer(networks, many=True)
            return Response({
                'code': 200,
                'message': '获取边缘网络列表成功',
                'data': serializer.data
            })
        except Exception as e:
            logger.error(f"获取边缘网络列表失败: {e}")
            return Response({
                'code': 500,
                'message': f'获取边缘网络列表失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def post(self, request):
        """创建边缘网络"""
        try:
            network_data = request.data
            network = edge_computing_service.create_edge_network(request.user, network_data)
            serializer = EdgeNetworkSerializer(network)
            return Response({
                'code': 200,
                'message': '边缘网络创建成功',
                'data': serializer.data
            })
        except ValidationError as e:
            return Response({
                'code': 400,
                'message': f'创建边缘网络失败: {str(e)}'
            }, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            logger.error(f"创建边缘网络失败: {e}")
            return Response({
                'code': 500,
                'message': f'创建边缘网络失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def add_node_to_network(request, network_id):
    """将节点添加到网络"""
    try:
        network = EdgeNetwork.objects.get(id=network_id, owner=request.user)
        node_id = request.data.get('node_id')
        
        node = EdgeNode.objects.get(id=node_id, owner=request.user)
        connection = edge_computing_service.add_node_to_network(network, node)
        serializer = EdgeConnectionSerializer(connection)
        return Response({
            'code': 200,
            'message': '节点添加到网络成功',
            'data': serializer.data
        })
    except EdgeNetwork.DoesNotExist:
        return Response({
            'code': 404,
            'message': '边缘网络不存在'
        }, status=status.HTTP_404_NOT_FOUND)
    except EdgeNode.DoesNotExist:
        return Response({
            'code': 404,
            'message': '边缘节点不存在'
        }, status=status.HTTP_404_NOT_FOUND)
    except ValidationError as e:
        return Response({
            'code': 400,
            'message': f'添加节点到网络失败: {str(e)}'
        }, status=status.HTTP_400_BAD_REQUEST)
    except Exception as e:
        logger.error(f"添加节点到网络失败: {e}")
        return Response({
            'code': 500,
            'message': f'添加节点到网络失败: {str(e)}'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_node_metrics(request, node_id):
    """获取节点指标"""
    try:
        node = EdgeNode.objects.get(id=node_id, owner=request.user)
        metrics = edge_computing_service.get_node_metrics(node)
        return Response({
            'code': 200,
            'message': '获取节点指标成功',
            'data': metrics
        })
    except EdgeNode.DoesNotExist:
        return Response({
            'code': 404,
            'message': '边缘节点不存在'
        }, status=status.HTTP_404_NOT_FOUND)
    except Exception as e:
        logger.error(f"获取节点指标失败: {e}")
        return Response({
            'code': 500,
            'message': f'获取节点指标失败: {str(e)}'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_network_topology(request, network_id):
    """获取网络拓扑"""
    try:
        network = EdgeNetwork.objects.get(id=network_id, owner=request.user)
        topology = edge_computing_service.get_network_topology(network)
        return Response({
            'code': 200,
            'message': '获取网络拓扑成功',
            'data': topology
        })
    except EdgeNetwork.DoesNotExist:
        return Response({
            'code': 404,
            'message': '边缘网络不存在'
        }, status=status.HTTP_404_NOT_FOUND)
    except Exception as e:
        logger.error(f"获取网络拓扑失败: {e}")
        return Response({
            'code': 500,
            'message': f'获取网络拓扑失败: {str(e)}'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class EdgeMetricView(APIView):
    """边缘指标API视图"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """获取指标列表"""
        try:
            node_id = request.GET.get('node_id')
            queryset = EdgeMetric.objects.filter(node__owner=request.user)
            
            if node_id:
                queryset = queryset.filter(node_id=node_id)
            
            serializer = EdgeMetricSerializer(queryset, many=True)
            return Response({
                'code': 200,
                'message': '获取指标列表成功',
                'data': serializer.data
            })
        except Exception as e:
            logger.error(f"获取指标列表失败: {e}")
            return Response({
                'code': 500,
                'message': f'获取指标列表失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class EdgeLogView(APIView):
    """边缘日志API视图"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """获取日志列表"""
        try:
            node_id = request.GET.get('node_id')
            queryset = EdgeLog.objects.filter(node__owner=request.user)
            
            if node_id:
                queryset = queryset.filter(node_id=node_id)
            
            serializer = EdgeLogSerializer(queryset, many=True)
            return Response({
                'code': 200,
                'message': '获取日志列表成功',
                'data': serializer.data
            })
        except Exception as e:
            logger.error(f"获取日志列表失败: {e}")
            return Response({
                'code': 500,
                'message': f'获取日志列表失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
