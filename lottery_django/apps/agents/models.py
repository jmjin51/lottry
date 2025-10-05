"""
代理商相关模型
"""
import uuid
from decimal import Decimal
from django.db import models
from django.utils import timezone
from django.core.exceptions import ValidationError
from django.contrib.auth import get_user_model
from django.db.models import F, Sum, ExpressionWrapper, DecimalField, Q, Count

User = get_user_model()


class AgentLevel(models.Model):
    """
    代理商等级模型
    """
    LEVEL_TYPE_CHOICES = [
        ('bronze', '青铜'),
        ('silver', '白银'),
        ('gold', '黄金'),
        ('platinum', '铂金'),
        ('diamond', '钻石'),
        ('crown', '皇冠'),
        ('custom', '自定义'),
    ]
    
    level_id = models.UUIDField(default=uuid.uuid4, unique=True, verbose_name='等级ID')
    name = models.CharField(max_length=50, unique=True, verbose_name='等级名称')
    level_type = models.CharField(max_length=20, choices=LEVEL_TYPE_CHOICES, verbose_name='等级类型')
    level_order = models.PositiveIntegerField(verbose_name='等级排序')
    
    # 等级条件
    min_deposit = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal('0.00'), verbose_name='最低充值金额')
    min_team_deposit = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal('0.00'), verbose_name='最低团队充值金额')
    min_team_count = models.PositiveIntegerField(default=0, verbose_name='最低团队人数')
    min_monthly_deposit = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal('0.00'), verbose_name='最低月充值金额')
    
    # 佣金比例
    deposit_commission_rate = models.DecimalField(max_digits=5, decimal_places=4, default=Decimal('0.0000'), verbose_name='充值佣金比例')
    bet_commission_rate = models.DecimalField(max_digits=5, decimal_places=4, default=Decimal('0.0000'), verbose_name='投注佣金比例')
    win_commission_rate = models.DecimalField(max_digits=5, decimal_places=4, default=Decimal('0.0000'), verbose_name='中奖佣金比例')
    
    # 等级特权
    max_withdraw_amount = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal('0.00'), verbose_name='最大提现金额')
    withdraw_fee_rate = models.DecimalField(max_digits=5, decimal_places=4, default=Decimal('0.0000'), verbose_name='提现手续费率')
    daily_withdraw_limit = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal('0.00'), verbose_name='日提现限额')
    
    # 等级状态
    status = models.CharField(max_length=20, choices=[
        ('active', '启用'),
        ('inactive', '禁用'),
    ], default='active', verbose_name='状态')
    
    # 等级描述
    description = models.TextField(blank=True, verbose_name='等级描述')
    benefits = models.JSONField(default=dict, verbose_name='等级特权')
    
    # 时间信息
    create_time = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    update_time = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        db_table = 'agents_agent_level'
        verbose_name = '代理商等级'
        verbose_name_plural = '代理商等级'
        ordering = ['level_order']
        indexes = [
            models.Index(fields=['level_type', 'status']),
            models.Index(fields=['level_order']),
            models.Index(fields=['status']),
        ]
    
    def __str__(self):
        return f"{self.name} ({self.get_level_type_display()})"
    
    def clean(self):
        if self.level_order <= 0:
            raise ValidationError("等级排序必须大于0")
        
        if self.min_deposit < 0:
            raise ValidationError("最低充值金额不能为负数")
        
        if self.min_team_deposit < 0:
            raise ValidationError("最低团队充值金额不能为负数")
        
        if self.min_team_count < 0:
            raise ValidationError("最低团队人数不能为负数")
        
        if self.min_monthly_deposit < 0:
            raise ValidationError("最低月充值金额不能为负数")
        
        if self.deposit_commission_rate < 0 or self.deposit_commission_rate > 1:
            raise ValidationError("充值佣金比例必须在0-1之间")
        
        if self.bet_commission_rate < 0 or self.bet_commission_rate > 1:
            raise ValidationError("投注佣金比例必须在0-1之间")
        
        if self.win_commission_rate < 0 or self.win_commission_rate > 1:
            raise ValidationError("中奖佣金比例必须在0-1之间")
        
        if self.max_withdraw_amount < 0:
            raise ValidationError("最大提现金额不能为负数")
        
        if self.withdraw_fee_rate < 0 or self.withdraw_fee_rate > 1:
            raise ValidationError("提现手续费率必须在0-1之间")
        
        if self.daily_withdraw_limit < 0:
            raise ValidationError("日提现限额不能为负数")
    
    def is_active(self):
        """判断等级是否启用"""
        return self.status == 'active'
    
    def can_upgrade(self, agent):
        """判断代理商是否可以升级到此等级"""
        if not self.is_active():
            return False
        
        # 检查充值金额
        if agent.total_deposit < self.min_deposit:
            return False
        
        # 检查团队充值金额
        if agent.team_total_deposit < self.min_team_deposit:
            return False
        
        # 检查团队人数
        if agent.team_count < self.min_team_count:
            return False
        
        # 检查月充值金额
        from django.utils import timezone
        from datetime import timedelta
        one_month_ago = timezone.now() - timedelta(days=30)
        monthly_deposit = agent.agent_deposit_records.filter(
            create_time__gte=one_month_ago
        ).aggregate(total=Sum('amount'))['total'] or Decimal('0.00')
        
        if monthly_deposit < self.min_monthly_deposit:
            return False
        
        return True


class Agent(models.Model):
    """
    代理商模型
    """
    AGENT_STATUS_CHOICES = [
        ('pending', '待审核'),
        ('active', '正常'),
        ('suspended', '暂停'),
        ('disabled', '禁用'),
        ('rejected', '已拒绝'),
    ]
    
    AGENT_TYPE_CHOICES = [
        ('individual', '个人代理'),
        ('company', '企业代理'),
        ('platform', '平台代理'),
    ]
    
    agent_id = models.UUIDField(default=uuid.uuid4, unique=True, verbose_name='代理商ID')
    user = models.OneToOneField(User, on_delete=models.CASCADE, verbose_name='用户')
    agent_level = models.ForeignKey(AgentLevel, on_delete=models.SET_NULL, null=True, blank=True, verbose_name='代理商等级')
    
    # 代理商信息
    agent_code = models.CharField(max_length=20, unique=True, verbose_name='代理商代码')
    agent_name = models.CharField(max_length=100, verbose_name='代理商名称')
    agent_type = models.CharField(max_length=20, choices=AGENT_TYPE_CHOICES, default='individual', verbose_name='代理商类型')
    
    # 联系信息
    contact_person = models.CharField(max_length=50, verbose_name='联系人')
    contact_phone = models.CharField(max_length=20, verbose_name='联系电话')
    contact_email = models.EmailField(verbose_name='联系邮箱')
    contact_address = models.TextField(blank=True, verbose_name='联系地址')
    
    # 代理商状态
    status = models.CharField(max_length=20, choices=AGENT_STATUS_CHOICES, default='pending', verbose_name='状态')
    
    # 邀请关系
    parent_agent = models.ForeignKey('self', on_delete=models.SET_NULL, null=True, blank=True, related_name='child_agents', verbose_name='上级代理商')
    invite_code = models.CharField(max_length=20, unique=True, verbose_name='邀请码')
    
    # 代理商统计
    total_deposit = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal('0.00'), verbose_name='总充值')
    total_withdraw = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal('0.00'), verbose_name='总提现')
    total_bet = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal('0.00'), verbose_name='总投注')
    total_win = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal('0.00'), verbose_name='总中奖')
    total_commission = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal('0.00'), verbose_name='总佣金')
    
    # 团队统计
    team_count = models.PositiveIntegerField(default=0, verbose_name='团队人数')
    team_total_deposit = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal('0.00'), verbose_name='团队总充值')
    team_total_bet = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal('0.00'), verbose_name='团队总投注')
    team_total_win = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal('0.00'), verbose_name='团队总中奖')
    
    # 代理商配置
    commission_rate = models.DecimalField(max_digits=5, decimal_places=4, default=Decimal('0.0000'), verbose_name='佣金比例')
    max_withdraw_amount = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal('0.00'), verbose_name='最大提现金额')
    daily_withdraw_limit = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal('0.00'), verbose_name='日提现限额')
    
    # 审核信息
    auditor = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='audited_agents', verbose_name='审核人员')
    audit_comment = models.TextField(blank=True, verbose_name='审核意见')
    audit_time = models.DateTimeField(null=True, blank=True, verbose_name='审核时间')
    
    # 时间信息
    create_time = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    update_time = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    last_active_time = models.DateTimeField(null=True, blank=True, verbose_name='最后活跃时间')
    
    class Meta:
        db_table = 'agents_agent'
        verbose_name = '代理商'
        verbose_name_plural = '代理商'
        ordering = ['-create_time']
        indexes = [
            models.Index(fields=['agent_code']),
            models.Index(fields=['invite_code']),
            models.Index(fields=['status']),
            models.Index(fields=['agent_type']),
            models.Index(fields=['parent_agent']),
            models.Index(fields=['agent_level']),
            models.Index(fields=['create_time']),
            models.Index(fields=['last_active_time']),
        ]
    
    def __str__(self):
        return f"{self.agent_name} ({self.agent_code})"
    
    def clean(self):
        if not self.agent_code:
            raise ValidationError("代理商代码不能为空")
        
        if not self.agent_name:
            raise ValidationError("代理商名称不能为空")
        
        if not self.invite_code:
            raise ValidationError("邀请码不能为空")
        
        if self.total_deposit < 0:
            raise ValidationError("总充值不能为负数")
        
        if self.total_withdraw < 0:
            raise ValidationError("总提现不能为负数")
        
        if self.total_bet < 0:
            raise ValidationError("总投注不能为负数")
        
        if self.total_win < 0:
            raise ValidationError("总中奖不能为负数")
        
        if self.total_commission < 0:
            raise ValidationError("总佣金不能为负数")
        
        if self.team_count < 0:
            raise ValidationError("团队人数不能为负数")
        
        if self.team_total_deposit < 0:
            raise ValidationError("团队总充值不能为负数")
        
        if self.team_total_bet < 0:
            raise ValidationError("团队总投注不能为负数")
        
        if self.team_total_win < 0:
            raise ValidationError("团队总中奖不能为负数")
        
        if self.commission_rate < 0 or self.commission_rate > 1:
            raise ValidationError("佣金比例必须在0-1之间")
        
        if self.max_withdraw_amount < 0:
            raise ValidationError("最大提现金额不能为负数")
        
        if self.daily_withdraw_limit < 0:
            raise ValidationError("日提现限额不能为负数")
    
    def is_active(self):
        """判断代理商是否正常"""
        return self.status == 'active'
    
    def is_pending(self):
        """判断代理商是否待审核"""
        return self.status == 'pending'
    
    def is_suspended(self):
        """判断代理商是否暂停"""
        return self.status == 'suspended'
    
    def is_disabled(self):
        """判断代理商是否禁用"""
        return self.status == 'disabled'
    
    def is_rejected(self):
        """判断代理商是否已拒绝"""
        return self.status == 'rejected'
    
    def can_withdraw(self, amount):
        """判断是否可以提现"""
        if not self.is_active():
            return False
        
        if amount <= 0:
            return False
        
        if self.max_withdraw_amount > 0 and amount > self.max_withdraw_amount:
            return False
        
        # 检查日提现限额
        from django.utils import timezone
        from datetime import timedelta
        today = timezone.now().date()
        today_withdraw = self.agent_withdraw_records.filter(
            create_time__date=today,
            status='success'
        ).aggregate(total=Sum('amount'))['total'] or Decimal('0.00')
        
        if self.daily_withdraw_limit > 0 and today_withdraw + amount > self.daily_withdraw_limit:
            return False
        
        return True
    
    def get_team_agents(self):
        """获取团队代理商"""
        return Agent.objects.filter(parent_agent=self)
    
    def get_all_team_agents(self):
        """获取所有下级代理商（递归）"""
        all_agents = []
        direct_agents = self.get_team_agents()
        
        for agent in direct_agents:
            all_agents.append(agent)
            all_agents.extend(agent.get_all_team_agents())
        
        return all_agents
    
    def update_team_statistics(self):
        """更新团队统计"""
        team_agents = self.get_all_team_agents()
        
        self.team_count = len(team_agents)
        self.team_total_deposit = sum(agent.total_deposit for agent in team_agents)
        self.team_total_bet = sum(agent.total_bet for agent in team_agents)
        self.team_total_win = sum(agent.total_win for agent in team_agents)
        
        self.save(update_fields=['team_count', 'team_total_deposit', 'team_total_bet', 'team_total_win'])
    
    def approve(self, auditor, comment=''):
        """审核通过"""
        if not self.is_pending():
            return False
        
        try:
            self.auditor = auditor
            self.status = 'active'
            self.audit_comment = comment
            self.audit_time = timezone.now()
            self.save(update_fields=['auditor', 'status', 'audit_comment', 'audit_time'])
            
            return True
        except Exception:
            return False
    
    def reject(self, auditor, comment=''):
        """审核拒绝"""
        if not self.is_pending():
            return False
        
        try:
            self.auditor = auditor
            self.status = 'rejected'
            self.audit_comment = comment
            self.audit_time = timezone.now()
            self.save(update_fields=['auditor', 'status', 'audit_comment', 'audit_time'])
            
            return True
        except Exception:
            return False
    
    def suspend(self, auditor, comment=''):
        """暂停代理商"""
        if not self.is_active():
            return False
        
        try:
            self.auditor = auditor
            self.status = 'suspended'
            self.audit_comment = comment
            self.audit_time = timezone.now()
            self.save(update_fields=['auditor', 'status', 'audit_comment', 'audit_time'])
            
            return True
        except Exception:
            return False
    
    def disable(self, auditor, comment=''):
        """禁用代理商"""
        if not self.is_active():
            return False
        
        try:
            self.auditor = auditor
            self.status = 'disabled'
            self.audit_comment = comment
            self.audit_time = timezone.now()
            self.save(update_fields=['auditor', 'status', 'audit_comment', 'audit_time'])
            
            return True
        except Exception:
            return False


class Invitation(models.Model):
    """
    邀请关系模型
    """
    INVITATION_STATUS_CHOICES = [
        ('pending', '待处理'),
        ('accepted', '已接受'),
        ('rejected', '已拒绝'),
        ('expired', '已过期'),
    ]
    
    invitation_id = models.UUIDField(default=uuid.uuid4, unique=True, verbose_name='邀请ID')
    inviter = models.ForeignKey(Agent, on_delete=models.CASCADE, related_name='sent_invitations', verbose_name='邀请人')
    invitee = models.ForeignKey(User, on_delete=models.CASCADE, related_name='received_invitations', verbose_name='被邀请人')
    
    # 邀请信息
    invitation_code = models.CharField(max_length=20, verbose_name='邀请码')
    invitation_type = models.CharField(max_length=20, choices=[
        ('agent', '代理商邀请'),
        ('user', '用户邀请'),
    ], default='user', verbose_name='邀请类型')
    
    # 邀请状态
    status = models.CharField(max_length=20, choices=INVITATION_STATUS_CHOICES, default='pending', verbose_name='状态')
    
    # 邀请奖励
    inviter_reward = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal('0.00'), verbose_name='邀请人奖励')
    invitee_reward = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal('0.00'), verbose_name='被邀请人奖励')
    
    # 备注信息
    remark = models.TextField(blank=True, verbose_name='备注')
    
    # 时间信息
    create_time = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    update_time = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    accept_time = models.DateTimeField(null=True, blank=True, verbose_name='接受时间')
    expire_time = models.DateTimeField(null=True, blank=True, verbose_name='过期时间')
    
    class Meta:
        db_table = 'agents_invitation'
        verbose_name = '邀请关系'
        verbose_name_plural = '邀请关系'
        ordering = ['-create_time']
        indexes = [
            models.Index(fields=['inviter', 'invitation_type']),
            models.Index(fields=['invitee', 'status']),
            models.Index(fields=['invitation_code']),
            models.Index(fields=['status', 'create_time']),
            models.Index(fields=['expire_time']),
        ]
    
    def __str__(self):
        return f"Invitation {self.invitation_id} - {self.inviter.agent_name} -> {self.invitee.username}"
    
    def clean(self):
        if self.inviter_reward < 0:
            raise ValidationError("邀请人奖励不能为负数")
        
        if self.invitee_reward < 0:
            raise ValidationError("被邀请人奖励不能为负数")
    
    def is_pending(self):
        """判断是否待处理"""
        return self.status == 'pending'
    
    def is_accepted(self):
        """判断是否已接受"""
        return self.status == 'accepted'
    
    def is_rejected(self):
        """判断是否已拒绝"""
        return self.status == 'rejected'
    
    def is_expired(self):
        """判断是否已过期"""
        return self.status == 'expired'
    
    def can_accept(self):
        """判断是否可以接受"""
        return self.status == 'pending' and (not self.expire_time or timezone.now() < self.expire_time)
    
    def can_reject(self):
        """判断是否可以拒绝"""
        return self.status == 'pending'
    
    def accept(self):
        """接受邀请"""
        if not self.can_accept():
            return False
        
        try:
            self.status = 'accepted'
            self.accept_time = timezone.now()
            self.save(update_fields=['status', 'accept_time'])
            
            return True
        except Exception:
            return False
    
    def reject(self):
        """拒绝邀请"""
        if not self.can_reject():
            return False
        
        try:
            self.status = 'rejected'
            self.save(update_fields=['status'])
            
            return True
        except Exception:
            return False
    
    def expire(self):
        """过期邀请"""
        if self.status != 'pending':
            return False
        
        try:
            self.status = 'expired'
            self.save(update_fields=['status'])
            
            return True
        except Exception:
            return False


class Commission(models.Model):
    """
    佣金记录模型
    """
    COMMISSION_TYPE_CHOICES = [
        ('deposit', '充值佣金'),
        ('bet', '投注佣金'),
        ('win', '中奖佣金'),
        ('invitation', '邀请佣金'),
        ('bonus', '奖金佣金'),
        ('follow_commission', '跟单佣金'),
        ('group_buying_commission', '合买佣金'),
        ('platform_commission', '平台佣金'),
        ('other', '其他'),
    ]
    
    COMMISSION_STATUS_CHOICES = [
        ('pending', '待结算'),
        ('settled', '已结算'),
        ('cancelled', '已取消'),
    ]
    
    commission_id = models.UUIDField(default=uuid.uuid4, unique=True, verbose_name='佣金ID')
    agent = models.ForeignKey(Agent, on_delete=models.CASCADE, verbose_name='代理商')
    
    # 佣金信息
    commission_type = models.CharField(max_length=30, choices=COMMISSION_TYPE_CHOICES, verbose_name='佣金类型')
    amount = models.DecimalField(max_digits=15, decimal_places=2, verbose_name='佣金金额')
    rate = models.DecimalField(max_digits=5, decimal_places=4, verbose_name='佣金比例')
    base_amount = models.DecimalField(max_digits=15, decimal_places=2, verbose_name='基础金额')
    
    # 佣金状态
    status = models.CharField(max_length=20, choices=COMMISSION_STATUS_CHOICES, default='pending', verbose_name='状态')
    
    # 关联信息
    related_id = models.CharField(max_length=200, blank=True, verbose_name='关联ID')
    related_type = models.CharField(max_length=50, blank=True, verbose_name='关联类型')
    related_user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, verbose_name='关联用户')
    
    # 结算信息
    settle_time = models.DateTimeField(null=True, blank=True, verbose_name='结算时间')
    settle_remark = models.TextField(blank=True, verbose_name='结算备注')
    
    # 备注信息
    remark = models.TextField(blank=True, verbose_name='备注')
    
    # 时间信息
    create_time = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    update_time = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        db_table = 'agents_commission'
        verbose_name = '佣金记录'
        verbose_name_plural = '佣金记录'
        ordering = ['-create_time']
        indexes = [
            models.Index(fields=['agent', 'commission_type']),
            models.Index(fields=['commission_type', 'status']),
            models.Index(fields=['status', 'create_time']),
            models.Index(fields=['related_id', 'related_type']),
            models.Index(fields=['related_user']),
            models.Index(fields=['create_time']),
            models.Index(fields=['settle_time']),
        ]
    
    def __str__(self):
        return f"Commission {self.commission_id} - {self.agent.agent_name} - {self.amount}"
    
    def clean(self):
        if self.amount <= 0:
            raise ValidationError("佣金金额必须大于0")
        
        if self.rate < 0 or self.rate > 1:
            raise ValidationError("佣金比例必须在0-1之间")
        
        if self.base_amount <= 0:
            raise ValidationError("基础金额必须大于0")
    
    def is_pending(self):
        """判断是否待结算"""
        return self.status == 'pending'
    
    def is_settled(self):
        """判断是否已结算"""
        return self.status == 'settled'
    
    def is_cancelled(self):
        """判断是否已取消"""
        return self.status == 'cancelled'
    
    def can_settle(self):
        """判断是否可以结算"""
        return self.status == 'pending'
    
    def can_cancel(self):
        """判断是否可以取消"""
        return self.status == 'pending'
    
    def settle(self, remark=''):
        """结算佣金"""
        if not self.can_settle():
            return False
        
        try:
            self.status = 'settled'
            self.settle_time = timezone.now()
            self.settle_remark = remark
            self.save(update_fields=['status', 'settle_time', 'settle_remark'])
            
            # 更新代理商总佣金
            self.agent.total_commission += self.amount
            self.agent.save(update_fields=['total_commission'])
            
            return True
        except Exception:
            return False
    
    def cancel(self, remark=''):
        """取消佣金"""
        if not self.can_cancel():
            return False
        
        try:
            self.status = 'cancelled'
            self.settle_remark = remark
            self.save(update_fields=['status', 'settle_remark'])
            
            return True
        except Exception:
            return False


class AgentDepositRecord(models.Model):
    """
    代理商充值记录模型
    """
    DEPOSIT_STATUS_CHOICES = [
        ('pending', '待处理'),
        ('success', '成功'),
        ('failed', '失败'),
    ]
    
    record_id = models.UUIDField(default=uuid.uuid4, unique=True, verbose_name='记录ID')
    agent = models.ForeignKey(Agent, on_delete=models.CASCADE, verbose_name='代理商')
    
    # 充值信息
    amount = models.DecimalField(max_digits=15, decimal_places=2, verbose_name='充值金额')
    status = models.CharField(max_length=20, choices=DEPOSIT_STATUS_CHOICES, default='pending', verbose_name='状态')
    
    # 关联信息
    related_id = models.CharField(max_length=200, blank=True, verbose_name='关联ID')
    related_type = models.CharField(max_length=50, blank=True, verbose_name='关联类型')
    
    # 备注信息
    remark = models.TextField(blank=True, verbose_name='备注')
    
    # 时间信息
    create_time = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    update_time = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    success_time = models.DateTimeField(null=True, blank=True, verbose_name='成功时间')
    
    class Meta:
        db_table = 'agents_agent_deposit_record'
        verbose_name = '代理商充值记录'
        verbose_name_plural = '代理商充值记录'
        ordering = ['-create_time']
        indexes = [
            models.Index(fields=['agent', 'status']),
            models.Index(fields=['status', 'create_time']),
            models.Index(fields=['related_id', 'related_type']),
            models.Index(fields=['create_time']),
        ]
    
    def __str__(self):
        return f"AgentDepositRecord {self.record_id} - {self.agent.agent_name} - {self.amount}"
    
    def clean(self):
        if self.amount <= 0:
            raise ValidationError("充值金额必须大于0")
    
    def is_successful(self):
        """判断是否成功"""
        return self.status == 'success'
    
    def is_failed(self):
        """判断是否失败"""
        return self.status == 'failed'
    
    def is_pending(self):
        """判断是否待处理"""
        return self.status == 'pending'


class AgentWithdrawRecord(models.Model):
    """
    代理商提现记录模型
    """
    WITHDRAW_STATUS_CHOICES = [
        ('pending', '待审核'),
        ('approved', '已通过'),
        ('processing', '处理中'),
        ('success', '成功'),
        ('failed', '失败'),
        ('cancelled', '已取消'),
    ]
    
    record_id = models.UUIDField(default=uuid.uuid4, unique=True, verbose_name='记录ID')
    agent = models.ForeignKey(Agent, on_delete=models.CASCADE, verbose_name='代理商')
    
    # 提现信息
    amount = models.DecimalField(max_digits=15, decimal_places=2, verbose_name='提现金额')
    status = models.CharField(max_length=20, choices=WITHDRAW_STATUS_CHOICES, default='pending', verbose_name='状态')
    
    # 关联信息
    related_id = models.CharField(max_length=200, blank=True, verbose_name='关联ID')
    related_type = models.CharField(max_length=50, blank=True, verbose_name='关联类型')
    
    # 备注信息
    remark = models.TextField(blank=True, verbose_name='备注')
    
    # 时间信息
    create_time = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    update_time = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    success_time = models.DateTimeField(null=True, blank=True, verbose_name='成功时间')
    
    class Meta:
        db_table = 'agents_agent_withdraw_record'
        verbose_name = '代理商提现记录'
        verbose_name_plural = '代理商提现记录'
        ordering = ['-create_time']
        indexes = [
            models.Index(fields=['agent', 'status']),
            models.Index(fields=['status', 'create_time']),
            models.Index(fields=['related_id', 'related_type']),
            models.Index(fields=['create_time']),
        ]
    
    def __str__(self):
        return f"AgentWithdrawRecord {self.record_id} - {self.agent.agent_name} - {self.amount}"
    
    def clean(self):
        if self.amount <= 0:
            raise ValidationError("提现金额必须大于0")
    
    def is_successful(self):
        """判断是否成功"""
        return self.status == 'success'
    
    def is_failed(self):
        """判断是否失败"""
        return self.status == 'failed'
    
    def is_pending(self):
        """判断是否待审核"""
        return self.status == 'pending'
    
    def is_approved(self):
        """判断是否已通过"""
        return self.status == 'approved'
    
    def is_cancelled(self):
        """判断是否已取消"""
        return self.status == 'cancelled'
