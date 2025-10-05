"""
支付相关服务
"""
from decimal import Decimal
from django.db import transaction
from django.utils import timezone
from django.core.exceptions import ValidationError

from .models import Payment, PaymentMethod, Transaction, PaymentRecord
from apps.users.models import User
from .notification_service import notification_service


class PaymentService:
    """支付服务"""
    
    @staticmethod
    def create_payment(user, payment_method_id, amount, purpose='deposit', remark=''):
        """创建支付订单"""
        try:
            payment_method = PaymentMethod.objects.get(
                payment_method_id=payment_method_id,
                status='active'
            )
            
            # 验证金额范围
            if amount < payment_method.min_amount:
                raise ValidationError(f"支付金额不能少于{payment_method.min_amount}元")
            
            if amount > payment_method.max_amount:
                raise ValidationError(f"支付金额不能超过{payment_method.max_amount}元")
            
            with transaction.atomic():
                # 先计算手续费和实际金额
                from decimal import Decimal
                amount_decimal = Decimal(str(amount))
                commission = amount_decimal * payment_method.commission_rate + payment_method.fixed_commission
                if purpose == 'deposit':
                    # 充值时，实际金额 = 支付金额 + 手续费
                    actual_amount = amount_decimal + commission
                else:
                    # 其他情况，实际金额 = 支付金额 - 手续费
                    actual_amount = amount_decimal - commission
                
                # 创建支付订单
                payment = Payment.objects.create(
                    user=user,
                    payment_method=payment_method,
                    amount=amount,
                    commission=commission,
                    actual_amount=actual_amount,
                    purpose=purpose,
                    status='pending',
                    remark=remark
                )
                
                # 创建支付记录
                PaymentRecord.objects.create(
                    payment=payment,
                    user=user,
                    record_type='create',
                    amount=amount,
                    balance=getattr(user, 'balance', Decimal('0.00')),
                    remark='创建支付订单',
                    ip_address='',
                    user_agent=''
                )
                
                return payment
                
        except PaymentMethod.DoesNotExist:
            raise ValidationError("支付方式不存在或已禁用")
        except Exception as e:
            raise ValidationError(f"创建支付订单失败: {str(e)}")
    
    @staticmethod
    def update_payment_status(payment_id, status, third_party_id='', third_party_order_id='', 
                           third_party_transaction_id='', remark='', failure_reason=''):
        """更新支付状态"""
        try:
            payment = Payment.objects.get(payment_id=payment_id)
            
            with transaction.atomic():
                old_status = payment.status
                payment.status = status
                
                # 更新相关时间
                now = timezone.now()
                if status == 'success':
                    payment.success_time = now
                    payment.payment_time = now
                elif status == 'failed':
                    payment.failure_time = now
                    payment.failure_reason = failure_reason
                elif status == 'cancelled':
                    payment.cancel_time = now
                
                # 更新第三方信息
                if third_party_id:
                    payment.third_party_id = third_party_id
                if third_party_order_id:
                    payment.third_party_order_id = third_party_order_id
                if third_party_transaction_id:
                    payment.third_party_transaction_id = third_party_transaction_id
                
                if remark:
                    payment.remark = remark
                
                payment.save()
                
                # 创建支付记录
                PaymentRecord.objects.create(
                    payment=payment,
                    user=payment.user,
                    record_type='status_change',
                    old_status=old_status,
                    new_status=status,
                    amount=payment.amount,
                    balance=getattr(payment.user, 'balance', Decimal('0.00')),
                    remark=remark or f'状态变更: {old_status} -> {status}',
                    ip_address='',
                    user_agent=''
                )
                
                # 发送支付失败通知
                if status == 'failed':
                    try:
                        notification_service.create_payment_failed_notification(
                            user=payment.user,
                            payment_id=str(payment.payment_id),
                            amount=payment.amount,
                            payment_method=payment.payment_method.name,
                            failure_reason=failure_reason or '支付失败',
                            extra_data={
                                'old_status': old_status,
                                'new_status': status,
                                'payment_method_type': payment.payment_method.payment_type
                            }
                        )
                    except Exception as e:
                        # 通知发送失败不影响支付流程
                        print(f"发送支付失败通知失败: {e}")
                
                return payment
                
        except Payment.DoesNotExist:
            raise ValidationError("支付订单不存在")
        except Exception as e:
            raise ValidationError(f"更新支付状态失败: {str(e)}")
    
    @staticmethod
    def cancel_payment(payment_id, user, reason=''):
        """取消支付"""
        try:
            payment = Payment.objects.get(payment_id=payment_id, user=user)
            
            if not payment.can_cancel():
                raise ValidationError("该支付订单无法取消")
            
            with transaction.atomic():
                payment.status = 'cancelled'
                payment.cancel_time = timezone.now()
                payment.save()
                
                # 创建支付记录
                PaymentRecord.objects.create(
                    payment=payment,
                    user=user,
                    record_type='cancel',
                    amount=payment.amount,
                    balance=getattr(user, 'balance', Decimal('0.00')),
                    remark=reason or '用户取消支付',
                    ip_address='',
                    user_agent=''
                )
                
                return payment
                
        except Payment.DoesNotExist:
            raise ValidationError("支付订单不存在")
        except Exception as e:
            raise ValidationError(f"取消支付失败: {str(e)}")


class RechargeService:
    """充值服务"""
    
    @staticmethod
    def create_recharge_order(user, payment_method_id, amount, remark=''):
        """创建充值订单"""
        return PaymentService.create_payment(
            user=user,
            payment_method_id=payment_method_id,
            amount=amount,
            purpose='deposit',
            remark=remark
        )
    
    @staticmethod
    def process_recharge_success(payment_id):
        """处理充值成功"""
        try:
            payment = Payment.objects.get(payment_id=payment_id)
            
            if payment.status != 'success':
                raise ValidationError("支付状态不是成功状态")
            
            if payment.purpose != 'deposit':
                raise ValidationError("不是充值订单")
            
            with transaction.atomic():
                # 更新用户余额
                user = payment.user
                if hasattr(user, 'balance'):
                    old_balance = user.balance
                    user.balance += payment.amount
                    user.save()
                    
                    # 创建交易记录
                    Transaction.objects.create(
                        user=user,
                        payment=payment,
                        transaction_type='deposit',
                        amount=payment.amount,
                        balance_before=old_balance,
                        balance_after=user.balance,
                        status='success',
                        related_id=str(payment.payment_id),
                        related_type='payment',
                        remark='充值成功',
                        success_time=timezone.now()
                    )
                    
                    # 创建支付记录
                    PaymentRecord.objects.create(
                        payment=payment,
                        user=user,
                        record_type='status_change',
                        amount=payment.amount,
                        balance=user.balance,
                        remark='充值成功，余额已更新',
                        ip_address='',
                        user_agent=''
                    )
                    
                    # 发送支付成功通知
                    try:
                        notification_service.create_payment_success_notification(
                            user=user,
                            payment_id=str(payment.payment_id),
                            amount=payment.amount,
                            payment_method=payment.payment_method.name,
                            extra_data={
                                'balance_before': float(old_balance),
                                'balance_after': float(user.balance),
                                'payment_method_type': payment.payment_method.payment_type
                            }
                        )
                    except Exception as e:
                        # 通知发送失败不影响支付流程
                        print(f"发送支付成功通知失败: {e}")
                    
                    return True
                else:
                    raise ValidationError("用户余额系统未配置")
                    
        except Payment.DoesNotExist:
            raise ValidationError("支付订单不存在")
        except Exception as e:
            raise ValidationError(f"处理充值成功失败: {str(e)}")
    
    @staticmethod
    def get_user_recharge_history(user, page=1, page_size=20, status_filter=''):
        """获取用户充值历史"""
        try:
            payments = Payment.objects.filter(
                user=user,
                purpose='deposit'
            ).order_by('-create_time')
            
            if status_filter:
                payments = payments.filter(status=status_filter)
            
            # 分页
            start = (page - 1) * page_size
            end = start + page_size
            payments = payments[start:end]
            
            return payments
            
        except Exception as e:
            raise ValidationError(f"获取充值历史失败: {str(e)}")
    
    @staticmethod
    def get_recharge_statistics(user):
        """获取充值统计"""
        try:
            from django.db.models import Sum, Count
            
            # 总充值金额
            total_deposits = Payment.objects.filter(
                user=user,
                purpose='deposit',
                status='success'
            ).aggregate(total=Sum('amount'))['total'] or Decimal('0.00')
            
            # 待处理充值
            pending_deposits = Payment.objects.filter(
                user=user,
                purpose='deposit',
                status='pending'
            ).count()
            
            # 本月充值
            from datetime import datetime, timedelta
            now = timezone.now()
            month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            
            monthly_deposits = Payment.objects.filter(
                user=user,
                purpose='deposit',
                status='success',
                success_time__gte=month_start
            ).aggregate(total=Sum('amount'))['total'] or Decimal('0.00')
            
            return {
                'total_deposits': float(total_deposits),
                'pending_deposits': pending_deposits,
                'monthly_deposits': float(monthly_deposits)
            }
            
        except Exception as e:
            raise ValidationError(f"获取充值统计失败: {str(e)}")