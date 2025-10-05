"""
支付管理器
"""
from decimal import Decimal
from django.conf import settings
from django.utils import timezone
from .models import Payment, PaymentMethod, PaymentConfig
from .payment_providers.alipay import AlipayProvider
from .payment_providers.wechat import WechatProvider
from .services import PaymentService, RechargeService


class PaymentManager:
    """支付管理器"""
    
    def __init__(self):
        self.providers = {}
        self._load_providers()
    
    def _load_providers(self):
        """加载支付提供商"""
        try:
            # 获取所有支付方式
            payment_methods = PaymentMethod.objects.filter(status='active')
            
            for method in payment_methods:
                # 获取配置
                configs = PaymentConfig.objects.filter(payment_method=method)
                config = {}
                for cfg in configs:
                    config[cfg.config_key] = cfg.get_value()
                
                # 添加支付方式配置
                config.update({
                    'min_amount': float(method.min_amount),
                    'max_amount': float(method.max_amount),
                    'commission_rate': float(method.commission_rate),
                    'fixed_commission': float(method.fixed_commission),
                })
                
                # 创建提供商实例
                if method.payment_type == 'alipay':
                    self.providers[method.payment_method_id] = AlipayProvider(config)
                elif method.payment_type == 'wechat':
                    self.providers[method.payment_method_id] = WechatProvider(config)
                elif method.payment_type == 'bank_card':
                    # 银行卡支付使用支付宝提供商作为默认实现
                    self.providers[method.payment_method_id] = AlipayProvider(config)
                elif method.payment_type == 'paypal':
                    # PayPal使用微信支付提供商作为默认实现
                    self.providers[method.payment_method_id] = WechatProvider(config)
                else:
                    # 其他支付方式使用支付宝提供商作为默认实现
                    self.providers[method.payment_method_id] = AlipayProvider(config)
                
        except Exception as e:
            print(f'加载支付提供商失败: {e}')
    
    def create_payment(self, user, payment_method_id, amount, purpose='deposit', remark=''):
        """创建支付订单"""
        try:
            # 创建支付记录
            payment = PaymentService.create_payment(
                user=user,
                payment_method_id=payment_method_id,
                amount=amount,
                purpose=purpose,
                remark=remark
            )
            
            # 获取支付提供商
            provider = self.providers.get(payment_method_id)
            if not provider:
                raise ValueError('支付方式不支持')
            
            # 创建支付订单
            result = provider.create_payment(payment)
            
            if result['success']:
                # 更新支付状态
                payment.status = 'processing'
                payment.save()
                
                return {
                    'success': True,
                    'payment': payment,
                    'payment_data': result
                }
            else:
                # 支付创建失败
                payment.status = 'failed'
                payment.failure_reason = result.get('error', '创建支付失败')
                payment.save()
                
                return {
                    'success': False,
                    'error': result.get('error', '创建支付失败')
                }
                
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def handle_callback(self, payment_method_id, request_data):
        """处理支付回调"""
        try:
            provider = self.providers.get(payment_method_id)
            if not provider:
                return False, '支付方式不支持'
            
            # 验证回调
            is_valid, result = provider.verify_callback(request_data)
            
            if not is_valid:
                return False, result
            
            # 获取支付记录
            payment_id = result['payment_id']
            try:
                payment = Payment.objects.get(payment_id=payment_id)
            except Payment.DoesNotExist:
                return False, '支付记录不存在'
            
            # 更新支付状态
            if result['status'] == 'success':
                payment.status = 'success'
                payment.third_party_id = result.get('third_party_id', '')
                payment.success_time = timezone.now()
                payment.save()
                
                # 处理充值成功
                if payment.purpose == 'deposit':
                    RechargeService.process_recharge_success(payment_id)
                
                return True, '支付成功'
            else:
                payment.status = 'failed'
                payment.failure_reason = '支付失败'
                payment.save()
                
                return False, '支付失败'
                
        except Exception as e:
            return False, f'处理回调失败: {str(e)}'
    
    def query_payment_status(self, payment_id):
        """查询支付状态"""
        try:
            payment = Payment.objects.get(payment_id=payment_id)
            provider = self.providers.get(payment.payment_method.payment_method_id)
            
            if not provider:
                return {
                    'success': False,
                    'error': '支付方式不支持'
                }
            
            result = provider.query_payment(payment_id)
            
            if result['success']:
                # 更新支付状态
                if result['status'] == 'success' and payment.status != 'success':
                    payment.status = 'success'
                    payment.third_party_id = result.get('third_party_id', '')
                    payment.success_time = timezone.now()
                    payment.save()
                    
                    # 处理充值成功
                    if payment.purpose == 'deposit':
                        RechargeService.process_recharge_success(payment_id)
                
                return {
                    'success': True,
                    'status': result['status'],
                    'payment': payment
                }
            else:
                return {
                    'success': False,
                    'error': result.get('error', '查询失败')
                }
                
        except Payment.DoesNotExist:
            return {
                'success': False,
                'error': '支付记录不存在'
            }
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def get_payment_methods(self):
        """获取可用的支付方式"""
        try:
            methods = PaymentMethod.objects.filter(status='active')
            return [
                {
                    'payment_method_id': str(method.payment_method_id),
                    'name': method.name,
                    'payment_type': method.payment_type,
                    'description': method.description,
                    'icon': method.icon,
                    'status': method.status,
                    'min_amount': float(method.min_amount),
                    'max_amount': float(method.max_amount),
                    'commission_rate': float(method.commission_rate),
                    'fixed_commission': float(method.fixed_commission),
                    'is_default': method.is_default,
                    'sort_order': method.sort_order
                }
                for method in methods
            ]
        except Exception as e:
            return []
    
    def calculate_commission(self, payment_method_id, amount):
        """计算手续费"""
        try:
            method = PaymentMethod.objects.get(
                payment_method_id=payment_method_id,
                status='active'
            )
            
            commission = amount * method.commission_rate + method.fixed_commission
            actual_amount = amount + commission
            
            return {
                'amount': float(amount),
                'commission': float(commission),
                'actual_amount': float(actual_amount)
            }
        except PaymentMethod.DoesNotExist:
            return None
        except Exception as e:
            return None
