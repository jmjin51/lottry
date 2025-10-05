"""
提现相关视图
"""
from decimal import Decimal
from django.db import transaction
from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from django.core.exceptions import ValidationError

from .models import Payment, PaymentMethod, Transaction, PaymentRecord
from .serializers import PaymentSerializer, PaymentCreateSerializer
from .services import PaymentService
from .notification_service import notification_service
from apps.users.models import User


class WithdrawCreateView(APIView):
    """创建提现订单"""
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        """创建提现订单"""
        try:
            serializer = PaymentCreateSerializer(data=request.data)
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
            
            # 检查用户余额
            if not hasattr(user, 'balance') or user.balance < amount:
                return Response({
                    'code': 400,
                    'message': '余额不足',
                    'data': None
                }, status=status.HTTP_400_BAD_REQUEST)
            
            # 验证支付方式
            try:
                payment_method = PaymentMethod.objects.get(
                    payment_method_id=payment_method_id,
                    status='active',
                    payment_type__in=['bank_card', 'alipay', 'wechat']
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
                    'message': f'提现金额不能少于{payment_method.min_amount}元',
                    'data': None
                }, status=status.HTTP_400_BAD_REQUEST)
            
            if amount > payment_method.max_amount:
                return Response({
                    'code': 400,
                    'message': f'提现金额不能超过{payment_method.max_amount}元',
                    'data': None
                }, status=status.HTTP_400_BAD_REQUEST)
            
            # 检查每日提现限额
            today = timezone.now().date()
            today_withdraws = Payment.objects.filter(
                user=user,
                purpose='withdraw',
                create_time__date=today,
                status__in=['pending', 'processing', 'success']
            ).aggregate(total=models.Sum('amount'))['total'] or Decimal('0.00')
            
            daily_limit = Decimal('50000.00')  # 每日提现限额
            if today_withdraws + amount > daily_limit:
                return Response({
                    'code': 400,
                    'message': f'超过每日提现限额{daily_limit}元',
                    'data': None
                }, status=status.HTTP_400_BAD_REQUEST)
            
            # 创建提现订单
            with transaction.atomic():
                payment = Payment.objects.create(
                    user=user,
                    payment_method=payment_method,
                    amount=amount,
                    purpose='withdraw',
                    status='pending',
                    remark=remark
                )
                
                # 计算手续费和实际金额
                payment.commission = payment.calculate_commission()
                payment.actual_amount = payment.calculate_actual_amount()
                payment.save()
                
                # 冻结用户余额
                user.balance -= amount
                user.save()
                
                # 创建交易记录
                Transaction.objects.create(
                    user=user,
                    payment=payment,
                    transaction_type='withdraw',
                    amount=amount,
                    balance_before=user.balance + amount,
                    balance_after=user.balance,
                    status='pending',
                    related_id=str(payment.payment_id),
                    related_type='payment',
                    remark='申请提现，余额已冻结'
                )
                
                # 创建支付记录
                PaymentRecord.objects.create(
                    payment=payment,
                    user=user,
                    record_type='create',
                    amount=amount,
                    balance=user.balance,
                    remark='创建提现订单',
                    ip_address=request.META.get('REMOTE_ADDR'),
                    user_agent=request.META.get('HTTP_USER_AGENT', '')
                )
            
            # 发送提现申请通知
            try:
                notification_service.create_notification(
                    user=user,
                    notification_type='withdraw_pending',
                    title='提现申请已提交',
                    content=f'您的提现申请{amount}元已提交，正在审核中，请耐心等待。',
                    payment_id=str(payment.payment_id),
                    amount=amount,
                    extra_data={
                        'payment_method': payment_method.name,
                        'bank_name': payment_method.name
                    }
                )
            except Exception as e:
                # 通知发送失败不影响提现流程
                print(f"发送提现申请通知失败: {e}")
            
            # 返回订单信息
            payment_serializer = PaymentSerializer(payment)
            return Response({
                'code': 200,
                'message': '提现订单创建成功，等待审核',
                'data': payment_serializer.data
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
                'message': f'创建提现订单失败: {str(e)}',
                'data': None
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class WithdrawListView(APIView):
    """提现记录列表"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """获取用户的提现记录"""
        try:
            from django.db.models import Q
            
            user = request.user
            page = int(request.GET.get('page', 1))
            page_size = int(request.GET.get('page_size', 20))
            status_filter = request.GET.get('status', '')
            search = request.GET.get('search', '')
            start_date = request.GET.get('start_date', '')
            end_date = request.GET.get('end_date', '')
            sort_by = request.GET.get('sort_by', 'time_desc')
            
            # 构建查询
            withdraws = Payment.objects.filter(
                user=user,
                purpose='withdraw'
            )
            
            if status_filter:
                withdraws = withdraws.filter(status=status_filter)
            
            # 搜索功能
            if search:
                withdraws = withdraws.filter(
                    Q(payment_id__icontains=search) |
                    Q(amount__icontains=search) |
                    Q(remark__icontains=search)
                )
            
            # 日期范围筛选
            if start_date:
                withdraws = withdraws.filter(create_time__date__gte=start_date)
            if end_date:
                withdraws = withdraws.filter(create_time__date__lte=end_date)
            
            # 排序
            if sort_by == 'time_desc':
                withdraws = withdraws.order_by('-create_time')
            elif sort_by == 'time_asc':
                withdraws = withdraws.order_by('create_time')
            elif sort_by == 'amount_desc':
                withdraws = withdraws.order_by('-amount')
            elif sort_by == 'amount_asc':
                withdraws = withdraws.order_by('amount')
            else:
                withdraws = withdraws.order_by('-create_time')
            
            # 分页
            start = (page - 1) * page_size
            end = start + page_size
            withdraws = withdraws[start:end]
            
            serializer = PaymentSerializer(withdraws, many=True)
            
            return Response({
                'code': 200,
                'message': '获取提现记录成功',
                'data': {
                    'withdraws': serializer.data,
                    'page': page,
                    'page_size': page_size,
                    'total': Payment.objects.filter(user=user, purpose='withdraw').count()
                }
            })
            
        except Exception as e:
            return Response({
                'code': 500,
                'message': f'获取提现记录失败: {str(e)}',
                'data': None
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def withdraw_statistics(request):
    """提现统计"""
    try:
        user = request.user
        
        # 统计信息
        total_withdraws = Payment.objects.filter(
            user=user, 
            purpose='withdraw', 
            status='success'
        ).aggregate(total=models.Sum('amount'))['total'] or Decimal('0.00')
        
        pending_withdraws = Payment.objects.filter(
            user=user, 
            purpose='withdraw', 
            status='pending'
        ).count()
        
        # 今日提现
        today = timezone.now().date()
        today_withdraws = Payment.objects.filter(
            user=user,
            purpose='withdraw',
            status='success',
            success_time__date=today
        ).aggregate(total=models.Sum('amount'))['total'] or Decimal('0.00')
        
        # 本月提现
        from datetime import datetime
        month_start = timezone.now().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        monthly_withdraws = Payment.objects.filter(
            user=user,
            purpose='withdraw',
            status='success',
            success_time__gte=month_start
        ).aggregate(total=models.Sum('amount'))['total'] or Decimal('0.00')
        
        return Response({
            'code': 200,
            'message': '获取提现统计成功',
            'data': {
                'total_withdraws': float(total_withdraws),
                'pending_withdraws': pending_withdraws,
                'today_withdraws': float(today_withdraws),
                'monthly_withdraws': float(monthly_withdraws),
                'daily_limit': 50000.00,
                'remaining_limit': 50000.00 - float(today_withdraws)
            }
        })
        
    except Exception as e:
        return Response({
            'code': 500,
            'message': f'获取提现统计失败: {str(e)}',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
