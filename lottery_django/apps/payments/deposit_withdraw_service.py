"""
提现和充值服务
"""
import uuid
from decimal import Decimal
from django.utils import timezone
from django.db import transaction
from typing import Dict, Any, Optional
import logging

from .models import PaymentMethod, Payment
from .balance import UserBalance, BalanceTransaction, BalanceFreeze
from .transactions import MoneyFlow, DepositRecord, WithdrawRecord, MoneyFlowManager
from .balance_service import BalanceService
from .validators import PaymentValidator

logger = logging.getLogger('lottery_django.payments')


class DepositService:
    """充值服务"""
    
    def __init__(self):
        self.balance_service = BalanceService()
        self.flow_manager = MoneyFlowManager()
        self.logger = logger
    
    def create_deposit(self, user, amount: Decimal, payment_method_id: str, 
                      deposit_type: str = 'online', remark: str = '') -> Dict[str, Any]:
        """
        创建充值记录
        
        Args:
            user: 用户对象
            amount: 充值金额
            payment_method_id: 支付方式ID
            deposit_type: 充值类型
            remark: 备注
            
        Returns:
            充值结果
        """
        try:
            if amount <= 0:
                return {
                    'success': False,
                    'error_code': 'INVALID_AMOUNT',
                    'error_message': '充值金额必须大于0'
                }
            
            # 获取支付方式
            try:
                payment_method = PaymentMethod.objects.get(
                    payment_method_id=payment_method_id,
                    status='active'
                )
            except PaymentMethod.DoesNotExist:
                return {
                    'success': False,
                    'error_code': 'PAYMENT_METHOD_NOT_FOUND',
                    'error_message': '支付方式不存在或未启用'
                }
            
            # 验证充值金额
            if amount < payment_method.min_amount:
                return {
                    'success': False,
                    'error_code': 'AMOUNT_TOO_SMALL',
                    'error_message': f'充值金额不能少于{payment_method.min_amount}元'
                }
            
            if amount > payment_method.max_amount:
                return {
                    'success': False,
                    'error_code': 'AMOUNT_TOO_LARGE',
                    'error_message': f'充值金额不能超过{payment_method.max_amount}元'
                }
            
            # 计算手续费和实际到账金额
            commission = amount * payment_method.commission_rate + payment_method.fixed_commission
            actual_amount = amount - commission
            
            # 创建充值记录
            deposit_record = DepositRecord.objects.create(
                user=user,
                deposit_type=deposit_type,
                amount=amount,
                actual_amount=actual_amount,
                commission=commission,
                status='pending',
                payment_method=payment_method.name,
                remark=remark
            )
            
            self.logger.info(f"充值记录创建成功: {user.username}, 金额: {amount}, 充值ID: {deposit_record.deposit_id}")
            
            return {
                'success': True,
                'data': {
                    'deposit_id': str(deposit_record.deposit_id),
                    'amount': float(amount),
                    'actual_amount': float(actual_amount),
                    'commission': float(commission),
                    'payment_method': payment_method.name,
                    'status': deposit_record.status
                }
            }
            
        except Exception as e:
            self.logger.error(f"创建充值记录失败: {e}")
            return {
                'success': False,
                'error_code': 'SYSTEM_ERROR',
                'error_message': '系统错误，请稍后重试'
            }
    
    def confirm_deposit(self, deposit_id: str, payment_id: str = '', 
                       third_party_id: str = '') -> Dict[str, Any]:
        """
        确认充值
        
        Args:
            deposit_id: 充值ID
            payment_id: 支付ID
            third_party_id: 第三方ID
            
        Returns:
            确认结果
        """
        try:
            # 获取充值记录
            try:
                deposit_record = DepositRecord.objects.get(deposit_id=deposit_id)
            except DepositRecord.DoesNotExist:
                return {
                    'success': False,
                    'error_code': 'DEPOSIT_NOT_FOUND',
                    'error_message': '充值记录不存在'
                }
            
            # 检查充值状态
            if deposit_record.status != 'pending':
                return {
                    'success': False,
                    'error_code': 'INVALID_STATUS',
                    'error_message': '充值状态无效'
                }
            
            with transaction.atomic():
                # 更新充值记录
                deposit_record.status = 'success'
                deposit_record.success_time = timezone.now()
                deposit_record.payment_id = payment_id
                deposit_record.third_party_id = third_party_id
                deposit_record.save(update_fields=['status', 'success_time', 'payment_id', 'third_party_id'])
                
                # 增加用户余额
                result = self.balance_service.add_balance(
                    user=deposit_record.user,
                    amount=deposit_record.actual_amount,
                    balance_type='available',
                    flow_type='deposit',
                    related_id=str(deposit_record.deposit_id),
                    related_type='deposit',
                    remark=f'充值成功: {deposit_record.remark}'
                )
                
                if not result['success']:
                    # 回滚充值记录状态
                    deposit_record.status = 'failed'
                    deposit_record.failure_reason = result['error_message']
                    deposit_record.failure_time = timezone.now()
                    deposit_record.save(update_fields=['status', 'failure_reason', 'failure_time'])
                    
                    return result
                
                self.logger.info(f"充值确认成功: {deposit_record.user.username}, 金额: {deposit_record.actual_amount}")
                
                return {
                    'success': True,
                    'data': {
                        'deposit_id': str(deposit_record.deposit_id),
                        'amount': float(deposit_record.amount),
                        'actual_amount': float(deposit_record.actual_amount),
                        'commission': float(deposit_record.commission),
                        'status': deposit_record.status
                    }
                }
                
        except Exception as e:
            self.logger.error(f"确认充值失败: {e}")
            return {
                'success': False,
                'error_code': 'SYSTEM_ERROR',
                'error_message': '系统错误，请稍后重试'
            }
    
    def cancel_deposit(self, deposit_id: str, reason: str = '') -> Dict[str, Any]:
        """
        取消充值
        
        Args:
            deposit_id: 充值ID
            reason: 取消原因
            
        Returns:
            取消结果
        """
        try:
            # 获取充值记录
            try:
                deposit_record = DepositRecord.objects.get(deposit_id=deposit_id)
            except DepositRecord.DoesNotExist:
                return {
                    'success': False,
                    'error_code': 'DEPOSIT_NOT_FOUND',
                    'error_message': '充值记录不存在'
                }
            
            # 检查充值状态
            if not deposit_record.can_cancel():
                return {
                    'success': False,
                    'error_code': 'CANNOT_CANCEL',
                    'error_message': '该充值记录无法取消'
                }
            
            # 更新充值记录
            deposit_record.status = 'cancelled'
            deposit_record.failure_reason = reason
            deposit_record.failure_time = timezone.now()
            deposit_record.save(update_fields=['status', 'failure_reason', 'failure_time'])
            
            self.logger.info(f"充值取消成功: {deposit_record.user.username}, 原因: {reason}")
            
            return {
                'success': True,
                'data': {
                    'deposit_id': str(deposit_record.deposit_id),
                    'status': deposit_record.status
                }
            }
            
        except Exception as e:
            self.logger.error(f"取消充值失败: {e}")
            return {
                'success': False,
                'error_code': 'SYSTEM_ERROR',
                'error_message': '系统错误，请稍后重试'
            }


class WithdrawService:
    """提现服务"""
    
    def __init__(self):
        self.balance_service = BalanceService()
        self.flow_manager = MoneyFlowManager()
        self.logger = logger
    
    def create_withdraw(self, user, amount: Decimal, withdraw_type: str, 
                       account_name: str, account_number: str, 
                       bank_name: str = '', bank_branch: str = '', 
                       remark: str = '') -> Dict[str, Any]:
        """
        创建提现记录
        
        Args:
            user: 用户对象
            amount: 提现金额
            withdraw_type: 提现类型
            account_name: 收款人姓名
            account_number: 收款账号
            bank_name: 银行名称
            bank_branch: 开户支行
            remark: 备注
            
        Returns:
            提现结果
        """
        try:
            if amount <= 0:
                return {
                    'success': False,
                    'error_code': 'INVALID_AMOUNT',
                    'error_message': '提现金额必须大于0'
                }
            
            # 获取用户余额
            user_balance, created = UserBalance.objects.get_or_create(user=user)
            
            # 检查可用余额是否足够
            if user_balance.available_balance < amount:
                return {
                    'success': False,
                    'error_code': 'INSUFFICIENT_BALANCE',
                    'error_message': '可用余额不足'
                }
            
            # 计算手续费和实际到账金额
            # 这里可以根据提现类型设置不同的手续费率
            commission_rate = Decimal('0.01')  # 1%手续费
            commission = amount * commission_rate
            actual_amount = amount - commission
            
            with transaction.atomic():
                # 冻结提现金额
                freeze_result = self.balance_service.freeze_balance(
                    user=user,
                    amount=amount,
                    freeze_type='withdraw',
                    reason=f'提现冻结: {remark}'
                )
                
                if not freeze_result['success']:
                    return freeze_result
                
                # 创建提现记录
                withdraw_record = WithdrawRecord.objects.create(
                    user=user,
                    withdraw_type=withdraw_type,
                    amount=amount,
                    actual_amount=actual_amount,
                    commission=commission,
                    status='pending',
                    account_name=account_name,
                    account_number=account_number,
                    bank_name=bank_name,
                    bank_branch=bank_branch,
                    remark=remark
                )
                
                self.logger.info(f"提现记录创建成功: {user.username}, 金额: {amount}, 提现ID: {withdraw_record.withdraw_id}")
                
                return {
                    'success': True,
                    'data': {
                        'withdraw_id': str(withdraw_record.withdraw_id),
                        'amount': float(amount),
                        'actual_amount': float(actual_amount),
                        'commission': float(commission),
                        'status': withdraw_record.status,
                        'freeze_id': freeze_result['data']['freeze_id']
                    }
                }
                
        except Exception as e:
            self.logger.error(f"创建提现记录失败: {e}")
            return {
                'success': False,
                'error_code': 'SYSTEM_ERROR',
                'error_message': '系统错误，请稍后重试'
            }
    
    def approve_withdraw(self, withdraw_id: str, auditor, comment: str = '') -> Dict[str, Any]:
        """
        审核通过提现
        
        Args:
            withdraw_id: 提现ID
            auditor: 审核人员
            comment: 审核意见
            
        Returns:
            审核结果
        """
        try:
            # 获取提现记录
            try:
                withdraw_record = WithdrawRecord.objects.get(withdraw_id=withdraw_id)
            except WithdrawRecord.DoesNotExist:
                return {
                    'success': False,
                    'error_code': 'WITHDRAW_NOT_FOUND',
                    'error_message': '提现记录不存在'
                }
            
            # 检查提现状态
            if not withdraw_record.can_approve():
                return {
                    'success': False,
                    'error_code': 'CANNOT_APPROVE',
                    'error_message': '该提现记录无法审核通过'
                }
            
            with transaction.atomic():
                # 审核通过
                if not withdraw_record.approve(auditor, comment):
                    return {
                        'success': False,
                        'error_code': 'APPROVE_FAILED',
                        'error_message': '审核通过失败'
                    }
                
                # 更新提现状态为处理中
                withdraw_record.status = 'processing'
                withdraw_record.save(update_fields=['status'])
                
                self.logger.info(f"提现审核通过: {withdraw_record.user.username}, 金额: {withdraw_record.amount}")
                
                return {
                    'success': True,
                    'data': {
                        'withdraw_id': str(withdraw_record.withdraw_id),
                        'status': withdraw_record.status,
                        'auditor': auditor.username,
                        'audit_time': withdraw_record.audit_time.isoformat()
                    }
                }
                
        except Exception as e:
            self.logger.error(f"审核通过提现失败: {e}")
            return {
                'success': False,
                'error_code': 'SYSTEM_ERROR',
                'error_message': '系统错误，请稍后重试'
            }
    
    def reject_withdraw(self, withdraw_id: str, auditor, comment: str = '') -> Dict[str, Any]:
        """
        审核拒绝提现
        
        Args:
            withdraw_id: 提现ID
            auditor: 审核人员
            comment: 审核意见
            
        Returns:
            审核结果
        """
        try:
            # 获取提现记录
            try:
                withdraw_record = WithdrawRecord.objects.get(withdraw_id=withdraw_id)
            except WithdrawRecord.DoesNotExist:
                return {
                    'success': False,
                    'error_code': 'WITHDRAW_NOT_FOUND',
                    'error_message': '提现记录不存在'
                }
            
            # 检查提现状态
            if not withdraw_record.can_reject():
                return {
                    'success': False,
                    'error_code': 'CANNOT_REJECT',
                    'error_message': '该提现记录无法审核拒绝'
                }
            
            with transaction.atomic():
                # 审核拒绝
                if not withdraw_record.reject(auditor, comment):
                    return {
                        'success': False,
                        'error_code': 'REJECT_FAILED',
                        'error_message': '审核拒绝失败'
                    }
                
                # 解冻余额
                unfreeze_result = self.balance_service.unfreeze_balance(
                    user=withdraw_record.user,
                    amount=withdraw_record.amount,
                    remark=f'提现拒绝解冻: {comment}'
                )
                
                if not unfreeze_result['success']:
                    self.logger.error(f"提现拒绝后解冻余额失败: {unfreeze_result['error_message']}")
                
                self.logger.info(f"提现审核拒绝: {withdraw_record.user.username}, 金额: {withdraw_record.amount}")
                
                return {
                    'success': True,
                    'data': {
                        'withdraw_id': str(withdraw_record.withdraw_id),
                        'status': withdraw_record.status,
                        'auditor': auditor.username,
                        'audit_time': withdraw_record.audit_time.isoformat()
                    }
                }
                
        except Exception as e:
            self.logger.error(f"审核拒绝提现失败: {e}")
            return {
                'success': False,
                'error_code': 'SYSTEM_ERROR',
                'error_message': '系统错误，请稍后重试'
            }
    
    def confirm_withdraw(self, withdraw_id: str, third_party_id: str = '') -> Dict[str, Any]:
        """
        确认提现成功
        
        Args:
            withdraw_id: 提现ID
            third_party_id: 第三方ID
            
        Returns:
            确认结果
        """
        try:
            # 获取提现记录
            try:
                withdraw_record = WithdrawRecord.objects.get(withdraw_id=withdraw_id)
            except WithdrawRecord.DoesNotExist:
                return {
                    'success': False,
                    'error_code': 'WITHDRAW_NOT_FOUND',
                    'error_message': '提现记录不存在'
                }
            
            # 检查提现状态
            if withdraw_record.status != 'processing':
                return {
                    'success': False,
                    'error_code': 'INVALID_STATUS',
                    'error_message': '提现状态无效'
                }
            
            with transaction.atomic():
                # 更新提现记录
                withdraw_record.status = 'success'
                withdraw_record.success_time = timezone.now()
                withdraw_record.third_party_id = third_party_id
                withdraw_record.save(update_fields=['status', 'success_time', 'third_party_id'])
                
                # 减少用户余额（从冻结余额中扣除）
                result = self.balance_service.subtract_balance(
                    user=withdraw_record.user,
                    amount=withdraw_record.amount,
                    balance_type='frozen',
                    flow_type='withdraw',
                    related_id=str(withdraw_record.withdraw_id),
                    related_type='withdraw',
                    remark=f'提现成功: {withdraw_record.remark}'
                )
                
                if not result['success']:
                    # 回滚提现记录状态
                    withdraw_record.status = 'failed'
                    withdraw_record.failure_reason = result['error_message']
                    withdraw_record.failure_time = timezone.now()
                    withdraw_record.save(update_fields=['status', 'failure_reason', 'failure_time'])
                    
                    return result
                
                self.logger.info(f"提现确认成功: {withdraw_record.user.username}, 金额: {withdraw_record.amount}")
                
                return {
                    'success': True,
                    'data': {
                        'withdraw_id': str(withdraw_record.withdraw_id),
                        'amount': float(withdraw_record.amount),
                        'actual_amount': float(withdraw_record.actual_amount),
                        'commission': float(withdraw_record.commission),
                        'status': withdraw_record.status
                    }
                }
                
        except Exception as e:
            self.logger.error(f"确认提现失败: {e}")
            return {
                'success': False,
                'error_code': 'SYSTEM_ERROR',
                'error_message': '系统错误，请稍后重试'
            }
    
    def cancel_withdraw(self, withdraw_id: str, reason: str = '') -> Dict[str, Any]:
        """
        取消提现
        
        Args:
            withdraw_id: 提现ID
            reason: 取消原因
            
        Returns:
            取消结果
        """
        try:
            # 获取提现记录
            try:
                withdraw_record = WithdrawRecord.objects.get(withdraw_id=withdraw_id)
            except WithdrawRecord.DoesNotExist:
                return {
                    'success': False,
                    'error_code': 'WITHDRAW_NOT_FOUND',
                    'error_message': '提现记录不存在'
                }
            
            # 检查提现状态
            if not withdraw_record.can_cancel():
                return {
                    'success': False,
                    'error_code': 'CANNOT_CANCEL',
                    'error_message': '该提现记录无法取消'
                }
            
            with transaction.atomic():
                # 更新提现记录
                withdraw_record.status = 'cancelled'
                withdraw_record.failure_reason = reason
                withdraw_record.failure_time = timezone.now()
                withdraw_record.save(update_fields=['status', 'failure_reason', 'failure_time'])
                
                # 解冻余额
                unfreeze_result = self.balance_service.unfreeze_balance(
                    user=withdraw_record.user,
                    amount=withdraw_record.amount,
                    remark=f'提现取消解冻: {reason}'
                )
                
                if not unfreeze_result['success']:
                    self.logger.error(f"提现取消后解冻余额失败: {unfreeze_result['error_message']}")
                
                self.logger.info(f"提现取消成功: {withdraw_record.user.username}, 原因: {reason}")
                
                return {
                    'success': True,
                    'data': {
                        'withdraw_id': str(withdraw_record.withdraw_id),
                        'status': withdraw_record.status
                    }
                }
                
        except Exception as e:
            self.logger.error(f"取消提现失败: {e}")
            return {
                'success': False,
                'error_code': 'SYSTEM_ERROR',
                'error_message': '系统错误，请稍后重试'
            }
