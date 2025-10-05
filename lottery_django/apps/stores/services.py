"""
店铺管理业务逻辑服务
"""

from django.db import transaction
from django.utils import timezone
from decimal import Decimal
from typing import Optional, Dict, Any
import logging

from .models import (
    Store, StoreStaff, StorePoints, StoreRedPacket, 
    StorePartnership, StoreAnnouncement, StoreTransaction,
    StoreGameplay, StoreCollection
)

logger = logging.getLogger(__name__)


class StoreService:
    """店铺管理服务"""
    
    @staticmethod
    def create_store(store_data: Dict[str, Any], owner_id: int, created_by_id: Optional[int] = None) -> Store:
        """创建店铺"""
        try:
            with transaction.atomic():
                store = Store.objects.create(
                    store_code=store_data['store_code'],
                    store_name=store_data['store_name'],
                    store_type=store_data.get('store_type', 'lottery'),
                    description=store_data.get('description', ''),
                    contact_person=store_data['contact_person'],
                    phone=store_data['phone'],
                    email=store_data.get('email', ''),
                    address=store_data['address'],
                    province=store_data['province'],
                    city=store_data['city'],
                    district=store_data['district'],
                    business_hours=store_data.get('business_hours', '09:00-21:00'),
                    commission_rate=Decimal(str(store_data.get('commission_rate', 5.00))),
                    min_withdraw_amount=Decimal(str(store_data.get('min_withdraw_amount', 100.00))),
                    max_withdraw_amount=Decimal(str(store_data.get('max_withdraw_amount', 10000.00))),
                    owner_id=owner_id,
                    created_by_id=created_by_id
                )
                
                # 自动添加店主为店长
                StoreStaff.objects.create(
                    store=store,
                    user_id=owner_id,
                    role='manager',
                    can_sell=True,
                    can_withdraw=True,
                    can_manage_staff=True,
                    can_view_reports=True
                )
                
                logger.info(f"店铺创建成功: {store.store_name} ({store.store_code})")
                return store
                
        except Exception as e:
            logger.error(f"创建店铺失败: {str(e)}")
            raise
    
    @staticmethod
    def update_store(store_id: int, store_data: Dict[str, Any]) -> Store:
        """更新店铺信息"""
        try:
            store = Store.objects.get(id=store_id)
            
            for field, value in store_data.items():
                if hasattr(store, field):
                    setattr(store, field, value)
            
            store.save()
            logger.info(f"店铺更新成功: {store.store_name}")
            return store
            
        except Store.DoesNotExist:
            logger.error(f"店铺不存在: {store_id}")
            raise
        except Exception as e:
            logger.error(f"更新店铺失败: {str(e)}")
            raise
    
    @staticmethod
    def get_store_statistics(store_id: int) -> Dict[str, Any]:
        """获取店铺统计信息"""
        try:
            store = Store.objects.get(id=store_id)
            
            # 今日统计
            today = timezone.now().date()
            today_transactions = StoreTransaction.objects.filter(
                store=store,
                created_at__date=today,
                transaction_type='sale'
            )
            
            today_sales = sum(t.amount for t in today_transactions)
            today_orders = today_transactions.count()
            
            # 本月统计
            month_start = today.replace(day=1)
            month_transactions = StoreTransaction.objects.filter(
                store=store,
                created_at__date__gte=month_start,
                transaction_type='sale'
            )
            
            month_sales = sum(t.amount for t in month_transactions)
            month_orders = month_transactions.count()
            
            # 员工统计
            active_staff = StoreStaff.objects.filter(store=store, status='active').count()
            
            # 积分统计
            total_points_earned = StorePoints.objects.filter(
                store=store,
                point_type='earn'
            ).aggregate(total=models.Sum('points'))['total'] or 0
            
            return {
                'store': store,
                'today_sales': today_sales,
                'today_orders': today_orders,
                'month_sales': month_sales,
                'month_orders': month_orders,
                'active_staff': active_staff,
                'total_points_earned': total_points_earned,
                'total_customers': store.customer_count,
                'total_commission': store.total_commission
            }
            
        except Store.DoesNotExist:
            logger.error(f"店铺不存在: {store_id}")
            raise
        except Exception as e:
            logger.error(f"获取店铺统计失败: {str(e)}")
            raise


class StoreStaffService:
    """店铺员工管理服务"""
    
    @staticmethod
    def add_staff(store_id: int, user_id: int, staff_data: Dict[str, Any]) -> StoreStaff:
        """添加员工"""
        try:
            store = Store.objects.get(id=store_id)
            
            staff = StoreStaff.objects.create(
                store=store,
                user_id=user_id,
                role=staff_data['role'],
                can_sell=staff_data.get('can_sell', True),
                can_withdraw=staff_data.get('can_withdraw', False),
                can_manage_staff=staff_data.get('can_manage_staff', False),
                can_view_reports=staff_data.get('can_view_reports', False),
                base_salary=Decimal(str(staff_data.get('base_salary', 0.00))),
                commission_rate=Decimal(str(staff_data.get('commission_rate', 0.00)))
            )
            
            logger.info(f"员工添加成功: {staff.user.username} - {store.store_name}")
            return staff
            
        except Store.DoesNotExist:
            logger.error(f"店铺不存在: {store_id}")
            raise
        except Exception as e:
            logger.error(f"添加员工失败: {str(e)}")
            raise
    
    @staticmethod
    def update_staff_permissions(staff_id: int, permissions: Dict[str, bool]) -> StoreStaff:
        """更新员工权限"""
        try:
            staff = StoreStaff.objects.get(id=staff_id)
            
            for permission, value in permissions.items():
                if hasattr(staff, permission):
                    setattr(staff, permission, value)
            
            staff.save()
            logger.info(f"员工权限更新成功: {staff.user.username}")
            return staff
            
        except StoreStaff.DoesNotExist:
            logger.error(f"员工不存在: {staff_id}")
            raise
        except Exception as e:
            logger.error(f"更新员工权限失败: {str(e)}")
            raise


class StorePointsService:
    """店铺积分管理服务"""
    
    @staticmethod
    def earn_points(store_id: int, user_id: int, points: int, 
                   description: str = '', order_id: str = '', 
                   staff_id: Optional[int] = None) -> StorePoints:
        """用户获得积分"""
        try:
            store = Store.objects.get(id=store_id)
            
            # 获取用户当前积分余额
            last_point = StorePoints.objects.filter(
                store=store,
                user_id=user_id
            ).order_by('-created_at').first()
            
            current_balance = last_point.balance if last_point else 0
            new_balance = current_balance + points
            
            point_record = StorePoints.objects.create(
                store=store,
                user_id=user_id,
                point_type='earn',
                points=points,
                balance=new_balance,
                description=description,
                order_id=order_id,
                staff_id=staff_id
            )
            
            logger.info(f"用户获得积分: {user_id} - {points}积分")
            return point_record
            
        except Store.DoesNotExist:
            logger.error(f"店铺不存在: {store_id}")
            raise
        except Exception as e:
            logger.error(f"用户获得积分失败: {str(e)}")
            raise
    
    @staticmethod
    def spend_points(store_id: int, user_id: int, points: int, 
                    description: str = '', order_id: str = '', 
                    staff_id: Optional[int] = None) -> StorePoints:
        """用户消费积分"""
        try:
            store = Store.objects.get(id=store_id)
            
            # 获取用户当前积分余额
            last_point = StorePoints.objects.filter(
                store=store,
                user_id=user_id
            ).order_by('-created_at').first()
            
            current_balance = last_point.balance if last_point else 0
            
            if current_balance < points:
                raise ValueError("积分余额不足")
            
            new_balance = current_balance - points
            
            point_record = StorePoints.objects.create(
                store=store,
                user_id=user_id,
                point_type='spend',
                points=-points,
                balance=new_balance,
                description=description,
                order_id=order_id,
                staff_id=staff_id
            )
            
            logger.info(f"用户消费积分: {user_id} - {points}积分")
            return point_record
            
        except Store.DoesNotExist:
            logger.error(f"店铺不存在: {store_id}")
            raise
        except Exception as e:
            logger.error(f"用户消费积分失败: {str(e)}")
            raise


class StoreRedPacketService:
    """店铺红包管理服务"""
    
    @staticmethod
    def create_red_packet(store_id: int, packet_data: Dict[str, Any]) -> StoreRedPacket:
        """创建红包"""
        try:
            store = Store.objects.get(id=store_id)
            
            red_packet = StoreRedPacket.objects.create(
                store=store,
                packet_name=packet_data['packet_name'],
                packet_type=packet_data['packet_type'],
                description=packet_data.get('description', ''),
                total_amount=Decimal(str(packet_data['total_amount'])),
                min_amount=Decimal(str(packet_data.get('min_amount', 0.01))),
                max_amount=Decimal(str(packet_data['max_amount'])),
                min_order_amount=Decimal(str(packet_data.get('min_order_amount', 0.00))),
                max_use_count=packet_data.get('max_use_count', 1),
                start_time=packet_data['start_time'],
                end_time=packet_data['end_time'],
                is_public=packet_data.get('is_public', True)
            )
            
            logger.info(f"红包创建成功: {red_packet.packet_name}")
            return red_packet
            
        except Store.DoesNotExist:
            logger.error(f"店铺不存在: {store_id}")
            raise
        except Exception as e:
            logger.error(f"创建红包失败: {str(e)}")
            raise
    
    @staticmethod
    def use_red_packet(packet_id: int, order_id: str, amount: Decimal) -> bool:
        """使用红包"""
        try:
            red_packet = StoreRedPacket.objects.get(id=packet_id)
            
            if not red_packet.is_valid():
                raise ValueError("红包无效或已过期")
            
            if amount < red_packet.min_order_amount:
                raise ValueError("订单金额不满足红包使用条件")
            
            with transaction.atomic():
                # 更新红包使用情况
                red_packet.used_count += 1
                red_packet.used_amount += amount
                
                if red_packet.used_count >= red_packet.max_use_count:
                    red_packet.status = 'used_up'
                elif red_packet.used_amount >= red_packet.total_amount:
                    red_packet.status = 'used_up'
                
                red_packet.save()
                
                logger.info(f"红包使用成功: {red_packet.packet_name} - {amount}")
                return True
                
        except StoreRedPacket.DoesNotExist:
            logger.error(f"红包不存在: {packet_id}")
            raise
        except Exception as e:
            logger.error(f"使用红包失败: {str(e)}")
            raise


class StoreTransactionService:
    """店铺流水管理服务"""
    
    @staticmethod
    def create_transaction(store_id: int, transaction_data: Dict[str, Any]) -> StoreTransaction:
        """创建交易记录"""
        try:
            store = Store.objects.get(id=store_id)
            
            transaction = StoreTransaction.objects.create(
                store=store,
                transaction_type=transaction_data['transaction_type'],
                amount=Decimal(str(transaction_data['amount'])),
                balance_before=Decimal(str(transaction_data['balance_before'])),
                balance_after=Decimal(str(transaction_data['balance_after'])),
                order_id=transaction_data.get('order_id', ''),
                description=transaction_data.get('description', ''),
                staff_id=transaction_data.get('staff_id')
            )
            
            logger.info(f"交易记录创建成功: {transaction.transaction_type} - {transaction.amount}")
            return transaction
            
        except Store.DoesNotExist:
            logger.error(f"店铺不存在: {store_id}")
            raise
        except Exception as e:
            logger.error(f"创建交易记录失败: {str(e)}")
            raise
    
    @staticmethod
    def get_store_balance(store_id: int) -> Decimal:
        """获取店铺余额"""
        try:
            store = Store.objects.get(id=store_id)
            
            # 计算总销售额
            total_sales = StoreTransaction.objects.filter(
                store=store,
                transaction_type='sale',
                status='completed'
            ).aggregate(total=models.Sum('amount'))['total'] or Decimal('0.00')
            
            # 计算总佣金
            total_commission = StoreTransaction.objects.filter(
                store=store,
                transaction_type='commission',
                status='completed'
            ).aggregate(total=models.Sum('amount'))['total'] or Decimal('0.00')
            
            # 计算总提现
            total_withdraw = StoreTransaction.objects.filter(
                store=store,
                transaction_type='withdraw',
                status='completed'
            ).aggregate(total=models.Sum('amount'))['total'] or Decimal('0.00')
            
            # 余额 = 佣金 - 提现
            balance = total_commission - total_withdraw
            
            return balance
            
        except Store.DoesNotExist:
            logger.error(f"店铺不存在: {store_id}")
            raise
        except Exception as e:
            logger.error(f"获取店铺余额失败: {str(e)}")
            raise


class StoreCollectionService:
    """店铺收款管理服务"""
    
    @staticmethod
    def create_collection(store_id: int, collection_data: Dict[str, Any]) -> StoreCollection:
        """创建收款记录"""
        try:
            store = Store.objects.get(id=store_id)
            
            collection = StoreCollection.objects.create(
                store=store,
                order_id=collection_data['order_id'],
                customer_id=collection_data.get('customer_id'),
                amount=Decimal(str(collection_data['amount'])),
                payment_method=collection_data['payment_method'],
                transaction_id=collection_data.get('transaction_id', ''),
                staff_id=collection_data.get('staff_id'),
                notes=collection_data.get('notes', '')
            )
            
            logger.info(f"收款记录创建成功: {collection.order_id} - {collection.amount}")
            return collection
            
        except Store.DoesNotExist:
            logger.error(f"店铺不存在: {store_id}")
            raise
        except Exception as e:
            logger.error(f"创建收款记录失败: {str(e)}")
            raise
    
    @staticmethod
    def complete_collection(collection_id: int, transaction_id: str = '') -> StoreCollection:
        """完成收款"""
        try:
            collection = StoreCollection.objects.get(id=collection_id)
            
            collection.status = 'completed'
            collection.transaction_id = transaction_id
            collection.completed_at = timezone.now()
            collection.save()
            
            # 创建对应的交易记录
            StoreTransactionService.create_transaction(
                store_id=collection.store.id,
                transaction_data={
                    'transaction_type': 'sale',
                    'amount': collection.amount,
                    'balance_before': StoreTransactionService.get_store_balance(collection.store.id),
                    'balance_after': StoreTransactionService.get_store_balance(collection.store.id) + collection.amount,
                    'order_id': collection.order_id,
                    'description': f'收款完成 - {collection.payment_method}',
                    'staff_id': collection.staff_id
                }
            )
            
            logger.info(f"收款完成: {collection.order_id}")
            return collection
            
        except StoreCollection.DoesNotExist:
            logger.error(f"收款记录不存在: {collection_id}")
            raise
        except Exception as e:
            logger.error(f"完成收款失败: {str(e)}")
            raise
