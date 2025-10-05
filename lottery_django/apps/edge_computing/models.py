"""
边缘计算系统模型
"""
from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone
import uuid
import json

User = get_user_model()


class EdgeNode(models.Model):
    """边缘节点"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200, verbose_name='边缘节点名称')
    description = models.TextField(verbose_name='边缘节点描述')
    
    # 节点信息
    node_id = models.CharField(max_length=100, unique=True, verbose_name='节点ID')
    node_type = models.CharField(max_length=50, verbose_name='节点类型', choices=[
        ('gateway', '网关节点'),
        ('compute', '计算节点'),
        ('storage', '存储节点'),
        ('sensor', '传感器节点'),
        ('actuator', '执行器节点'),
        ('hybrid', '混合节点'),
        ('custom', '自定义节点'),
    ])
    
    # 节点配置
    ip_address = models.GenericIPAddressField(verbose_name='IP地址')
    port = models.IntegerField(default=8080, verbose_name='端口')
    protocol = models.CharField(max_length=20, verbose_name='协议', choices=[
        ('http', 'HTTP'),
        ('https', 'HTTPS'),
        ('mqtt', 'MQTT'),
        ('coap', 'CoAP'),
        ('websocket', 'WebSocket'),
        ('tcp', 'TCP'),
        ('udp', 'UDP'),
    ], default='http')
    
    # 节点状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('online', '在线'),
        ('offline', '离线'),
        ('maintenance', '维护中'),
        ('error', '错误'),
        ('sleeping', '休眠'),
    ], default='offline')
    
    # 节点位置
    location = models.CharField(max_length=200, verbose_name='位置')
    latitude = models.FloatField(null=True, blank=True, verbose_name='纬度')
    longitude = models.FloatField(null=True, blank=True, verbose_name='经度')
    altitude = models.FloatField(null=True, blank=True, verbose_name='海拔')
    
    # 节点配置
    config = models.JSONField(default=dict, verbose_name='节点配置')
    capabilities = models.JSONField(default=list, verbose_name='节点能力')
    
    # 时间信息
    last_seen = models.DateTimeField(null=True, blank=True, verbose_name='最后在线时间')
    registered_at = models.DateTimeField(auto_now_add=True, verbose_name='注册时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    # 创建者
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_edge_nodes', verbose_name='创建者')
    
    class Meta:
        verbose_name = '边缘节点'
        verbose_name_plural = '边缘节点'
        ordering = ['-registered_at']
        indexes = [
            models.Index(fields=['node_type', 'status']),
            models.Index(fields=['status', 'last_seen']),
            models.Index(fields=['created_by', 'registered_at']),
        ]


class EdgeApplication(models.Model):
    """边缘应用"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    node = models.ForeignKey(EdgeNode, on_delete=models.CASCADE, related_name='edge_applications')
    
    # 应用信息
    name = models.CharField(max_length=200, verbose_name='应用名称')
    description = models.TextField(verbose_name='应用描述')
    app_type = models.CharField(max_length=50, verbose_name='应用类型', choices=[
        ('data_processing', '数据处理'),
        ('machine_learning', '机器学习'),
        ('image_processing', '图像处理'),
        ('video_processing', '视频处理'),
        ('audio_processing', '音频处理'),
        ('sensor_fusion', '传感器融合'),
        ('control_system', '控制系统'),
        ('monitoring', '监控系统'),
        ('custom', '自定义应用'),
    ])
    
    # 应用配置
    version = models.CharField(max_length=50, verbose_name='版本')
    config = models.JSONField(default=dict, verbose_name='应用配置')
    parameters = models.JSONField(default=dict, verbose_name='应用参数')
    
    # 应用状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('draft', '草稿'),
        ('deployed', '已部署'),
        ('running', '运行中'),
        ('stopped', '已停止'),
        ('error', '错误'),
    ], default='draft')
    
    # 应用资源
    cpu_usage = models.FloatField(default=0, verbose_name='CPU使用率(%)')
    memory_usage = models.FloatField(default=0, verbose_name='内存使用率(%)')
    disk_usage = models.FloatField(default=0, verbose_name='磁盘使用率(%)')
    network_usage = models.FloatField(default=0, verbose_name='网络使用率(%)')
    
    # 时间信息
    deployed_at = models.DateTimeField(null=True, blank=True, verbose_name='部署时间')
    started_at = models.DateTimeField(null=True, blank=True, verbose_name='启动时间')
    stopped_at = models.DateTimeField(null=True, blank=True, verbose_name='停止时间')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '边缘应用'
        verbose_name_plural = '边缘应用'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['node', 'app_type']),
            models.Index(fields=['status', 'deployed_at']),
        ]


class EdgeTask(models.Model):
    """边缘任务"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    application = models.ForeignKey(EdgeApplication, on_delete=models.CASCADE, related_name='edge_tasks')
    
    # 任务信息
    name = models.CharField(max_length=200, verbose_name='任务名称')
    description = models.TextField(verbose_name='任务描述')
    task_type = models.CharField(max_length=50, verbose_name='任务类型', choices=[
        ('data_processing', '数据处理'),
        ('model_inference', '模型推理'),
        ('image_analysis', '图像分析'),
        ('video_analysis', '视频分析'),
        ('audio_analysis', '音频分析'),
        ('sensor_data', '传感器数据'),
        ('control_command', '控制命令'),
        ('monitoring', '监控任务'),
        ('custom', '自定义任务'),
    ])
    
    # 任务配置
    input_data = models.JSONField(default=dict, verbose_name='输入数据')
    output_format = models.JSONField(default=dict, verbose_name='输出格式')
    task_config = models.JSONField(default=dict, verbose_name='任务配置')
    
    # 任务状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('pending', '待处理'),
        ('processing', '处理中'),
        ('completed', '已完成'),
        ('failed', '失败'),
        ('cancelled', '已取消'),
    ], default='pending')
    
    # 任务结果
    result = models.JSONField(default=dict, verbose_name='任务结果')
    confidence = models.FloatField(null=True, blank=True, verbose_name='置信度')
    processing_time = models.FloatField(null=True, blank=True, verbose_name='处理时间(秒)')
    
    # 时间信息
    started_at = models.DateTimeField(null=True, blank=True, verbose_name='开始时间')
    completed_at = models.DateTimeField(null=True, blank=True, verbose_name='完成时间')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '边缘任务'
        verbose_name_plural = '边缘任务'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['application', 'task_type']),
            models.Index(fields=['status', 'started_at']),
        ]


class EdgeModel(models.Model):
    """边缘模型"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    application = models.ForeignKey(EdgeApplication, on_delete=models.CASCADE, related_name='edge_models')
    
    # 模型信息
    name = models.CharField(max_length=200, verbose_name='模型名称')
    description = models.TextField(verbose_name='模型描述')
    model_type = models.CharField(max_length=50, verbose_name='模型类型', choices=[
        ('classification', '分类模型'),
        ('regression', '回归模型'),
        ('clustering', '聚类模型'),
        ('anomaly_detection', '异常检测'),
        ('object_detection', '目标检测'),
        ('face_recognition', '人脸识别'),
        ('speech_recognition', '语音识别'),
        ('natural_language', '自然语言处理'),
        ('custom', '自定义模型'),
    ])
    
    # 模型配置
    version = models.CharField(max_length=50, verbose_name='模型版本')
    framework = models.CharField(max_length=50, verbose_name='框架', choices=[
        ('tensorflow', 'TensorFlow'),
        ('pytorch', 'PyTorch'),
        ('onnx', 'ONNX'),
        ('openvino', 'OpenVINO'),
        ('tensorrt', 'TensorRT'),
        ('coreml', 'CoreML'),
        ('custom', '自定义框架'),
    ])
    
    # 模型文件
    model_file = models.FileField(upload_to='edge_models/', null=True, blank=True, verbose_name='模型文件')
    model_size = models.BigIntegerField(null=True, blank=True, verbose_name='模型大小(字节)')
    
    # 模型状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('draft', '草稿'),
        ('trained', '已训练'),
        ('deployed', '已部署'),
        ('running', '运行中'),
        ('error', '错误'),
    ], default='draft')
    
    # 模型性能
    accuracy = models.FloatField(null=True, blank=True, verbose_name='准确率')
    precision = models.FloatField(null=True, blank=True, verbose_name='精确率')
    recall = models.FloatField(null=True, blank=True, verbose_name='召回率')
    f1_score = models.FloatField(null=True, blank=True, verbose_name='F1分数')
    
    # 时间信息
    trained_at = models.DateTimeField(null=True, blank=True, verbose_name='训练时间')
    deployed_at = models.DateTimeField(null=True, blank=True, verbose_name='部署时间')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '边缘模型'
        verbose_name_plural = '边缘模型'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['application', 'model_type']),
            models.Index(fields=['status', 'deployed_at']),
        ]


class EdgeData(models.Model):
    """边缘数据"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    node = models.ForeignKey(EdgeNode, on_delete=models.CASCADE, related_name='edge_data')
    
    # 数据信息
    data_type = models.CharField(max_length=50, verbose_name='数据类型', choices=[
        ('sensor', '传感器数据'),
        ('image', '图像数据'),
        ('video', '视频数据'),
        ('audio', '音频数据'),
        ('text', '文本数据'),
        ('structured', '结构化数据'),
        ('unstructured', '非结构化数据'),
        ('custom', '自定义数据'),
    ])
    
    # 数据内容
    data = models.JSONField(default=dict, verbose_name='数据内容')
    metadata = models.JSONField(default=dict, verbose_name='元数据')
    
    # 数据质量
    quality = models.CharField(max_length=20, verbose_name='数据质量', choices=[
        ('good', '良好'),
        ('warning', '警告'),
        ('bad', '不良'),
        ('unknown', '未知'),
    ], default='good')
    
    # 数据标签
    tags = models.JSONField(default=dict, verbose_name='标签')
    
    # 时间信息
    timestamp = models.DateTimeField(auto_now_add=True, verbose_name='时间戳')
    
    class Meta:
        verbose_name = '边缘数据'
        verbose_name_plural = '边缘数据'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['node', 'data_type']),
            models.Index(fields=['quality', 'timestamp']),
            models.Index(fields=['timestamp']),
        ]


class EdgeNetwork(models.Model):
    """边缘网络"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200, verbose_name='网络名称')
    description = models.TextField(verbose_name='网络描述')
    
    # 网络信息
    network_type = models.CharField(max_length=50, verbose_name='网络类型', choices=[
        ('mesh', '网状网络'),
        ('star', '星型网络'),
        ('tree', '树型网络'),
        ('ring', '环型网络'),
        ('bus', '总线网络'),
        ('hybrid', '混合网络'),
        ('custom', '自定义网络'),
    ])
    
    # 网络配置
    topology = models.JSONField(default=dict, verbose_name='网络拓扑')
    routing_config = models.JSONField(default=dict, verbose_name='路由配置')
    security_config = models.JSONField(default=dict, verbose_name='安全配置')
    
    # 网络状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('active', '活跃'),
        ('inactive', '非活跃'),
        ('maintenance', '维护中'),
        ('error', '错误'),
    ], default='active')
    
    # 网络统计
    node_count = models.IntegerField(default=0, verbose_name='节点数量')
    connection_count = models.IntegerField(default=0, verbose_name='连接数量')
    data_transfer = models.BigIntegerField(default=0, verbose_name='数据传输量(字节)')
    
    # 时间信息
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    # 创建者
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_edge_networks', verbose_name='创建者')
    
    class Meta:
        verbose_name = '边缘网络'
        verbose_name_plural = '边缘网络'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['network_type', 'status']),
            models.Index(fields=['status', 'node_count']),
            models.Index(fields=['created_by', 'created_at']),
        ]


class EdgeConnection(models.Model):
    """边缘连接"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    network = models.ForeignKey(EdgeNetwork, on_delete=models.CASCADE, related_name='connections')
    source_node = models.ForeignKey(EdgeNode, on_delete=models.CASCADE, related_name='outgoing_connections', verbose_name='源节点')
    target_node = models.ForeignKey(EdgeNode, on_delete=models.CASCADE, related_name='incoming_connections', verbose_name='目标节点')
    
    # 连接信息
    connection_type = models.CharField(max_length=50, verbose_name='连接类型', choices=[
        ('wired', '有线连接'),
        ('wireless', '无线连接'),
        ('cellular', '蜂窝连接'),
        ('satellite', '卫星连接'),
        ('fiber', '光纤连接'),
        ('ethernet', '以太网连接'),
        ('wifi', 'WiFi连接'),
        ('bluetooth', '蓝牙连接'),
        ('custom', '自定义连接'),
    ])
    
    # 连接配置
    bandwidth = models.FloatField(verbose_name='带宽(Mbps)')
    latency = models.FloatField(verbose_name='延迟(ms)')
    reliability = models.FloatField(verbose_name='可靠性(%)')
    
    # 连接状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('active', '活跃'),
        ('inactive', '非活跃'),
        ('maintenance', '维护中'),
        ('error', '错误'),
    ], default='active')
    
    # 连接统计
    data_transferred = models.BigIntegerField(default=0, verbose_name='已传输数据(字节)')
    packet_count = models.BigIntegerField(default=0, verbose_name='数据包数量')
    error_count = models.IntegerField(default=0, verbose_name='错误数量')
    
    # 时间信息
    established_at = models.DateTimeField(auto_now_add=True, verbose_name='建立时间')
    last_activity = models.DateTimeField(auto_now=True, verbose_name='最后活动时间')
    
    class Meta:
        verbose_name = '边缘连接'
        verbose_name_plural = '边缘连接'
        ordering = ['-established_at']
        unique_together = ['network', 'source_node', 'target_node']
        indexes = [
            models.Index(fields=['network', 'connection_type']),
            models.Index(fields=['status', 'established_at']),
        ]


class EdgeMetric(models.Model):
    """边缘指标"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    node = models.ForeignKey(EdgeNode, on_delete=models.CASCADE, related_name='edge_metrics')
    
    # 指标信息
    metric_name = models.CharField(max_length=100, verbose_name='指标名称')
    metric_value = models.FloatField(verbose_name='指标值')
    metric_unit = models.CharField(max_length=20, verbose_name='单位')
    
    # 指标类型
    metric_type = models.CharField(max_length=50, verbose_name='指标类型', choices=[
        ('cpu_usage', 'CPU使用率'),
        ('memory_usage', '内存使用率'),
        ('disk_usage', '磁盘使用率'),
        ('network_usage', '网络使用率'),
        ('temperature', '温度'),
        ('power_consumption', '功耗'),
        ('response_time', '响应时间'),
        ('throughput', '吞吐量'),
        ('latency', '延迟'),
        ('error_rate', '错误率'),
        ('availability', '可用性'),
        ('custom', '自定义指标'),
    ])
    
    # 指标标签
    tags = models.JSONField(default=dict, verbose_name='标签')
    
    # 时间信息
    timestamp = models.DateTimeField(auto_now_add=True, verbose_name='时间戳')
    
    class Meta:
        verbose_name = '边缘指标'
        verbose_name_plural = '边缘指标'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['node', 'metric_name']),
            models.Index(fields=['metric_type', 'timestamp']),
            models.Index(fields=['timestamp']),
        ]


class EdgeLog(models.Model):
    """边缘日志"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    node = models.ForeignKey(EdgeNode, on_delete=models.CASCADE, related_name='edge_logs')
    
    # 日志信息
    level = models.CharField(max_length=20, verbose_name='日志级别', choices=[
        ('debug', '调试'),
        ('info', '信息'),
        ('warning', '警告'),
        ('error', '错误'),
        ('critical', '严重'),
    ])
    
    # 日志内容
    message = models.TextField(verbose_name='日志消息')
    details = models.JSONField(default=dict, verbose_name='日志详情')
    
    # 日志来源
    source = models.CharField(max_length=100, verbose_name='日志来源')
    component = models.CharField(max_length=100, verbose_name='组件')
    
    # 时间信息
    timestamp = models.DateTimeField(auto_now_add=True, verbose_name='时间戳')
    
    class Meta:
        verbose_name = '边缘日志'
        verbose_name_plural = '边缘日志'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['node', 'level']),
            models.Index(fields=['source', 'component']),
            models.Index(fields=['timestamp']),
        ]
