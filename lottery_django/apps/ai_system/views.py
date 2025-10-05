"""
AI系统API视图
提供人工智能相关的REST API接口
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
    AITask, AIDataset, AIModel, AIPrediction, AITrainingJob,
    AIEvaluation, AIExperiment, AIMetric, AILog
)
from .services import ai_service
from .serializers import (
    AITaskSerializer, AIDatasetSerializer, AIModelSerializer, AIPredictionSerializer,
    AITrainingJobSerializer, AIEvaluationSerializer, AIExperimentSerializer,
    AIMetricSerializer, AILogSerializer
)

User = get_user_model()
logger = logging.getLogger(__name__)


class AITaskView(APIView):
    """AI任务API视图"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """获取AI任务列表"""
        try:
            tasks = AITask.objects.filter(created_by=request.user)
            serializer = AITaskSerializer(tasks, many=True)
            return Response({
                'code': 200,
                'message': '获取AI任务列表成功',
                'data': serializer.data
            })
        except Exception as e:
            logger.error(f"获取AI任务列表失败: {e}")
            return Response({
                'code': 500,
                'message': f'获取AI任务列表失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def post(self, request):
        """创建AI任务"""
        try:
            task_data = request.data
            task = ai_service.create_ai_task(request.user, task_data)
            serializer = AITaskSerializer(task)
            return Response({
                'code': 200,
                'message': 'AI任务创建成功',
                'data': serializer.data
            })
        except ValidationError as e:
            return Response({
                'code': 400,
                'message': f'创建AI任务失败: {str(e)}'
            }, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            logger.error(f"创建AI任务失败: {e}")
            return Response({
                'code': 500,
                'message': f'创建AI任务失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class AIDatasetView(APIView):
    """AI数据集API视图"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """获取AI数据集列表"""
        try:
            datasets = AIDataset.objects.filter(created_by=request.user)
            serializer = AIDatasetSerializer(datasets, many=True)
            return Response({
                'code': 200,
                'message': '获取AI数据集列表成功',
                'data': serializer.data
            })
        except Exception as e:
            logger.error(f"获取AI数据集列表失败: {e}")
            return Response({
                'code': 500,
                'message': f'获取AI数据集列表失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def post(self, request):
        """创建AI数据集"""
        try:
            dataset_data = request.data
            dataset = ai_service.create_ai_dataset(request.user, dataset_data)
            serializer = AIDatasetSerializer(dataset)
            return Response({
                'code': 200,
                'message': 'AI数据集创建成功',
                'data': serializer.data
            })
        except ValidationError as e:
            return Response({
                'code': 400,
                'message': f'创建AI数据集失败: {str(e)}'
            }, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            logger.error(f"创建AI数据集失败: {e}")
            return Response({
                'code': 500,
                'message': f'创建AI数据集失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class AIDatasetDetailView(APIView):
    """AI数据集详情API视图"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request, dataset_id):
        """获取AI数据集详情"""
        try:
            dataset = AIDataset.objects.get(id=dataset_id, created_by=request.user)
            serializer = AIDatasetSerializer(dataset)
            return Response({
                'code': 200,
                'message': '获取AI数据集详情成功',
                'data': serializer.data
            })
        except AIDataset.DoesNotExist:
            return Response({
                'code': 404,
                'message': 'AI数据集不存在'
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            logger.error(f"获取AI数据集详情失败: {e}")
            return Response({
                'code': 500,
                'message': f'获取AI数据集详情失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def put(self, request, dataset_id):
        """更新AI数据集"""
        try:
            dataset = AIDataset.objects.get(id=dataset_id, created_by=request.user)
            serializer = AIDatasetSerializer(dataset, data=request.data, partial=True)
            if serializer.is_valid():
                serializer.save()
                return Response({
                    'code': 200,
                    'message': 'AI数据集更新成功',
                    'data': serializer.data
                })
            else:
                return Response({
                    'code': 400,
                    'message': f'更新AI数据集失败: {serializer.errors}'
                }, status=status.HTTP_400_BAD_REQUEST)
        except AIDataset.DoesNotExist:
            return Response({
                'code': 404,
                'message': 'AI数据集不存在'
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            logger.error(f"更新AI数据集失败: {e}")
            return Response({
                'code': 500,
                'message': f'更新AI数据集失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def delete(self, request, dataset_id):
        """删除AI数据集"""
        try:
            dataset = AIDataset.objects.get(id=dataset_id, created_by=request.user)
            dataset.delete()
            return Response({
                'code': 200,
                'message': 'AI数据集删除成功'
            })
        except AIDataset.DoesNotExist:
            return Response({
                'code': 404,
                'message': 'AI数据集不存在'
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            logger.error(f"删除AI数据集失败: {e}")
            return Response({
                'code': 500,
                'message': f'删除AI数据集失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class AIModelView(APIView):
    """AI模型API视图"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """获取AI模型列表"""
        try:
            models = AIModel.objects.filter(created_by=request.user)
            serializer = AIModelSerializer(models, many=True)
            return Response({
                'code': 200,
                'message': '获取AI模型列表成功',
                'data': serializer.data
            })
        except Exception as e:
            logger.error(f"获取AI模型列表失败: {e}")
            return Response({
                'code': 500,
                'message': f'获取AI模型列表失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def post(self, request):
        """创建AI模型"""
        try:
            model_data = request.data
            model = ai_service.create_ai_model(request.user, model_data)
            serializer = AIModelSerializer(model)
            return Response({
                'code': 200,
                'message': 'AI模型创建成功',
                'data': serializer.data
            })
        except ValidationError as e:
            return Response({
                'code': 400,
                'message': f'创建AI模型失败: {str(e)}'
            }, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            logger.error(f"创建AI模型失败: {e}")
            return Response({
                'code': 500,
                'message': f'创建AI模型失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class AIModelDetailView(APIView):
    """AI模型详情API视图"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request, model_id):
        """获取AI模型详情"""
        try:
            model = AIModel.objects.get(id=model_id, created_by=request.user)
            serializer = AIModelSerializer(model)
            return Response({
                'code': 200,
                'message': '获取AI模型详情成功',
                'data': serializer.data
            })
        except AIModel.DoesNotExist:
            return Response({
                'code': 404,
                'message': 'AI模型不存在'
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            logger.error(f"获取AI模型详情失败: {e}")
            return Response({
                'code': 500,
                'message': f'获取AI模型详情失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def put(self, request, model_id):
        """更新AI模型"""
        try:
            model = AIModel.objects.get(id=model_id, created_by=request.user)
            serializer = AIModelSerializer(model, data=request.data, partial=True)
            if serializer.is_valid():
                serializer.save()
                return Response({
                    'code': 200,
                    'message': 'AI模型更新成功',
                    'data': serializer.data
                })
            else:
                return Response({
                    'code': 400,
                    'message': f'更新AI模型失败: {serializer.errors}'
                }, status=status.HTTP_400_BAD_REQUEST)
        except AIModel.DoesNotExist:
            return Response({
                'code': 404,
                'message': 'AI模型不存在'
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            logger.error(f"更新AI模型失败: {e}")
            return Response({
                'code': 500,
                'message': f'更新AI模型失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def delete(self, request, model_id):
        """删除AI模型"""
        try:
            model = AIModel.objects.get(id=model_id, created_by=request.user)
            model.delete()
            return Response({
                'code': 200,
                'message': 'AI模型删除成功'
            })
        except AIModel.DoesNotExist:
            return Response({
                'code': 404,
                'message': 'AI模型不存在'
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            logger.error(f"删除AI模型失败: {e}")
            return Response({
                'code': 500,
                'message': f'删除AI模型失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def start_training_job(request):
    """开始训练任务"""
    try:
        model_id = request.data.get('model_id')
        dataset_id = request.data.get('dataset_id')
        training_config = request.data.get('training_config', {})
        
        model = AIModel.objects.get(id=model_id, created_by=request.user)
        dataset = AIDataset.objects.get(id=dataset_id, created_by=request.user)
        
        training_job = ai_service.start_training_job(model, dataset, training_config)
        serializer = AITrainingJobSerializer(training_job)
        return Response({
            'code': 200,
            'message': '训练任务开始成功',
            'data': serializer.data
        })
    except AIModel.DoesNotExist:
        return Response({
            'code': 404,
            'message': 'AI模型不存在'
        }, status=status.HTTP_404_NOT_FOUND)
    except AIDataset.DoesNotExist:
        return Response({
            'code': 404,
            'message': 'AI数据集不存在'
        }, status=status.HTTP_404_NOT_FOUND)
    except ValidationError as e:
        return Response({
            'code': 400,
            'message': f'开始训练任务失败: {str(e)}'
        }, status=status.HTTP_400_BAD_REQUEST)
    except Exception as e:
        logger.error(f"开始训练任务失败: {e}")
        return Response({
            'code': 500,
            'message': f'开始训练任务失败: {str(e)}'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def make_prediction(request, model_id):
    """进行预测"""
    try:
        model = AIModel.objects.get(id=model_id, created_by=request.user)
        input_data = request.data.get('input_data', {})
        
        prediction = ai_service.make_prediction(model, input_data)
        serializer = AIPredictionSerializer(prediction)
        return Response({
            'code': 200,
            'message': '预测成功',
            'data': serializer.data
        })
    except AIModel.DoesNotExist:
        return Response({
            'code': 404,
            'message': 'AI模型不存在'
        }, status=status.HTTP_404_NOT_FOUND)
    except ValidationError as e:
        return Response({
            'code': 400,
            'message': f'预测失败: {str(e)}'
        }, status=status.HTTP_400_BAD_REQUEST)
    except Exception as e:
        logger.error(f"预测失败: {e}")
        return Response({
            'code': 500,
            'message': f'预测失败: {str(e)}'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def evaluate_model(request, model_id):
    """评估模型"""
    try:
        model = AIModel.objects.get(id=model_id, created_by=request.user)
        test_dataset_id = request.data.get('test_dataset_id')
        
        test_dataset = AIDataset.objects.get(id=test_dataset_id, created_by=request.user)
        
        evaluation = ai_service.evaluate_model(model, test_dataset)
        serializer = AIEvaluationSerializer(evaluation)
        return Response({
            'code': 200,
            'message': '模型评估成功',
            'data': serializer.data
        })
    except AIModel.DoesNotExist:
        return Response({
            'code': 404,
            'message': 'AI模型不存在'
        }, status=status.HTTP_404_NOT_FOUND)
    except AIDataset.DoesNotExist:
        return Response({
            'code': 404,
            'message': '测试数据集不存在'
        }, status=status.HTTP_404_NOT_FOUND)
    except ValidationError as e:
        return Response({
            'code': 400,
            'message': f'模型评估失败: {str(e)}'
        }, status=status.HTTP_400_BAD_REQUEST)
    except Exception as e:
        logger.error(f"模型评估失败: {e}")
        return Response({
            'code': 500,
            'message': f'模型评估失败: {str(e)}'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class AITrainingJobView(APIView):
    """AI训练任务API视图"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """获取训练任务列表"""
        try:
            jobs = AITrainingJob.objects.filter(model__created_by=request.user)
            serializer = AITrainingJobSerializer(jobs, many=True)
            return Response({
                'code': 200,
                'message': '获取训练任务列表成功',
                'data': serializer.data
            })
        except Exception as e:
            logger.error(f"获取训练任务列表失败: {e}")
            return Response({
                'code': 500,
                'message': f'获取训练任务列表失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class AIPredictionView(APIView):
    """AI预测API视图"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """获取预测列表"""
        try:
            predictions = AIPrediction.objects.filter(model__created_by=request.user)
            serializer = AIPredictionSerializer(predictions, many=True)
            return Response({
                'code': 200,
                'message': '获取预测列表成功',
                'data': serializer.data
            })
        except Exception as e:
            logger.error(f"获取预测列表失败: {e}")
            return Response({
                'code': 500,
                'message': f'获取预测列表失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class AIEvaluationView(APIView):
    """AI评估API视图"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """获取评估列表"""
        try:
            evaluations = AIEvaluation.objects.filter(model__created_by=request.user)
            serializer = AIEvaluationSerializer(evaluations, many=True)
            return Response({
                'code': 200,
                'message': '获取评估列表成功',
                'data': serializer.data
            })
        except Exception as e:
            logger.error(f"获取评估列表失败: {e}")
            return Response({
                'code': 500,
                'message': f'获取评估列表失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class AIExperimentView(APIView):
    """AI实验API视图"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """获取实验列表"""
        try:
            experiments = AIExperiment.objects.filter(created_by=request.user)
            serializer = AIExperimentSerializer(experiments, many=True)
            return Response({
                'code': 200,
                'message': '获取实验列表成功',
                'data': serializer.data
            })
        except Exception as e:
            logger.error(f"获取实验列表失败: {e}")
            return Response({
                'code': 500,
                'message': f'获取实验列表失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def post(self, request):
        """创建AI实验"""
        try:
            experiment_data = request.data
            experiment = AIExperiment.objects.create(
                created_by=request.user,
                **experiment_data
            )
            serializer = AIExperimentSerializer(experiment)
            return Response({
                'code': 200,
                'message': 'AI实验创建成功',
                'data': serializer.data
            })
        except ValidationError as e:
            return Response({
                'code': 400,
                'message': f'创建AI实验失败: {str(e)}'
            }, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            logger.error(f"创建AI实验失败: {e}")
            return Response({
                'code': 500,
                'message': f'创建AI实验失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class AIMetricView(APIView):
    """AI指标API视图"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """获取指标列表"""
        try:
            metrics = AIMetric.objects.all()
            serializer = AIMetricSerializer(metrics, many=True)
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


class AILogView(APIView):
    """AI日志API视图"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """获取日志列表"""
        try:
            logs = AILog.objects.all()
            serializer = AILogSerializer(logs, many=True)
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
