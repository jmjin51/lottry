"""
会员管理业务逻辑服务
"""

from django.db import transaction
from django.utils import timezone
from decimal import Decimal
from typing import Optional, Dict, Any, List
import logging

from .models import (
    Member, MemberGroup, MemberRule, MemberBalance,
    MemberPoints, MemberDetail, MemberLog, MemberWithdraw
)

logger = logging.getLogger(__name__)


class MemberService:
    """会员管理服务"""
    
    @staticmethod
    def create_member(user_id: int, member_data: Dict[str, Any]) -> Member:
        """创建会员"""
        try:
            with transaction.atomic():
                member = Member.objects.create(
                    user_id=user_id,
                    nickname=member_data.get('nickname', ''),
                    avatar=member_data.get('avatar', ''),
                    gender=member_data.get('gender', ''),
                    birthday=member_data.get('birthday'),
                    group_id=member_data.get('group_id'),
                    level=member_data.get('level', 'bronze'),
                    inviter_id=member_data.get('inviter_id')
                )
                
                # 创建会员详情
                MemberDetail.objects.create(
                    member=member,
                    real_name=member_data.get('real_name', ''),
                    phone=member_data.get('phone', ''),
                    email=member_data.get('email', ''),
                    address=member_data.get('address', '')
                )
                
                # 创建默认余额账户
                MemberBalance.objects.create(
                    member=member,
                    balance_type='main',
                    amount=Decimal('0.00')
                )
                
                # 记录日志
                MemberLog.objects.create(
                    member=member,
                    log_type='register',
                    description='会员注册',
                    ip_address=member_data.get('ip_address'),
                    user_agent=member_data.get('user_agent', '')
                )
                
                logger.info(f"会员创建成功: {member.user.username} ({member.member_id})")
                return member
                
        except Exception as e:
            logger.error(f"创建会员失败: {str(e)}")
            raise
    
    @staticmethod
    def update_member(member_id: int, member_data: Dict[str, Any]) -> Member:
        """更新会员信息"""
        try:
            member = Member.objects.get(id=member_id)
            
            for field, value in member_data.items():
                if hasattr(member, field):
                    setattr(member, field, value)
            
            member.save()
            
            # 记录日志
            MemberLog.objects.create(
                member=member,
                log_type='profile_update',
                description='会员信息更新',
                ip_address=member_data.get('ip_address'),
                user_agent=member_data.get('user_agent', '')
            )
            
            logger.info(f"会员更新成功: {member.user.username}")
            return member
            
        except Member.DoesNotExist:
            logger.error(f"会员不存在: {member_id}")
            raise
        except Exception as e:
            logger.error(f"更新会员失败: {str(e)}")
            raise
    
    @staticmethod
    def upgrade_member(member_id: int, new_group_id: int) -> Member:
        """升级会员"""
        try:
            member = Member.objects.get(id=member_id)
            new_group = MemberGroup.objects.get(id=new_group_id)
            
            if member.points < new_group.min_points:
                raise ValueError("积分不足，无法升级")
            
            old_group = member.group
            member.group = new_group
            member.level = new_group.level
            member.upgraded_at = timezone.now()
            member.save()
            
            # 记录日志
            MemberLog.objects.create(
                member=member,
                log_type='upgrade',
                description=f'会员升级: {old_group.name if old_group else "无"} -> {new_group.name}',
                related_id=str(new_group.id),
                related_type='member_group'
            )
            
            logger.info(f"会员升级成功: {member.user.username} -> {new_group.name}")
            return member
            
        except Member.DoesNotExist:
            logger.error(f"会员不存在: {member_id}")
            raise
        except MemberGroup.DoesNotExist:
            logger.error(f"会员分组不存在: {new_group_id}")
            raise
        except Exception as e:
            logger.error(f"升级会员失败: {str(e)}")
            raise


class MemberBalanceService:
    """会员余额管理服务"""
    
    @staticmethod
    def get_balance(member_id: int, balance_type: str = 'main') -> Decimal:
        """获取会员余额"""
        try:
            balance = MemberBalance.objects.get(
                member_id=member_id,
                balance_type=balance_type
            )
            return balance.amount
        except MemberBalance.DoesNotExist:
            return Decimal('0.00')
    
    @staticmethod
    def add_balance(member_id: int, amount: Decimal, balance_type: str = 'main', 
                   description: str = '', order_id: str = '') -> MemberBalance:
        """增加余额"""
        try:
            with transaction.atomic():
                balance, created = MemberBalance.objects.get_or_create(
                    member_id=member_id,
                    balance_type=balance_type,
                    defaults={'amount': Decimal('0.00')}
                )
                
                balance.amount += amount
                balance.save()
                
                # 记录日志
                MemberLog.objects.create(
                    member_id=member_id,
                    log_type='balance_change',
                    description=f'余额增加: {amount} ({description})',
                    related_id=order_id,
                    related_type='order'
                )
                
                logger.info(f"余额增加成功: {member_id} - {amount}")
                return balance
                
        except Exception as e:
            logger.error(f"增加余额失败: {str(e)}")
            raise
    
    @staticmethod
    def subtract_balance(member_id: int, amount: Decimal, balance_type: str = 'main',
                       description: str = '', order_id: str = '') -> MemberBalance:
        """减少余额"""
        try:
            with transaction.atomic():
                balance = MemberBalance.objects.get(
                    member_id=member_id,
                    balance_type=balance_type
                )
                
                if balance.amount < amount:
                    raise ValueError("余额不足")
                
                balance.amount -= amount
                balance.save()
                
                # 记录日志
                MemberLog.objects.create(
                    member_id=member_id,
                    log_type='balance_change',
                    description=f'余额减少: {amount} ({description})',
                    related_id=order_id,
                    related_type='order'
                )
                
                logger.info(f"余额减少成功: {member_id} - {amount}")
                return balance
                
        except MemberBalance.DoesNotExist:
            logger.error(f"余额账户不存在: {member_id} - {balance_type}")
            raise
        except Exception as e:
            logger.error(f"减少余额失败: {str(e)}")
            raise


class MemberPointsService:
    """会员积分管理服务"""
    
    @staticmethod
    def earn_points(member_id: int, points: int, point_type: str = 'earn',
                   description: str = '', order_id: str = '', activity_id: str = '') -> MemberPoints:
        """获得积分"""
        try:
            with transaction.atomic():
                member = Member.objects.get(id=member_id)
                
                # 获取当前积分余额
                last_point = MemberPoints.objects.filter(
                    member=member
                ).order_by('-created_at').first()
                
                current_balance = last_point.balance if last_point else member.points
                new_balance = current_balance + points
                
                # 创建积分记录
                point_record = MemberPoints.objects.create(
                    member=member,
                    point_type=point_type,
                    points=points,
                    balance=new_balance,
                    description=description,
                    order_id=order_id,
                    activity_id=activity_id
                )
                
                # 更新会员积分
                member.points = new_balance
                member.total_points_earned += points
                member.save()
                
                logger.info(f"积分获得成功: {member_id} - {points}积分")
                return point_record
                
        except Member.DoesNotExist:
            logger.error(f"会员不存在: {member_id}")
            raise
        except Exception as e:
            logger.error(f"获得积分失败: {str(e)}")
            raise
    
    @staticmethod
    def spend_points(member_id: int, points: int, description: str = '', 
                    order_id: str = '') -> MemberPoints:
        """消费积分"""
        try:
            with transaction.atomic():
                member = Member.objects.get(id=member_id)
                
                if member.points < points:
                    raise ValueError("积分不足")
                
                # 获取当前积分余额
                last_point = MemberPoints.objects.filter(
                    member=member
                ).order_by('-created_at').first()
                
                current_balance = last_point.balance if last_point else member.points
                new_balance = current_balance - points
                
                # 创建积分记录
                point_record = MemberPoints.objects.create(
                    member=member,
                    point_type='spend',
                    points=-points,
                    balance=new_balance,
                    description=description,
                    order_id=order_id
                )
                
                # 更新会员积分
                member.points = new_balance
                member.total_points_spent += points
                member.save()
                
                logger.info(f"积分消费成功: {member_id} - {points}积分")
                return point_record
                
        except Member.DoesNotExist:
            logger.error(f"会员不存在: {member_id}")
            raise
        except Exception as e:
            logger.error(f"消费积分失败: {str(e)}")
            raise


class MemberWithdrawService:
    """会员提现管理服务"""
    
    @staticmethod
    def create_withdraw(member_id: int, withdraw_data: Dict[str, Any]) -> MemberWithdraw:
        """创建提现申请"""
        try:
            member = Member.objects.get(id=member_id)
            amount = Decimal(str(withdraw_data['amount']))
            
            # 检查余额
            balance = MemberBalanceService.get_balance(member_id, 'main')
            if balance < amount:
                raise ValueError("余额不足")
            
            # 检查提现限额
            if member.group and amount > member.group.withdraw_limit:
                raise ValueError("超过提现限额")
            
            # 创建提现记录
            withdraw = MemberWithdraw.objects.create(
                member=member,
                amount=amount,
                fee=withdraw_data.get('fee', Decimal('0.00')),
                payment_method=withdraw_data['payment_method'],
                bank_name=withdraw_data.get('bank_name', ''),
                bank_account=withdraw_data.get('bank_account', ''),
                bank_holder=withdraw_data.get('bank_holder', ''),
                remark=withdraw_data.get('remark', '')
            )
            
            # 冻结余额
            MemberBalanceService.subtract_balance(
                member_id, amount, 'main', 
                f'提现冻结: {withdraw.withdraw_id}', withdraw.withdraw_id
            )
            
            # 记录日志
            MemberLog.objects.create(
                member=member,
                log_type='withdraw',
                description=f'提现申请: {amount}',
                related_id=withdraw.withdraw_id,
                related_type='withdraw'
            )
            
            logger.info(f"提现申请创建成功: {member_id} - {amount}")
            return withdraw
            
        except Member.DoesNotExist:
            logger.error(f"会员不存在: {member_id}")
            raise
        except Exception as e:
            logger.error(f"创建提现申请失败: {str(e)}")
            raise
    
    @staticmethod
    def approve_withdraw(withdraw_id: int, reviewer_id: int, remark: str = '') -> MemberWithdraw:
        """审核通过提现"""
        try:
            withdraw = MemberWithdraw.objects.get(id=withdraw_id)
            
            if not withdraw.can_approve():
                raise ValueError("提现申请状态不允许审核")
            
            withdraw.status = 'approved'
            withdraw.reviewer_id = reviewer_id
            withdraw.reviewed_at = timezone.now()
            withdraw.remark = remark
            withdraw.save()
            
            # 记录日志
            MemberLog.objects.create(
                member=withdraw.member,
                log_type='withdraw',
                description=f'提现审核通过: {withdraw.amount}',
                related_id=withdraw.withdraw_id,
                related_type='withdraw'
            )
            
            logger.info(f"提现审核通过: {withdraw_id}")
            return withdraw
            
        except MemberWithdraw.DoesNotExist:
            logger.error(f"提现记录不存在: {withdraw_id}")
            raise
        except Exception as e:
            logger.error(f"审核提现失败: {str(e)}")
            raise
    
    @staticmethod
    def reject_withdraw(withdraw_id: int, reviewer_id: int, reject_reason: str) -> MemberWithdraw:
        """拒绝提现"""
        try:
            withdraw = MemberWithdraw.objects.get(id=withdraw_id)
            
            if not withdraw.can_reject():
                raise ValueError("提现申请状态不允许拒绝")
            
            with transaction.atomic():
                withdraw.status = 'rejected'
                withdraw.reviewer_id = reviewer_id
                withdraw.reviewed_at = timezone.now()
                withdraw.reject_reason = reject_reason
                withdraw.save()
                
                # 解冻余额
                MemberBalanceService.add_balance(
                    withdraw.member.id, withdraw.amount, 'main',
                    f'提现拒绝解冻: {withdraw.withdraw_id}', withdraw.withdraw_id
                )
                
                # 记录日志
                MemberLog.objects.create(
                    member=withdraw.member,
                    log_type='withdraw',
                    description=f'提现被拒绝: {withdraw.amount} - {reject_reason}',
                    related_id=withdraw.withdraw_id,
                    related_type='withdraw'
                )
                
                logger.info(f"提现拒绝成功: {withdraw_id}")
                return withdraw
                
        except MemberWithdraw.DoesNotExist:
            logger.error(f"提现记录不存在: {withdraw_id}")
            raise
        except Exception as e:
            logger.error(f"拒绝提现失败: {str(e)}")
            raise
    
    @staticmethod
    def complete_withdraw(withdraw_id: int, processor_id: int, transaction_id: str = '') -> MemberWithdraw:
        """完成提现"""
        try:
            withdraw = MemberWithdraw.objects.get(id=withdraw_id)
            
            if not withdraw.can_process():
                raise ValueError("提现申请状态不允许处理")
            
            withdraw.status = 'completed'
            withdraw.processor_id = processor_id
            withdraw.processed_at = timezone.now()
            withdraw.transaction_id = transaction_id
            withdraw.save()
            
            # 更新会员统计
            withdraw.member.total_withdraw_amount += withdraw.amount
            withdraw.member.last_withdraw_at = timezone.now()
            withdraw.member.save()
            
            # 记录日志
            MemberLog.objects.create(
                member=withdraw.member,
                log_type='withdraw',
                description=f'提现完成: {withdraw.amount}',
                related_id=withdraw.withdraw_id,
                related_type='withdraw'
            )
            
            logger.info(f"提现完成: {withdraw_id}")
            return withdraw
            
        except MemberWithdraw.DoesNotExist:
            logger.error(f"提现记录不存在: {withdraw_id}")
            raise
        except Exception as e:
            logger.error(f"完成提现失败: {str(e)}")
            raise


class MemberRuleService:
    """会员规则管理服务"""
    
    @staticmethod
    def apply_rules(member_id: int, rule_type: str, context: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        """应用会员规则"""
        try:
            member = Member.objects.get(id=member_id)
            context = context or {}
            context['member'] = member
            
            # 获取适用的规则
            rules = MemberRule.objects.filter(
                rule_type=rule_type,
                status='active'
            ).filter(
                models.Q(target_groups__isnull=True) | models.Q(target_groups=member.group),
                models.Q(target_users__isnull=True) | models.Q(target_users=member.user)
            ).order_by('priority', 'sort_order')
            
            results = []
            for rule in rules:
                if rule.is_valid():
                    # 检查规则条件
                    if MemberRuleService.check_conditions(rule.conditions, context):
                        # 执行规则动作
                        action_result = MemberRuleService.execute_actions(rule.actions, context)
                        results.append({
                            'rule': rule,
                            'result': action_result
                        })
            
            logger.info(f"应用规则完成: {member_id} - {rule_type} - {len(results)}条规则")
            return results
            
        except Member.DoesNotExist:
            logger.error(f"会员不存在: {member_id}")
            raise
        except Exception as e:
            logger.error(f"应用规则失败: {str(e)}")
            raise
    
    @staticmethod
    def check_conditions(conditions: Dict[str, Any], context: Dict[str, Any]) -> bool:
        """检查规则条件"""
        # 这里可以实现复杂的条件检查逻辑
        # 例如：积分范围、投注金额、时间条件等
        return True
    
    @staticmethod
    def execute_actions(actions: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """执行规则动作"""
        # 这里可以实现规则动作的执行逻辑
        # 例如：赠送积分、发放奖金、升级会员等
        return {'status': 'success', 'message': '规则执行成功'}
