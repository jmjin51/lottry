"""
权限管理序列化器
"""
from rest_framework import serializers
from .models import PermissionGroup, PermissionRule, UserGroupAccess, UserPermission, PermissionLog


class PermissionGroupSerializer(serializers.ModelSerializer):
    """权限组序列化器"""
    rules_list = serializers.SerializerMethodField()
    children_count = serializers.SerializerMethodField()
    users_count = serializers.SerializerMethodField()
    
    class Meta:
        model = PermissionGroup
        fields = [
            'id', 'name', 'description', 'rules', 'rules_list',
            'status', 'is_super_admin', 'parent', 'sort_order',
            'children_count', 'users_count', 'create_time', 'update_time'
        ]
        read_only_fields = ['create_time', 'update_time']
    
    def get_rules_list(self, obj):
        """获取权限规则列表"""
        return obj.get_rules_list()
    
    def get_children_count(self, obj):
        """获取子组数量"""
        return obj.children.count()
    
    def get_users_count(self, obj):
        """获取用户数量"""
        return obj.usergroupaccess_set.count()
    
    def validate_rules(self, value):
        """验证权限规则"""
        if value:
            try:
                import json
                json.loads(value)
            except json.JSONDecodeError:
                raise serializers.ValidationError('权限规则必须是有效的JSON格式')
        return value


class PermissionRuleSerializer(serializers.ModelSerializer):
    """权限规则序列化器"""
    full_path = serializers.SerializerMethodField()
    parent_title = serializers.SerializerMethodField()
    children_count = serializers.SerializerMethodField()
    
    class Meta:
        model = PermissionRule
        fields = [
            'id', 'name', 'title', 'description', 'module', 'controller', 'action',
            'url', 'method', 'parent', 'parent_title', 'level', 'sort_order',
            'is_menu', 'icon', 'status', 'full_path', 'children_count',
            'create_time', 'update_time'
        ]
        read_only_fields = ['create_time', 'update_time']
    
    def get_full_path(self, obj):
        """获取完整路径"""
        return obj.get_full_path()
    
    def get_parent_title(self, obj):
        """获取父级标题"""
        return obj.parent.title if obj.parent else None
    
    def get_children_count(self, obj):
        """获取子规则数量"""
        return obj.children.count()


class UserGroupAccessSerializer(serializers.ModelSerializer):
    """用户组关系序列化器"""
    username = serializers.CharField(source='user.username', read_only=True)
    group_name = serializers.CharField(source='group.name', read_only=True)
    
    class Meta:
        model = UserGroupAccess
        fields = [
            'id', 'user', 'username', 'group', 'group_name', 'create_time'
        ]
        read_only_fields = ['create_time']


class UserPermissionSerializer(serializers.ModelSerializer):
    """用户权限序列化器"""
    username = serializers.CharField(source='user.username', read_only=True)
    rule_name = serializers.CharField(source='rule.name', read_only=True)
    rule_title = serializers.CharField(source='rule.title', read_only=True)
    
    class Meta:
        model = UserPermission
        fields = [
            'id', 'user', 'username', 'rule', 'rule_name', 'rule_title',
            'granted', 'create_time'
        ]
        read_only_fields = ['create_time']


class PermissionLogSerializer(serializers.ModelSerializer):
    """权限日志序列化器"""
    username = serializers.CharField(source='user.username', read_only=True)
    
    class Meta:
        model = PermissionLog
        fields = [
            'id', 'user', 'username', 'action', 'resource', 'result',
            'ip_address', 'user_agent', 'request_data', 'create_time'
        ]
        read_only_fields = ['create_time']


class PermissionGroupTreeSerializer(serializers.ModelSerializer):
    """权限组树形序列化器"""
    children = serializers.SerializerMethodField()
    
    class Meta:
        model = PermissionGroup
        fields = [
            'id', 'name', 'description', 'status', 'is_super_admin',
            'parent', 'sort_order', 'children'
        ]
    
    def get_children(self, obj):
        """获取子组"""
        children = obj.children.filter(status='active').order_by('sort_order', 'id')
        return PermissionGroupTreeSerializer(children, many=True).data


class PermissionRuleTreeSerializer(serializers.ModelSerializer):
    """权限规则树形序列化器"""
    children = serializers.SerializerMethodField()
    
    class Meta:
        model = PermissionRule
        fields = [
            'id', 'name', 'title', 'module', 'controller', 'action',
            'url', 'method', 'parent', 'level', 'sort_order',
            'is_menu', 'icon', 'status', 'children'
        ]
    
    def get_children(self, obj):
        """获取子规则"""
        children = obj.children.filter(status='active').order_by('level', 'sort_order', 'id')
        return PermissionRuleTreeSerializer(children, many=True).data


class UserPermissionSummarySerializer(serializers.Serializer):
    """用户权限摘要序列化器"""
    user_id = serializers.IntegerField()
    username = serializers.CharField()
    groups = serializers.ListField(child=serializers.CharField())
    rules = serializers.ListField(child=serializers.CharField())
    is_superuser = serializers.BooleanField()
    is_staff = serializers.BooleanField()


class PermissionCheckSerializer(serializers.Serializer):
    """权限检查序列化器"""
    permission = serializers.CharField(max_length=100)
    has_permission = serializers.BooleanField()
    user_id = serializers.IntegerField()
    username = serializers.CharField()


class MenuSerializer(serializers.Serializer):
    """菜单序列化器"""
    id = serializers.IntegerField()
    name = serializers.CharField()
    title = serializers.CharField()
    url = serializers.CharField()
    icon = serializers.CharField()
    parent_id = serializers.IntegerField(allow_null=True)
    level = serializers.IntegerField()
    sort_order = serializers.IntegerField()
    children = serializers.ListField(child=serializers.DictField(), required=False)
