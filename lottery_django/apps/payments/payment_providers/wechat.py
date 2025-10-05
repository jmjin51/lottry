"""
微信支付集成
"""
import json
import hashlib
import hmac
import base64
import time
import uuid
import xml.etree.ElementTree as ET
from decimal import Decimal
from django.conf import settings
from django.utils import timezone
from .base import BasePaymentProvider


class WechatProvider(BasePaymentProvider):
    """微信支付提供商"""
    
    def __init__(self, config):
        super().__init__(config)
        self.app_id = config.get('app_id', '')
        self.mch_id = config.get('mch_id', '')
        self.api_key = config.get('api_key', '')
        self.notify_url = config.get('notify_url', '')
        self.gateway_url = 'https://api.mch.weixin.qq.com/pay/unifiedorder'
    
    def create_payment(self, payment):
        """创建支付订单"""
        try:
            # 开发环境：跳过实际的微信支付集成，返回模拟结果
            if not self.app_id or self.app_id == 'your_wechat_app_id':
                return {
                    'success': True,
                    'payment_url': f'http://localhost:1667/payment/success/{payment.payment_id}',
                    'payment_id': str(payment.payment_id),
                    'qr_code': f'模拟微信二维码-{payment.payment_id}',
                    'expires_at': timezone.now() + timezone.timedelta(minutes=30),
                    'is_simulation': True
                }
            
            # 构建支付参数
            params = {
                'appid': self.app_id,
                'mch_id': self.mch_id,
                'nonce_str': self._generate_nonce(),
                'body': f'账户充值-{payment.amount}元',
                'out_trade_no': str(payment.payment_id),
                'total_fee': int(payment.actual_amount * 100),  # 转换为分
                'spbill_create_ip': '127.0.0.1',
                'notify_url': self.notify_url,
                'trade_type': 'NATIVE',  # 扫码支付
            }
            
            # 生成签名
            params['sign'] = self._generate_sign(params)
            
            # 发送请求
            response = self._send_request(params)
            
            if response.get('return_code') == 'SUCCESS' and response.get('result_code') == 'SUCCESS':
                return {
                    'success': True,
                    'qr_code': response.get('code_url'),
                    'payment_id': str(payment.payment_id),
                    'expires_at': timezone.now() + timezone.timedelta(minutes=30)
                }
            else:
                return {
                    'success': False,
                    'error': response.get('return_msg', '创建微信支付失败')
                }
                
        except Exception as e:
            return {
                'success': False,
                'error': f'创建微信支付失败: {str(e)}'
            }
    
    def verify_callback(self, request_data):
        """验证支付回调"""
        try:
            # 验证签名
            if not self._verify_sign(request_data):
                return False, '签名验证失败'
            
            # 检查支付状态
            return_code = request_data.get('return_code')
            result_code = request_data.get('result_code')
            
            if return_code != 'SUCCESS' or result_code != 'SUCCESS':
                return False, f'支付状态异常: {return_code}'
            
            return True, {
                'payment_id': request_data.get('out_trade_no'),
                'third_party_id': request_data.get('transaction_id'),
                'amount': Decimal(request_data.get('total_fee', 0)) / 100,
                'status': 'success'
            }
            
        except Exception as e:
            return False, f'验证回调失败: {str(e)}'
    
    def query_payment(self, payment_id):
        """查询支付状态"""
        try:
            params = {
                'appid': self.app_id,
                'mch_id': self.mch_id,
                'out_trade_no': payment_id,
                'nonce_str': self._generate_nonce()
            }
            
            params['sign'] = self._generate_sign(params)
            
            # 发送查询请求
            response = self._send_request(params, 'https://api.mch.weixin.qq.com/pay/orderquery')
            
            if response.get('return_code') == 'SUCCESS':
                trade_state = response.get('trade_state')
                return {
                    'success': True,
                    'status': self._map_trade_state(trade_state),
                    'third_party_id': response.get('transaction_id'),
                    'amount': Decimal(response.get('total_fee', 0)) / 100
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
    
    def _generate_nonce(self):
        """生成随机字符串"""
        return str(uuid.uuid4()).replace('-', '')
    
    def _generate_sign(self, params):
        """生成签名"""
        # 过滤空值并排序
        filtered_params = {k: v for k, v in params.items() if v and k != 'sign'}
        sorted_params = sorted(filtered_params.items())
        
        # 构建签名字符串
        sign_string = '&'.join([f'{k}={v}' for k, v in sorted_params])
        sign_string += f'&key={self.api_key}'
        
        # MD5签名
        return hashlib.md5(sign_string.encode('utf-8')).hexdigest().upper()
    
    def _verify_sign(self, params):
        """验证签名"""
        try:
            sign = params.get('sign', '')
            params_copy = params.copy()
            params_copy.pop('sign', None)
            
            # 重新生成签名
            expected_sign = self._generate_sign(params_copy)
            return sign == expected_sign
            
        except Exception:
            return False
    
    def _send_request(self, params, url=None):
        """发送请求"""
        import requests
        
        # 构建XML数据
        xml_data = self._dict_to_xml(params)
        
        # 发送请求
        response_url = url or self.gateway_url
        response = requests.post(response_url, data=xml_data, timeout=30)
        
        # 解析XML响应
        return self._xml_to_dict(response.text)
    
    def _dict_to_xml(self, data):
        """字典转XML"""
        xml = '<xml>'
        for k, v in data.items():
            xml += f'<{k}><![CDATA[{v}]]></{k}>'
        xml += '</xml>'
        return xml.encode('utf-8')
    
    def _xml_to_dict(self, xml_string):
        """XML转字典"""
        try:
            root = ET.fromstring(xml_string)
            result = {}
            for child in root:
                result[child.tag] = child.text
            return result
        except Exception:
            return {}
    
    def _map_trade_state(self, trade_state):
        """映射交易状态"""
        status_map = {
            'NOTPAY': 'pending',
            'CLOSED': 'cancelled',
            'SUCCESS': 'success',
            'REFUND': 'refunded',
            'REVOKED': 'cancelled',
            'USERPAYING': 'processing',
            'PAYERROR': 'failed'
        }
        return status_map.get(trade_state, 'unknown')
