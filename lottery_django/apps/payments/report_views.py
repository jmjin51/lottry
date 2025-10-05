"""
财务报表视图
"""
from decimal import Decimal
from django.db import models
from django.utils import timezone
from datetime import datetime, timedelta
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Payment, Transaction, PaymentMethod


class FinancialReportView(APIView):
    """财务报表"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """获取财务报表"""
        try:
            user = request.user
            report_type = request.GET.get('type', 'daily')  # daily, weekly, monthly, yearly
            start_date = request.GET.get('start_date')
            end_date = request.GET.get('end_date')
            
            # 计算时间范围
            now = timezone.now()
            if report_type == 'daily':
                start = now.replace(hour=0, minute=0, second=0, microsecond=0)
                end = now
            elif report_type == 'weekly':
                start = now - timedelta(days=7)
                end = now
            elif report_type == 'monthly':
                start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
                end = now
            elif report_type == 'yearly':
                start = now.replace(month=1, day=1, hour=0, minute=0, second=0, microsecond=0)
                end = now
            else:
                # 自定义时间范围
                if start_date and end_date:
                    start = timezone.datetime.fromisoformat(start_date.replace('Z', '+00:00'))
                    end = timezone.datetime.fromisoformat(end_date.replace('Z', '+00:00'))
                else:
                    start = now - timedelta(days=30)
                    end = now
            
            # 获取支付数据
            payments = Payment.objects.filter(
                user=user,
                create_time__gte=start,
                create_time__lte=end
            )
            
            # 获取交易数据
            transactions = Transaction.objects.filter(
                user=user,
                create_time__gte=start,
                create_time__lte=end
            )
            
            # 计算统计数据
            stats = self._calculate_statistics(payments, transactions)
            
            # 按支付方式统计
            payment_method_stats = self._calculate_payment_method_stats(payments)
            
            # 按时间统计
            time_stats = self._calculate_time_stats(payments, start, end, report_type)
            
            return Response({
                'code': 200,
                'message': '获取财务报表成功',
                'data': {
                    'period': {
                        'type': report_type,
                        'start': start.isoformat(),
                        'end': end.isoformat()
                    },
                    'statistics': stats,
                    'payment_methods': payment_method_stats,
                    'time_series': time_stats
                }
            })
            
        except Exception as e:
            return Response({
                'code': 500,
                'message': f'获取财务报表失败: {str(e)}',
                'data': None
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def _calculate_statistics(self, payments, transactions):
        """计算统计数据"""
        # 充值统计
        deposits = payments.filter(purpose='deposit', status='success')
        total_deposits = deposits.aggregate(total=models.Sum('amount'))['total'] or Decimal('0.00')
        deposit_count = deposits.count()
        
        # 提现统计
        withdraws = payments.filter(purpose='withdraw', status='success')
        total_withdraws = withdraws.aggregate(total=models.Sum('amount'))['total'] or Decimal('0.00')
        withdraw_count = withdraws.count()
        
        # 手续费统计
        total_commission = payments.aggregate(total=models.Sum('commission'))['total'] or Decimal('0.00')
        
        # 交易统计
        total_transactions = transactions.count()
        successful_transactions = transactions.filter(status='success').count()
        
        # 净收入
        net_income = total_deposits - total_withdraws
        
        return {
            'deposits': {
                'amount': float(total_deposits),
                'count': deposit_count
            },
            'withdraws': {
                'amount': float(total_withdraws),
                'count': withdraw_count
            },
            'commission': {
                'amount': float(total_commission)
            },
            'transactions': {
                'total': total_transactions,
                'successful': successful_transactions,
                'success_rate': (successful_transactions / total_transactions * 100) if total_transactions > 0 else 0
            },
            'net_income': float(net_income)
        }
    
    def _calculate_payment_method_stats(self, payments):
        """计算支付方式统计"""
        stats = []
        
        for method in PaymentMethod.objects.filter(status='active'):
            method_payments = payments.filter(payment_method=method)
            
            if method_payments.exists():
                total_amount = method_payments.aggregate(total=models.Sum('amount'))['total'] or Decimal('0.00')
                total_commission = method_payments.aggregate(total=models.Sum('commission'))['total'] or Decimal('0.00')
                
                stats.append({
                    'payment_method_id': str(method.payment_method_id),
                    'name': method.name,
                    'payment_type': method.payment_type,
                    'total_amount': float(total_amount),
                    'total_commission': float(total_commission),
                    'count': method_payments.count()
                })
        
        return stats
    
    def _calculate_time_stats(self, payments, start, end, report_type):
        """计算时间序列统计"""
        time_stats = []
        
        if report_type == 'daily':
            # 按小时统计
            for hour in range(24):
                hour_start = start.replace(hour=hour)
                hour_end = hour_start + timedelta(hours=1)
                
                hour_payments = payments.filter(
                    create_time__gte=hour_start,
                    create_time__lt=hour_end
                )
                
                total_amount = hour_payments.aggregate(total=models.Sum('amount'))['total'] or Decimal('0.00')
                
                time_stats.append({
                    'time': hour_start.strftime('%H:00'),
                    'amount': float(total_amount),
                    'count': hour_payments.count()
                })
        
        elif report_type in ['weekly', 'monthly']:
            # 按天统计
            current = start
            while current < end:
                next_day = current + timedelta(days=1)
                
                day_payments = payments.filter(
                    create_time__gte=current,
                    create_time__lt=next_day
                )
                
                total_amount = day_payments.aggregate(total=models.Sum('amount'))['total'] or Decimal('0.00')
                
                time_stats.append({
                    'time': current.strftime('%Y-%m-%d'),
                    'amount': float(total_amount),
                    'count': day_payments.count()
                })
                
                current = next_day
        
        return time_stats


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def payment_analytics(request):
    """支付分析"""
    try:
        user = request.user
        days = int(request.GET.get('days', 30))
        
        # 计算时间范围
        end_date = timezone.now()
        start_date = end_date - timedelta(days=days)
        
        # 获取支付数据
        payments = Payment.objects.filter(
            user=user,
            create_time__gte=start_date,
            create_time__lte=end_date
        )
        
        # 按状态统计
        status_stats = {}
        for status, _ in Payment.PAYMENT_STATUS_CHOICES:
            count = payments.filter(status=status).count()
            if count > 0:
                status_stats[status] = count
        
        # 按目的统计
        purpose_stats = {}
        for purpose, _ in Payment.PAYMENT_PURPOSE_CHOICES:
            count = payments.filter(purpose=purpose).count()
            if count > 0:
                purpose_stats[purpose] = count
        
        # 按支付方式统计
        method_stats = {}
        for method in PaymentMethod.objects.filter(status='active'):
            count = payments.filter(payment_method=method).count()
            if count > 0:
                method_stats[method.name] = count
        
        # 趋势分析
        trend_data = []
        for i in range(days):
            date = start_date + timedelta(days=i)
            next_date = date + timedelta(days=1)
            
            day_payments = payments.filter(
                create_time__gte=date,
                create_time__lt=next_date
            )
            
            deposits = day_payments.filter(purpose='deposit', status='success')
            withdraws = day_payments.filter(purpose='withdraw', status='success')
            
            trend_data.append({
                'date': date.strftime('%Y-%m-%d'),
                'deposits': float(deposits.aggregate(total=models.Sum('amount'))['total'] or 0),
                'withdraws': float(withdraws.aggregate(total=models.Sum('amount'))['total'] or 0),
                'count': day_payments.count()
            })
        
        return Response({
            'code': 200,
            'message': '获取支付分析成功',
            'data': {
                'period': {
                    'start': start_date.isoformat(),
                    'end': end_date.isoformat(),
                    'days': days
                },
                'status_distribution': status_stats,
                'purpose_distribution': purpose_stats,
                'method_distribution': method_stats,
                'trend_data': trend_data
            }
        })
        
    except Exception as e:
        return Response({
            'code': 500,
            'message': f'获取支付分析失败: {str(e)}',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def export_financial_report(request):
    """导出财务报表"""
    try:
        print(f"Export financial report called with type={request.GET.get('type')}, format={request.GET.get('format')}")
        user = request.user
        report_type = request.GET.get('type', 'daily')
        format_type = request.GET.get('format', 'json')  # json, csv, excel
        print(f"User: {user}, report_type: {report_type}, format_type: {format_type}")
        
        # 直接获取报表数据，不通过FinancialReportView
        from django.utils import timezone
        from datetime import timedelta
        from django.db import models
        from decimal import Decimal
        
        # 计算时间范围
        now = timezone.now()
        if report_type == 'daily':
            start = now.replace(hour=0, minute=0, second=0, microsecond=0)
            end = now
        elif report_type == 'weekly':
            start = now - timedelta(days=7)
            end = now
        elif report_type == 'monthly':
            start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            end = now
        elif report_type == 'yearly':
            start = now.replace(month=1, day=1, hour=0, minute=0, second=0, microsecond=0)
            end = now
        else:
            start = now - timedelta(days=30)
            end = now
        
        # 获取支付数据
        payments = Payment.objects.filter(
            user=user,
            create_time__gte=start,
            create_time__lte=end
        )
        
        # 获取交易数据
        transactions = Transaction.objects.filter(
            user=user,
            create_time__gte=start,
            create_time__lte=end
        )
        
        # 计算统计数据
        deposits = payments.filter(purpose='deposit', status='success')
        total_deposits = deposits.aggregate(total=models.Sum('amount'))['total'] or Decimal('0.00')
        deposit_count = deposits.count()
        
        withdraws = payments.filter(purpose='withdraw', status='success')
        total_withdraws = withdraws.aggregate(total=models.Sum('amount'))['total'] or Decimal('0.00')
        withdraw_count = withdraws.count()
        
        total_commission = payments.aggregate(total=models.Sum('commission'))['total'] or Decimal('0.00')
        
        total_transactions = transactions.count()
        successful_transactions = transactions.filter(status='success').count()
        
        net_income = total_deposits - total_withdraws
        
        data = {
            'period': {
                'type': report_type,
                'start': start.isoformat(),
                'end': end.isoformat()
            },
            'statistics': {
                'deposits': {
                    'amount': float(total_deposits),
                    'count': deposit_count
                },
                'withdraws': {
                    'amount': float(total_withdraws),
                    'count': withdraw_count
                },
                'commission': {
                    'amount': float(total_commission)
                },
                'transactions': {
                    'total': total_transactions,
                    'successful': successful_transactions,
                    'success_rate': (successful_transactions / total_transactions * 100) if total_transactions > 0 else 0
                },
                'net_income': float(net_income)
            }
        }
        
        if format_type == 'json':
            return Response({
                'code': 200,
                'message': '财务报表导出成功',
                'data': data
            })
        
        elif format_type == 'csv':
            # 生成CSV数据
            import csv
            import io
            
            output = io.StringIO()
            writer = csv.writer(output)
            
            # 写入标题
            writer.writerow(['财务报表'])
            writer.writerow(['统计期间', f"{data['period']['start']} 至 {data['period']['end']}"])
            writer.writerow([])
            
            # 写入统计数据
            stats = data['statistics']
            writer.writerow(['项目', '金额', '次数'])
            writer.writerow(['充值总额', stats['deposits']['amount'], stats['deposits']['count']])
            writer.writerow(['提现总额', stats['withdraws']['amount'], stats['withdraws']['count']])
            writer.writerow(['手续费总额', stats['commission']['amount'], ''])
            writer.writerow(['净收入', stats['net_income'], ''])
            
            csv_data = output.getvalue()
            output.close()
            
            from django.http import HttpResponse
            response = HttpResponse(csv_data, content_type='text/csv')
            response['Content-Disposition'] = f'attachment; filename="financial_report_{report_type}.csv"'
            return response
        
        else:
            return Response({
                'code': 400,
                'message': '不支持的导出格式',
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
        
    except Exception as e:
        print(f"Exception in export_financial_report: {str(e)}")
        import traceback
        traceback.print_exc()
        return Response({
            'code': 500,
            'message': f'导出财务报表失败: {str(e)}',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
