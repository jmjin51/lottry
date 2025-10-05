"""
物联网系统API视图
提供物联网设备管理和数据处理相关的REST API接口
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
    IoTDevice, Sensor, SensorData, Actuator, ActuatorCommand,
    IoTGateway, DeviceGroup, DeviceGroupMember, IoTAlert, IoTMetric, IoTLog
)
from .services import iot_service
from .serializers import (
    IoTDeviceSerializer, SensorSerializer, SensorDataSerializer, ActuatorSerializer,
    ActuatorCommandSerializer, IoTGatewaySerializer, DeviceGroupSerializer,
    DeviceGroupMemberSerializer, IoTAlertSerializer, IoTMetricSerializer, IoTLogSerializer
)

User = get_user_model()
logger = logging.getLogger(__name__)


class IoTDeviceView(APIView):
    """物联网设备API视图"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """获取物联网设备列表"""
        try:
            devices = IoTDevice.objects.filter(owner=request.user)
            serializer = IoTDeviceSerializer(devices, many=True)
            return Response({
                'code': 200,
                'message': '获取物联网设备列表成功',
                'data': serializer.data
            })
        except Exception as e:
            logger.error(f"获取物联网设备列表失败: {e}")
            return Response({
                'code': 500,
                'message': f'获取物联网设备列表失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def post(self, request):
        """注册物联网设备"""
        try:
            device_data = request.data
            device = iot_service.register_device(request.user, device_data)
            serializer = IoTDeviceSerializer(device)
            return Response({
                'code': 200,
                'message': '物联网设备注册成功',
                'data': serializer.data
            })
        except ValidationError as e:
            return Response({
                'code': 400,
                'message': f'注册物联网设备失败: {str(e)}'
            }, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            logger.error(f"注册物联网设备失败: {e}")
            return Response({
                'code': 500,
                'message': f'注册物联网设备失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class IoTDeviceDetailView(APIView):
    """物联网设备详情API视图"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request, device_id):
        """获取物联网设备详情"""
        try:
            device = IoTDevice.objects.get(id=device_id, owner=request.user)
            serializer = IoTDeviceSerializer(device)
            return Response({
                'code': 200,
                'message': '获取物联网设备详情成功',
                'data': serializer.data
            })
        except IoTDevice.DoesNotExist:
            return Response({
                'code': 404,
                'message': '物联网设备不存在'
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            logger.error(f"获取物联网设备详情失败: {e}")
            return Response({
                'code': 500,
                'message': f'获取物联网设备详情失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def put(self, request, device_id):
        """更新物联网设备"""
        try:
            device = IoTDevice.objects.get(id=device_id, owner=request.user)
            serializer = IoTDeviceSerializer(device, data=request.data, partial=True)
            if serializer.is_valid():
                serializer.save()
                return Response({
                    'code': 200,
                    'message': '物联网设备更新成功',
                    'data': serializer.data
                })
            else:
                return Response({
                    'code': 400,
                    'message': f'更新物联网设备失败: {serializer.errors}'
                }, status=status.HTTP_400_BAD_REQUEST)
        except IoTDevice.DoesNotExist:
            return Response({
                'code': 404,
                'message': '物联网设备不存在'
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            logger.error(f"更新物联网设备失败: {e}")
            return Response({
                'code': 500,
                'message': f'更新物联网设备失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def delete(self, request, device_id):
        """删除物联网设备"""
        try:
            device = IoTDevice.objects.get(id=device_id, owner=request.user)
            device.delete()
            return Response({
                'code': 200,
                'message': '物联网设备删除成功'
            })
        except IoTDevice.DoesNotExist:
            return Response({
                'code': 404,
                'message': '物联网设备不存在'
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            logger.error(f"删除物联网设备失败: {e}")
            return Response({
                'code': 500,
                'message': f'删除物联网设备失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class SensorView(APIView):
    """传感器API视图"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """获取传感器列表"""
        try:
            sensors = Sensor.objects.filter(device__owner=request.user)
            serializer = SensorSerializer(sensors, many=True)
            return Response({
                'code': 200,
                'message': '获取传感器列表成功',
                'data': serializer.data
            })
        except Exception as e:
            logger.error(f"获取传感器列表失败: {e}")
            return Response({
                'code': 500,
                'message': f'获取传感器列表失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def post(self, request):
        """为设备添加传感器"""
        try:
            sensor_data = request.data
            device_id = sensor_data.get('device_id')
            
            device = IoTDevice.objects.get(id=device_id, owner=request.user)
            sensor = iot_service.add_sensor_to_device(device, sensor_data)
            serializer = SensorSerializer(sensor)
            return Response({
                'code': 200,
                'message': '传感器添加成功',
                'data': serializer.data
            })
        except IoTDevice.DoesNotExist:
            return Response({
                'code': 404,
                'message': '物联网设备不存在'
            }, status=status.HTTP_404_NOT_FOUND)
        except ValidationError as e:
            return Response({
                'code': 400,
                'message': f'添加传感器失败: {str(e)}'
            }, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            logger.error(f"添加传感器失败: {e}")
            return Response({
                'code': 500,
                'message': f'添加传感器失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class SensorDataView(APIView):
    """传感器数据API视图"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """获取传感器数据列表"""
        try:
            sensor_id = request.GET.get('sensor_id')
            start_time = request.GET.get('start_time')
            end_time = request.GET.get('end_time')
            
            queryset = SensorData.objects.filter(sensor__device__owner=request.user)
            
            if sensor_id:
                queryset = queryset.filter(sensor_id=sensor_id)
            if start_time:
                queryset = queryset.filter(timestamp__gte=start_time)
            if end_time:
                queryset = queryset.filter(timestamp__lte=end_time)
            
            serializer = SensorDataSerializer(queryset, many=True)
            return Response({
                'code': 200,
                'message': '获取传感器数据列表成功',
                'data': serializer.data
            })
        except Exception as e:
            logger.error(f"获取传感器数据列表失败: {e}")
            return Response({
                'code': 500,
                'message': f'获取传感器数据列表失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class ActuatorView(APIView):
    """执行器API视图"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """获取执行器列表"""
        try:
            actuators = Actuator.objects.filter(device__owner=request.user)
            serializer = ActuatorSerializer(actuators, many=True)
            return Response({
                'code': 200,
                'message': '获取执行器列表成功',
                'data': serializer.data
            })
        except Exception as e:
            logger.error(f"获取执行器列表失败: {e}")
            return Response({
                'code': 500,
                'message': f'获取执行器列表失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def post(self, request):
        """为设备添加执行器"""
        try:
            actuator_data = request.data
            device_id = actuator_data.get('device_id')
            
            device = IoTDevice.objects.get(id=device_id, owner=request.user)
            actuator = iot_service.add_actuator_to_device(device, actuator_data)
            serializer = ActuatorSerializer(actuator)
            return Response({
                'code': 200,
                'message': '执行器添加成功',
                'data': serializer.data
            })
        except IoTDevice.DoesNotExist:
            return Response({
                'code': 404,
                'message': '物联网设备不存在'
            }, status=status.HTTP_404_NOT_FOUND)
        except ValidationError as e:
            return Response({
                'code': 400,
                'message': f'添加执行器失败: {str(e)}'
            }, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            logger.error(f"添加执行器失败: {e}")
            return Response({
                'code': 500,
                'message': f'添加执行器失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def send_actuator_command(request, actuator_id):
    """发送执行器命令"""
    try:
        actuator = Actuator.objects.get(id=actuator_id, device__owner=request.user)
        command = request.data.get('command')
        parameters = request.data.get('parameters', {})
        
        command_obj = iot_service.send_actuator_command(actuator, command, parameters)
        serializer = ActuatorCommandSerializer(command_obj)
        return Response({
            'code': 200,
            'message': '执行器命令发送成功',
            'data': serializer.data
        })
    except Actuator.DoesNotExist:
        return Response({
            'code': 404,
            'message': '执行器不存在'
        }, status=status.HTTP_404_NOT_FOUND)
    except ValidationError as e:
        return Response({
            'code': 400,
            'message': f'发送执行器命令失败: {str(e)}'
        }, status=status.HTTP_400_BAD_REQUEST)
    except Exception as e:
        logger.error(f"发送执行器命令失败: {e}")
        return Response({
            'code': 500,
            'message': f'发送执行器命令失败: {str(e)}'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_device_data(request, device_id):
    """获取设备数据"""
    try:
        device = IoTDevice.objects.get(id=device_id, owner=request.user)
        start_time = request.GET.get('start_time')
        end_time = request.GET.get('end_time')
        
        if start_time:
            start_time = datetime.fromisoformat(start_time)
        else:
            start_time = timezone.now() - timedelta(hours=24)
        
        if end_time:
            end_time = datetime.fromisoformat(end_time)
        else:
            end_time = timezone.now()
        
        data = iot_service.get_device_data(device, start_time, end_time)
        return Response({
            'code': 200,
            'message': '获取设备数据成功',
            'data': data
        })
    except IoTDevice.DoesNotExist:
        return Response({
            'code': 404,
            'message': '物联网设备不存在'
        }, status=status.HTTP_404_NOT_FOUND)
    except Exception as e:
        logger.error(f"获取设备数据失败: {e}")
        return Response({
            'code': 500,
            'message': f'获取设备数据失败: {str(e)}'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_device_metrics(request, device_id):
    """获取设备指标"""
    try:
        device = IoTDevice.objects.get(id=device_id, owner=request.user)
        metrics = iot_service.get_device_metrics(device)
        return Response({
            'code': 200,
            'message': '获取设备指标成功',
            'data': metrics
        })
    except IoTDevice.DoesNotExist:
        return Response({
            'code': 404,
            'message': '物联网设备不存在'
        }, status=status.HTTP_404_NOT_FOUND)
    except Exception as e:
        logger.error(f"获取设备指标失败: {e}")
        return Response({
            'code': 500,
            'message': f'获取设备指标失败: {str(e)}'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class DeviceGroupView(APIView):
    """设备组API视图"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """获取设备组列表"""
        try:
            groups = DeviceGroup.objects.filter(owner=request.user)
            serializer = DeviceGroupSerializer(groups, many=True)
            return Response({
                'code': 200,
                'message': '获取设备组列表成功',
                'data': serializer.data
            })
        except Exception as e:
            logger.error(f"获取设备组列表失败: {e}")
            return Response({
                'code': 500,
                'message': f'获取设备组列表失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def post(self, request):
        """创建设备组"""
        try:
            group_data = request.data
            group = iot_service.create_device_group(request.user, group_data)
            serializer = DeviceGroupSerializer(group)
            return Response({
                'code': 200,
                'message': '设备组创建成功',
                'data': serializer.data
            })
        except ValidationError as e:
            return Response({
                'code': 400,
                'message': f'创建设备组失败: {str(e)}'
            }, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            logger.error(f"创建设备组失败: {e}")
            return Response({
                'code': 500,
                'message': f'创建设备组失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def add_device_to_group(request, group_id):
    """将设备添加到组"""
    try:
        group = DeviceGroup.objects.get(id=group_id, owner=request.user)
        device_id = request.data.get('device_id')
        
        device = IoTDevice.objects.get(id=device_id, owner=request.user)
        member = iot_service.add_device_to_group(group, device)
        serializer = DeviceGroupMemberSerializer(member)
        return Response({
            'code': 200,
            'message': '设备添加到组成功',
            'data': serializer.data
        })
    except DeviceGroup.DoesNotExist:
        return Response({
            'code': 404,
            'message': '设备组不存在'
        }, status=status.HTTP_404_NOT_FOUND)
    except IoTDevice.DoesNotExist:
        return Response({
            'code': 404,
            'message': '物联网设备不存在'
        }, status=status.HTTP_404_NOT_FOUND)
    except ValidationError as e:
        return Response({
            'code': 400,
            'message': f'添加设备到组失败: {str(e)}'
        }, status=status.HTTP_400_BAD_REQUEST)
    except Exception as e:
        logger.error(f"添加设备到组失败: {e}")
        return Response({
            'code': 500,
            'message': f'添加设备到组失败: {str(e)}'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_group_devices(request, group_id):
    """获取组内设备"""
    try:
        group = DeviceGroup.objects.get(id=group_id, owner=request.user)
        devices = iot_service.get_group_devices(group)
        serializer = IoTDeviceSerializer(devices, many=True)
        return Response({
            'code': 200,
            'message': '获取组内设备成功',
            'data': serializer.data
        })
    except DeviceGroup.DoesNotExist:
        return Response({
            'code': 404,
            'message': '设备组不存在'
        }, status=status.HTTP_404_NOT_FOUND)
    except Exception as e:
        logger.error(f"获取组内设备失败: {e}")
        return Response({
            'code': 500,
            'message': f'获取组内设备失败: {str(e)}'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def batch_control_devices(request):
    """批量控制设备"""
    try:
        device_ids = request.data.get('device_ids', [])
        command = request.data.get('command')
        parameters = request.data.get('parameters', {})
        
        devices = IoTDevice.objects.filter(id__in=device_ids, owner=request.user)
        commands = iot_service.batch_control_devices(devices, command, parameters)
        serializer = ActuatorCommandSerializer(commands, many=True)
        return Response({
            'code': 200,
            'message': '批量控制设备成功',
            'data': serializer.data
        })
    except ValidationError as e:
        return Response({
            'code': 400,
            'message': f'批量控制设备失败: {str(e)}'
        }, status=status.HTTP_400_BAD_REQUEST)
    except Exception as e:
        logger.error(f"批量控制设备失败: {e}")
        return Response({
            'code': 500,
            'message': f'批量控制设备失败: {str(e)}'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class IoTAlertView(APIView):
    """物联网告警API视图"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """获取告警列表"""
        try:
            alerts = IoTAlert.objects.filter(device__owner=request.user)
            serializer = IoTAlertSerializer(alerts, many=True)
            return Response({
                'code': 200,
                'message': '获取告警列表成功',
                'data': serializer.data
            })
        except Exception as e:
            logger.error(f"获取告警列表失败: {e}")
            return Response({
                'code': 500,
                'message': f'获取告警列表失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class IoTMetricView(APIView):
    """物联网指标API视图"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """获取指标列表"""
        try:
            device_id = request.GET.get('device_id')
            queryset = IoTMetric.objects.filter(device__owner=request.user)
            
            if device_id:
                queryset = queryset.filter(device_id=device_id)
            
            serializer = IoTMetricSerializer(queryset, many=True)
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


class IoTLogView(APIView):
    """物联网日志API视图"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """获取日志列表"""
        try:
            device_id = request.GET.get('device_id')
            queryset = IoTLog.objects.filter(device__owner=request.user)
            
            if device_id:
                queryset = queryset.filter(device_id=device_id)
            
            serializer = IoTLogSerializer(queryset, many=True)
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
