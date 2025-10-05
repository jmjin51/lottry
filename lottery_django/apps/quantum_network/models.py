"""
量子网络系统模型
"""
from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone
import uuid
import json

User = get_user_model()


class QuantumNode(models.Model):
    """量子节点"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200, verbose_name='节点名称')
    description = models.TextField(verbose_name='节点描述')
    
    # 节点信息
    node_id = models.CharField(max_length=100, unique=True, verbose_name='节点ID')
    node_type = models.CharField(max_length=50, verbose_name='节点类型', choices=[
        ('quantum_processor', '量子处理器'),
        ('quantum_memory', '量子存储器'),
        ('quantum_repeater', '量子中继器'),
        ('quantum_switch', '量子交换机'),
        ('quantum_router', '量子路由器'),
        ('quantum_gateway', '量子网关'),
        ('custom', '自定义节点'),
    ])
    
    # 节点配置
    ip_address = models.GenericIPAddressField(verbose_name='IP地址')
    port = models.IntegerField(default=8080, verbose_name='端口')
    protocol = models.CharField(max_length=20, verbose_name='协议', choices=[
        ('http', 'HTTP'),
        ('https', 'HTTPS'),
        ('mqtt', 'MQTT'),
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
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_quantum_nodes', verbose_name='创建者')
    
    class Meta:
        verbose_name = '量子节点'
        verbose_name_plural = '量子节点'
        ordering = ['-registered_at']
        indexes = [
            models.Index(fields=['node_type', 'status']),
            models.Index(fields=['status', 'last_seen']),
            models.Index(fields=['created_by', 'registered_at']),
        ]


class QuantumNetwork(models.Model):
    """量子网络"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200, verbose_name='网络名称')
    description = models.TextField(verbose_name='网络描述')
    
    # 网络信息
    network_type = models.CharField(max_length=50, verbose_name='网络类型', choices=[
        ('quantum_internet', '量子互联网'),
        ('quantum_lan', '量子局域网'),
        ('quantum_wan', '量子广域网'),
        ('quantum_man', '量子城域网'),
        ('quantum_san', '量子存储区域网'),
        ('quantum_vpn', '量子虚拟专用网'),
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
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_quantum_networks', verbose_name='创建者')
    
    class Meta:
        verbose_name = '量子网络'
        verbose_name_plural = '量子网络'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['network_type', 'status']),
            models.Index(fields=['status', 'node_count']),
            models.Index(fields=['created_by', 'created_at']),
        ]


class QuantumConnection(models.Model):
    """量子连接"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    network = models.ForeignKey(QuantumNetwork, on_delete=models.CASCADE, related_name='quantum_connections')
    source_node = models.ForeignKey(QuantumNode, on_delete=models.CASCADE, related_name='outgoing_connections', verbose_name='源节点')
    target_node = models.ForeignKey(QuantumNode, on_delete=models.CASCADE, related_name='incoming_connections', verbose_name='目标节点')
    
    # 连接信息
    connection_type = models.CharField(max_length=50, verbose_name='连接类型', choices=[
        ('quantum_channel', '量子信道'),
        ('classical_channel', '经典信道'),
        ('hybrid_channel', '混合信道'),
        ('fiber_optics', '光纤连接'),
        ('free_space', '自由空间连接'),
        ('satellite', '卫星连接'),
        ('custom', '自定义连接'),
    ])
    
    # 连接配置
    bandwidth = models.FloatField(verbose_name='带宽(Mbps)')
    latency = models.FloatField(verbose_name='延迟(ms)')
    reliability = models.FloatField(verbose_name='可靠性(%)')
    security_level = models.CharField(max_length=20, verbose_name='安全级别', choices=[
        ('low', '低'),
        ('medium', '中'),
        ('high', '高'),
        ('critical', '严重'),
    ], default='medium')
    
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
        verbose_name = '量子连接'
        verbose_name_plural = '量子连接'
        ordering = ['-established_at']
        unique_together = ['network', 'source_node', 'target_node']
        indexes = [
            models.Index(fields=['network', 'connection_type']),
            models.Index(fields=['status', 'established_at']),
        ]


class QuantumRoute(models.Model):
    """量子路由"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    network = models.ForeignKey(QuantumNetwork, on_delete=models.CASCADE, related_name='quantum_routes')
    
    # 路由信息
    route_name = models.CharField(max_length=200, verbose_name='路由名称')
    source_node = models.ForeignKey(QuantumNode, on_delete=models.CASCADE, related_name='source_routes', verbose_name='源节点')
    destination_node = models.ForeignKey(QuantumNode, on_delete=models.CASCADE, related_name='destination_routes', verbose_name='目标节点')
    
    # 路由配置
    path = models.JSONField(default=list, verbose_name='路径')
    routing_algorithm = models.CharField(max_length=50, verbose_name='路由算法', choices=[
        ('shortest_path', '最短路径'),
        ('quantum_routing', '量子路由'),
        ('adaptive_routing', '自适应路由'),
        ('load_balancing', '负载均衡'),
        ('custom', '自定义路由'),
    ])
    
    # 路由状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('active', '活跃'),
        ('inactive', '非活跃'),
        ('maintenance', '维护中'),
        ('error', '错误'),
    ], default='active')
    
    # 路由统计
    hop_count = models.IntegerField(default=0, verbose_name='跳数')
    total_distance = models.FloatField(default=0, verbose_name='总距离(公里)')
    success_rate = models.FloatField(default=0, verbose_name='成功率(%)')
    
    # 时间信息
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '量子路由'
        verbose_name_plural = '量子路由'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['network', 'source_node']),
            models.Index(fields=['status', 'created_at']),
        ]


class QuantumPacket(models.Model):
    """量子数据包"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    connection = models.ForeignKey(QuantumConnection, on_delete=models.CASCADE, related_name='quantum_packets')
    
    # 数据包信息
    packet_type = models.CharField(max_length=50, verbose_name='数据包类型', choices=[
        ('quantum_data', '量子数据'),
        ('classical_data', '经典数据'),
        ('control_signal', '控制信号'),
        ('routing_info', '路由信息'),
        ('security_info', '安全信息'),
        ('custom', '自定义数据包'),
    ])
    
    # 数据包内容
    payload = models.TextField(verbose_name='数据包载荷')
    header = models.JSONField(default=dict, verbose_name='数据包头')
    metadata = models.JSONField(default=dict, verbose_name='元数据')
    
    # 数据包状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('pending', '待发送'),
        ('sent', '已发送'),
        ('in_transit', '传输中'),
        ('received', '已接收'),
        ('processed', '已处理'),
        ('failed', '失败'),
    ], default='pending')
    
    # 数据包配置
    priority = models.CharField(max_length=20, verbose_name='优先级', choices=[
        ('low', '低'),
        ('medium', '中'),
        ('high', '高'),
        ('critical', '严重'),
    ], default='medium')
    
    # 时间信息
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    sent_at = models.DateTimeField(null=True, blank=True, verbose_name='发送时间')
    received_at = models.DateTimeField(null=True, blank=True, verbose_name='接收时间')
    processed_at = models.DateTimeField(null=True, blank=True, verbose_name='处理时间')
    
    class Meta:
        verbose_name = '量子数据包'
        verbose_name_plural = '量子数据包'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['connection', 'packet_type']),
            models.Index(fields=['status', 'created_at']),
        ]


class QuantumProtocol(models.Model):
    """量子协议"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    network = models.ForeignKey(QuantumNetwork, on_delete=models.CASCADE, related_name='quantum_protocols')
    
    # 协议信息
    protocol_name = models.CharField(max_length=200, verbose_name='协议名称')
    protocol_type = models.CharField(max_length=50, verbose_name='协议类型', choices=[
        ('routing', '路由协议'),
        ('security', '安全协议'),
        ('communication', '通信协议'),
        ('synchronization', '同步协议'),
        ('error_correction', '错误纠正协议'),
        ('custom', '自定义协议'),
    ])
    
    # 协议配置
    protocol_version = models.CharField(max_length=20, verbose_name='协议版本')
    parameters = models.JSONField(default=dict, verbose_name='协议参数')
    implementation = models.TextField(verbose_name='协议实现')
    
    # 协议状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('draft', '草稿'),
        ('implemented', '已实现'),
        ('tested', '已测试'),
        ('deployed', '已部署'),
        ('deprecated', '已弃用'),
    ], default='draft')
    
    # 时间信息
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    # 创建者
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_quantum_protocols', verbose_name='创建者')
    
    class Meta:
        verbose_name = '量子协议'
        verbose_name_plural = '量子协议'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['network', 'protocol_type']),
            models.Index(fields=['status', 'created_at']),
            models.Index(fields=['created_by', 'created_at']),
        ]


class QuantumSecurity(models.Model):
    """量子安全"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    network = models.ForeignKey(QuantumNetwork, on_delete=models.CASCADE, related_name='quantum_security')
    
    # 安全信息
    security_type = models.CharField(max_length=50, verbose_name='安全类型', choices=[
        ('quantum_key_distribution', '量子密钥分发'),
        ('quantum_authentication', '量子认证'),
        ('quantum_encryption', '量子加密'),
        ('quantum_signature', '量子签名'),
        ('quantum_verification', '量子验证'),
        ('custom', '自定义安全'),
    ])
    
    # 安全配置
    security_level = models.CharField(max_length=20, verbose_name='安全级别', choices=[
        ('low', '低'),
        ('medium', '中'),
        ('high', '高'),
        ('critical', '严重'),
    ], default='medium')
    
    # 安全状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('active', '活跃'),
        ('violated', '违规'),
        ('compromised', '泄露'),
        ('secure', '安全'),
    ], default='active')
    
    # 安全数据
    security_data = models.JSONField(default=dict, verbose_name='安全数据')
    threat_level = models.CharField(max_length=20, verbose_name='威胁级别', choices=[
        ('low', '低'),
        ('medium', '中'),
        ('high', '高'),
        ('critical', '严重'),
    ], default='low')
    
    # 时间信息
    detected_at = models.DateTimeField(auto_now_add=True, verbose_name='检测时间')
    resolved_at = models.DateTimeField(null=True, blank=True, verbose_name='解决时间')
    
    class Meta:
        verbose_name = '量子安全'
        verbose_name_plural = '量子安全'
        ordering = ['-detected_at']
        indexes = [
            models.Index(fields=['network', 'security_type']),
            models.Index(fields=['status', 'threat_level']),
            models.Index(fields=['detected_at']),
        ]


class QuantumMetric(models.Model):
    """量子指标"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    network = models.ForeignKey(QuantumNetwork, on_delete=models.CASCADE, related_name='quantum_metrics')
    
    # 指标信息
    metric_name = models.CharField(max_length=100, verbose_name='指标名称')
    metric_value = models.FloatField(verbose_name='指标值')
    metric_unit = models.CharField(max_length=20, verbose_name='单位')
    
    # 指标类型
    metric_type = models.CharField(max_length=50, verbose_name='指标类型', choices=[
        ('throughput', '吞吐量'),
        ('latency', '延迟'),
        ('reliability', '可靠性'),
        ('security', '安全性'),
        ('efficiency', '效率'),
        ('scalability', '可扩展性'),
        ('custom', '自定义指标'),
    ])
    
    # 指标标签
    tags = models.JSONField(default=dict, verbose_name='标签')
    
    # 时间信息
    timestamp = models.DateTimeField(auto_now_add=True, verbose_name='时间戳')
    
    class Meta:
        verbose_name = '量子指标'
        verbose_name_plural = '量子指标'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['network', 'metric_name']),
            models.Index(fields=['metric_type', 'timestamp']),
            models.Index(fields=['timestamp']),
        ]


class QuantumLog(models.Model):
    """量子日志"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    network = models.ForeignKey(QuantumNetwork, on_delete=models.CASCADE, related_name='quantum_logs')
    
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
        verbose_name = '量子日志'
        verbose_name_plural = '量子日志'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['network', 'level']),
            models.Index(fields=['source', 'component']),
            models.Index(fields=['timestamp']),
        ]
