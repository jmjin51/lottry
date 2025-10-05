"""
管理员支付审核视图
"""
from decimal import Decimal
from django.db import models
from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from rest_framework.response import Response
from rest_framework.views import APIView
from django.core.exceptions import ValidationError

from .models import Payment, PaymentMethod, PaymentRecord, Transaction
from .serializers import PaymentSerializer, PaymentRecordSerializer
from .services import PaymentService


class AdminPaymentListView(APIView):
    """管理员支付列表"""
    permission_classes = [IsAuthenticated, IsAdminUser]
    
    def get(self, request):
        """获取待审核的支付列表"""
        try:
            # 获取查询参数
            status_filter = request.GET.get('status', 'pending')
            payment_type = request.GET.get('payment_type', '')
            purpose = request.GET.get('purpose', '')
            page = int(request.GET.get('page', 1))
            page_size = int(request.GET.get('page_size', 20))
            
            # 构建查询
            payments = Payment.objects.all()
            
            if status_filter:
                payments = payments.filter(status=status_filter)
            
            if payment_type:
                payments = payments.filter(payment_method__payment_type=payment_type)
            
            if purpose:
                payments = payments.filter(purpose=purpose)
            
            # 按创建时间倒序
            payments = payments.order_by('-create_time')
            
            # 分页
            start = (page - 1) * page_size
            end = start + page_size
            payments_page = payments[start:end]
            
            # 序列化数据
            serializer = PaymentSerializer(payments_page, many=True)
            
            return Response({
                'code': 200,
                'message': '获取支付列表成功',
                'data': {
                    'payments': serializer.data,
                    'page': page,
                    'page_size': page_size,
                    'total': payments.count()
                }
            })
            
        except Exception as e:
            return Response({
                'code': 500,
                'message': f'获取支付列表失败: {str(e)}',
                'data': None
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class AdminPaymentDetailView(APIView):
    """管理员支付详情"""
    permission_classes = [IsAuthenticated, IsAdminUser]
    
    def get(self, request, payment_id):
        """获取支付详情"""
        try:
            payment = Payment.objects.get(payment_id=payment_id)
            
            # 获取支付记录
            records = PaymentRecord.objects.filter(payment=payment).order_by('-create_time')
            records_serializer = PaymentRecordSerializer(records, many=True)
            
            # 获取相关交易
            transactions = Transaction.objects.filter(
                related_id=str(payment_id),
                related_type='payment'
            ).order_by('-create_time')
            
            payment_serializer = PaymentSerializer(payment)
            
            return Response({
                'code': 200,
                'message': '获取支付详情成功',
                'data': {
                    'payment': payment_serializer.data,
                    'records': records_serializer.data,
                    'transactions': [
                        {
                            'id': t.id,
                            'transaction_type': t.transaction_type,
                            'amount': float(t.amount),
                            'status': t.status,
                            'create_time': t.create_time.isoformat(),
                            'remark': t.remark
                        }
                        for t in transactions
                    ]
                }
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


class AdminPaymentApproveView(APIView):
    """管理员审核通过"""
    permission_classes = [IsAuthenticated, IsAdminUser]
    
    def post(self, request, payment_id):
        """审核通过支付"""
        try:
            payment = Payment.objects.get(payment_id=payment_id)
            admin_user = request.user
            remark = request.data.get('remark', '')
            
            # 检查支付状态
            if payment.status != 'pending':
                return Response({
                    'code': 400,
                    'message': f'支付状态为{payment.status}，无法审核',
                    'data': None
                }, status=status.HTTP_400_BAD_REQUEST)
            
            # 执行审核通过
            if payment.purpose == 'deposit':
                # 充值审核通过
                result = PaymentService.process_recharge_success(payment)
            elif payment.purpose == 'withdraw':
                # 提现审核通过
                result = PaymentService.process_withdraw_success(payment)
            else:
                return Response({
                    'code': 400,
                    'message': '不支持的支付目的',
                    'data': None
                }, status=status.HTTP_400_BAD_REQUEST)
            
            if result['success']:
                # 创建审核记录
                PaymentRecord.objects.create(
                    payment=payment,
                    user=payment.user,
                    record_type='admin_approve',
                    old_status='pending',
                    new_status='success',
                    amount=payment.amount,
                    balance=payment.user.balance if hasattr(payment.user, 'balance') else 0,
                    remark=f'管理员审核通过: {remark}',
                    ip_address=request.META.get('REMOTE_ADDR'),
                    user_agent=request.META.get('HTTP_USER_AGENT', '')
                )
                
                return Response({
                    'code': 200,
                    'message': '支付审核通过成功',
                    'data': PaymentSerializer(payment).data
                })
            else:
                return Response({
                    'code': 400,
                    'message': result.get('error', '审核通过失败'),
                    'data': None
                }, status=status.HTTP_400_BAD_REQUEST)
            
        except Payment.DoesNotExist:
            return Response({
                'code': 404,
                'message': '支付记录不存在',
                'data': None
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({
                'code': 500,
                'message': f'审核支付失败: {str(e)}',
                'data': None
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class AdminPaymentRejectView(APIView):
    """管理员审核拒绝"""
    permission_classes = [IsAuthenticated, IsAdminUser]
    
    def post(self, request, payment_id):
        """审核拒绝支付"""
        try:
            payment = Payment.objects.get(payment_id=payment_id)
            admin_user = request.user
            reason = request.data.get('reason', '')
            remark = request.data.get('remark', '')
            
            # 检查支付状态
            if payment.status != 'pending':
                return Response({
                    'code': 400,
                    'message': f'支付状态为{payment.status}，无法审核',
                    'data': None
                }, status=status.HTTP_400_BAD_REQUEST)
            
            # 执行审核拒绝
            if payment.purpose == 'deposit':
                # 充值审核拒绝
                result = PaymentService.process_recharge_failure(payment, reason)
            elif payment.purpose == 'withdraw':
                # 提现审核拒绝
                result = PaymentService.process_withdraw_failure(payment, reason)
            else:
                return Response({
                    'code': 400,
                    'message': '不支持的支付目的',
                    'data': None
                }, status=status.HTTP_400_BAD_REQUEST)
            
            if result['success']:
                # 创建审核记录
                PaymentRecord.objects.create(
                    payment=payment,
                    user=payment.user,
                    record_type='admin_reject',
                    old_status='pending',
                    new_status='failed',
                    amount=payment.amount,
                    balance=payment.user.balance if hasattr(payment.user, 'balance') else 0,
                    remark=f'管理员审核拒绝: {reason} - {remark}',
                    ip_address=request.META.get('REMOTE_ADDR'),
                    user_agent=request.META.get('HTTP_USER_AGENT', '')
                )
                
                return Response({
                    'code': 200,
                    'message': '支付审核拒绝成功',
                    'data': PaymentSerializer(payment).data
                })
            else:
                return Response({
                    'code': 400,
                    'message': result.get('error', '审核拒绝失败'),
                    'data': None
                }, status=status.HTTP_400_BAD_REQUEST)
            
        except Payment.DoesNotExist:
            return Response({
                'code': 404,
                'message': '支付记录不存在',
                'data': None
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({
                'code': 500,
                'message': f'审核支付失败: {str(e)}',
                'data': None
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated, IsAdminUser])
def admin_payment_statistics(request):
    """管理员支付统计"""
    try:
        # 获取统计参数
        days = int(request.GET.get('days', 30))
        end_date = timezone.now()
        start_date = end_date - timezone.timedelta(days=days)
        
        # 基础统计
        total_payments = Payment.objects.filter(
            create_time__gte=start_date,
            create_time__lte=end_date
        ).count()
        
        pending_payments = Payment.objects.filter(
            status='pending',
            create_time__gte=start_date,
            create_time__lte=end_date
        ).count()
        
        successful_payments = Payment.objects.filter(
            status='success',
            create_time__gte=start_date,
            create_time__lte=end_date
        ).count()
        
        failed_payments = Payment.objects.filter(
            status='failed',
            create_time__gte=start_date,
            create_time__lte=end_date
        ).count()
        
        # 金额统计
        total_amount = Payment.objects.filter(
            create_time__gte=start_date,
            create_time__lte=end_date
        ).aggregate(total=models.Sum('amount'))['total'] or Decimal('0.00')
        
        successful_amount = Payment.objects.filter(
            status='success',
            create_time__gte=start_date,
            create_time__lte=end_date
        ).aggregate(total=models.Sum('amount'))['total'] or Decimal('0.00')
        
        # 按支付方式统计
        method_stats = []
        for method in PaymentMethod.objects.filter(status='active'):
            method_payments = Payment.objects.filter(
                payment_method=method,
                create_time__gte=start_date,
                create_time__lte=end_date
            )
            
            method_count = method_payments.count()
            method_amount = method_payments.aggregate(total=models.Sum('amount'))['total'] or Decimal('0.00')
            
            if method_count > 0:
                method_stats.append({
                    'payment_method_id': str(method.payment_method_id),
                    'name': method.name,
                    'payment_type': method.payment_type,
                    'count': method_count,
                    'amount': float(method_amount)
                })
        
        # 按状态统计
        status_stats = {}
        for status, _ in Payment.PAYMENT_STATUS_CHOICES:
            count = Payment.objects.filter(
                status=status,
                create_time__gte=start_date,
                create_time__lte=end_date
            ).count()
            if count > 0:
                status_stats[status] = count
        
        return Response({
            'code': 200,
            'message': '获取支付统计成功',
            'data': {
                'period': {
                    'start': start_date.isoformat(),
                    'end': end_date.isoformat(),
                    'days': days
                },
                'overview': {
                    'total_payments': total_payments,
                    'pending_payments': pending_payments,
                    'successful_payments': successful_payments,
                    'failed_payments': failed_payments,
                    'total_amount': float(total_amount),
                    'successful_amount': float(successful_amount)
                },
                'method_statistics': method_stats,
                'status_statistics': status_stats
            }
        })
        
    except Exception as e:
        return Response({
            'code': 500,
            'message': f'获取支付统计失败: {str(e)}',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated, IsAdminUser])
def admin_batch_approve(request):
    """批量审核通过"""
    try:
        payment_ids = request.data.get('payment_ids', [])
        remark = request.data.get('remark', '')
        
        if not payment_ids:
            return Response({
                'code': 400,
                'message': '请选择要审核的支付记录',
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
        
        success_count = 0
        failed_count = 0
        results = []
        
        for payment_id in payment_ids:
            try:
                payment = Payment.objects.get(payment_id=payment_id)
                
                if payment.status != 'pending':
                    failed_count += 1
                    results.append({
                        'payment_id': payment_id,
                        'status': 'failed',
                        'message': f'支付状态为{payment.status}，无法审核'
                    })
                    continue
                
                # 执行审核通过
                if payment.purpose == 'deposit':
                    result = PaymentService.process_recharge_success(payment)
                elif payment.purpose == 'withdraw':
                    result = PaymentService.process_withdraw_success(payment)
                else:
                    failed_count += 1
                    results.append({
                        'payment_id': payment_id,
                        'status': 'failed',
                        'message': '不支持的支付目的'
                    })
                    continue
                
                if result['success']:
                    success_count += 1
                    results.append({
                        'payment_id': payment_id,
                        'status': 'success',
                        'message': '审核通过成功'
                    })
                else:
                    failed_count += 1
                    results.append({
                        'payment_id': payment_id,
                        'status': 'failed',
                        'message': result.get('error', '审核失败')
                    })
                    
            except Payment.DoesNotExist:
                failed_count += 1
                results.append({
                    'payment_id': payment_id,
                    'status': 'failed',
                    'message': '支付记录不存在'
                })
            except Exception as e:
                failed_count += 1
                results.append({
                    'payment_id': payment_id,
                    'status': 'failed',
                    'message': str(e)
                })
        
        return Response({
            'code': 200,
            'message': f'批量审核完成，成功{success_count}个，失败{failed_count}个',
            'data': {
                'success_count': success_count,
                'failed_count': failed_count,
                'results': results
            }
        })
        
    except Exception as e:
        return Response({
            'code': 500,
            'message': f'批量审核失败: {str(e)}',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
