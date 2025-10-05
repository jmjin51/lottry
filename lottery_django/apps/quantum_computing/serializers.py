"""
量子计算序列化器
"""
from rest_framework import serializers
from .models import (
    QuantumProcessor, QuantumAlgorithm, QuantumCircuit, QuantumJob,
    QuantumGate, QuantumState, QuantumError, QuantumMetric, QuantumLog
)


class QuantumProcessorSerializer(serializers.ModelSerializer):
    """量子处理器序列化器"""
    created_by_username = serializers.CharField(source='created_by.username', read_only=True)
    
    class Meta:
        model = QuantumProcessor
        fields = '__all__'
        read_only_fields = ('created_at', 'updated_at', 'last_seen')
    
    def validate_qubit_count(self, value):
        """验证量子比特数量"""
        if value <= 0:
            raise serializers.ValidationError("量子比特数量必须大于0")
        if value > 1000:
            raise serializers.ValidationError("量子比特数量不能超过1000")
        return value
    
    def validate_coherence_time(self, value):
        """验证相干时间"""
        if value <= 0:
            raise serializers.ValidationError("相干时间必须大于0")
        return value
    
    def validate_gate_fidelity(self, value):
        """验证门保真度"""
        if not (0 <= value <= 1):
            raise serializers.ValidationError("门保真度必须在0到1之间")
        return value


class QuantumAlgorithmSerializer(serializers.ModelSerializer):
    """量子算法序列化器"""
    created_by_username = serializers.CharField(source='created_by.username', read_only=True)
    
    class Meta:
        model = QuantumAlgorithm
        fields = '__all__'
        read_only_fields = ('created_at', 'updated_at')
    
    def validate_algorithm_type(self, value):
        """验证算法类型"""
        valid_types = ['optimization', 'simulation', 'machine_learning', 'cryptography']
        if value not in valid_types:
            raise serializers.ValidationError(f"算法类型必须是以下之一: {', '.join(valid_types)}")
        return value


class QuantumCircuitSerializer(serializers.ModelSerializer):
    """量子电路序列化器"""
    algorithm_name = serializers.CharField(source='algorithm.name', read_only=True)
    processor_name = serializers.CharField(source='processor.name', read_only=True)
    
    class Meta:
        model = QuantumCircuit
        fields = '__all__'
        read_only_fields = ('created_at', 'updated_at')
    
    def validate_qubit_count(self, value):
        """验证量子比特数量"""
        if value <= 0:
            raise serializers.ValidationError("量子比特数量必须大于0")
        return value
    
    def validate_depth(self, value):
        """验证电路深度"""
        if value < 0:
            raise serializers.ValidationError("电路深度不能为负数")
        return value


class QuantumJobSerializer(serializers.ModelSerializer):
    """量子任务序列化器"""
    created_by_username = serializers.CharField(source='created_by.username', read_only=True)
    circuit_name = serializers.CharField(source='circuit.name', read_only=True)
    processor_name = serializers.CharField(source='processor.name', read_only=True)
    
    class Meta:
        model = QuantumJob
        fields = '__all__'
        read_only_fields = ('created_at', 'updated_at', 'started_at', 'completed_at')
    
    def validate_shots(self, value):
        """验证测量次数"""
        if value <= 0:
            raise serializers.ValidationError("测量次数必须大于0")
        if value > 1000000:
            raise serializers.ValidationError("测量次数不能超过1000000")
        return value


class QuantumGateSerializer(serializers.ModelSerializer):
    """量子门序列化器"""
    
    class Meta:
        model = QuantumGate
        fields = '__all__'
        read_only_fields = ('created_at', 'updated_at')
    
    def validate_gate_type(self, value):
        """验证门类型"""
        valid_types = ['h', 'x', 'y', 'z', 'cx', 'cz', 'ry', 'rz', 'rx', 'measure']
        if value not in valid_types:
            raise serializers.ValidationError(f"门类型必须是以下之一: {', '.join(valid_types)}")
        return value


class QuantumStateSerializer(serializers.ModelSerializer):
    """量子状态序列化器"""
    job_name = serializers.CharField(source='job.name', read_only=True)
    
    class Meta:
        model = QuantumState
        fields = '__all__'
        read_only_fields = ('created_at', 'updated_at')


class QuantumErrorSerializer(serializers.ModelSerializer):
    """量子错误序列化器"""
    processor_name = serializers.CharField(source='processor.name', read_only=True)
    
    class Meta:
        model = QuantumError
        fields = '__all__'
        read_only_fields = ('created_at', 'updated_at')
    
    def validate_severity(self, value):
        """验证严重程度"""
        valid_severities = ['low', 'medium', 'high', 'critical']
        if value not in valid_severities:
            raise serializers.ValidationError(f"严重程度必须是以下之一: {', '.join(valid_severities)}")
        return value


class QuantumMetricSerializer(serializers.ModelSerializer):
    """量子指标序列化器"""
    processor_name = serializers.CharField(source='processor.name', read_only=True)
    
    class Meta:
        model = QuantumMetric
        fields = '__all__'
        read_only_fields = ('timestamp',)


class QuantumLogSerializer(serializers.ModelSerializer):
    """量子日志序列化器"""
    processor_name = serializers.CharField(source='processor.name', read_only=True)
    
    class Meta:
        model = QuantumLog
        fields = '__all__'
        read_only_fields = ('created_at',)
    
    def validate_level(self, value):
        """验证日志级别"""
        valid_levels = ['debug', 'info', 'warning', 'error', 'critical']
        if value not in valid_levels:
            raise serializers.ValidationError(f"日志级别必须是以下之一: {', '.join(valid_levels)}")
        return value


# 创建和更新序列化器
class QuantumProcessorCreateSerializer(serializers.ModelSerializer):
    """量子处理器创建序列化器"""
    
    class Meta:
        model = QuantumProcessor
        fields = ['name', 'description', 'qubit_count', 'coherence_time', 'gate_fidelity', 'capabilities', 'status']
    
    def create(self, validated_data):
        validated_data['created_by'] = self.context['request'].user
        return super().create(validated_data)


class QuantumAlgorithmCreateSerializer(serializers.ModelSerializer):
    """量子算法创建序列化器"""
    
    class Meta:
        model = QuantumAlgorithm
        fields = ['name', 'description', 'algorithm_type', 'parameters', 'code', 'version']
    
    def create(self, validated_data):
        validated_data['created_by'] = self.context['request'].user
        return super().create(validated_data)


class QuantumCircuitCreateSerializer(serializers.ModelSerializer):
    """量子电路创建序列化器"""
    
    class Meta:
        model = QuantumCircuit
        fields = ['name', 'description', 'algorithm', 'processor', 'qubit_count', 'depth', 'gates', 'circuit_data']
    
    def validate_algorithm(self, value):
        """验证算法是否属于当前用户"""
        if value.created_by != self.context['request'].user:
            raise serializers.ValidationError("您没有权限使用此算法")
        return value
    
    def validate_processor(self, value):
        """验证处理器是否属于当前用户"""
        if value.created_by != self.context['request'].user:
            raise serializers.ValidationError("您没有权限使用此处理器")
        return value


class QuantumJobCreateSerializer(serializers.ModelSerializer):
    """量子任务创建序列化器"""
    
    class Meta:
        model = QuantumJob
        fields = ['name', 'description', 'circuit', 'shots', 'parameters', 'priority']
    
    def validate_circuit(self, value):
        """验证电路是否属于当前用户"""
        if value.algorithm.created_by != self.context['request'].user:
            raise serializers.ValidationError("您没有权限使用此电路")
        return value
    
    def create(self, validated_data):
        validated_data['created_by'] = self.context['request'].user
        validated_data['processor'] = validated_data['circuit'].processor
        return super().create(validated_data)


# 统计序列化器
class QuantumProcessorStatsSerializer(serializers.Serializer):
    """量子处理器统计序列化器"""
    processor_id = serializers.UUIDField()
    processor_name = serializers.CharField()
    total_jobs = serializers.IntegerField()
    completed_jobs = serializers.IntegerField()
    failed_jobs = serializers.IntegerField()
    average_execution_time = serializers.FloatField()
    success_rate = serializers.FloatField()


class QuantumAlgorithmStatsSerializer(serializers.Serializer):
    """量子算法统计序列化器"""
    algorithm_id = serializers.UUIDField()
    algorithm_name = serializers.CharField()
    algorithm_type = serializers.CharField()
    total_circuits = serializers.IntegerField()
    total_jobs = serializers.IntegerField()
    average_execution_time = serializers.FloatField()
    success_rate = serializers.FloatField()
