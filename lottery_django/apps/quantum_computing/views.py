"""
量子计算API视图
提供量子计算相关的REST API接口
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
    QuantumProcessor, QuantumAlgorithm, QuantumCircuit as QuantumCircuitModel,
    QuantumJob, QuantumGate, QuantumState, QuantumError, QuantumMetric, QuantumLog
)
from .services import quantum_computing_service
from .serializers import (
    QuantumProcessorSerializer, QuantumAlgorithmSerializer, QuantumCircuitSerializer,
    QuantumJobSerializer, QuantumGateSerializer, QuantumStateSerializer,
    QuantumErrorSerializer, QuantumMetricSerializer, QuantumLogSerializer
)

User = get_user_model()
logger = logging.getLogger(__name__)


class QuantumProcessorView(APIView):
    """量子处理器API视图"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """获取量子处理器列表"""
        try:
            processors = QuantumProcessor.objects.filter(created_by=request.user)
            serializer = QuantumProcessorSerializer(processors, many=True)
            return Response({
                'code': 200,
                'message': '获取量子处理器列表成功',
                'data': serializer.data
            })
        except Exception as e:
            logger.error(f"获取量子处理器列表失败: {e}")
            return Response({
                'code': 500,
                'message': f'获取量子处理器列表失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def post(self, request):
        """创建量子处理器"""
        try:
            processor_data = request.data
            processor = quantum_computing_service.create_quantum_processor(request.user, processor_data)
            serializer = QuantumProcessorSerializer(processor)
            return Response({
                'code': 200,
                'message': '量子处理器创建成功',
                'data': serializer.data
            })
        except ValidationError as e:
            return Response({
                'code': 400,
                'message': f'创建量子处理器失败: {str(e)}'
            }, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            logger.error(f"创建量子处理器失败: {e}")
            return Response({
                'code': 500,
                'message': f'创建量子处理器失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class QuantumProcessorDetailView(APIView):
    """量子处理器详情API视图"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request, processor_id):
        """获取量子处理器详情"""
        try:
            processor = QuantumProcessor.objects.get(id=processor_id, created_by=request.user)
            serializer = QuantumProcessorSerializer(processor)
            return Response({
                'code': 200,
                'message': '获取量子处理器详情成功',
                'data': serializer.data
            })
        except QuantumProcessor.DoesNotExist:
            return Response({
                'code': 404,
                'message': '量子处理器不存在'
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            logger.error(f"获取量子处理器详情失败: {e}")
            return Response({
                'code': 500,
                'message': f'获取量子处理器详情失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def put(self, request, processor_id):
        """更新量子处理器"""
        try:
            processor = QuantumProcessor.objects.get(id=processor_id, created_by=request.user)
            serializer = QuantumProcessorSerializer(processor, data=request.data, partial=True)
            if serializer.is_valid():
                serializer.save()
                return Response({
                    'code': 200,
                    'message': '量子处理器更新成功',
                    'data': serializer.data
                })
            else:
                return Response({
                    'code': 400,
                    'message': f'更新量子处理器失败: {serializer.errors}'
                }, status=status.HTTP_400_BAD_REQUEST)
        except QuantumProcessor.DoesNotExist:
            return Response({
                'code': 404,
                'message': '量子处理器不存在'
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            logger.error(f"更新量子处理器失败: {e}")
            return Response({
                'code': 500,
                'message': f'更新量子处理器失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def delete(self, request, processor_id):
        """删除量子处理器"""
        try:
            processor = QuantumProcessor.objects.get(id=processor_id, created_by=request.user)
            processor.delete()
            return Response({
                'code': 200,
                'message': '量子处理器删除成功'
            })
        except QuantumProcessor.DoesNotExist:
            return Response({
                'code': 404,
                'message': '量子处理器不存在'
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            logger.error(f"删除量子处理器失败: {e}")
            return Response({
                'code': 500,
                'message': f'删除量子处理器失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class QuantumAlgorithmView(APIView):
    """量子算法API视图"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """获取量子算法列表"""
        try:
            algorithms = QuantumAlgorithm.objects.filter(created_by=request.user)
            serializer = QuantumAlgorithmSerializer(algorithms, many=True)
            return Response({
                'code': 200,
                'message': '获取量子算法列表成功',
                'data': serializer.data
            })
        except Exception as e:
            logger.error(f"获取量子算法列表失败: {e}")
            return Response({
                'code': 500,
                'message': f'获取量子算法列表失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def post(self, request):
        """创建量子算法"""
        try:
            algorithm_data = request.data
            algorithm = quantum_computing_service.create_quantum_algorithm(request.user, algorithm_data)
            serializer = QuantumAlgorithmSerializer(algorithm)
            return Response({
                'code': 200,
                'message': '量子算法创建成功',
                'data': serializer.data
            })
        except ValidationError as e:
            return Response({
                'code': 400,
                'message': f'创建量子算法失败: {str(e)}'
            }, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            logger.error(f"创建量子算法失败: {e}")
            return Response({
                'code': 500,
                'message': f'创建量子算法失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class QuantumCircuitView(APIView):
    """量子电路API视图"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """获取量子电路列表"""
        try:
            circuits = QuantumCircuitModel.objects.filter(algorithm__created_by=request.user)
            serializer = QuantumCircuitSerializer(circuits, many=True)
            return Response({
                'code': 200,
                'message': '获取量子电路列表成功',
                'data': serializer.data
            })
        except Exception as e:
            logger.error(f"获取量子电路列表失败: {e}")
            return Response({
                'code': 500,
                'message': f'获取量子电路列表失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def post(self, request):
        """创建量子电路"""
        try:
            circuit_data = request.data
            algorithm_id = circuit_data.get('algorithm_id')
            processor_id = circuit_data.get('processor_id')
            
            algorithm = QuantumAlgorithm.objects.get(id=algorithm_id, created_by=request.user)
            processor = QuantumProcessor.objects.get(id=processor_id, created_by=request.user)
            
            circuit = quantum_computing_service.create_quantum_circuit(algorithm, processor, circuit_data)
            serializer = QuantumCircuitSerializer(circuit)
            return Response({
                'code': 200,
                'message': '量子电路创建成功',
                'data': serializer.data
            })
        except ValidationError as e:
            return Response({
                'code': 400,
                'message': f'创建量子电路失败: {str(e)}'
            }, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            logger.error(f"创建量子电路失败: {e}")
            return Response({
                'code': 500,
                'message': f'创建量子电路失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class QuantumJobView(APIView):
    """量子任务API视图"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """获取量子任务列表"""
        try:
            jobs = QuantumJob.objects.filter(created_by=request.user)
            serializer = QuantumJobSerializer(jobs, many=True)
            return Response({
                'code': 200,
                'message': '获取量子任务列表成功',
                'data': serializer.data
            })
        except Exception as e:
            logger.error(f"获取量子任务列表失败: {e}")
            return Response({
                'code': 500,
                'message': f'获取量子任务列表失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def post(self, request):
        """创建量子任务"""
        try:
            job_data = request.data
            circuit_id = job_data.get('circuit_id')
            
            circuit = QuantumCircuitModel.objects.get(id=circuit_id, algorithm__created_by=request.user)
            
            job = quantum_computing_service.submit_quantum_job(request.user, circuit, job_data)
            serializer = QuantumJobSerializer(job)
            return Response({
                'code': 200,
                'message': '量子任务创建成功',
                'data': serializer.data
            })
        except ValidationError as e:
            return Response({
                'code': 400,
                'message': f'创建量子任务失败: {str(e)}'
            }, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            logger.error(f"创建量子任务失败: {e}")
            return Response({
                'code': 500,
                'message': f'创建量子任务失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def execute_quantum_job(request, job_id):
    """执行量子任务"""
    try:
        job = QuantumJob.objects.get(id=job_id, created_by=request.user)
        result = quantum_computing_service.execute_quantum_job(job)
        return Response({
            'code': 200,
            'message': '量子任务执行成功',
            'data': result
        })
    except QuantumJob.DoesNotExist:
        return Response({
            'code': 404,
            'message': '量子任务不存在'
        }, status=status.HTTP_404_NOT_FOUND)
    except ValidationError as e:
        return Response({
            'code': 400,
            'message': f'执行量子任务失败: {str(e)}'
        }, status=status.HTTP_400_BAD_REQUEST)
    except Exception as e:
        logger.error(f"执行量子任务失败: {e}")
        return Response({
            'code': 500,
            'message': f'执行量子任务失败: {str(e)}'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def optimize_quantum_circuit(request, circuit_id):
    """优化量子电路"""
    try:
        circuit = QuantumCircuitModel.objects.get(id=circuit_id, algorithm__created_by=request.user)
        optimized_circuit = quantum_computing_service.optimize_quantum_circuit(circuit)
        serializer = QuantumCircuitSerializer(optimized_circuit)
        return Response({
            'code': 200,
            'message': '量子电路优化成功',
            'data': serializer.data
        })
    except QuantumCircuitModel.DoesNotExist:
        return Response({
            'code': 404,
            'message': '量子电路不存在'
        }, status=status.HTTP_404_NOT_FOUND)
    except ValidationError as e:
        return Response({
            'code': 400,
            'message': f'优化量子电路失败: {str(e)}'
        }, status=status.HTTP_400_BAD_REQUEST)
    except Exception as e:
        logger.error(f"优化量子电路失败: {e}")
        return Response({
            'code': 500,
            'message': f'优化量子电路失败: {str(e)}'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def run_quantum_algorithm(request, algorithm_id):
    """运行量子算法"""
    try:
        algorithm = QuantumAlgorithm.objects.get(id=algorithm_id, created_by=request.user)
        processor_id = request.data.get('processor_id')
        parameters = request.data.get('parameters', {})
        
        processor = QuantumProcessor.objects.get(id=processor_id, created_by=request.user)
        
        result = quantum_computing_service.run_quantum_algorithm(algorithm, processor, parameters)
        return Response({
            'code': 200,
            'message': '量子算法运行成功',
            'data': result
        })
    except QuantumAlgorithm.DoesNotExist:
        return Response({
            'code': 404,
            'message': '量子算法不存在'
        }, status=status.HTTP_404_NOT_FOUND)
    except QuantumProcessor.DoesNotExist:
        return Response({
            'code': 404,
            'message': '量子处理器不存在'
        }, status=status.HTTP_404_NOT_FOUND)
    except ValidationError as e:
        return Response({
            'code': 400,
            'message': f'运行量子算法失败: {str(e)}'
        }, status=status.HTTP_400_BAD_REQUEST)
    except Exception as e:
        logger.error(f"运行量子算法失败: {e}")
        return Response({
            'code': 500,
            'message': f'运行量子算法失败: {str(e)}'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_processor_metrics(request, processor_id):
    """获取处理器指标"""
    try:
        processor = QuantumProcessor.objects.get(id=processor_id, created_by=request.user)
        metrics = quantum_computing_service.get_processor_metrics(processor)
        return Response({
            'code': 200,
            'message': '获取处理器指标成功',
            'data': metrics
        })
    except QuantumProcessor.DoesNotExist:
        return Response({
            'code': 404,
            'message': '量子处理器不存在'
        }, status=status.HTTP_404_NOT_FOUND)
    except Exception as e:
        logger.error(f"获取处理器指标失败: {e}")
        return Response({
            'code': 500,
            'message': f'获取处理器指标失败: {str(e)}'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_processor_status(request, processor_id):
    """获取处理器状态"""
    try:
        processor = QuantumProcessor.objects.get(id=processor_id, created_by=request.user)
        status_info = quantum_computing_service.get_processor_status(processor)
        return Response({
            'code': 200,
            'message': '获取处理器状态成功',
            'data': status_info
        })
    except QuantumProcessor.DoesNotExist:
        return Response({
            'code': 404,
            'message': '量子处理器不存在'
        }, status=status.HTTP_404_NOT_FOUND)
    except Exception as e:
        logger.error(f"获取处理器状态失败: {e}")
        return Response({
            'code': 500,
            'message': f'获取处理器状态失败: {str(e)}'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class QuantumGateView(APIView):
    """量子门API视图"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """获取量子门列表"""
        try:
            gates = QuantumGate.objects.filter(is_active=True)
            serializer = QuantumGateSerializer(gates, many=True)
            return Response({
                'code': 200,
                'message': '获取量子门列表成功',
                'data': serializer.data
            })
        except Exception as e:
            logger.error(f"获取量子门列表失败: {e}")
            return Response({
                'code': 500,
                'message': f'获取量子门列表失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class QuantumErrorView(APIView):
    """量子错误API视图"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """获取量子错误列表"""
        try:
            errors = QuantumError.objects.filter(processor__created_by=request.user)
            serializer = QuantumErrorSerializer(errors, many=True)
            return Response({
                'code': 200,
                'message': '获取量子错误列表成功',
                'data': serializer.data
            })
        except Exception as e:
            logger.error(f"获取量子错误列表失败: {e}")
            return Response({
                'code': 500,
                'message': f'获取量子错误列表失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class QuantumLogView(APIView):
    """量子日志API视图"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """获取量子日志列表"""
        try:
            logs = QuantumLog.objects.filter(processor__created_by=request.user)
            serializer = QuantumLogSerializer(logs, many=True)
            return Response({
                'code': 200,
                'message': '获取量子日志列表成功',
                'data': serializer.data
            })
        except Exception as e:
            logger.error(f"获取量子日志列表失败: {e}")
            return Response({
                'code': 500,
                'message': f'获取量子日志列表失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
