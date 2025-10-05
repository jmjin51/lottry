"""
AI系统序列化器
"""
from rest_framework import serializers
from .models import (
    AIModel, Dataset, Prediction, TrainingJob, Experiment,
    ModelVersion, ModelEvaluation, ModelDeployment, AIMetric, AILog
)


class AIModelSerializer(serializers.ModelSerializer):
    """AI模型序列化器"""
    created_by_username = serializers.CharField(source='created_by.username', read_only=True)
    
    class Meta:
        model = AIModel
        fields = '__all__'
        read_only_fields = ('created_at', 'updated_at')
    
    def validate_model_type(self, value):
        """验证模型类型"""
        valid_types = ['classification', 'regression', 'clustering', 'nlp', 'computer_vision', 'recommendation', 'custom']
        if value not in valid_types:
            raise serializers.ValidationError(f"模型类型必须是以下之一: {', '.join(valid_types)}")
        return value
    
    def validate_framework(self, value):
        """验证框架"""
        valid_frameworks = ['tensorflow', 'pytorch', 'sklearn', 'keras', 'xgboost', 'lightgbm', 'custom']
        if value not in valid_frameworks:
            raise serializers.ValidationError(f"框架必须是以下之一: {', '.join(valid_frameworks)}")
        return value


class DatasetSerializer(serializers.ModelSerializer):
    """数据集序列化器"""
    created_by_username = serializers.CharField(source='created_by.username', read_only=True)
    
    class Meta:
        model = Dataset
        fields = '__all__'
        read_only_fields = ('created_at', 'updated_at')
    
    def validate_dataset_type(self, value):
        """验证数据集类型"""
        valid_types = ['tabular', 'image', 'text', 'audio', 'video', 'time_series', 'custom']
        if value not in valid_types:
            raise serializers.ValidationError(f"数据集类型必须是以下之一: {', '.join(valid_types)}")
        return value
    
    def validate_size(self, value):
        """验证数据集大小"""
        if value <= 0:
            raise serializers.ValidationError("数据集大小必须大于0")
        return value


class PredictionSerializer(serializers.ModelSerializer):
    """预测序列化器"""
    model_name = serializers.CharField(source='model.name', read_only=True)
    created_by_username = serializers.CharField(source='created_by.username', read_only=True)
    
    class Meta:
        model = Prediction
        fields = '__all__'
        read_only_fields = ('created_at', 'updated_at')
    
    def validate_prediction_type(self, value):
        """验证预测类型"""
        valid_types = ['classification', 'regression', 'clustering', 'anomaly_detection', 'forecasting', 'custom']
        if value not in valid_types:
            raise serializers.ValidationError(f"预测类型必须是以下之一: {', '.join(valid_types)}")
        return value


class TrainingJobSerializer(serializers.ModelSerializer):
    """训练任务序列化器"""
    created_by_username = serializers.CharField(source='created_by.username', read_only=True)
    model_name = serializers.CharField(source='model.name', read_only=True)
    dataset_name = serializers.CharField(source='dataset.name', read_only=True)
    
    class Meta:
        model = TrainingJob
        fields = '__all__'
        read_only_fields = ('created_at', 'updated_at', 'started_at', 'completed_at')
    
    def validate_status(self, value):
        """验证训练状态"""
        valid_statuses = ['pending', 'running', 'completed', 'failed', 'cancelled', 'paused']
        if value not in valid_statuses:
            raise serializers.ValidationError(f"训练状态必须是以下之一: {', '.join(valid_statuses)}")
        return value
    
    def validate_epochs(self, value):
        """验证训练轮数"""
        if value <= 0:
            raise serializers.ValidationError("训练轮数必须大于0")
        return value
    
    def validate_batch_size(self, value):
        """验证批次大小"""
        if value <= 0:
            raise serializers.ValidationError("批次大小必须大于0")
        return value


class ExperimentSerializer(serializers.ModelSerializer):
    """实验序列化器"""
    created_by_username = serializers.CharField(source='created_by.username', read_only=True)
    
    class Meta:
        model = Experiment
        fields = '__all__'
        read_only_fields = ('created_at', 'updated_at')
    
    def validate_experiment_type(self, value):
        """验证实验类型"""
        valid_types = ['hyperparameter_tuning', 'model_comparison', 'feature_selection', 'ab_testing', 'custom']
        if value not in valid_types:
            raise serializers.ValidationError(f"实验类型必须是以下之一: {', '.join(valid_types)}")
        return value


class ModelVersionSerializer(serializers.ModelSerializer):
    """模型版本序列化器"""
    model_name = serializers.CharField(source='model.name', read_only=True)
    
    class Meta:
        model = ModelVersion
        fields = '__all__'
        read_only_fields = ('created_at', 'updated_at')
    
    def validate_version(self, value):
        """验证版本号"""
        if not value or not isinstance(value, str):
            raise serializers.ValidationError("版本号不能为空")
        return value


class ModelEvaluationSerializer(serializers.ModelSerializer):
    """模型评估序列化器"""
    model_name = serializers.CharField(source='model.name', read_only=True)
    dataset_name = serializers.CharField(source='dataset.name', read_only=True)
    
    class Meta:
        model = ModelEvaluation
        fields = '__all__'
        read_only_fields = ('created_at', 'updated_at')
    
    def validate_metric_name(self, value):
        """验证指标名称"""
        valid_metrics = ['accuracy', 'precision', 'recall', 'f1_score', 'auc', 'mse', 'mae', 'rmse', 'custom']
        if value not in valid_metrics:
            raise serializers.ValidationError(f"指标名称必须是以下之一: {', '.join(valid_metrics)}")
        return value


class ModelDeploymentSerializer(serializers.ModelSerializer):
    """模型部署序列化器"""
    model_name = serializers.CharField(source='model.name', read_only=True)
    
    class Meta:
        model = ModelDeployment
        fields = '__all__'
        read_only_fields = ('created_at', 'updated_at', 'deployed_at')
    
    def validate_deployment_type(self, value):
        """验证部署类型"""
        valid_types = ['api', 'batch', 'streaming', 'edge', 'cloud', 'custom']
        if value not in valid_types:
            raise serializers.ValidationError(f"部署类型必须是以下之一: {', '.join(valid_types)}")
        return value
    
    def validate_status(self, value):
        """验证部署状态"""
        valid_statuses = ['pending', 'deploying', 'deployed', 'failed', 'updating', 'stopped']
        if value not in valid_statuses:
            raise serializers.ValidationError(f"部署状态必须是以下之一: {', '.join(valid_statuses)}")
        return value


class AIMetricSerializer(serializers.ModelSerializer):
    """AI指标序列化器"""
    model_name = serializers.CharField(source='model.name', read_only=True)
    
    class Meta:
        model = AIMetric
        fields = '__all__'
        read_only_fields = ('timestamp',)
    
    def validate_metric_name(self, value):
        """验证指标名称"""
        valid_metrics = ['accuracy', 'precision', 'recall', 'f1_score', 'auc', 'mse', 'mae', 'rmse', 'latency', 'throughput', 'custom']
        if value not in valid_metrics:
            raise serializers.ValidationError(f"指标名称必须是以下之一: {', '.join(valid_metrics)}")
        return value


class AILogSerializer(serializers.ModelSerializer):
    """AI日志序列化器"""
    model_name = serializers.CharField(source='model.name', read_only=True)
    
    class Meta:
        model = AILog
        fields = '__all__'
        read_only_fields = ('created_at',)
    
    def validate_level(self, value):
        """验证日志级别"""
        valid_levels = ['debug', 'info', 'warning', 'error', 'critical']
        if value not in valid_levels:
            raise serializers.ValidationError(f"日志级别必须是以下之一: {', '.join(valid_levels)}")
        return value


# 创建和更新序列化器
class AIModelCreateSerializer(serializers.ModelSerializer):
    """AI模型创建序列化器"""
    
    class Meta:
        model = AIModel
        fields = ['name', 'description', 'model_type', 'framework', 'architecture', 'parameters', 'version']
    
    def create(self, validated_data):
        validated_data['created_by'] = self.context['request'].user
        return super().create(validated_data)


class DatasetCreateSerializer(serializers.ModelSerializer):
    """数据集创建序列化器"""
    
    class Meta:
        model = Dataset
        fields = ['name', 'description', 'dataset_type', 'size', 'features', 'target_column', 'data_source']
    
    def create(self, validated_data):
        validated_data['created_by'] = self.context['request'].user
        return super().create(validated_data)


class PredictionCreateSerializer(serializers.ModelSerializer):
    """预测创建序列化器"""
    
    class Meta:
        model = Prediction
        fields = ['model', 'input_data', 'prediction_type', 'parameters']
    
    def validate_model(self, value):
        """验证模型是否属于当前用户"""
        if value.created_by != self.context['request'].user:
            raise serializers.ValidationError("您没有权限使用此模型")
        return value
    
    def create(self, validated_data):
        validated_data['created_by'] = self.context['request'].user
        return super().create(validated_data)


class TrainingJobCreateSerializer(serializers.ModelSerializer):
    """训练任务创建序列化器"""
    
    class Meta:
        model = TrainingJob
        fields = ['model', 'dataset', 'epochs', 'batch_size', 'learning_rate', 'optimizer', 'loss_function', 'metrics']
    
    def validate_model(self, value):
        """验证模型是否属于当前用户"""
        if value.created_by != self.context['request'].user:
            raise serializers.ValidationError("您没有权限使用此模型")
        return value
    
    def validate_dataset(self, value):
        """验证数据集是否属于当前用户"""
        if value.created_by != self.context['request'].user:
            raise serializers.ValidationError("您没有权限使用此数据集")
        return value
    
    def create(self, validated_data):
        validated_data['created_by'] = self.context['request'].user
        return super().create(validated_data)


class ExperimentCreateSerializer(serializers.ModelSerializer):
    """实验创建序列化器"""
    
    class Meta:
        model = Experiment
        fields = ['name', 'description', 'experiment_type', 'parameters', 'metrics', 'baseline_model']
    
    def create(self, validated_data):
        validated_data['created_by'] = self.context['request'].user
        return super().create(validated_data)


# 统计序列化器
class AIModelStatsSerializer(serializers.Serializer):
    """AI模型统计序列化器"""
    model_id = serializers.UUIDField()
    model_name = serializers.CharField()
    model_type = serializers.CharField()
    framework = serializers.CharField()
    total_predictions = serializers.IntegerField()
    total_training_jobs = serializers.IntegerField()
    average_accuracy = serializers.FloatField()
    last_activity = serializers.DateTimeField()


class DatasetStatsSerializer(serializers.Serializer):
    """数据集统计序列化器"""
    dataset_id = serializers.UUIDField()
    dataset_name = serializers.CharField()
    dataset_type = serializers.CharField()
    size = serializers.IntegerField()
    features_count = serializers.IntegerField()
    total_training_jobs = serializers.IntegerField()
    average_performance = serializers.FloatField()
    last_activity = serializers.DateTimeField()


class TrainingJobStatsSerializer(serializers.Serializer):
    """训练任务统计序列化器"""
    job_id = serializers.UUIDField()
    job_name = serializers.CharField()
    model_name = serializers.CharField()
    dataset_name = serializers.CharField()
    status = serializers.CharField()
    epochs = serializers.IntegerField()
    batch_size = serializers.IntegerField()
    learning_rate = serializers.FloatField()
    final_accuracy = serializers.FloatField()
    training_time = serializers.DurationField()


class PredictionStatsSerializer(serializers.Serializer):
    """预测统计序列化器"""
    prediction_id = serializers.UUIDField()
    model_name = serializers.CharField()
    prediction_type = serializers.CharField()
    confidence = serializers.FloatField()
    processing_time = serializers.DurationField()
    created_at = serializers.DateTimeField()


class ExperimentStatsSerializer(serializers.Serializer):
    """实验统计序列化器"""
    experiment_id = serializers.UUIDField()
    experiment_name = serializers.CharField()
    experiment_type = serializers.CharField()
    status = serializers.CharField()
    total_runs = serializers.IntegerField()
    best_accuracy = serializers.FloatField()
    average_accuracy = serializers.FloatField()
    created_at = serializers.DateTimeField()
