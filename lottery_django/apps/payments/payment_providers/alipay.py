"""
支付宝支付集成
"""
import json
import hashlib
import hmac
import base64
import time
import uuid
from decimal import Decimal
from django.conf import settings
from django.utils import timezone
from .base import BasePaymentProvider


class AlipayProvider(BasePaymentProvider):
    """支付宝支付提供商"""
    
    def __init__(self, config):
        super().__init__(config)
        self.app_id = config.get('app_id', '')
        self.private_key = config.get('private_key', '')
        self.public_key = config.get('public_key', '')
        self.gateway_url = config.get('gateway_url', 'https://openapi.alipay.com/gateway.do')
        self.notify_url = config.get('notify_url', '')
        self.return_url = config.get('return_url', '')
    
    def create_payment(self, payment):
        """创建支付订单"""
        try:
            # 开发环境：跳过实际的支付宝集成，返回模拟结果
            if not self.app_id or self.app_id == 'your_alipay_app_id':
                return {
                    'success': True,
                    'payment_url': f'http://localhost:1667/payment/success/{payment.payment_id}',
                    'payment_id': str(payment.payment_id),
                    'qr_code': f'模拟二维码-{payment.payment_id}',
                    'expires_at': timezone.now() + timezone.timedelta(minutes=30),
                    'is_simulation': True
                }
            
            # 构建支付参数
            biz_content = {
                'out_trade_no': str(payment.payment_id),
                'total_amount': str(payment.actual_amount),
                'subject': f'账户充值-{payment.amount}元',
                'body': payment.remark or '用户账户充值',
                'product_code': 'FAST_INSTANT_TRADE_PAY',
                'timeout_express': '30m',
            }
            
            # 构建请求参数
            params = {
                'app_id': self.app_id,
                'method': 'alipay.trade.page.pay',
                'charset': 'utf-8',
                'sign_type': 'RSA2',
                'timestamp': timezone.now().strftime('%Y-%m-%d %H:%M:%S'),
                'version': '1.0',
                'notify_url': self.notify_url,
                'return_url': self.return_url,
                'biz_content': json.dumps(biz_content, separators=(',', ':'))
            }
            
            # 生成签名
            sign = self._generate_sign(params)
            params['sign'] = sign
            
            # 构建支付URL
            payment_url = self._build_payment_url(params)
            
            return {
                'success': True,
                'payment_url': payment_url,
                'payment_id': str(payment.payment_id),
                'qr_code': self._generate_qr_code(payment_url),
                'expires_at': timezone.now() + timezone.timedelta(minutes=30)
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': f'创建支付宝支付失败: {str(e)}'
            }
    
    def verify_callback(self, request_data):
        """验证支付回调"""
        try:
            # 验证签名
            if not self._verify_sign(request_data):
                return False, '签名验证失败'
            
            # 检查支付状态
            trade_status = request_data.get('trade_status')
            if trade_status not in ['TRADE_SUCCESS', 'TRADE_FINISHED']:
                return False, f'支付状态异常: {trade_status}'
            
            return True, {
                'payment_id': request_data.get('out_trade_no'),
                'third_party_id': request_data.get('trade_no'),
                'amount': request_data.get('total_amount'),
                'status': 'success' if trade_status == 'TRADE_SUCCESS' else 'finished'
            }
            
        except Exception as e:
            return False, f'验证回调失败: {str(e)}'
    
    def query_payment(self, payment_id):
        """查询支付状态"""
        try:
            biz_content = {
                'out_trade_no': payment_id
            }
            
            params = {
                'app_id': self.app_id,
                'method': 'alipay.trade.query',
                'charset': 'utf-8',
                'sign_type': 'RSA2',
                'timestamp': timezone.now().strftime('%Y-%m-%d %H:%M:%S'),
                'version': '1.0',
                'biz_content': json.dumps(biz_content, separators=(',', ':'))
            }
            
            sign = self._generate_sign(params)
            params['sign'] = sign
            
            # 发送查询请求
            response = self._send_request(params)
            
            if response.get('alipay_trade_query_response', {}).get('code') == '10000':
                trade_status = response['alipay_trade_query_response']['trade_status']
                return {
                    'success': True,
                    'status': self._map_trade_status(trade_status),
                    'third_party_id': response['alipay_trade_query_response'].get('trade_no'),
                    'amount': response['alipay_trade_query_response'].get('total_amount')
                }
            else:
                return {
                    'success': False,
                    'error': '查询支付状态失败'
                }
                
        except Exception as e:
            return {
                'success': False,
                'error': f'查询支付状态失败: {str(e)}'
            }
    
    def _generate_sign(self, params):
        """生成签名"""
        # 过滤空值并排序
        filtered_params = {k: v for k, v in params.items() if v}
        sorted_params = sorted(filtered_params.items())
        
        # 构建签名字符串
        sign_string = '&'.join([f'{k}={v}' for k, v in sorted_params])
        
        # 使用私钥签名
        import rsa
        private_key = rsa.PrivateKey.load_pkcs1(self.private_key.encode())
        signature = rsa.sign(sign_string.encode('utf-8'), private_key, 'SHA-256')
        
        return base64.b64encode(signature).decode('utf-8')
    
    def _verify_sign(self, params):
        """验证签名"""
        try:
            sign = params.pop('sign', '')
            sign_type = params.pop('sign_type', '')
            
            if sign_type != 'RSA2':
                return False
            
            # 构建验证字符串
            filtered_params = {k: v for k, v in params.items() if v}
            sorted_params = sorted(filtered_params.items())
            sign_string = '&'.join([f'{k}={v}' for k, v in sorted_params])
            
            # 验证签名
            import rsa
            public_key = rsa.PublicKey.load_pkcs1(self.public_key.encode())
            signature = base64.b64decode(sign.encode('utf-8'))
            
            return rsa.verify(sign_string.encode('utf-8'), signature, public_key)
            
        except Exception:
            return False
    
    def _build_payment_url(self, params):
        """构建支付URL"""
        query_string = '&'.join([f'{k}={v}' for k, v in params.items()])
        return f'{self.gateway_url}?{query_string}'
    
    def _generate_qr_code(self, payment_url):
        """生成二维码"""
        try:
            import qrcode
            from io import BytesIO
            import base64
            
            qr = qrcode.QRCode(version=1, box_size=10, border=5)
            qr.add_data(payment_url)
            qr.make(fit=True)
            
            img = qr.make_image(fill_color="black", back_color="white")
            buffer = BytesIO()
            img.save(buffer, format='PNG')
            img_str = base64.b64encode(buffer.getvalue()).decode()
            
            return f'data:image/png;base64,{img_str}'
            
        except ImportError:
            return None
    
    def _send_request(self, params):
        """发送请求"""
        import requests
        
        response = requests.post(self.gateway_url, data=params, timeout=30)
        return response.json()
    
    def _map_trade_status(self, trade_status):
        """映射交易状态"""
        status_map = {
            'WAIT_BUYER_PAY': 'pending',
            'TRADE_CLOSED': 'cancelled',
            'TRADE_SUCCESS': 'success',
            'TRADE_FINISHED': 'success'
        }
        return status_map.get(trade_status, 'unknown')
