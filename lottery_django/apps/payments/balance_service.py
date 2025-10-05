"""
资金管理服务
"""
import uuid
from decimal import Decimal
from django.utils import timezone
from django.db import transaction
from typing import Dict, Any, Optional, Tuple
import logging

from .models import PaymentMethod, Payment, PaymentRecord, Transaction
from .balance import UserBalance, BalanceTransaction, BalanceFreeze, BalanceAudit
from .transactions import MoneyFlow, DepositRecord, WithdrawRecord, MoneyFlowManager
from .validators import PaymentValidator

logger = logging.getLogger('lottery_django.payments')


class BalanceService:
    """余额管理服务"""
    
    def __init__(self):
        self.validator = PaymentValidator()
        self.flow_manager = MoneyFlowManager()
        self.logger = logger
    
    def get_user_balance(self, user) -> Dict[str, Any]:
        """
        获取用户余额信息
        
        Args:
            user: 用户对象
            
        Returns:
            余额信息
        """
        try:
            balance, created = UserBalance.objects.get_or_create(user=user)
            
            if created:
                self.logger.info(f"创建用户余额记录: {user.username}")
            
            return {
                'success': True,
                'data': balance.get_balance_info()
            }
            
        except Exception as e:
            self.logger.error(f"获取用户余额失败: {e}")
            return {
                'success': False,
                'error_code': 'SYSTEM_ERROR',
                'error_message': '系统错误，请稍后重试'
            }
    
    def add_balance(self, user, amount: Decimal, balance_type: str = 'available', 
                   flow_type: str = 'deposit', related_id: str = '', 
                   related_type: str = '', remark: str = '') -> Dict[str, Any]:
        """
        增加用户余额
        
        Args:
            user: 用户对象
            amount: 增加金额
            balance_type: 余额类型
            flow_type: 流水类型
            related_id: 关联ID
            related_type: 关联类型
            remark: 备注
            
        Returns:
            操作结果
        """
        try:
            if amount <= 0:
                return {
                    'success': False,
                    'error_code': 'INVALID_AMOUNT',
                    'error_message': '金额必须大于0'
                }
            
            with transaction.atomic():
                # 获取用户余额
                user_balance, created = UserBalance.objects.get_or_create(user=user)
                
                # 记录增加前余额
                balance_before = getattr(user_balance, f'{balance_type}_balance')
                
                # 增加余额
                if not user_balance.add_balance(amount, balance_type):
                    return {
                        'success': False,
                        'error_code': 'BALANCE_ADD_FAILED',
                        'error_message': '余额增加失败'
                    }
                
                # 记录增加后余额
                balance_after = getattr(user_balance, f'{balance_type}_balance')
                
                # 创建余额交易记录
                BalanceTransaction.objects.create(
                    user=user,
                    user_balance=user_balance,
                    transaction_type=flow_type,
                    amount=amount,
                    balance_before=balance_before,
                    balance_after=balance_after,
                    status='success',
                    success_time=timezone.now(),
                    related_id=related_id,
                    related_type=related_type,
                    remark=remark
                )
                
                # 创建资金流水记录
                self.flow_manager.create_flow(
                    user=user,
                    flow_type=flow_type,
                    amount=amount,
                    balance_before=balance_before,
                    balance_after=balance_after,
                    related_id=related_id,
                    related_type=related_type,
                    remark=remark
                )
                
                # 更新统计信息
                if flow_type == 'deposit':
                    user_balance.total_deposit += amount
                elif flow_type == 'win':
                    user_balance.total_win += amount
                
                user_balance.save(update_fields=['total_deposit', 'total_win'])
                
                self.logger.info(f"用户余额增加成功: {user.username}, 金额: {amount}, 类型: {balance_type}")
                
                return {
                    'success': True,
                    'data': {
                        'amount': float(amount),
                        'balance_before': float(balance_before),
                        'balance_after': float(balance_after),
                        'balance_change': float(amount)
                    }
                }
                
        except Exception as e:
            self.logger.error(f"增加用户余额失败: {e}")
            return {
                'success': False,
                'error_code': 'SYSTEM_ERROR',
                'error_message': '系统错误，请稍后重试'
            }
    
    def subtract_balance(self, user, amount: Decimal, balance_type: str = 'available', 
                        flow_type: str = 'bet', related_id: str = '', 
                        related_type: str = '', remark: str = '') -> Dict[str, Any]:
        """
        减少用户余额
        
        Args:
            user: 用户对象
            amount: 减少金额
            balance_type: 余额类型
            flow_type: 流水类型
            related_id: 关联ID
            related_type: 关联类型
            remark: 备注
            
        Returns:
            操作结果
        """
        try:
            if amount <= 0:
                return {
                    'success': False,
                    'error_code': 'INVALID_AMOUNT',
                    'error_message': '金额必须大于0'
                }
            
            with transaction.atomic():
                # 获取用户余额
                user_balance, created = UserBalance.objects.get_or_create(user=user)
                
                # 检查余额是否足够
                current_balance = getattr(user_balance, f'{balance_type}_balance')
                if current_balance < amount:
                    return {
                        'success': False,
                        'error_code': 'INSUFFICIENT_BALANCE',
                        'error_message': '余额不足'
                    }
                
                # 记录减少前余额
                balance_before = current_balance
                
                # 减少余额
                if not user_balance.subtract_balance(amount, balance_type):
                    return {
                        'success': False,
                        'error_code': 'BALANCE_SUBTRACT_FAILED',
                        'error_message': '余额减少失败'
                    }
                
                # 记录减少后余额
                balance_after = getattr(user_balance, f'{balance_type}_balance')
                
                # 创建余额交易记录
                BalanceTransaction.objects.create(
                    user=user,
                    user_balance=user_balance,
                    transaction_type=flow_type,
                    amount=amount,
                    balance_before=balance_before,
                    balance_after=balance_after,
                    status='success',
                    success_time=timezone.now(),
                    related_id=related_id,
                    related_type=related_type,
                    remark=remark
                )
                
                # 创建资金流水记录
                self.flow_manager.create_flow(
                    user=user,
                    flow_type=flow_type,
                    amount=amount,
                    balance_before=balance_before,
                    balance_after=balance_after,
                    related_id=related_id,
                    related_type=related_type,
                    remark=remark
                )
                
                # 更新统计信息
                if flow_type == 'withdraw':
                    user_balance.total_withdraw += amount
                elif flow_type == 'bet':
                    user_balance.total_bet += amount
                
                user_balance.save(update_fields=['total_withdraw', 'total_bet'])
                
                self.logger.info(f"用户余额减少成功: {user.username}, 金额: {amount}, 类型: {balance_type}")
                
                return {
                    'success': True,
                    'data': {
                        'amount': float(amount),
                        'balance_before': float(balance_before),
                        'balance_after': float(balance_after),
                        'balance_change': float(-amount)
                    }
                }
                
        except Exception as e:
            self.logger.error(f"减少用户余额失败: {e}")
            return {
                'success': False,
                'error_code': 'SYSTEM_ERROR',
                'error_message': '系统错误，请稍后重试'
            }
    
    def freeze_balance(self, user, amount: Decimal, freeze_type: str = 'bet', 
                      related_id: str = '', related_type: str = '', 
                      reason: str = '') -> Dict[str, Any]:
        """
        冻结用户余额
        
        Args:
            user: 用户对象
            amount: 冻结金额
            freeze_type: 冻结类型
            related_id: 关联ID
            related_type: 关联类型
            reason: 冻结原因
            
        Returns:
            操作结果
        """
        try:
            if amount <= 0:
                return {
                    'success': False,
                    'error_code': 'INVALID_AMOUNT',
                    'error_message': '金额必须大于0'
                }
            
            with transaction.atomic():
                # 获取用户余额
                user_balance, created = UserBalance.objects.get_or_create(user=user)
                
                # 检查可用余额是否足够
                if user_balance.available_balance < amount:
                    return {
                        'success': False,
                        'error_code': 'INSUFFICIENT_BALANCE',
                        'error_message': '可用余额不足'
                    }
                
                # 冻结余额
                if not user_balance.freeze_balance(amount):
                    return {
                        'success': False,
                        'error_code': 'BALANCE_FREEZE_FAILED',
                        'error_message': '余额冻结失败'
                    }
                
                # 创建冻结记录
                freeze_record = BalanceFreeze.objects.create(
                    user=user,
                    user_balance=user_balance,
                    freeze_type=freeze_type,
                    amount=amount,
                    reason=reason,
                    related_id=related_id,
                    related_type=related_type,
                    status='active'
                )
                
                # 创建余额交易记录
                BalanceTransaction.objects.create(
                    user=user,
                    user_balance=user_balance,
                    transaction_type='freeze',
                    amount=amount,
                    balance_before=user_balance.available_balance + amount,
                    balance_after=user_balance.available_balance,
                    status='success',
                    success_time=timezone.now(),
                    related_id=related_id,
                    related_type=related_type,
                    remark=f'冻结: {reason}'
                )
                
                # 创建资金流水记录
                self.flow_manager.create_flow(
                    user=user,
                    flow_type='freeze',
                    amount=amount,
                    balance_before=user_balance.available_balance + amount,
                    balance_after=user_balance.available_balance,
                    related_id=related_id,
                    related_type=related_type,
                    remark=f'冻结: {reason}'
                )
                
                self.logger.info(f"用户余额冻结成功: {user.username}, 金额: {amount}, 类型: {freeze_type}")
                
                return {
                    'success': True,
                    'data': {
                        'freeze_id': str(freeze_record.freeze_id),
                        'amount': float(amount),
                        'available_balance': float(user_balance.available_balance),
                        'frozen_balance': float(user_balance.frozen_balance),
                        'total_balance': float(user_balance.total_balance)
                    }
                }
                
        except Exception as e:
            self.logger.error(f"冻结用户余额失败: {e}")
            return {
                'success': False,
                'error_code': 'SYSTEM_ERROR',
                'error_message': '系统错误，请稍后重试'
            }
    
    def unfreeze_balance(self, user, amount: Decimal, freeze_id: str = '', 
                        related_id: str = '', related_type: str = '', 
                        remark: str = '') -> Dict[str, Any]:
        """
        解冻用户余额
        
        Args:
            user: 用户对象
            amount: 解冻金额
            freeze_id: 冻结记录ID
            related_id: 关联ID
            related_type: 关联类型
            remark: 备注
            
        Returns:
            操作结果
        """
        try:
            if amount <= 0:
                return {
                    'success': False,
                    'error_code': 'INVALID_AMOUNT',
                    'error_message': '金额必须大于0'
                }
            
            with transaction.atomic():
                # 获取用户余额
                user_balance, created = UserBalance.objects.get_or_create(user=user)
                
                # 检查冻结余额是否足够
                if user_balance.frozen_balance < amount:
                    return {
                        'success': False,
                        'error_code': 'INSUFFICIENT_FROZEN_BALANCE',
                        'error_message': '冻结余额不足'
                    }
                
                # 解冻余额
                if not user_balance.unfreeze_balance(amount):
                    return {
                        'success': False,
                        'error_code': 'BALANCE_UNFREEZE_FAILED',
                        'error_message': '余额解冻失败'
                    }
                
                # 更新冻结记录
                if freeze_id:
                    try:
                        freeze_record = BalanceFreeze.objects.get(
                            freeze_id=freeze_id,
                            user=user,
                            status='active'
                        )
                        freeze_record.release()
                    except BalanceFreeze.DoesNotExist:
                        pass
                
                # 创建余额交易记录
                BalanceTransaction.objects.create(
                    user=user,
                    user_balance=user_balance,
                    transaction_type='unfreeze',
                    amount=amount,
                    balance_before=user_balance.available_balance - amount,
                    balance_after=user_balance.available_balance,
                    status='success',
                    success_time=timezone.now(),
                    related_id=related_id,
                    related_type=related_type,
                    remark=remark or '解冻'
                )
                
                # 创建资金流水记录
                self.flow_manager.create_flow(
                    user=user,
                    flow_type='unfreeze',
                    amount=amount,
                    balance_before=user_balance.available_balance - amount,
                    balance_after=user_balance.available_balance,
                    related_id=related_id,
                    related_type=related_type,
                    remark=remark or '解冻'
                )
                
                self.logger.info(f"用户余额解冻成功: {user.username}, 金额: {amount}")
                
                return {
                    'success': True,
                    'data': {
                        'amount': float(amount),
                        'available_balance': float(user_balance.available_balance),
                        'frozen_balance': float(user_balance.frozen_balance),
                        'total_balance': float(user_balance.total_balance)
                    }
                }
                
        except Exception as e:
            self.logger.error(f"解冻用户余额失败: {e}")
            return {
                'success': False,
                'error_code': 'SYSTEM_ERROR',
                'error_message': '系统错误，请稍后重试'
            }
    
    def transfer_balance(self, from_user, to_user, amount: Decimal, 
                        balance_type: str = 'available', remark: str = '') -> Dict[str, Any]:
        """
        转账余额
        
        Args:
            from_user: 转出用户
            to_user: 转入用户
            amount: 转账金额
            balance_type: 余额类型
            remark: 备注
            
        Returns:
            操作结果
        """
        try:
            if amount <= 0:
                return {
                    'success': False,
                    'error_code': 'INVALID_AMOUNT',
                    'error_message': '金额必须大于0'
                }
            
            if from_user == to_user:
                return {
                    'success': False,
                    'error_code': 'INVALID_TRANSFER',
                    'error_message': '不能转账给自己'
                }
            
            with transaction.atomic():
                # 获取转出用户余额
                from_balance, created = UserBalance.objects.get_or_create(user=from_user)
                
                # 检查转出用户余额是否足够
                current_balance = getattr(from_balance, f'{balance_type}_balance')
                if current_balance < amount:
                    return {
                        'success': False,
                        'error_code': 'INSUFFICIENT_BALANCE',
                        'error_message': '余额不足'
                    }
                
                # 获取转入用户余额
                to_balance, created = UserBalance.objects.get_or_create(user=to_user)
                
                # 记录转账前余额
                from_balance_before = current_balance
                to_balance_before = getattr(to_balance, f'{balance_type}_balance')
                
                # 执行转账
                if not from_balance.transfer_balance(to_user, amount, balance_type):
                    return {
                        'success': False,
                        'error_code': 'TRANSFER_FAILED',
                        'error_message': '转账失败'
                    }
                
                # 记录转账后余额
                from_balance_after = getattr(from_balance, f'{balance_type}_balance')
                to_balance_after = getattr(to_balance, f'{balance_type}_balance')
                
                # 创建转出交易记录
                BalanceTransaction.objects.create(
                    user=from_user,
                    user_balance=from_balance,
                    transaction_type='transfer_out',
                    amount=amount,
                    balance_before=from_balance_before,
                    balance_after=from_balance_after,
                    status='success',
                    success_time=timezone.now(),
                    related_id=str(to_user.id),
                    related_type='user',
                    remark=f'转出给{to_user.username}: {remark}'
                )
                
                # 创建转入交易记录
                BalanceTransaction.objects.create(
                    user=to_user,
                    user_balance=to_balance,
                    transaction_type='transfer_in',
                    amount=amount,
                    balance_before=to_balance_before,
                    balance_after=to_balance_after,
                    status='success',
                    success_time=timezone.now(),
                    related_id=str(from_user.id),
                    related_type='user',
                    remark=f'来自{from_user.username}: {remark}'
                )
                
                # 创建转出资金流水记录
                self.flow_manager.create_flow(
                    user=from_user,
                    flow_type='transfer_out',
                    amount=amount,
                    balance_before=from_balance_before,
                    balance_after=from_balance_after,
                    related_id=str(to_user.id),
                    related_type='user',
                    remark=f'转出给{to_user.username}: {remark}'
                )
                
                # 创建转入资金流水记录
                self.flow_manager.create_flow(
                    user=to_user,
                    flow_type='transfer_in',
                    amount=amount,
                    balance_before=to_balance_before,
                    balance_after=to_balance_after,
                    related_id=str(from_user.id),
                    related_type='user',
                    remark=f'来自{from_user.username}: {remark}'
                )
                
                self.logger.info(f"用户转账成功: {from_user.username} -> {to_user.username}, 金额: {amount}")
                
                return {
                    'success': True,
                    'data': {
                        'amount': float(amount),
                        'from_user': from_user.username,
                        'to_user': to_user.username,
                        'from_balance_before': float(from_balance_before),
                        'from_balance_after': float(from_balance_after),
                        'to_balance_before': float(to_balance_before),
                        'to_balance_after': float(to_balance_after)
                    }
                }
                
        except Exception as e:
            self.logger.error(f"用户转账失败: {e}")
            return {
                'success': False,
                'error_code': 'SYSTEM_ERROR',
                'error_message': '系统错误，请稍后重试'
            }
    
    def get_user_transactions(self, user, transaction_type: str = None, status: str = None, 
                            start_date=None, end_date=None, page: int = 1, page_size: int = 20) -> Dict[str, Any]:
        """
        获取用户交易记录
        
        Args:
            user: 用户对象
            transaction_type: 交易类型
            status: 交易状态
            start_date: 开始日期
            end_date: 结束日期
            page: 页码
            page_size: 每页数量
            
        Returns:
            交易记录列表
        """
        try:
            queryset = BalanceTransaction.objects.filter(user=user)
            
            if transaction_type:
                queryset = queryset.filter(transaction_type=transaction_type)
            if status:
                queryset = queryset.filter(status=status)
            if start_date:
                queryset = queryset.filter(create_time__gte=start_date)
            if end_date:
                queryset = queryset.filter(create_time__lte=end_date)
            
            # 分页
            total_count = queryset.count()
            start_index = (page - 1) * page_size
            end_index = start_index + page_size
            transactions = queryset.order_by('-create_time')[start_index:end_index]
            
            # 构建返回数据
            transaction_list = []
            for transaction in transactions:
                transaction_list.append({
                    'transaction_id': str(transaction.transaction_id),
                    'transaction_type': transaction.transaction_type,
                    'amount': float(transaction.amount),
                    'balance_before': float(transaction.balance_before),
                    'balance_after': float(transaction.balance_after),
                    'balance_change': float(transaction.calculate_balance_change()),
                    'status': transaction.status,
                    'related_id': transaction.related_id,
                    'related_type': transaction.related_type,
                    'remark': transaction.remark,
                    'create_time': transaction.create_time.isoformat(),
                    'success_time': transaction.success_time.isoformat() if transaction.success_time else None,
                })
            
            return {
                'success': True,
                'data': {
                    'transactions': transaction_list,
                    'total_count': total_count,
                    'page': page,
                    'page_size': page_size,
                    'total_pages': (total_count + page_size - 1) // page_size
                }
            }
            
        except Exception as e:
            self.logger.error(f"获取用户交易记录失败: {e}")
            return {
                'success': False,
                'error_code': 'SYSTEM_ERROR',
                'error_message': '系统错误，请稍后重试'
            }
    
    def get_user_statistics(self, user, start_date=None, end_date=None) -> Dict[str, Any]:
        """
        获取用户统计信息
        
        Args:
            user: 用户对象
            start_date: 开始日期
            end_date: 结束日期
            
        Returns:
            统计信息
        """
        try:
            # 获取用户余额
            user_balance, created = UserBalance.objects.get_or_create(user=user)
            
            # 获取资金流水统计
            flow_stats = self.flow_manager.get_user_statistics(user, start_date, end_date)
            
            return {
                'success': True,
                'data': {
                    'balance': user_balance.get_balance_info(),
                    'statistics': {
                        'total_deposit': float(flow_stats['total_deposit'] or 0),
                        'total_withdraw': float(flow_stats['total_withdraw'] or 0),
                        'total_bet': float(flow_stats['total_bet'] or 0),
                        'total_win': float(flow_stats['total_win'] or 0),
                        'total_refund': float(flow_stats['total_refund'] or 0),
                        'total_commission': float(flow_stats['total_commission'] or 0),
                        'total_bonus': float(flow_stats['total_bonus'] or 0),
                        'total_penalty': float(flow_stats['total_penalty'] or 0),
                    }
                }
            }
            
        except Exception as e:
            self.logger.error(f"获取用户统计信息失败: {e}")
            return {
                'success': False,
                'error_code': 'SYSTEM_ERROR',
                'error_message': '系统错误，请稍后重试'
            }
