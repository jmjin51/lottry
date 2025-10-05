"""
支付安全视图
"""
from decimal import Decimal
from django.db import models
from django.utils import timezone
from django.core.cache import cache
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from django.core.exceptions import ValidationError

from .models import Payment, PaymentMethod, PaymentRecord
from .security import PaymentSecurityManager


class PaymentSecurityView(APIView):
    """支付安全检查"""
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        """执行支付安全检查"""
        try:
            user = request.user
            payment_method_id = request.data.get('payment_method_id')
            amount = Decimal(request.data.get('amount', 0))
            ip_address = request.META.get('REMOTE_ADDR')
            user_agent = request.META.get('HTTP_USER_AGENT', '')
            
            # 创建安全检查器
            security_manager = PaymentSecurityManager()
            
            # 执行安全检查
            security_result = security_manager.check_payment_security(
                user=user,
                payment_method_id=payment_method_id,
                amount=amount,
                ip_address=ip_address,
                user_agent=user_agent
            )
            
            if security_result['is_safe']:
                return Response({
                    'code': 200,
                    'message': '支付安全检查通过',
                    'data': {
                        'is_safe': True,
                        'risk_level': security_result['risk_level'],
                        'warnings': security_result.get('warnings', [])
                    }
                })
            else:
                return Response({
                    'code': 400,
                    'message': '支付安全检查未通过',
                    'data': {
                        'is_safe': False,
                        'risk_level': security_result['risk_level'],
                        'reasons': security_result.get('reasons', []),
                        'suggestions': security_result.get('suggestions', [])
                    }
                }, status=status.HTTP_400_BAD_REQUEST)
            
        except Exception as e:
            return Response({
                'code': 500,
                'message': f'支付安全检查失败: {str(e)}',
                'data': None
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def payment_risk_assessment(request):
    """支付风险评估"""
    try:
        user = request.user
        payment_method_id = request.GET.get('payment_method_id')
        amount = Decimal(request.GET.get('amount', 0))
        
        if not payment_method_id or amount <= 0:
            return Response({
                'code': 400,
                'message': '参数错误',
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # 创建安全检查器
        security_manager = PaymentSecurityManager()
        
        # 执行风险评估
        risk_assessment = security_manager.assess_payment_risk(
            user=user,
            payment_method_id=payment_method_id,
            amount=amount
        )
        
        return Response({
            'code': 200,
            'message': '支付风险评估完成',
            'data': risk_assessment
        })
        
    except Exception as e:
        return Response({
            'code': 500,
            'message': f'支付风险评估失败: {str(e)}',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def report_suspicious_activity(request):
    """举报可疑活动"""
    try:
        user = request.user
        activity_type = request.data.get('activity_type')
        description = request.data.get('description')
        payment_id = request.data.get('payment_id')
        
        if not activity_type or not description:
            return Response({
                'code': 400,
                'message': '缺少必要参数',
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # 记录可疑活动
        security_manager = PaymentSecurityManager()
        report_result = security_manager.report_suspicious_activity(
            user=user,
            activity_type=activity_type,
            description=description,
            payment_id=payment_id
        )
        
        return Response({
            'code': 200,
            'message': '可疑活动举报成功',
            'data': report_result
        })
        
    except Exception as e:
        return Response({
            'code': 500,
            'message': f'举报可疑活动失败: {str(e)}',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def payment_security_settings(request):
    """获取支付安全设置"""
    try:
        user = request.user
        
        # 获取用户安全设置
        security_settings = {
            'two_factor_enabled': getattr(user, 'two_factor_enabled', False),
            'payment_notifications': getattr(user, 'payment_notifications', True),
            'risk_threshold': getattr(user, 'risk_threshold', 'medium'),
            'max_daily_amount': getattr(user, 'max_daily_amount', 50000),
            'max_single_amount': getattr(user, 'max_single_amount', 10000),
            'allowed_payment_methods': getattr(user, 'allowed_payment_methods', []),
            'blocked_ips': getattr(user, 'blocked_ips', []),
            'security_questions': getattr(user, 'security_questions', [])
        }
        
        return Response({
            'code': 200,
            'message': '获取支付安全设置成功',
            'data': security_settings
        })
        
    except Exception as e:
        return Response({
            'code': 500,
            'message': f'获取支付安全设置失败: {str(e)}',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def update_payment_security_settings(request):
    """更新支付安全设置"""
    try:
        user = request.user
        
        # 更新安全设置
        if 'two_factor_enabled' in request.data:
            user.two_factor_enabled = request.data['two_factor_enabled']
        
        if 'payment_notifications' in request.data:
            user.payment_notifications = request.data['payment_notifications']
        
        if 'risk_threshold' in request.data:
            user.risk_threshold = request.data['risk_threshold']
        
        if 'max_daily_amount' in request.data:
            user.max_daily_amount = Decimal(request.data['max_daily_amount'])
        
        if 'max_single_amount' in request.data:
            user.max_single_amount = Decimal(request.data['max_single_amount'])
        
        if 'allowed_payment_methods' in request.data:
            user.allowed_payment_methods = request.data['allowed_payment_methods']
        
        if 'blocked_ips' in request.data:
            user.blocked_ips = request.data['blocked_ips']
        
        user.save()
        
        return Response({
            'code': 200,
            'message': '支付安全设置更新成功',
            'data': None
        })
        
    except Exception as e:
        return Response({
            'code': 500,
            'message': f'更新支付安全设置失败: {str(e)}',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def payment_security_logs(request):
    """获取支付安全日志"""
    try:
        user = request.user
        page = int(request.GET.get('page', 1))
        page_size = int(request.GET.get('page_size', 20))
        
        # 获取安全日志
        security_manager = PaymentSecurityManager()
        logs = security_manager.get_security_logs(
            user=user,
            page=page,
            page_size=page_size
        )
        
        return Response({
            'code': 200,
            'message': '获取支付安全日志成功',
            'data': logs
        })
        
    except Exception as e:
        return Response({
            'code': 500,
            'message': f'获取支付安全日志失败: {str(e)}',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
