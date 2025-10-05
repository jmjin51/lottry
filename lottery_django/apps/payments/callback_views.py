"""
支付回调处理视图
"""
import json
import logging
from django.http import HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.utils.decorators import method_decorator
from django.views import View
from .payment_manager import PaymentManager
from .models import PaymentMethod

logger = logging.getLogger(__name__)


@method_decorator(csrf_exempt, name='dispatch')
class AlipayCallbackView(View):
    """支付宝回调处理"""
    
    def post(self, request):
        """处理支付宝回调"""
        try:
            # 获取回调数据
            callback_data = request.POST.dict()
            logger.info(f'支付宝回调数据: {callback_data}')
            
            # 获取支付方式
            payment_method = PaymentMethod.objects.filter(
                payment_type='alipay',
                status='active'
            ).first()
            
            if not payment_method:
                logger.error('支付宝支付方式未配置')
                return HttpResponse('FAIL')
            
            # 处理回调
            payment_manager = PaymentManager()
            success, result = payment_manager.handle_callback(
                payment_method.payment_method_id,
                callback_data
            )
            
            if success:
                logger.info(f'支付宝回调处理成功: {result}')
                return HttpResponse('SUCCESS')
            else:
                logger.error(f'支付宝回调处理失败: {result}')
                return HttpResponse('FAIL')
                
        except Exception as e:
            logger.error(f'支付宝回调处理异常: {str(e)}')
            return HttpResponse('FAIL')


@method_decorator(csrf_exempt, name='dispatch')
class WechatCallbackView(View):
    """微信支付回调处理"""
    
    def post(self, request):
        """处理微信支付回调"""
        try:
            # 获取回调数据
            callback_data = request.body.decode('utf-8')
            logger.info(f'微信支付回调数据: {callback_data}')
            
            # 解析XML数据
            import xml.etree.ElementTree as ET
            root = ET.fromstring(callback_data)
            callback_dict = {}
            for child in root:
                callback_dict[child.tag] = child.text
            
            # 获取支付方式
            payment_method = PaymentMethod.objects.filter(
                payment_type='wechat',
                status='active'
            ).first()
            
            if not payment_method:
                logger.error('微信支付方式未配置')
                return HttpResponse('FAIL')
            
            # 处理回调
            payment_manager = PaymentManager()
            success, result = payment_manager.handle_callback(
                payment_method.payment_method_id,
                callback_dict
            )
            
            if success:
                logger.info(f'微信支付回调处理成功: {result}')
                return HttpResponse('SUCCESS')
            else:
                logger.error(f'微信支付回调处理失败: {result}')
                return HttpResponse('FAIL')
                
        except Exception as e:
            logger.error(f'微信支付回调处理异常: {str(e)}')
            return HttpResponse('FAIL')


@method_decorator(csrf_exempt, name='dispatch')
class PaymentCallbackView(View):
    """通用支付回调处理"""
    
    def post(self, request, payment_type):
        """处理支付回调"""
        try:
            # 获取回调数据
            if request.content_type == 'application/json':
                callback_data = json.loads(request.body)
            else:
                callback_data = request.POST.dict()
            
            logger.info(f'{payment_type}支付回调数据: {callback_data}')
            
            # 获取支付方式
            payment_method = PaymentMethod.objects.filter(
                payment_type=payment_type,
                status='active'
            ).first()
            
            if not payment_method:
                logger.error(f'{payment_type}支付方式未配置')
                return HttpResponse('FAIL')
            
            # 处理回调
            payment_manager = PaymentManager()
            success, result = payment_manager.handle_callback(
                payment_method.payment_method_id,
                callback_data
            )
            
            if success:
                logger.info(f'{payment_type}支付回调处理成功: {result}')
                return HttpResponse('SUCCESS')
            else:
                logger.error(f'{payment_type}支付回调处理失败: {result}')
                return HttpResponse('FAIL')
                
        except Exception as e:
            logger.error(f'{payment_type}支付回调处理异常: {str(e)}')
            return HttpResponse('FAIL')


@csrf_exempt
@require_http_methods(["POST"])
def payment_notify(request, payment_type):
    """支付通知处理"""
    try:
        # 记录回调日志
        logger.info(f'收到{payment_type}支付通知')
        
        # 根据支付类型处理
        if payment_type == 'alipay':
            view = AlipayCallbackView()
            return view.post(request)
        elif payment_type == 'wechat':
            view = WechatCallbackView()
            return view.post(request)
        else:
            view = PaymentCallbackView()
            return view.post(request, payment_type)
            
    except Exception as e:
        logger.error(f'处理{payment_type}支付通知失败: {str(e)}')
        return HttpResponse('FAIL')
