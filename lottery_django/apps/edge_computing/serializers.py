"""
边缘计算序列化器
"""
from rest_framework import serializers
from .models import (
    EdgeNode, EdgeApplication, EdgeTask, EdgeModel, EdgeData,
    EdgeNetwork, EdgeConnection, EdgeMetric, EdgeLog
)


class EdgeNodeSerializer(serializers.ModelSerializer):
    """边缘节点序列化器"""
    owner_username = serializers.CharField(source='owner.username', read_only=True)
    
    class Meta:
        model = EdgeNode
        fields = '__all__'
        read_only_fields = ('created_at', 'updated_at', 'last_seen')
    
    def validate_node_type(self, value):
        """验证节点类型"""
        valid_types = ['server', 'gateway', 'edge_device', 'mobile', 'embedded', 'custom']
        if value not in valid_types:
            raise serializers.ValidationError(f"节点类型必须是以下之一: {', '.join(valid_types)}")
        return value
    
    def validate_status(self, value):
        """验证节点状态"""
        valid_statuses = ['online', 'offline', 'maintenance', 'error', 'unknown']
        if value not in valid_statuses:
            raise serializers.ValidationError(f"节点状态必须是以下之一: {', '.join(valid_statuses)}")
        return value
    
    def validate_cpu_cores(self, value):
        """验证CPU核心数"""
        if value <= 0:
            raise serializers.ValidationError("CPU核心数必须大于0")
        return value
    
    def validate_memory_gb(self, value):
        """验证内存大小"""
        if value <= 0:
            raise serializers.ValidationError("内存大小必须大于0")
        return value


class EdgeApplicationSerializer(serializers.ModelSerializer):
    """边缘应用序列化器"""
    node_name = serializers.CharField(source='node.name', read_only=True)
    
    class Meta:
        model = EdgeApplication
        fields = '__all__'
        read_only_fields = ('created_at', 'updated_at', 'container_id', 'pod_name')
    
    def validate_deployment_type(self, value):
        """验证部署类型"""
        valid_types = ['docker', 'kubernetes', 'native', 'container']
        if value not in valid_types:
            raise serializers.ValidationError(f"部署类型必须是以下之一: {', '.join(valid_types)}")
        return value
    
    def validate_status(self, value):
        """验证应用状态"""
        valid_statuses = ['pending', 'deploying', 'running', 'stopped', 'failed', 'updating']
        if value not in valid_statuses:
            raise serializers.ValidationError(f"应用状态必须是以下之一: {', '.join(valid_statuses)}")
        return value


class EdgeTaskSerializer(serializers.ModelSerializer):
    """边缘任务序列化器"""
    created_by_username = serializers.CharField(source='created_by.username', read_only=True)
    assigned_node_name = serializers.CharField(source='assigned_node.name', read_only=True)
    
    class Meta:
        model = EdgeTask
        fields = '__all__'
        read_only_fields = ('created_at', 'updated_at', 'started_at', 'completed_at')
    
    def validate_task_type(self, value):
        """验证任务类型"""
        valid_types = ['computation', 'data_processing', 'inference', 'training', 'monitoring', 'custom']
        if value not in valid_types:
            raise serializers.ValidationError(f"任务类型必须是以下之一: {', '.join(valid_types)}")
        return value
    
    def validate_priority(self, value):
        """验证任务优先级"""
        valid_priorities = ['low', 'normal', 'high', 'critical']
        if value not in valid_priorities:
            raise serializers.ValidationError(f"任务优先级必须是以下之一: {', '.join(valid_priorities)}")
        return value
    
    def validate_status(self, value):
        """验证任务状态"""
        valid_statuses = ['pending', 'scheduled', 'running', 'completed', 'failed', 'cancelled']
        if value not in valid_statuses:
            raise serializers.ValidationError(f"任务状态必须是以下之一: {', '.join(valid_statuses)}")
        return value


class EdgeModelSerializer(serializers.ModelSerializer):
    """边缘模型序列化器"""
    node_name = serializers.CharField(source='node.name', read_only=True)
    
    class Meta:
        model = EdgeModel
        fields = '__all__'
        read_only_fields = ('created_at', 'updated_at')
    
    def validate_model_type(self, value):
        """验证模型类型"""
        valid_types = ['tensorflow', 'pytorch', 'onnx', 'tflite', 'custom']
        if value not in valid_types:
            raise serializers.ValidationError(f"模型类型必须是以下之一: {', '.join(valid_types)}")
        return value
    
    def validate_status(self, value):
        """验证模型状态"""
        valid_statuses = ['pending', 'deploying', 'deployed', 'failed', 'updating']
        if value not in valid_statuses:
            raise serializers.ValidationError(f"模型状态必须是以下之一: {', '.join(valid_statuses)}")
        return value


class EdgeDataSerializer(serializers.ModelSerializer):
    """边缘数据序列化器"""
    node_name = serializers.CharField(source='node.name', read_only=True)
    
    class Meta:
        model = EdgeData
        fields = '__all__'
        read_only_fields = ('created_at', 'updated_at')
    
    def validate_processing_type(self, value):
        """验证处理类型"""
        valid_types = ['filtering', 'aggregation', 'transformation', 'analysis', 'inference', 'custom']
        if value not in valid_types:
            raise serializers.ValidationError(f"处理类型必须是以下之一: {', '.join(valid_types)}")
        return value
    
    def validate_status(self, value):
        """验证数据状态"""
        valid_statuses = ['pending', 'processing', 'processed', 'failed', 'archived']
        if value not in valid_statuses:
            raise serializers.ValidationError(f"数据状态必须是以下之一: {', '.join(valid_statuses)}")
        return value


class EdgeNetworkSerializer(serializers.ModelSerializer):
    """边缘网络序列化器"""
    owner_username = serializers.CharField(source='owner.username', read_only=True)
    node_count = serializers.SerializerMethodField()
    
    class Meta:
        model = EdgeNetwork
        fields = '__all__'
        read_only_fields = ('created_at', 'updated_at')
    
    def get_node_count(self, obj):
        """获取节点数量"""
        return obj.connections.count()
    
    def validate_network_type(self, value):
        """验证网络类型"""
        valid_types = ['mesh', 'star', 'tree', 'bus', 'ring', 'custom']
        if value not in valid_types:
            raise serializers.ValidationError(f"网络类型必须是以下之一: {', '.join(valid_types)}")
        return value


class EdgeConnectionSerializer(serializers.ModelSerializer):
    """边缘连接序列化器"""
    network_name = serializers.CharField(source='network.name', read_only=True)
    node_name = serializers.CharField(source='node.name', read_only=True)
    from_node_name = serializers.CharField(source='from_node.name', read_only=True)
    
    class Meta:
        model = EdgeConnection
        fields = '__all__'
        read_only_fields = ('created_at', 'updated_at')
    
    def validate_connection_type(self, value):
        """验证连接类型"""
        valid_types = ['wired', 'wireless', 'cellular', 'satellite', 'fiber', 'custom']
        if value not in valid_types:
            raise serializers.ValidationError(f"连接类型必须是以下之一: {', '.join(valid_types)}")
        return value
    
    def validate_bandwidth(self, value):
        """验证带宽"""
        if value < 0:
            raise serializers.ValidationError("带宽不能为负数")
        return value
    
    def validate_latency(self, value):
        """验证延迟"""
        if value < 0:
            raise serializers.ValidationError("延迟不能为负数")
        return value


class EdgeMetricSerializer(serializers.ModelSerializer):
    """边缘指标序列化器"""
    node_name = serializers.CharField(source='node.name', read_only=True)
    
    class Meta:
        model = EdgeMetric
        fields = '__all__'
        read_only_fields = ('timestamp',)
    
    def validate_metric_name(self, value):
        """验证指标名称"""
        valid_names = ['cpu_usage', 'memory_usage', 'disk_usage', 'network_usage', 'temperature', 'power_consumption', 'custom']
        if value not in valid_names:
            raise serializers.ValidationError(f"指标名称必须是以下之一: {', '.join(valid_names)}")
        return value


class EdgeLogSerializer(serializers.ModelSerializer):
    """边缘日志序列化器"""
    node_name = serializers.CharField(source='node.name', read_only=True)
    
    class Meta:
        model = EdgeLog
        fields = '__all__'
        read_only_fields = ('created_at',)
    
    def validate_level(self, value):
        """验证日志级别"""
        valid_levels = ['debug', 'info', 'warning', 'error', 'critical']
        if value not in valid_levels:
            raise serializers.ValidationError(f"日志级别必须是以下之一: {', '.join(valid_levels)}")
        return value


# 创建和更新序列化器
class EdgeNodeCreateSerializer(serializers.ModelSerializer):
    """边缘节点创建序列化器"""
    
    class Meta:
        model = EdgeNode
        fields = ['name', 'description', 'node_type', 'ip_address', 'port', 'cpu_cores', 'memory_gb', 'storage_gb', 'capabilities', 'status']
    
    def create(self, validated_data):
        validated_data['owner'] = self.context['request'].user
        return super().create(validated_data)


class EdgeApplicationCreateSerializer(serializers.ModelSerializer):
    """边缘应用创建序列化器"""
    
    class Meta:
        model = EdgeApplication
        fields = ['name', 'description', 'node', 'deployment_type', 'source_path', 'port', 'environment', 'requirements']
    
    def validate_node(self, value):
        """验证节点是否属于当前用户"""
        if value.owner != self.context['request'].user:
            raise serializers.ValidationError("您没有权限在此节点上部署应用")
        return value


class EdgeTaskCreateSerializer(serializers.ModelSerializer):
    """边缘任务创建序列化器"""
    
    class Meta:
        model = EdgeTask
        fields = ['name', 'description', 'task_type', 'parameters', 'requirements', 'priority', 'deadline']
    
    def create(self, validated_data):
        validated_data['created_by'] = self.context['request'].user
        return super().create(validated_data)


class EdgeModelCreateSerializer(serializers.ModelSerializer):
    """边缘模型创建序列化器"""
    
    class Meta:
        model = EdgeModel
        fields = ['name', 'description', 'node', 'model_type', 'version', 'model_data', 'config']
    
    def validate_node(self, value):
        """验证节点是否属于当前用户"""
        if value.owner != self.context['request'].user:
            raise serializers.ValidationError("您没有权限在此节点上部署模型")
        return value


class EdgeDataCreateSerializer(serializers.ModelSerializer):
    """边缘数据创建序列化器"""
    
    class Meta:
        model = EdgeData
        fields = ['name', 'description', 'node', 'data_type', 'raw_data', 'processing_type', 'parameters']
    
    def validate_node(self, value):
        """验证节点是否属于当前用户"""
        if value.owner != self.context['request'].user:
            raise serializers.ValidationError("您没有权限在此节点上处理数据")
        return value


class EdgeNetworkCreateSerializer(serializers.ModelSerializer):
    """边缘网络创建序列化器"""
    
    class Meta:
        model = EdgeNetwork
        fields = ['name', 'description', 'network_type', 'topology', 'capabilities']
    
    def create(self, validated_data):
        validated_data['owner'] = self.context['request'].user
        return super().create(validated_data)


# 统计序列化器
class EdgeNodeStatsSerializer(serializers.Serializer):
    """边缘节点统计序列化器"""
    node_id = serializers.UUIDField()
    node_name = serializers.CharField()
    node_type = serializers.CharField()
    status = serializers.CharField()
    total_applications = serializers.IntegerField()
    total_tasks = serializers.IntegerField()
    total_models = serializers.IntegerField()
    cpu_usage = serializers.FloatField()
    memory_usage = serializers.FloatField()
    last_activity = serializers.DateTimeField()


class EdgeApplicationStatsSerializer(serializers.Serializer):
    """边缘应用统计序列化器"""
    application_id = serializers.UUIDField()
    application_name = serializers.CharField()
    deployment_type = serializers.CharField()
    status = serializers.CharField()
    uptime = serializers.DurationField()
    resource_usage = serializers.DictField()
    performance_metrics = serializers.DictField()


class EdgeTaskStatsSerializer(serializers.Serializer):
    """边缘任务统计序列化器"""
    task_id = serializers.UUIDField()
    task_name = serializers.CharField()
    task_type = serializers.CharField()
    status = serializers.CharField()
    execution_time = serializers.DurationField()
    resource_consumption = serializers.DictField()
    success_rate = serializers.FloatField()


class EdgeNetworkStatsSerializer(serializers.Serializer):
    """边缘网络统计序列化器"""
    network_id = serializers.UUIDField()
    network_name = serializers.CharField()
    network_type = serializers.CharField()
    total_nodes = serializers.IntegerField()
    total_connections = serializers.IntegerField()
    average_latency = serializers.FloatField()
    total_bandwidth = serializers.FloatField()
    network_health = serializers.FloatField()
