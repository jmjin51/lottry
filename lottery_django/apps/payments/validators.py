"""
支付验证器
"""
from django.core.exceptions import ValidationError
from django.utils import timezone
from decimal import Decimal
from .models import PaymentMethod, Payment, PaymentLimit, Transaction
import logging

logger = logging.getLogger('lottery_django.payments')


def validate_payment_amount(amount, payment_method):
    """验证支付金额"""
    if not isinstance(amount, (int, float, Decimal)):
        raise ValidationError("支付金额必须是数字类型")
    
    amount = Decimal(str(amount))
    
    if amount <= 0:
        raise ValidationError("支付金额必须大于0")
    
    if amount < payment_method.min_amount:
        raise ValidationError(f"支付金额不能少于{payment_method.min_amount}元")
    
    if amount > payment_method.max_amount:
        raise ValidationError(f"支付金额不能超过{payment_method.max_amount}元")
    
    return amount


def validate_payment_method(payment_method):
    """验证支付方式"""
    if not payment_method:
        raise ValidationError("支付方式不能为空")
    
    if not isinstance(payment_method, PaymentMethod):
        raise ValidationError("支付方式必须是PaymentMethod实例")
    
    if payment_method.status != 'active':
        raise ValidationError("支付方式未启用")
    
    return payment_method


def validate_payment_status(status):
    """验证支付状态"""
    valid_statuses = ['pending', 'processing', 'success', 'failed', 'cancelled', 'refunded', 'partial_refunded']
    
    if status not in valid_statuses:
        raise ValidationError(f"无效的支付状态: {status}")
    
    return status


def validate_transaction_type(transaction_type):
    """验证交易类型"""
    valid_types = ['deposit', 'withdraw', 'bet', 'win', 'refund', 'commission', 'bonus', 'penalty', 'other']
    
    if transaction_type not in valid_types:
        raise ValidationError(f"无效的交易类型: {transaction_type}")
    
    return transaction_type


def validate_transaction_status(status):
    """验证交易状态"""
    valid_statuses = ['pending', 'processing', 'success', 'failed', 'cancelled']
    
    if status not in valid_statuses:
        raise ValidationError(f"无效的交易状态: {status}")
    
    return status


def validate_payment_purpose(purpose):
    """验证支付目的"""
    valid_purposes = ['deposit', 'withdraw', 'bet', 'refund', 'commission', 'bonus', 'other']
    
    if purpose not in valid_purposes:
        raise ValidationError(f"无效的支付目的: {purpose}")
    
    return purpose


def validate_payment_limit(user, payment_method, amount, limit_type='daily_amount'):
    """验证支付限制"""
    from datetime import datetime, timedelta
    
    # 获取当前时间
    now = timezone.now()
    
    # 根据限制类型确定时间范围
    if limit_type == 'daily_amount':
        start_time = now.replace(hour=0, minute=0, second=0, microsecond=0)
        end_time = start_time + timedelta(days=1)
    elif limit_type == 'monthly_amount':
        start_time = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        end_time = start_time + timedelta(days=32)
        end_time = end_time.replace(day=1) - timedelta(days=1)
    else:
        start_time = now.replace(hour=0, minute=0, second=0, microsecond=0)
        end_time = start_time + timedelta(days=1)
    
    # 获取用户在该时间范围内的支付限制
    try:
        payment_limit = PaymentLimit.objects.get(
            user=user,
            payment_method=payment_method,
            limit_type=limit_type,
            period_start__lte=now,
            period_end__gte=now,
            status='active'
        )
        
        # 检查是否超出限制
        if payment_limit.current_value + amount > payment_limit.limit_value:
            raise ValidationError(f"超出{limit_type}限制: {payment_limit.limit_value}元")
        
    except PaymentLimit.DoesNotExist:
        # 如果没有设置限制，则通过验证
        pass
    
    return True


def validate_user_balance(user, amount, transaction_type='withdraw'):
    """验证用户余额"""
    if transaction_type in ['withdraw', 'bet']:
        if user.money < amount:
            raise ValidationError("用户余额不足")
    
    return True


def validate_payment_data(payment_data):
    """验证支付数据"""
    required_fields = ['user', 'payment_method', 'amount', 'purpose']
    
    for field in required_fields:
        if field not in payment_data:
            raise ValidationError(f"缺少必填字段: {field}")
    
    # 验证用户
    user = payment_data['user']
    if not user or not user.is_active:
        raise ValidationError("用户不存在或已禁用")
    
    # 验证支付方式
    payment_method = payment_data['payment_method']
    validate_payment_method(payment_method)
    
    # 验证支付金额
    amount = validate_payment_amount(payment_data['amount'], payment_method)
    
    # 验证支付目的
    purpose = validate_payment_purpose(payment_data['purpose'])
    
    # 验证支付限制
    validate_payment_limit(user, payment_method, amount)
    
    # 验证用户余额（如果是提现）
    if purpose == 'withdraw':
        validate_user_balance(user, amount, 'withdraw')
    
    return {
        'user': user,
        'payment_method': payment_method,
        'amount': amount,
        'purpose': purpose
    }


def validate_transaction_data(transaction_data):
    """验证交易数据"""
    required_fields = ['user', 'transaction_type', 'amount', 'balance_before', 'balance_after']
    
    for field in required_fields:
        if field not in transaction_data:
            raise ValidationError(f"缺少必填字段: {field}")
    
    # 验证用户
    user = transaction_data['user']
    if not user or not user.is_active:
        raise ValidationError("用户不存在或已禁用")
    
    # 验证交易类型
    transaction_type = validate_transaction_type(transaction_data['transaction_type'])
    
    # 验证交易金额
    amount = Decimal(str(transaction_data['amount']))
    if amount <= 0:
        raise ValidationError("交易金额必须大于0")
    
    # 验证余额
    balance_before = Decimal(str(transaction_data['balance_before']))
    balance_after = Decimal(str(transaction_data['balance_after']))
    
    if balance_before < 0:
        raise ValidationError("交易前余额不能为负数")
    
    if balance_after < 0:
        raise ValidationError("交易后余额不能为负数")
    
    # 验证余额变化
    balance_change = balance_after - balance_before
    if abs(balance_change) != amount:
        raise ValidationError("余额变化与交易金额不匹配")
    
    return {
        'user': user,
        'transaction_type': transaction_type,
        'amount': amount,
        'balance_before': balance_before,
        'balance_after': balance_after
    }


def validate_payment_method_config(payment_method, config_data):
    """验证支付方式配置"""
    if not payment_method:
        raise ValidationError("支付方式不能为空")
    
    if not isinstance(config_data, dict):
        raise ValidationError("配置数据必须是字典类型")
    
    # 验证必填配置项
    required_configs = ['app_id', 'app_secret', 'merchant_id']
    
    for config_key in required_configs:
        if config_key not in config_data:
            raise ValidationError(f"缺少必填配置项: {config_key}")
    
    # 验证配置值
    for key, value in config_data.items():
        if not value:
            raise ValidationError(f"配置项{key}不能为空")
    
    return config_data


def validate_refund_amount(payment, refund_amount):
    """验证退款金额"""
    if not payment:
        raise ValidationError("支付记录不能为空")
    
    if not payment.can_refund():
        raise ValidationError("该支付记录不支持退款")
    
    refund_amount = Decimal(str(refund_amount))
    
    if refund_amount <= 0:
        raise ValidationError("退款金额必须大于0")
    
    if refund_amount > payment.amount:
        raise ValidationError("退款金额不能超过支付金额")
    
    return refund_amount


def validate_payment_timeout(payment, timeout_minutes=30):
    """验证支付超时"""
    if not payment:
        raise ValidationError("支付记录不能为空")
    
    if payment.status != 'pending':
        raise ValidationError("只有待支付状态的支付才能检查超时")
    
    now = timezone.now()
    timeout_time = payment.create_time + timezone.timedelta(minutes=timeout_minutes)
    
    if now > timeout_time:
        return True  # 已超时
    
    return False  # 未超时


class PaymentValidator:
    """支付验证器类"""
    
    def __init__(self):
        self.logger = logger
    
    def validate_payment_creation(self, user, payment_method, amount, purpose):
        """验证支付创建"""
        try:
            # 验证用户
            if not user or not user.is_active:
                raise ValidationError("用户不存在或已禁用")
            
            # 验证支付方式
            validate_payment_method(payment_method)
            
            # 验证支付金额
            amount = validate_payment_amount(amount, payment_method)
            
            # 验证支付目的
            purpose = validate_payment_purpose(purpose)
            
            # 验证支付限制
            validate_payment_limit(user, payment_method, amount)
            
            # 验证用户余额（如果是提现）
            if purpose == 'withdraw':
                validate_user_balance(user, amount, 'withdraw')
            
            self.logger.info(f"支付创建验证通过: 用户{user.username}, 金额{amount}, 目的{purpose}")
            
            return True
        
        except ValidationError as e:
            self.logger.error(f"支付创建验证失败: {e}")
            raise
    
    def validate_payment_update(self, payment, new_status):
        """验证支付更新"""
        try:
            if not payment:
                raise ValidationError("支付记录不能为空")
            
            # 验证状态转换
            valid_transitions = {
                'pending': ['processing', 'success', 'failed', 'cancelled'],
                'processing': ['success', 'failed', 'cancelled'],
                'success': ['refunded', 'partial_refunded'],
                'failed': ['pending'],
                'cancelled': [],
                'refunded': [],
                'partial_refunded': ['refunded'],
            }
            
            current_status = payment.status
            if new_status not in valid_transitions.get(current_status, []):
                raise ValidationError(f"无效的状态转换: {current_status} -> {new_status}")
            
            self.logger.info(f"支付更新验证通过: 支付{payment.payment_id}, 状态{current_status} -> {new_status}")
            
            return True
        
        except ValidationError as e:
            self.logger.error(f"支付更新验证失败: {e}")
            raise
    
    def validate_transaction_creation(self, user, transaction_type, amount, balance_before, balance_after):
        """验证交易创建"""
        try:
            # 验证用户
            if not user or not user.is_active:
                raise ValidationError("用户不存在或已禁用")
            
            # 验证交易类型
            transaction_type = validate_transaction_type(transaction_type)
            
            # 验证交易金额
            amount = Decimal(str(amount))
            if amount <= 0:
                raise ValidationError("交易金额必须大于0")
            
            # 验证余额
            balance_before = Decimal(str(balance_before))
            balance_after = Decimal(str(balance_after))
            
            if balance_before < 0:
                raise ValidationError("交易前余额不能为负数")
            
            if balance_after < 0:
                raise ValidationError("交易后余额不能为负数")
            
            # 验证余额变化
            balance_change = balance_after - balance_before
            if abs(balance_change) != amount:
                raise ValidationError("余额变化与交易金额不匹配")
            
            self.logger.info(f"交易创建验证通过: 用户{user.username}, 类型{transaction_type}, 金额{amount}")
            
            return True
        
        except ValidationError as e:
            self.logger.error(f"交易创建验证失败: {e}")
            raise
    
    def validate_payment_method_availability(self, payment_method, amount):
        """验证支付方式可用性"""
        try:
            # 验证支付方式状态
            if payment_method.status != 'active':
                raise ValidationError("支付方式未启用")
            
            # 验证金额范围
            if amount < payment_method.min_amount:
                raise ValidationError(f"支付金额不能少于{payment_method.min_amount}元")
            
            if amount > payment_method.max_amount:
                raise ValidationError(f"支付金额不能超过{payment_method.max_amount}元")
            
            self.logger.info(f"支付方式可用性验证通过: {payment_method.name}, 金额{amount}")
            
            return True
        
        except ValidationError as e:
            self.logger.error(f"支付方式可用性验证失败: {e}")
            raise
    
    def validate_payment_limit_check(self, user, payment_method, amount, limit_type='daily_amount'):
        """验证支付限制检查"""
        try:
            # 获取当前时间
            now = timezone.now()
            
            # 根据限制类型确定时间范围
            if limit_type == 'daily_amount':
                start_time = now.replace(hour=0, minute=0, second=0, microsecond=0)
                end_time = start_time + timezone.timedelta(days=1)
            elif limit_type == 'monthly_amount':
                start_time = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
                end_time = start_time + timezone.timedelta(days=32)
                end_time = end_time.replace(day=1) - timezone.timedelta(days=1)
            else:
                start_time = now.replace(hour=0, minute=0, second=0, microsecond=0)
                end_time = start_time + timezone.timedelta(days=1)
            
            # 获取用户在该时间范围内的支付限制
            try:
                payment_limit = PaymentLimit.objects.get(
                    user=user,
                    payment_method=payment_method,
                    limit_type=limit_type,
                    period_start__lte=now,
                    period_end__gte=now,
                    status='active'
                )
                
                # 检查是否超出限制
                if payment_limit.current_value + amount > payment_limit.limit_value:
                    raise ValidationError(f"超出{limit_type}限制: {payment_limit.limit_value}元")
                
            except PaymentLimit.DoesNotExist:
                # 如果没有设置限制，则通过验证
                pass
            
            self.logger.info(f"支付限制检查通过: 用户{user.username}, 支付方式{payment_method.name}, 金额{amount}")
            
            return True
        
        except ValidationError as e:
            self.logger.error(f"支付限制检查失败: {e}")
            raise
