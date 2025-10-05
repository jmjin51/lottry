"""
支付提供商基类
"""
from abc import ABC, abstractmethod
from decimal import Decimal


class BasePaymentProvider(ABC):
    """支付提供商基类"""
    
    def __init__(self, config):
        self.config = config
    
    @abstractmethod
    def create_payment(self, payment):
        """创建支付订单"""
        pass
    
    @abstractmethod
    def verify_callback(self, request_data):
        """验证支付回调"""
        pass
    
    @abstractmethod
    def query_payment(self, payment_id):
        """查询支付状态"""
        pass
    
    def calculate_fee(self, amount):
        """计算手续费"""
        rate = self.config.get('commission_rate', 0)
        fixed = self.config.get('fixed_commission', 0)
        return amount * Decimal(str(rate)) + Decimal(str(fixed))
    
    def validate_amount(self, amount):
        """验证金额"""
        min_amount = self.config.get('min_amount', 0.01)
        max_amount = self.config.get('max_amount', 100000)
        
        if amount < min_amount:
            raise ValueError(f'支付金额不能少于{min_amount}元')
        
        if amount > max_amount:
            raise ValueError(f'支付金额不能超过{max_amount}元')
        
        return True
