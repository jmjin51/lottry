"""
支付限额管理视图
"""
from decimal import Decimal
from django.db import models
from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from django.core.exceptions import ValidationError

from .models import Payment, PaymentMethod, PaymentLimit
from .serializers import PaymentLimitSerializer


class PaymentLimitListView(APIView):
    """支付限额列表"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """获取用户的支付限额"""
        try:
            user = request.user
            payment_method_id = request.GET.get('payment_method_id', '')
            
            # 构建查询
            limits = PaymentLimit.objects.filter(user=user)
            
            if payment_method_id:
                limits = limits.filter(payment_method_id=payment_method_id)
            
            # 只显示当前有效的限额
            now = timezone.now()
            limits = limits.filter(
                period_start__lte=now,
                period_end__gte=now,
                status='active'
            ).order_by('-create_time')
            
            serializer = PaymentLimitSerializer(limits, many=True)
            
            return Response({
                'code': 200,
                'message': '获取支付限额成功',
                'data': serializer.data
            })
            
        except Exception as e:
            return Response({
                'code': 500,
                'message': f'获取支付限额失败: {str(e)}',
                'data': None
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class PaymentLimitCreateView(APIView):
    """创建支付限额"""
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        """创建支付限额"""
        try:
            user = request.user
            payment_method_id = request.data.get('payment_method_id')
            limit_type = request.data.get('limit_type')
            limit_value = Decimal(request.data.get('limit_value', 0))
            period_days = int(request.data.get('period_days', 1))
            
            # 验证参数
            if not all([payment_method_id, limit_type, limit_value]):
                return Response({
                    'code': 400,
                    'message': '缺少必要参数',
                    'data': None
                }, status=status.HTTP_400_BAD_REQUEST)
            
            # 验证支付方式
            try:
                payment_method = PaymentMethod.objects.get(
                    payment_method_id=payment_method_id,
                    status='active'
                )
            except PaymentMethod.DoesNotExist:
                return Response({
                    'code': 400,
                    'message': '支付方式不存在',
                    'data': None
                }, status=status.HTTP_400_BAD_REQUEST)
            
            # 计算周期时间
            now = timezone.now()
            period_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
            period_end = period_start + timezone.timedelta(days=period_days)
            
            # 创建限额
            limit = PaymentLimit.objects.create(
                user=user,
                payment_method=payment_method,
                limit_type=limit_type,
                limit_value=limit_value,
                current_value=Decimal('0.00'),
                period_start=period_start,
                period_end=period_end,
                status='active'
            )
            
            serializer = PaymentLimitSerializer(limit)
            
            return Response({
                'code': 200,
                'message': '支付限额创建成功',
                'data': serializer.data
            })
            
        except ValidationError as e:
            return Response({
                'code': 400,
                'message': f'参数验证失败: {str(e)}',
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            return Response({
                'code': 500,
                'message': f'创建支付限额失败: {str(e)}',
                'data': None
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def check_payment_limit(request):
    """检查支付限额"""
    try:
        user = request.user
        payment_method_id = request.GET.get('payment_method_id')
        amount = Decimal(request.GET.get('amount', 0))
        limit_type = request.GET.get('limit_type', 'daily_amount')
        
        if not payment_method_id or amount <= 0:
            return Response({
                'code': 400,
                'message': '参数错误',
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # 获取当前限额
        now = timezone.now()
        limit = PaymentLimit.objects.filter(
            user=user,
            payment_method_id=payment_method_id,
            limit_type=limit_type,
            period_start__lte=now,
            period_end__gte=now,
            status='active'
        ).first()
        
        if not limit:
            return Response({
                'code': 200,
                'message': '无支付限额',
                'data': {
                    'can_pay': True,
                    'remaining': None,
                    'limit': None
                }
            })
        
        # 检查是否超出限额
        if limit.current_value + amount > limit.limit_value:
            return Response({
                'code': 400,
                'message': f'超出{limit_type}限额',
                'data': {
                    'can_pay': False,
                    'remaining': float(limit.get_remaining()),
                    'limit': float(limit.limit_value),
                    'current': float(limit.current_value)
                }
            })
        
        return Response({
            'code': 200,
            'message': '支付限额检查通过',
            'data': {
                'can_pay': True,
                'remaining': float(limit.get_remaining()),
                'limit': float(limit.limit_value),
                'current': float(limit.current_value)
            }
        })
        
    except Exception as e:
        return Response({
            'code': 500,
            'message': f'检查支付限额失败: {str(e)}',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def update_payment_limit(request, limit_id):
    """更新支付限额"""
    try:
        user = request.user
        limit = PaymentLimit.objects.get(limit_id=limit_id, user=user)
        
        # 更新限额值
        if 'limit_value' in request.data:
            limit.limit_value = Decimal(request.data['limit_value'])
        
        if 'status' in request.data:
            limit.status = request.data['status']
        
        limit.save()
        
        serializer = PaymentLimitSerializer(limit)
        
        return Response({
            'code': 200,
            'message': '支付限额更新成功',
            'data': serializer.data
        })
        
    except PaymentLimit.DoesNotExist:
        return Response({
            'code': 404,
            'message': '支付限额不存在',
            'data': None
        }, status=status.HTTP_404_NOT_FOUND)
    except Exception as e:
        return Response({
            'code': 500,
            'message': f'更新支付限额失败: {str(e)}',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def payment_limit_statistics(request):
    """支付限额统计"""
    try:
        user = request.user
        payment_method_id = request.GET.get('payment_method_id', '')
        
        # 构建查询
        limits = PaymentLimit.objects.filter(user=user)
        
        if payment_method_id:
            limits = limits.filter(payment_method_id=payment_method_id)
        
        # 统计信息
        total_limits = limits.count()
        active_limits = limits.filter(status='active').count()
        
        # 按类型统计
        type_stats = {}
        for limit_type, _ in PaymentLimit.LIMIT_TYPE_CHOICES:
            type_limits = limits.filter(limit_type=limit_type)
            type_stats[limit_type] = {
                'count': type_limits.count(),
                'total_limit': float(type_limits.aggregate(total=models.Sum('limit_value'))['total'] or 0),
                'total_current': float(type_limits.aggregate(total=models.Sum('current_value'))['total'] or 0)
            }
        
        return Response({
            'code': 200,
            'message': '获取支付限额统计成功',
            'data': {
                'total_limits': total_limits,
                'active_limits': active_limits,
                'type_statistics': type_stats
            }
        })
        
    except Exception as e:
        return Response({
            'code': 500,
            'message': f'获取支付限额统计失败: {str(e)}',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
