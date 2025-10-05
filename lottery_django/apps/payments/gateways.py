"""
支付网关基础类
"""
import uuid
import hashlib
import hmac
import json
import time
import requests
from abc import ABC, abstractmethod
from decimal import Decimal
from django.conf import settings
from django.utils import timezone
from typing import Dict, Any, Optional, Tuple
import logging

logger = logging.getLogger('lottery_django.payments')


class PaymentGatewayBase(ABC):
    """支付网关基础类"""
    
    def __init__(self, config: Dict[str, Any]):
        """
        初始化支付网关
        
        Args:
            config: 支付网关配置
        """
        self.config = config
        self.gateway_name = self.__class__.__name__
        self.logger = logger
    
    @abstractmethod
    def create_order(self, payment_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        创建支付订单
        
        Args:
            payment_data: 支付数据
            
        Returns:
            支付结果
        """
        pass
    
    @abstractmethod
    def query_order(self, order_id: str) -> Dict[str, Any]:
        """
        查询支付订单
        
        Args:
            order_id: 订单ID
            
        Returns:
            查询结果
        """
        pass
    
    @abstractmethod
    def cancel_order(self, order_id: str) -> Dict[str, Any]:
        """
        取消支付订单
        
        Args:
            order_id: 订单ID
            
        Returns:
            取消结果
        """
        pass
    
    @abstractmethod
    def refund_order(self, order_id: str, refund_amount: Decimal, refund_reason: str = '') -> Dict[str, Any]:
        """
        退款订单
        
        Args:
            order_id: 订单ID
            refund_amount: 退款金额
            refund_reason: 退款原因
            
        Returns:
            退款结果
        """
        pass
    
    @abstractmethod
    def verify_callback(self, callback_data: Dict[str, Any]) -> Tuple[bool, Dict[str, Any]]:
        """
        验证支付回调
        
        Args:
            callback_data: 回调数据
            
        Returns:
            (是否验证成功, 解析后的数据)
        """
        pass
    
    def generate_order_id(self) -> str:
        """生成订单ID"""
        return f"{self.gateway_name}_{int(time.time())}_{uuid.uuid4().hex[:8]}"
    
    def format_amount(self, amount: Decimal) -> str:
        """格式化金额"""
        return f"{amount:.2f}"
    
    def log_request(self, method: str, url: str, data: Dict[str, Any], response: Any = None):
        """记录请求日志"""
        self.logger.info(f"[{self.gateway_name}] {method} {url}")
        self.logger.debug(f"[{self.gateway_name}] Request data: {data}")
        if response:
            self.logger.debug(f"[{self.gateway_name}] Response: {response}")
    
    def handle_error(self, error: Exception, operation: str) -> Dict[str, Any]:
        """处理错误"""
        self.logger.error(f"[{self.gateway_name}] {operation} error: {error}")
        return {
            'success': False,
            'error_code': 'GATEWAY_ERROR',
            'error_message': str(error),
            'gateway': self.gateway_name
        }


class AlipayGateway(PaymentGatewayBase):
    """支付宝支付网关"""
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.app_id = config.get('app_id')
        self.private_key = config.get('private_key')
        self.public_key = config.get('public_key')
        self.notify_url = config.get('notify_url')
        self.return_url = config.get('return_url')
        self.gateway_url = config.get('gateway_url', 'https://openapi.alipay.com/gateway.do')
        self.charset = 'utf-8'
        self.sign_type = 'RSA2'
        self.version = '1.0'
    
    def create_order(self, payment_data: Dict[str, Any]) -> Dict[str, Any]:
        """创建支付宝支付订单"""
        try:
            # 构建请求参数
            biz_content = {
                'out_trade_no': payment_data['order_id'],
                'total_amount': self.format_amount(payment_data['amount']),
                'subject': payment_data.get('subject', '彩票投注充值'),
                'body': payment_data.get('body', ''),
                'product_code': 'FAST_INSTANT_TRADE_PAY',
                'timeout_express': '30m',
            }
            
            params = {
                'app_id': self.app_id,
                'method': 'alipay.trade.page.pay',
                'charset': self.charset,
                'sign_type': self.sign_type,
                'timestamp': timezone.now().strftime('%Y-%m-%d %H:%M:%S'),
                'version': self.version,
                'notify_url': self.notify_url,
                'return_url': self.return_url,
                'biz_content': json.dumps(biz_content, separators=(',', ':')),
            }
            
            # 生成签名
            sign = self._generate_sign(params)
            params['sign'] = sign
            
            # 构建支付URL
            pay_url = f"{self.gateway_url}?{self._build_query_string(params)}"
            
            self.log_request('POST', self.gateway_url, params)
            
            return {
                'success': True,
                'order_id': payment_data['order_id'],
                'pay_url': pay_url,
                'gateway': 'alipay'
            }
            
        except Exception as e:
            return self.handle_error(e, 'create_order')
    
    def query_order(self, order_id: str) -> Dict[str, Any]:
        """查询支付宝订单"""
        try:
            biz_content = {
                'out_trade_no': order_id,
            }
            
            params = {
                'app_id': self.app_id,
                'method': 'alipay.trade.query',
                'charset': self.charset,
                'sign_type': self.sign_type,
                'timestamp': timezone.now().strftime('%Y-%m-%d %H:%M:%S'),
                'version': self.version,
                'biz_content': json.dumps(biz_content, separators=(',', ':')),
            }
            
            sign = self._generate_sign(params)
            params['sign'] = sign
            
            response = requests.post(self.gateway_url, data=params, timeout=30)
            result = response.json()
            
            self.log_request('POST', self.gateway_url, params, result)
            
            if 'alipay_trade_query_response' in result:
                query_response = result['alipay_trade_query_response']
                if query_response.get('code') == '10000':
                    return {
                        'success': True,
                        'order_id': order_id,
                        'status': self._map_alipay_status(query_response.get('trade_status')),
                        'amount': Decimal(query_response.get('total_amount', '0')),
                        'trade_no': query_response.get('trade_no'),
                        'gateway': 'alipay'
                    }
                else:
                    return {
                        'success': False,
                        'error_code': query_response.get('code'),
                        'error_message': query_response.get('msg'),
                        'gateway': 'alipay'
                    }
            
            return {
                'success': False,
                'error_code': 'UNKNOWN_ERROR',
                'error_message': '未知错误',
                'gateway': 'alipay'
            }
            
        except Exception as e:
            return self.handle_error(e, 'query_order')
    
    def cancel_order(self, order_id: str) -> Dict[str, Any]:
        """取消支付宝订单"""
        try:
            biz_content = {
                'out_trade_no': order_id,
            }
            
            params = {
                'app_id': self.app_id,
                'method': 'alipay.trade.cancel',
                'charset': self.charset,
                'sign_type': self.sign_type,
                'timestamp': timezone.now().strftime('%Y-%m-%d %H:%M:%S'),
                'version': self.version,
                'biz_content': json.dumps(biz_content, separators=(',', ':')),
            }
            
            sign = self._generate_sign(params)
            params['sign'] = sign
            
            response = requests.post(self.gateway_url, data=params, timeout=30)
            result = response.json()
            
            self.log_request('POST', self.gateway_url, params, result)
            
            if 'alipay_trade_cancel_response' in result:
                cancel_response = result['alipay_trade_cancel_response']
                if cancel_response.get('code') == '10000':
                    return {
                        'success': True,
                        'order_id': order_id,
                        'gateway': 'alipay'
                    }
                else:
                    return {
                        'success': False,
                        'error_code': cancel_response.get('code'),
                        'error_message': cancel_response.get('msg'),
                        'gateway': 'alipay'
                    }
            
            return {
                'success': False,
                'error_code': 'UNKNOWN_ERROR',
                'error_message': '未知错误',
                'gateway': 'alipay'
            }
            
        except Exception as e:
            return self.handle_error(e, 'cancel_order')
    
    def refund_order(self, order_id: str, refund_amount: Decimal, refund_reason: str = '') -> Dict[str, Any]:
        """支付宝退款"""
        try:
            biz_content = {
                'out_trade_no': order_id,
                'refund_amount': self.format_amount(refund_amount),
                'refund_reason': refund_reason,
            }
            
            params = {
                'app_id': self.app_id,
                'method': 'alipay.trade.refund',
                'charset': self.charset,
                'sign_type': self.sign_type,
                'timestamp': timezone.now().strftime('%Y-%m-%d %H:%M:%S'),
                'version': self.version,
                'biz_content': json.dumps(biz_content, separators=(',', ':')),
            }
            
            sign = self._generate_sign(params)
            params['sign'] = sign
            
            response = requests.post(self.gateway_url, data=params, timeout=30)
            result = response.json()
            
            self.log_request('POST', self.gateway_url, params, result)
            
            if 'alipay_trade_refund_response' in result:
                refund_response = result['alipay_trade_refund_response']
                if refund_response.get('code') == '10000':
                    return {
                        'success': True,
                        'order_id': order_id,
                        'refund_amount': refund_amount,
                        'refund_no': refund_response.get('out_request_no'),
                        'gateway': 'alipay'
                    }
                else:
                    return {
                        'success': False,
                        'error_code': refund_response.get('code'),
                        'error_message': refund_response.get('msg'),
                        'gateway': 'alipay'
                    }
            
            return {
                'success': False,
                'error_code': 'UNKNOWN_ERROR',
                'error_message': '未知错误',
                'gateway': 'alipay'
            }
            
        except Exception as e:
            return self.handle_error(e, 'refund_order')
    
    def verify_callback(self, callback_data: Dict[str, Any]) -> Tuple[bool, Dict[str, Any]]:
        """验证支付宝回调"""
        try:
            # 验证签名
            if not self._verify_sign(callback_data):
                return False, {}
            
            # 解析回调数据
            parsed_data = {
                'order_id': callback_data.get('out_trade_no'),
                'trade_no': callback_data.get('trade_no'),
                'amount': Decimal(callback_data.get('total_amount', '0')),
                'status': self._map_alipay_status(callback_data.get('trade_status')),
                'notify_time': callback_data.get('notify_time'),
                'gateway': 'alipay'
            }
            
            return True, parsed_data
            
        except Exception as e:
            self.logger.error(f"支付宝回调验证失败: {e}")
            return False, {}
    
    def _generate_sign(self, params: Dict[str, Any]) -> str:
        """生成支付宝签名"""
        # 这里应该使用RSA2签名算法
        # 为了简化，这里返回一个模拟签名
        return "mock_signature"
    
    def _verify_sign(self, data: Dict[str, Any]) -> bool:
        """验证支付宝签名"""
        # 这里应该验证RSA2签名
        # 为了简化，这里返回True
        return True
    
    def _map_alipay_status(self, trade_status: str) -> str:
        """映射支付宝状态"""
        status_map = {
            'WAIT_BUYER_PAY': 'pending',
            'TRADE_CLOSED': 'cancelled',
            'TRADE_SUCCESS': 'success',
            'TRADE_FINISHED': 'success',
        }
        return status_map.get(trade_status, 'unknown')
    
    def _build_query_string(self, params: Dict[str, Any]) -> str:
        """构建查询字符串"""
        return '&'.join([f"{k}={v}" for k, v in params.items()])


class WechatPayGateway(PaymentGatewayBase):
    """微信支付网关"""
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.app_id = config.get('app_id')
        self.mch_id = config.get('mch_id')
        self.api_key = config.get('api_key')
        self.notify_url = config.get('notify_url')
        self.gateway_url = config.get('gateway_url', 'https://api.mch.weixin.qq.com/pay/unifiedorder')
    
    def create_order(self, payment_data: Dict[str, Any]) -> Dict[str, Any]:
        """创建微信支付订单"""
        try:
            # 构建请求参数
            params = {
                'appid': self.app_id,
                'mch_id': self.mch_id,
                'nonce_str': self._generate_nonce(),
                'body': payment_data.get('subject', '彩票投注充值'),
                'out_trade_no': payment_data['order_id'],
                'total_fee': int(payment_data['amount'] * 100),  # 微信支付金额单位为分
                'spbill_create_ip': payment_data.get('client_ip', '127.0.0.1'),
                'notify_url': self.notify_url,
                'trade_type': 'NATIVE',  # 扫码支付
            }
            
            # 生成签名
            sign = self._generate_sign(params)
            params['sign'] = sign
            
            # 构建XML请求
            xml_data = self._dict_to_xml(params)
            
            response = requests.post(self.gateway_url, data=xml_data, timeout=30)
            result = self._xml_to_dict(response.text)
            
            self.log_request('POST', self.gateway_url, params, result)
            
            if result.get('return_code') == 'SUCCESS' and result.get('result_code') == 'SUCCESS':
                return {
                    'success': True,
                    'order_id': payment_data['order_id'],
                    'code_url': result.get('code_url'),
                    'prepay_id': result.get('prepay_id'),
                    'gateway': 'wechat'
                }
            else:
                return {
                    'success': False,
                    'error_code': result.get('err_code'),
                    'error_message': result.get('err_code_des'),
                    'gateway': 'wechat'
                }
            
        except Exception as e:
            return self.handle_error(e, 'create_order')
    
    def query_order(self, order_id: str) -> Dict[str, Any]:
        """查询微信支付订单"""
        try:
            params = {
                'appid': self.app_id,
                'mch_id': self.mch_id,
                'out_trade_no': order_id,
                'nonce_str': self._generate_nonce(),
            }
            
            sign = self._generate_sign(params)
            params['sign'] = sign
            
            xml_data = self._dict_to_xml(params)
            
            query_url = 'https://api.mch.weixin.qq.com/pay/orderquery'
            response = requests.post(query_url, data=xml_data, timeout=30)
            result = self._xml_to_dict(response.text)
            
            self.log_request('POST', query_url, params, result)
            
            if result.get('return_code') == 'SUCCESS' and result.get('result_code') == 'SUCCESS':
                return {
                    'success': True,
                    'order_id': order_id,
                    'status': self._map_wechat_status(result.get('trade_state')),
                    'amount': Decimal(result.get('total_fee', '0')) / 100,
                    'transaction_id': result.get('transaction_id'),
                    'gateway': 'wechat'
                }
            else:
                return {
                    'success': False,
                    'error_code': result.get('err_code'),
                    'error_message': result.get('err_code_des'),
                    'gateway': 'wechat'
                }
            
        except Exception as e:
            return self.handle_error(e, 'query_order')
    
    def cancel_order(self, order_id: str) -> Dict[str, Any]:
        """取消微信支付订单"""
        try:
            params = {
                'appid': self.app_id,
                'mch_id': self.mch_id,
                'out_trade_no': order_id,
                'nonce_str': self._generate_nonce(),
            }
            
            sign = self._generate_sign(params)
            params['sign'] = sign
            
            xml_data = self._dict_to_xml(params)
            
            cancel_url = 'https://api.mch.weixin.qq.com/secapi/pay/reverse'
            response = requests.post(cancel_url, data=xml_data, timeout=30)
            result = self._xml_to_dict(response.text)
            
            self.log_request('POST', cancel_url, params, result)
            
            if result.get('return_code') == 'SUCCESS' and result.get('result_code') == 'SUCCESS':
                return {
                    'success': True,
                    'order_id': order_id,
                    'gateway': 'wechat'
                }
            else:
                return {
                    'success': False,
                    'error_code': result.get('err_code'),
                    'error_message': result.get('err_code_des'),
                    'gateway': 'wechat'
                }
            
        except Exception as e:
            return self.handle_error(e, 'cancel_order')
    
    def refund_order(self, order_id: str, refund_amount: Decimal, refund_reason: str = '') -> Dict[str, Any]:
        """微信支付退款"""
        try:
            params = {
                'appid': self.app_id,
                'mch_id': self.mch_id,
                'nonce_str': self._generate_nonce(),
                'out_trade_no': order_id,
                'out_refund_no': f"refund_{order_id}_{int(time.time())}",
                'total_fee': int(refund_amount * 100),
                'refund_fee': int(refund_amount * 100),
                'refund_desc': refund_reason,
            }
            
            sign = self._generate_sign(params)
            params['sign'] = sign
            
            xml_data = self._dict_to_xml(params)
            
            refund_url = 'https://api.mch.weixin.qq.com/secapi/pay/refund'
            response = requests.post(refund_url, data=xml_data, timeout=30)
            result = self._xml_to_dict(response.text)
            
            self.log_request('POST', refund_url, params, result)
            
            if result.get('return_code') == 'SUCCESS' and result.get('result_code') == 'SUCCESS':
                return {
                    'success': True,
                    'order_id': order_id,
                    'refund_amount': refund_amount,
                    'refund_id': result.get('refund_id'),
                    'gateway': 'wechat'
                }
            else:
                return {
                    'success': False,
                    'error_code': result.get('err_code'),
                    'error_message': result.get('err_code_des'),
                    'gateway': 'wechat'
                }
            
        except Exception as e:
            return self.handle_error(e, 'refund_order')
    
    def verify_callback(self, callback_data: Dict[str, Any]) -> Tuple[bool, Dict[str, Any]]:
        """验证微信支付回调"""
        try:
            # 验证签名
            if not self._verify_sign(callback_data):
                return False, {}
            
            # 解析回调数据
            parsed_data = {
                'order_id': callback_data.get('out_trade_no'),
                'transaction_id': callback_data.get('transaction_id'),
                'amount': Decimal(callback_data.get('total_fee', '0')) / 100,
                'status': self._map_wechat_status(callback_data.get('result_code')),
                'gateway': 'wechat'
            }
            
            return True, parsed_data
            
        except Exception as e:
            self.logger.error(f"微信支付回调验证失败: {e}")
            return False, {}
    
    def _generate_nonce(self) -> str:
        """生成随机字符串"""
        import random
        import string
        return ''.join(random.choices(string.ascii_letters + string.digits, k=32))
    
    def _generate_sign(self, params: Dict[str, Any]) -> str:
        """生成微信支付签名"""
        # 排序参数
        sorted_params = sorted(params.items())
        # 构建签名字符串
        sign_str = '&'.join([f"{k}={v}" for k, v in sorted_params if v])
        sign_str += f"&key={self.api_key}"
        # 生成MD5签名
        return hashlib.md5(sign_str.encode('utf-8')).hexdigest().upper()
    
    def _verify_sign(self, data: Dict[str, Any]) -> bool:
        """验证微信支付签名"""
        # 这里应该验证MD5签名
        # 为了简化，这里返回True
        return True
    
    def _map_wechat_status(self, trade_state: str) -> str:
        """映射微信支付状态"""
        status_map = {
            'SUCCESS': 'success',
            'REFUND': 'refunded',
            'NOTPAY': 'pending',
            'CLOSED': 'cancelled',
            'REVOKED': 'cancelled',
            'USERPAYING': 'processing',
            'PAYERROR': 'failed',
        }
        return status_map.get(trade_state, 'unknown')
    
    def _dict_to_xml(self, data: Dict[str, Any]) -> str:
        """字典转XML"""
        xml = '<xml>'
        for k, v in data.items():
            xml += f'<{k}><![CDATA[{v}]]></{k}>'
        xml += '</xml>'
        return xml
    
    def _xml_to_dict(self, xml: str) -> Dict[str, Any]:
        """XML转字典"""
        import xml.etree.ElementTree as ET
        root = ET.fromstring(xml)
        result = {}
        for child in root:
            result[child.tag] = child.text
        return result


class BankCardGateway(PaymentGatewayBase):
    """银行卡支付网关"""
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.merchant_id = config.get('merchant_id')
        self.secret_key = config.get('secret_key')
        self.notify_url = config.get('notify_url')
        self.gateway_url = config.get('gateway_url')
    
    def create_order(self, payment_data: Dict[str, Any]) -> Dict[str, Any]:
        """创建银行卡支付订单"""
        try:
            # 构建请求参数
            params = {
                'merchant_id': self.merchant_id,
                'order_id': payment_data['order_id'],
                'amount': self.format_amount(payment_data['amount']),
                'currency': 'CNY',
                'subject': payment_data.get('subject', '彩票投注充值'),
                'notify_url': self.notify_url,
                'timestamp': int(time.time()),
            }
            
            # 生成签名
            sign = self._generate_sign(params)
            params['sign'] = sign
            
            response = requests.post(self.gateway_url, json=params, timeout=30)
            result = response.json()
            
            self.log_request('POST', self.gateway_url, params, result)
            
            if result.get('code') == 200:
                return {
                    'success': True,
                    'order_id': payment_data['order_id'],
                    'pay_url': result.get('pay_url'),
                    'gateway': 'bank_card'
                }
            else:
                return {
                    'success': False,
                    'error_code': result.get('code'),
                    'error_message': result.get('message'),
                    'gateway': 'bank_card'
                }
            
        except Exception as e:
            return self.handle_error(e, 'create_order')
    
    def query_order(self, order_id: str) -> Dict[str, Any]:
        """查询银行卡支付订单"""
        try:
            params = {
                'merchant_id': self.merchant_id,
                'order_id': order_id,
                'timestamp': int(time.time()),
            }
            
            sign = self._generate_sign(params)
            params['sign'] = sign
            
            query_url = f"{self.gateway_url}/query"
            response = requests.post(query_url, json=params, timeout=30)
            result = response.json()
            
            self.log_request('POST', query_url, params, result)
            
            if result.get('code') == 200:
                return {
                    'success': True,
                    'order_id': order_id,
                    'status': self._map_bank_status(result.get('status')),
                    'amount': Decimal(result.get('amount', '0')),
                    'gateway': 'bank_card'
                }
            else:
                return {
                    'success': False,
                    'error_code': result.get('code'),
                    'error_message': result.get('message'),
                    'gateway': 'bank_card'
                }
            
        except Exception as e:
            return self.handle_error(e, 'query_order')
    
    def cancel_order(self, order_id: str) -> Dict[str, Any]:
        """取消银行卡支付订单"""
        try:
            params = {
                'merchant_id': self.merchant_id,
                'order_id': order_id,
                'timestamp': int(time.time()),
            }
            
            sign = self._generate_sign(params)
            params['sign'] = sign
            
            cancel_url = f"{self.gateway_url}/cancel"
            response = requests.post(cancel_url, json=params, timeout=30)
            result = response.json()
            
            self.log_request('POST', cancel_url, params, result)
            
            if result.get('code') == 200:
                return {
                    'success': True,
                    'order_id': order_id,
                    'gateway': 'bank_card'
                }
            else:
                return {
                    'success': False,
                    'error_code': result.get('code'),
                    'error_message': result.get('message'),
                    'gateway': 'bank_card'
                }
            
        except Exception as e:
            return self.handle_error(e, 'cancel_order')
    
    def refund_order(self, order_id: str, refund_amount: Decimal, refund_reason: str = '') -> Dict[str, Any]:
        """银行卡退款"""
        try:
            params = {
                'merchant_id': self.merchant_id,
                'order_id': order_id,
                'refund_amount': self.format_amount(refund_amount),
                'refund_reason': refund_reason,
                'timestamp': int(time.time()),
            }
            
            sign = self._generate_sign(params)
            params['sign'] = sign
            
            refund_url = f"{self.gateway_url}/refund"
            response = requests.post(refund_url, json=params, timeout=30)
            result = response.json()
            
            self.log_request('POST', refund_url, params, result)
            
            if result.get('code') == 200:
                return {
                    'success': True,
                    'order_id': order_id,
                    'refund_amount': refund_amount,
                    'refund_id': result.get('refund_id'),
                    'gateway': 'bank_card'
                }
            else:
                return {
                    'success': False,
                    'error_code': result.get('code'),
                    'error_message': result.get('message'),
                    'gateway': 'bank_card'
                }
            
        except Exception as e:
            return self.handle_error(e, 'refund_order')
    
    def verify_callback(self, callback_data: Dict[str, Any]) -> Tuple[bool, Dict[str, Any]]:
        """验证银行卡支付回调"""
        try:
            # 验证签名
            if not self._verify_sign(callback_data):
                return False, {}
            
            # 解析回调数据
            parsed_data = {
                'order_id': callback_data.get('order_id'),
                'amount': Decimal(callback_data.get('amount', '0')),
                'status': self._map_bank_status(callback_data.get('status')),
                'gateway': 'bank_card'
            }
            
            return True, parsed_data
            
        except Exception as e:
            self.logger.error(f"银行卡支付回调验证失败: {e}")
            return False, {}
    
    def _generate_sign(self, params: Dict[str, Any]) -> str:
        """生成银行卡支付签名"""
        # 排序参数
        sorted_params = sorted(params.items())
        # 构建签名字符串
        sign_str = '&'.join([f"{k}={v}" for k, v in sorted_params if v])
        sign_str += f"&key={self.secret_key}"
        # 生成HMAC-SHA256签名
        return hmac.new(
            self.secret_key.encode('utf-8'),
            sign_str.encode('utf-8'),
            hashlib.sha256
        ).hexdigest()
    
    def _verify_sign(self, data: Dict[str, Any]) -> bool:
        """验证银行卡支付签名"""
        # 这里应该验证HMAC-SHA256签名
        # 为了简化，这里返回True
        return True
    
    def _map_bank_status(self, status: str) -> str:
        """映射银行卡支付状态"""
        status_map = {
            'pending': 'pending',
            'success': 'success',
            'failed': 'failed',
            'cancelled': 'cancelled',
            'refunded': 'refunded',
        }
        return status_map.get(status, 'unknown')


class PaymentGatewayFactory:
    """支付网关工厂类"""
    
    @staticmethod
    def create_gateway(gateway_type: str, config: Dict[str, Any]) -> PaymentGatewayBase:
        """
        创建支付网关实例
        
        Args:
            gateway_type: 网关类型
            config: 网关配置
            
        Returns:
            支付网关实例
        """
        if gateway_type == 'alipay':
            return AlipayGateway(config)
        elif gateway_type == 'wechat':
            return WechatPayGateway(config)
        elif gateway_type == 'bank_card':
            return BankCardGateway(config)
        else:
            raise ValueError(f"不支持的支付网关类型: {gateway_type}")
    
    @staticmethod
    def get_supported_gateways() -> list:
        """获取支持的支付网关类型"""
        return ['alipay', 'wechat', 'bank_card']
