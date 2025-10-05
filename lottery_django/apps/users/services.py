"""
用户服务层 - 整合用户和会员功能
"""
from django.db import transaction
from django.utils import timezone
from django.core.exceptions import ValidationError
from decimal import Decimal
import uuid
from .models import (
    User, UserGroup, UserBalance, UserPoints, UserDetail, 
    UserLog, UserWithdraw, UserMoneyLog
)


class UserService:
    """用户服务"""
    
    @staticmethod
    def create_user(username, email=None, mobile=None, password=None, **extra_fields):
        """创建用户"""
        with transaction.atomic():
            # 生成邀请码
            invitation_code = UserService._generate_invitation_code()
            
            user = User.objects.create_user(
                username=username,
                email=email,
                mobile=mobile,
                password=password,
                invitation_code=invitation_code,
                **extra_fields
            )
            
            # 创建默认余额
            UserBalance.objects.create(
                user=user,
                balance_type='main',
                amount=Decimal('0.00')
            )
            
            # 创建用户详情
            UserDetail.objects.create(user=user)
            
            return user
    
    @staticmethod
    def _generate_invitation_code():
        """生成邀请码"""
        while True:
            code = str(uuid.uuid4())[:8].upper()
            if not User.objects.filter(invitation_code=code).exists():
                return code
    
    @staticmethod
    def update_user_profile(user, **data):
        """更新用户资料"""
        allowed_fields = [
            'nickname', 'avatar', 'gender', 'birthday', 'motto',
            'real_name', 'id_card_number', 'mobile', 'email'
        ]
        
        for field in allowed_fields:
            if field in data:
                setattr(user, field, data[field])
        
        user.save()
        return user
    
    @staticmethod
    def change_password(user, old_password, new_password):
        """修改密码"""
        if not user.check_password(old_password):
            raise ValidationError('原密码错误')
        
        user.set_password(new_password)
        user.save()
        
        # 记录日志
        UserLog.objects.create(
            user=user,
            log_type='password_change',
            description='用户修改密码',
            ip_address=user.last_login_ip
        )
        
        return True
    
    @staticmethod
    def get_user_balance(user, balance_type='main'):
        """获取用户余额"""
        try:
            balance = UserBalance.objects.get(user=user, balance_type=balance_type)
            return balance.amount
        except UserBalance.DoesNotExist:
            return Decimal('0.00')
    
    @staticmethod
    def update_user_balance(user, amount, balance_type='main', transaction_type='manual', description=''):
        """更新用户余额"""
        with transaction.atomic():
            balance, created = UserBalance.objects.get_or_create(
                user=user, 
                balance_type=balance_type,
                defaults={'amount': Decimal('0.00')}
            )
            
            old_amount = balance.amount
            balance.amount += amount
            balance.save()
            
            # 记录资金流水
            UserMoneyLog.objects.create(
                user=user,
                balance_type=balance_type,
                transaction_type=transaction_type,
                amount=amount,
                old_balance=old_amount,
                new_balance=balance.amount,
                description=description
            )
            
            return balance.amount
    
    @staticmethod
    def add_points(user, points, point_type='activity', description=''):
        """增加用户积分"""
        user.points += points
        user.save()
        
        UserPoints.objects.create(
            user=user,
            points=points,
            point_type=point_type,
            description=description,
            current_points=user.points
        )
        
        return user.points
    
    @staticmethod
    def subtract_points(user, points, point_type='exchange', description=''):
        """扣除用户积分"""
        if user.points < points:
            raise ValidationError("积分不足")
        
        user.points -= points
        user.save()
        
        UserPoints.objects.create(
            user=user,
            points=-points,
            point_type=point_type,
            description=description,
            current_points=user.points
        )
        
        return user.points
    
    @staticmethod
    def check_level_upgrade(user):
        """检查用户等级升级"""
        if not user.group:
            return False
        
        current_group = user.group
        next_group = UserGroup.objects.filter(
            min_points__gt=current_group.min_points,
            status='active'
        ).order_by('min_points').first()
        
        if next_group and user.points >= next_group.min_points:
            user.group = next_group
            user.level = next_group.level
            user.upgraded_at = timezone.now()
            user.save()
            
            # 记录升级日志
            UserLog.objects.create(
                user=user,
                log_type='group_change',
                description=f'用户升级到 {next_group.name}',
                ip_address=user.last_login_ip
            )
            
            return True
        
        return False


class UserGroupService:
    """用户分组服务"""
    
    @staticmethod
    def create_group(name, level, **data):
        """创建用户分组"""
        group = UserGroup.objects.create(
            name=name,
            level=level,
            **data
        )
        return group
    
    @staticmethod
    def update_group(group, **data):
        """更新用户分组"""
        allowed_fields = [
            'name', 'level', 'description', 'status',
            'min_points', 'max_points', 'upgrade_points',
            'discount_rate', 'bonus_rate', 'withdraw_limit', 'daily_bet_limit',
            'free_withdraw_count', 'priority_support', 'exclusive_games'
        ]
        
        for field in allowed_fields:
            if field in data:
                setattr(group, field, data[field])
        
        group.save()
        return group
    
    @staticmethod
    def get_group_by_level(level):
        """根据等级获取分组"""
        try:
            return UserGroup.objects.get(level=level, status='active')
        except UserGroup.DoesNotExist:
            return None
    
    @staticmethod
    def get_available_groups():
        """获取可用分组列表"""
        return UserGroup.objects.filter(status='active').order_by('min_points')


class UserWithdrawService:
    """用户提现服务"""
    
    @staticmethod
    def create_withdraw_request(user, amount, payment_method, **data):
        """创建提现申请"""
        # 检查用户余额
        balance = UserService.get_user_balance(user)
        if balance < amount:
            raise ValidationError('余额不足')
        
        # 检查提现限额
        if user.group and amount > user.group.withdraw_limit:
            raise ValidationError(f'提现金额超过限额 {user.group.withdraw_limit}')
        
        withdraw = UserWithdraw.objects.create(
            user=user,
            amount=amount,
            payment_method=payment_method,
            **data
        )
        
        # 记录日志
        UserLog.objects.create(
            user=user,
            log_type='withdraw',
            description=f'申请提现 {amount} 元',
            ip_address=user.last_login_ip
        )
        
        return withdraw
    
    @staticmethod
    def approve_withdraw(withdraw, reviewer):
        """批准提现申请"""
        if withdraw.status != 'pending':
            raise ValidationError('只能批准待审核的提现申请')
        
        with transaction.atomic():
            # 冻结用户余额
            UserService.update_user_balance(
                user=withdraw.user,
                amount=-withdraw.amount,
                balance_type='main',
                transaction_type='withdraw',
                description=f'提现冻结 {withdraw.amount} 元'
            )
            
            # 更新提现状态
            withdraw.status = 'approved'
            withdraw.reviewer = reviewer
            withdraw.reviewed_at = timezone.now()
            withdraw.save()
            
            # 记录日志
            UserLog.objects.create(
                user=withdraw.user,
                log_type='withdraw',
                description=f'提现申请已批准',
                ip_address=reviewer.last_login_ip
            )
        
        return withdraw
    
    @staticmethod
    def reject_withdraw(withdraw, reviewer, reject_reason):
        """拒绝提现申请"""
        if withdraw.status != 'pending':
            raise ValidationError('只能拒绝待审核的提现申请')
        
        withdraw.status = 'rejected'
        withdraw.reviewer = reviewer
        withdraw.reviewed_at = timezone.now()
        withdraw.reject_reason = reject_reason
        withdraw.save()
        
        # 记录日志
        UserLog.objects.create(
            user=withdraw.user,
            log_type='withdraw',
            description=f'提现申请被拒绝: {reject_reason}',
            ip_address=reviewer.last_login_ip
        )
        
        return withdraw
    
    @staticmethod
    def complete_withdraw(withdraw, processor, transaction_id):
        """完成提现处理"""
        if withdraw.status != 'approved':
            raise ValidationError('只能处理已批准的提现申请')
        
        withdraw.status = 'completed'
        withdraw.processor = processor
        withdraw.processed_at = timezone.now()
        withdraw.transaction_id = transaction_id
        withdraw.save()
        
        # 记录日志
        UserLog.objects.create(
            user=withdraw.user,
            log_type='withdraw',
            description=f'提现已完成，交易号: {transaction_id}',
            ip_address=processor.last_login_ip
        )
        
        return withdraw


class UserLogService:
    """用户日志服务"""
    
    @staticmethod
    def create_log(user, log_type, description, ip_address=None, device_info=None):
        """创建用户日志"""
        return UserLog.objects.create(
            user=user,
            log_type=log_type,
            description=description,
            ip_address=ip_address,
            device_info=device_info
        )
    
    @staticmethod
    def get_user_logs(user, log_type=None, limit=50):
        """获取用户日志"""
        queryset = UserLog.objects.filter(user=user)
        
        if log_type:
            queryset = queryset.filter(log_type=log_type)
        
        return queryset.order_by('-created_at')[:limit]
    
    @staticmethod
    def get_logs_by_type(log_type, limit=100):
        """根据类型获取日志"""
        return UserLog.objects.filter(log_type=log_type).order_by('-created_at')[:limit]
