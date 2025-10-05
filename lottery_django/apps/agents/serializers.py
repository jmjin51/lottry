"""
代理商序列化器
"""
from rest_framework import serializers
from decimal import Decimal
from .models import Agent, AgentLevel, Invitation, Commission, AgentDepositRecord, AgentWithdrawRecord


class AgentLevelSerializer(serializers.ModelSerializer):
    """代理商等级序列化器"""
    
    class Meta:
        model = AgentLevel
        fields = [
            'level_id', 'name', 'level_type', 'level_order',
            'min_deposit', 'min_team_deposit', 'min_team_count', 'min_monthly_deposit',
            'deposit_commission_rate', 'bet_commission_rate', 'win_commission_rate',
            'max_withdraw_amount', 'withdraw_fee_rate', 'daily_withdraw_limit',
            'status', 'description', 'benefits',
            'create_time', 'update_time'
        ]
        read_only_fields = ['level_id', 'create_time', 'update_time']
    
    def validate_level_order(self, value):
        """验证等级排序"""
        if value <= 0:
            raise serializers.ValidationError("等级排序必须大于0")
        return value
    
    def validate_min_deposit(self, value):
        """验证最低充值金额"""
        if value < 0:
            raise serializers.ValidationError("最低充值金额不能为负数")
        return value
    
    def validate_deposit_commission_rate(self, value):
        """验证充值佣金比例"""
        if value < 0 or value > 1:
            raise serializers.ValidationError("充值佣金比例必须在0-1之间")
        return value


class AgentSerializer(serializers.ModelSerializer):
    """代理商序列化器"""
    
    agent_level_name = serializers.CharField(source='agent_level.name', read_only=True)
    agent_level_type = serializers.CharField(source='agent_level.level_type', read_only=True)
    parent_agent_name = serializers.CharField(source='parent_agent.agent_name', read_only=True)
    parent_agent_code = serializers.CharField(source='parent_agent.agent_code', read_only=True)
    
    class Meta:
        model = Agent
        fields = [
            'agent_id', 'user', 'agent_level', 'agent_code', 'agent_name', 'agent_type',
            'contact_person', 'contact_phone', 'contact_email', 'contact_address',
            'status', 'parent_agent', 'invite_code',
            'total_deposit', 'total_withdraw', 'total_bet', 'total_win', 'total_commission',
            'team_count', 'team_total_deposit', 'team_total_bet', 'team_total_win',
            'commission_rate', 'max_withdraw_amount', 'daily_withdraw_limit',
            'auditor', 'audit_comment', 'audit_time',
            'agent_level_name', 'agent_level_type', 'parent_agent_name', 'parent_agent_code',
            'create_time', 'update_time', 'last_active_time'
        ]
        read_only_fields = [
            'agent_id', 'user', 'total_deposit', 'total_withdraw', 'total_bet', 
            'total_win', 'total_commission', 'team_count', 'team_total_deposit', 
            'team_total_bet', 'team_total_win', 'auditor', 'audit_comment', 
            'audit_time', 'create_time', 'update_time', 'last_active_time'
        ]
    
    def validate_agent_code(self, value):
        """验证代理商代码"""
        if not value:
            raise serializers.ValidationError("代理商代码不能为空")
        
        if len(value) < 3 or len(value) > 20:
            raise serializers.ValidationError("代理商代码长度必须在3-20个字符之间")
        
        return value
    
    def validate_agent_name(self, value):
        """验证代理商名称"""
        if not value:
            raise serializers.ValidationError("代理商名称不能为空")
        
        if len(value) < 2 or len(value) > 100:
            raise serializers.ValidationError("代理商名称长度必须在2-100个字符之间")
        
        return value
    
    def validate_invite_code(self, value):
        """验证邀请码"""
        if not value:
            raise serializers.ValidationError("邀请码不能为空")
        
        if len(value) < 6 or len(value) > 20:
            raise serializers.ValidationError("邀请码长度必须在6-20个字符之间")
        
        return value
    
    def validate_commission_rate(self, value):
        """验证佣金比例"""
        if value < 0 or value > 1:
            raise serializers.ValidationError("佣金比例必须在0-1之间")
        return value


class InvitationSerializer(serializers.ModelSerializer):
    """邀请关系序列化器"""
    
    inviter_name = serializers.CharField(source='inviter.agent_name', read_only=True)
    inviter_code = serializers.CharField(source='inviter.agent_code', read_only=True)
    invitee_name = serializers.CharField(source='invitee.username', read_only=True)
    
    class Meta:
        model = Invitation
        fields = [
            'invitation_id', 'inviter', 'invitee', 'invitation_code', 'invitation_type',
            'status', 'inviter_reward', 'invitee_reward', 'remark',
            'inviter_name', 'inviter_code', 'invitee_name',
            'create_time', 'update_time', 'accept_time', 'expire_time'
        ]
        read_only_fields = [
            'invitation_id', 'inviter', 'invitee', 'create_time', 'update_time', 
            'accept_time', 'expire_time'
        ]
    
    def validate_invitation_code(self, value):
        """验证邀请码"""
        if not value:
            raise serializers.ValidationError("邀请码不能为空")
        
        if len(value) < 6 or len(value) > 20:
            raise serializers.ValidationError("邀请码长度必须在6-20个字符之间")
        
        return value
    
    def validate_inviter_reward(self, value):
        """验证邀请人奖励"""
        if value < 0:
            raise serializers.ValidationError("邀请人奖励不能为负数")
        return value
    
    def validate_invitee_reward(self, value):
        """验证被邀请人奖励"""
        if value < 0:
            raise serializers.ValidationError("被邀请人奖励不能为负数")
        return value


class CommissionSerializer(serializers.ModelSerializer):
    """佣金记录序列化器"""
    
    agent_name = serializers.CharField(source='agent.agent_name', read_only=True)
    agent_code = serializers.CharField(source='agent.agent_code', read_only=True)
    related_user_name = serializers.CharField(source='related_user.username', read_only=True)
    
    class Meta:
        model = Commission
        fields = [
            'commission_id', 'agent', 'commission_type', 'amount', 'rate', 'base_amount',
            'status', 'related_id', 'related_type', 'related_user',
            'settle_time', 'settle_remark', 'remark',
            'agent_name', 'agent_code', 'related_user_name',
            'create_time', 'update_time'
        ]
        read_only_fields = [
            'commission_id', 'agent', 'create_time', 'update_time', 'settle_time'
        ]
    
    def validate_amount(self, value):
        """验证佣金金额"""
        if value <= 0:
            raise serializers.ValidationError("佣金金额必须大于0")
        return value
    
    def validate_rate(self, value):
        """验证佣金比例"""
        if value < 0 or value > 1:
            raise serializers.ValidationError("佣金比例必须在0-1之间")
        return value
    
    def validate_base_amount(self, value):
        """验证基础金额"""
        if value <= 0:
            raise serializers.ValidationError("基础金额必须大于0")
        return value


class AgentDepositRecordSerializer(serializers.ModelSerializer):
    """代理商充值记录序列化器"""
    
    agent_name = serializers.CharField(source='agent.agent_name', read_only=True)
    agent_code = serializers.CharField(source='agent.agent_code', read_only=True)
    
    class Meta:
        model = AgentDepositRecord
        fields = [
            'record_id', 'agent', 'amount', 'status', 'related_id', 'related_type', 'remark',
            'agent_name', 'agent_code',
            'create_time', 'update_time', 'success_time'
        ]
        read_only_fields = [
            'record_id', 'agent', 'create_time', 'update_time', 'success_time'
        ]
    
    def validate_amount(self, value):
        """验证充值金额"""
        if value <= 0:
            raise serializers.ValidationError("充值金额必须大于0")
        return value


class AgentWithdrawRecordSerializer(serializers.ModelSerializer):
    """代理商提现记录序列化器"""
    
    agent_name = serializers.CharField(source='agent.agent_name', read_only=True)
    agent_code = serializers.CharField(source='agent.agent_code', read_only=True)
    
    class Meta:
        model = AgentWithdrawRecord
        fields = [
            'record_id', 'agent', 'amount', 'status', 'related_id', 'related_type', 'remark',
            'agent_name', 'agent_code',
            'create_time', 'update_time', 'success_time'
        ]
        read_only_fields = [
            'record_id', 'agent', 'create_time', 'update_time', 'success_time'
        ]
    
    def validate_amount(self, value):
        """验证提现金额"""
        if value <= 0:
            raise serializers.ValidationError("提现金额必须大于0")
        return value


# 创建和更新序列化器
class AgentCreateSerializer(serializers.ModelSerializer):
    """代理商创建序列化器"""
    
    class Meta:
        model = Agent
        fields = [
            'agent_name', 'agent_code', 'agent_type',
            'contact_person', 'contact_phone', 'contact_email', 'contact_address',
            'invite_code', 'commission_rate', 'max_withdraw_amount', 'daily_withdraw_limit'
        ]
    
    def validate_agent_code(self, value):
        """验证代理商代码唯一性"""
        if Agent.objects.filter(agent_code=value).exists():
            raise serializers.ValidationError("代理商代码已存在")
        return value
    
    def validate_invite_code(self, value):
        """验证邀请码唯一性"""
        if Agent.objects.filter(invite_code=value).exists():
            raise serializers.ValidationError("邀请码已存在")
        return value


class AgentUpdateSerializer(serializers.ModelSerializer):
    """代理商更新序列化器"""
    
    class Meta:
        model = Agent
        fields = [
            'agent_name', 'contact_person', 'contact_phone', 'contact_email', 'contact_address',
            'commission_rate', 'max_withdraw_amount', 'daily_withdraw_limit'
        ]
    
    def validate_commission_rate(self, value):
        """验证佣金比例"""
        if value < 0 or value > 1:
            raise serializers.ValidationError("佣金比例必须在0-1之间")
        return value


class AgentLevelCreateSerializer(serializers.ModelSerializer):
    """代理商等级创建序列化器"""
    
    class Meta:
        model = AgentLevel
        fields = [
            'name', 'level_type', 'level_order',
            'min_deposit', 'min_team_deposit', 'min_team_count', 'min_monthly_deposit',
            'deposit_commission_rate', 'bet_commission_rate', 'win_commission_rate',
            'max_withdraw_amount', 'withdraw_fee_rate', 'daily_withdraw_limit',
            'status', 'description', 'benefits'
        ]
    
    def validate_name(self, value):
        """验证等级名称唯一性"""
        if AgentLevel.objects.filter(name=value).exists():
            raise serializers.ValidationError("等级名称已存在")
        return value
    
    def validate_level_order(self, value):
        """验证等级排序唯一性"""
        if AgentLevel.objects.filter(level_order=value).exists():
            raise serializers.ValidationError("等级排序已存在")
        return value


class AgentLevelUpdateSerializer(serializers.ModelSerializer):
    """代理商等级更新序列化器"""
    
    class Meta:
        model = AgentLevel
        fields = [
            'name', 'level_type', 'level_order',
            'min_deposit', 'min_team_deposit', 'min_team_count', 'min_monthly_deposit',
            'deposit_commission_rate', 'bet_commission_rate', 'win_commission_rate',
            'max_withdraw_amount', 'withdraw_fee_rate', 'daily_withdraw_limit',
            'status', 'description', 'benefits'
        ]
    
    def validate_name(self, value):
        """验证等级名称唯一性（排除当前实例）"""
        if AgentLevel.objects.filter(name=value).exclude(pk=self.instance.pk).exists():
            raise serializers.ValidationError("等级名称已存在")
        return value
    
    def validate_level_order(self, value):
        """验证等级排序唯一性（排除当前实例）"""
        if AgentLevel.objects.filter(level_order=value).exclude(pk=self.instance.pk).exists():
            raise serializers.ValidationError("等级排序已存在")
        return value


class InvitationCreateSerializer(serializers.ModelSerializer):
    """邀请关系创建序列化器"""
    
    class Meta:
        model = Invitation
        fields = [
            'invitee', 'invitation_code', 'invitation_type',
            'inviter_reward', 'invitee_reward', 'remark', 'expire_time'
        ]
    
    def validate_invitation_code(self, value):
        """验证邀请码唯一性"""
        if Invitation.objects.filter(invitation_code=value).exists():
            raise serializers.ValidationError("邀请码已存在")
        return value


class CommissionCreateSerializer(serializers.ModelSerializer):
    """佣金记录创建序列化器"""
    
    class Meta:
        model = Commission
        fields = [
            'agent', 'commission_type', 'amount', 'rate', 'base_amount',
            'related_id', 'related_type', 'related_user', 'remark'
        ]
    
    def validate(self, attrs):
        """验证佣金计算"""
        amount = attrs.get('amount')
        rate = attrs.get('rate')
        base_amount = attrs.get('base_amount')
        
        if amount and rate and base_amount:
            expected_amount = base_amount * rate
            if abs(amount - expected_amount) > Decimal('0.01'):
                raise serializers.ValidationError("佣金金额计算错误")
        
        return attrs


# 查询序列化器
class AgentQuerySerializer(serializers.Serializer):
    """代理商查询序列化器"""
    status = serializers.CharField(required=False)
    agent_type = serializers.CharField(required=False)
    agent_level = serializers.CharField(required=False)
    parent_agent = serializers.CharField(required=False)
    search = serializers.CharField(required=False)
    page = serializers.IntegerField(default=1, min_value=1)
    page_size = serializers.IntegerField(default=20, min_value=1, max_value=100)


class CommissionQuerySerializer(serializers.Serializer):
    """佣金查询序列化器"""
    agent = serializers.CharField(required=False)
    commission_type = serializers.CharField(required=False)
    status = serializers.CharField(required=False)
    start_date = serializers.DateTimeField(required=False)
    end_date = serializers.DateTimeField(required=False)
    page = serializers.IntegerField(default=1, min_value=1)
    page_size = serializers.IntegerField(default=20, min_value=1, max_value=100)


class InvitationQuerySerializer(serializers.Serializer):
    """邀请关系查询序列化器"""
    inviter = serializers.CharField(required=False)
    invitee = serializers.CharField(required=False)
    invitation_type = serializers.CharField(required=False)
    status = serializers.CharField(required=False)
    start_date = serializers.DateTimeField(required=False)
    end_date = serializers.DateTimeField(required=False)
    page = serializers.IntegerField(default=1, min_value=1)
    page_size = serializers.IntegerField(default=20, min_value=1, max_value=100)
