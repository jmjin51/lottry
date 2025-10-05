"""
支付相关视图
"""
from decimal import Decimal
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from django.core.exceptions import ValidationError

from .models import Payment, PaymentMethod, Transaction, PaymentRecord
from .serializers import (
    PaymentMethodSerializer, 
    PaymentSerializer, 
    PaymentCreateSerializer,
    TransactionSerializer,
    PaymentRecordSerializer
)
from .services import PaymentService, RechargeService
from .payment_manager import PaymentManager
from apps.users.models import User


class PaymentMethodListView(APIView):
    """支付方式列表"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """获取可用的支付方式"""
        try:
            payment_manager = PaymentManager()
            payment_methods = payment_manager.get_payment_methods()
            
            return Response({
                'code': 200,
                'message': '获取支付方式成功',
                'data': payment_methods
            })
        except Exception as e:
            return Response({
                'code': 500,
                'message': f'获取支付方式失败: {str(e)}',
                'data': None
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class RechargeCreateView(APIView):
    """创建充值订单"""
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        """创建充值订单"""
        try:
            # 安全地获取请求数据
            if hasattr(request, 'data'):
                data = request.data
            else:
                # 如果是 WSGIRequest，从 body 中解析 JSON
                import json
                try:
                    data = json.loads(request.body.decode('utf-8'))
                except (json.JSONDecodeError, UnicodeDecodeError):
                    return Response({
                        'code': 400,
                        'message': '请求数据格式错误',
                        'data': None
                    }, status=status.HTTP_400_BAD_REQUEST)
            
            serializer = PaymentCreateSerializer(data=data)
            if not serializer.is_valid():
                return Response({
                    'code': 400,
                    'message': '参数错误',
                    'data': serializer.errors
                }, status=status.HTTP_400_BAD_REQUEST)
            
            # 获取用户和支付方式
            user = request.user
            payment_method_id = serializer.validated_data['payment_method_id']
            amount = serializer.validated_data['amount']
            remark = serializer.validated_data.get('remark', '')
            
            # 验证支付方式
            try:
                payment_method = PaymentMethod.objects.get(
                    payment_method_id=payment_method_id,
                    status='active'
                )
            except PaymentMethod.DoesNotExist:
                return Response({
                    'code': 400,
                    'message': '支付方式不存在或已禁用',
                    'data': None
                }, status=status.HTTP_400_BAD_REQUEST)
            
            # 验证金额范围
            if amount < payment_method.min_amount:
                return Response({
                    'code': 400,
                    'message': f'充值金额不能少于{payment_method.min_amount}元',
                    'data': None
                }, status=status.HTTP_400_BAD_REQUEST)
            
            if amount > payment_method.max_amount:
                return Response({
                    'code': 400,
                    'message': f'充值金额不能超过{payment_method.max_amount}元',
                    'data': None
                }, status=status.HTTP_400_BAD_REQUEST)
            
            # 使用支付管理器创建支付订单
            payment_manager = PaymentManager()
            result = payment_manager.create_payment(
                user=user,
                payment_method_id=payment_method_id,
                amount=amount,
                purpose='deposit',
                remark=remark
            )
            
            if result['success']:
                payment = result['payment']
                payment_data = result['payment_data']
                
                # 返回订单信息
                payment_serializer = PaymentSerializer(payment)
                
                return Response({
                    'code': 200,
                    'message': '充值订单创建成功',
                    'data': {
                        'payment': payment_serializer.data,
                        'payment_data': payment_data
                    }
                })
            else:
                return Response({
                    'code': 400,
                    'message': result.get('error', '创建充值订单失败'),
                    'data': None
                }, status=status.HTTP_400_BAD_REQUEST)
            
        except ValidationError as e:
            return Response({
                'code': 400,
                'message': f'参数验证失败: {str(e)}',
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            import traceback
            error_trace = traceback.format_exc()
            print(f'充值订单创建错误: {str(e)}')
            print(f'错误堆栈: {error_trace}')
            return Response({
                'code': 500,
                'message': f'创建充值订单失败: {str(e)}',
                'data': None
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class PaymentListView(APIView):
    """支付记录列表"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """获取用户的支付记录"""
        try:
            user = request.user
            page = int(request.GET.get('page', 1))
            page_size = int(request.GET.get('page_size', 20))
            payment_type = request.GET.get('payment_type', '')
            status_filter = request.GET.get('status', '')
            search = request.GET.get('search', '')
            start_date = request.GET.get('start_date', '')
            end_date = request.GET.get('end_date', '')
            sort_by = request.GET.get('sort_by', 'time_desc')
            
            # 构建查询
            payments = Payment.objects.filter(user=user)
            
            if payment_type:
                payments = payments.filter(purpose=payment_type)
            
            if status_filter:
                payments = payments.filter(status=status_filter)
            
            # 搜索功能
            if search:
                payments = payments.filter(
                    Q(payment_id__icontains=search) |
                    Q(amount__icontains=search) |
                    Q(remark__icontains=search)
                )
            
            # 日期范围筛选
            if start_date:
                payments = payments.filter(create_time__date__gte=start_date)
            if end_date:
                payments = payments.filter(create_time__date__lte=end_date)
            
            # 排序
            if sort_by == 'time_desc':
                payments = payments.order_by('-create_time')
            elif sort_by == 'time_asc':
                payments = payments.order_by('create_time')
            elif sort_by == 'amount_desc':
                payments = payments.order_by('-amount')
            elif sort_by == 'amount_asc':
                payments = payments.order_by('amount')
            else:
                payments = payments.order_by('-create_time')
            
            # 分页
            start = (page - 1) * page_size
            end = start + page_size
            payments = payments[start:end]
            
            serializer = PaymentSerializer(payments, many=True)
            
            return Response({
                'code': 200,
                'message': '获取支付记录成功',
                'data': {
                    'payments': serializer.data,
                    'page': page,
                    'page_size': page_size,
                    'total': Payment.objects.filter(user=user).count()
                }
            })
            
        except Exception as e:
            return Response({
                'code': 500,
                'message': f'获取支付记录失败: {str(e)}',
                'data': None
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class PaymentDetailView(APIView):
    """支付详情"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request, payment_id):
        """获取支付详情"""
        try:
            user = request.user
            payment = Payment.objects.get(payment_id=payment_id, user=user)
            
            serializer = PaymentSerializer(payment)
            return Response({
                'code': 200,
                'message': '获取支付详情成功',
                'data': serializer.data
            })
            
        except Payment.DoesNotExist:
            return Response({
                'code': 404,
                'message': '支付记录不存在',
                'data': None
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({
                'code': 500,
                'message': f'获取支付详情失败: {str(e)}',
                'data': None
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class TransactionListView(APIView):
    """交易记录列表"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """获取用户的交易记录"""
        try:
            user = request.user
            page = int(request.GET.get('page', 1))
            page_size = int(request.GET.get('page_size', 20))
            transaction_type = request.GET.get('transaction_type', '')
            status_filter = request.GET.get('status', '')
            
            # 构建查询
            transactions = Transaction.objects.filter(user=user)
            
            if transaction_type:
                transactions = transactions.filter(transaction_type=transaction_type)
            
            if status_filter:
                transactions = transactions.filter(status=status_filter)
            
            # 分页
            start = (page - 1) * page_size
            end = start + page_size
            transactions = transactions.order_by('-create_time')[start:end]
            
            serializer = TransactionSerializer(transactions, many=True)
            
            return Response({
                'code': 200,
                'message': '获取交易记录成功',
                'data': {
                    'transactions': serializer.data,
                    'page': page,
                    'page_size': page_size,
                    'total': Transaction.objects.filter(user=user).count()
                }
            })
            
        except Exception as e:
            return Response({
                'code': 500,
                'message': f'获取交易记录失败: {str(e)}',
                'data': None
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def cancel_payment(request, payment_id):
    """取消支付"""
    try:
        user = request.user
        payment = Payment.objects.get(payment_id=payment_id, user=user)
        
        if not payment.can_cancel():
            return Response({
                'code': 400,
                'message': '该支付订单无法取消',
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
        
        with transaction.atomic():
            payment.status = 'cancelled'
            payment.cancel_time = timezone.now()
            payment.save()
            
            # 创建支付记录
            PaymentRecord.objects.create(
                payment=payment,
                user=user,
                record_type='cancel',
                amount=payment.amount,
                balance=user.balance if hasattr(user, 'balance') else Decimal('0.00'),
                remark='用户取消支付',
                ip_address=request.META.get('REMOTE_ADDR'),
                user_agent=request.META.get('HTTP_USER_AGENT', '')
            )
        
        return Response({
            'code': 200,
            'message': '支付订单已取消',
            'data': None
        })
        
    except Payment.DoesNotExist:
        return Response({
            'code': 404,
            'message': '支付记录不存在',
            'data': None
        }, status=status.HTTP_404_NOT_FOUND)
    except Exception as e:
        return Response({
            'code': 500,
            'message': f'取消支付失败: {str(e)}',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def payment_statistics(request):
    """支付统计"""
    try:
        user = request.user
        
        # 统计信息
        total_deposits = Payment.objects.filter(
            user=user, 
            purpose='deposit', 
            status='success'
        ).aggregate(total=models.Sum('amount'))['total'] or Decimal('0.00')
        
        total_withdraws = Payment.objects.filter(
            user=user, 
            purpose='withdraw', 
            status='success'
        ).aggregate(total=models.Sum('amount'))['total'] or Decimal('0.00')
        
        pending_deposits = Payment.objects.filter(
            user=user, 
            purpose='deposit', 
            status='pending'
        ).count()
        
        pending_withdraws = Payment.objects.filter(
            user=user, 
            purpose='withdraw', 
            status='pending'
        ).count()
        
        return Response({
            'code': 200,
            'message': '获取支付统计成功',
            'data': {
                'total_deposits': float(total_deposits),
                'total_withdraws': float(total_withdraws),
                'pending_deposits': pending_deposits,
                'pending_withdraws': pending_withdraws,
                'net_amount': float(total_deposits - total_withdraws)
            }
        })
        
    except Exception as e:
        return Response({
            'code': 500,
            'message': f'获取支付统计失败: {str(e)}',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)