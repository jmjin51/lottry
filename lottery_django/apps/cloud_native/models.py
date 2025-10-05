"""
云原生部署模型
"""
from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone
import uuid
import json

User = get_user_model()


class CloudProvider(models.Model):
    """云服务提供商"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100, verbose_name='提供商名称')
    provider_type = models.CharField(max_length=50, verbose_name='提供商类型', choices=[
        ('aws', 'Amazon Web Services'),
        ('azure', 'Microsoft Azure'),
        ('gcp', 'Google Cloud Platform'),
        ('aliyun', '阿里云'),
        ('tencent', '腾讯云'),
        ('huawei', '华为云'),
        ('self_hosted', '自托管'),
    ])
    
    # 配置信息
    config = models.JSONField(default=dict, verbose_name='提供商配置')
    credentials = models.JSONField(default=dict, verbose_name='认证信息')
    regions = models.JSONField(default=list, verbose_name='可用区域')
    
    # 状态
    is_active = models.BooleanField(default=True, verbose_name='是否启用')
    is_verified = models.BooleanField(default=False, verbose_name='是否已验证')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '云服务提供商'
        verbose_name_plural = '云服务提供商'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['provider_type', 'is_active']),
        ]


class KubernetesCluster(models.Model):
    """Kubernetes集群"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100, verbose_name='集群名称')
    description = models.TextField(verbose_name='集群描述')
    
    # 集群信息
    provider = models.ForeignKey(CloudProvider, on_delete=models.CASCADE, related_name='clusters')
    region = models.CharField(max_length=50, verbose_name='区域')
    zone = models.CharField(max_length=50, verbose_name='可用区')
    
    # 集群配置
    k8s_version = models.CharField(max_length=20, verbose_name='Kubernetes版本')
    node_count = models.IntegerField(verbose_name='节点数量')
    node_type = models.CharField(max_length=50, verbose_name='节点类型')
    
    # 网络配置
    network_config = models.JSONField(default=dict, verbose_name='网络配置')
    security_config = models.JSONField(default=dict, verbose_name='安全配置')
    
    # 集群状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('creating', '创建中'),
        ('running', '运行中'),
        ('updating', '更新中'),
        ('scaling', '扩缩容中'),
        ('stopping', '停止中'),
        ('stopped', '已停止'),
        ('error', '错误'),
    ], default='creating')
    
    # 连接信息
    api_endpoint = models.URLField(verbose_name='API端点')
    kubeconfig = models.TextField(verbose_name='Kubeconfig')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = 'Kubernetes集群'
        verbose_name_plural = 'Kubernetes集群'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['provider', 'status']),
            models.Index(fields=['region', 'zone']),
        ]


class ContainerImage(models.Model):
    """容器镜像"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200, verbose_name='镜像名称')
    tag = models.CharField(max_length=50, verbose_name='镜像标签')
    description = models.TextField(verbose_name='镜像描述')
    
    # 镜像信息
    registry = models.CharField(max_length=255, verbose_name='镜像仓库')
    repository = models.CharField(max_length=255, verbose_name='仓库地址')
    digest = models.CharField(max_length=100, verbose_name='镜像摘要')
    
    # 镜像配置
    config = models.JSONField(default=dict, verbose_name='镜像配置')
    environment = models.JSONField(default=dict, verbose_name='环境变量')
    ports = models.JSONField(default=list, verbose_name='端口配置')
    volumes = models.JSONField(default=list, verbose_name='卷配置')
    
    # 镜像大小
    size = models.BigIntegerField(verbose_name='镜像大小(字节)')
    layers = models.JSONField(default=list, verbose_name='镜像层')
    
    # 构建信息
    build_info = models.JSONField(default=dict, verbose_name='构建信息')
    base_image = models.CharField(max_length=255, null=True, blank=True, verbose_name='基础镜像')
    
    # 状态
    is_public = models.BooleanField(default=False, verbose_name='是否公开')
    is_verified = models.BooleanField(default=False, verbose_name='是否已验证')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '容器镜像'
        verbose_name_plural = '容器镜像'
        unique_together = ['repository', 'tag']
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['registry', 'repository']),
            models.Index(fields=['is_public', 'is_verified']),
        ]


class Deployment(models.Model):
    """部署"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100, verbose_name='部署名称')
    description = models.TextField(verbose_name='部署描述')
    
    # 部署信息
    cluster = models.ForeignKey(KubernetesCluster, on_delete=models.CASCADE, related_name='deployments')
    namespace = models.CharField(max_length=100, verbose_name='命名空间')
    
    # 应用配置
    image = models.ForeignKey(ContainerImage, on_delete=models.CASCADE, related_name='deployments')
    replicas = models.IntegerField(default=1, verbose_name='副本数')
    strategy = models.CharField(max_length=20, verbose_name='部署策略', choices=[
        ('rolling', '滚动更新'),
        ('recreate', '重新创建'),
        ('blue_green', '蓝绿部署'),
        ('canary', '金丝雀部署'),
    ], default='rolling')
    
    # 资源配置
    resources = models.JSONField(default=dict, verbose_name='资源配置')
    environment = models.JSONField(default=dict, verbose_name='环境变量')
    config_maps = models.JSONField(default=list, verbose_name='配置映射')
    secrets = models.JSONField(default=list, verbose_name='密钥')
    
    # 网络配置
    service_config = models.JSONField(default=dict, verbose_name='服务配置')
    ingress_config = models.JSONField(default=dict, verbose_name='入口配置')
    
    # 健康检查
    health_check = models.JSONField(default=dict, verbose_name='健康检查')
    readiness_check = models.JSONField(default=dict, verbose_name='就绪检查')
    liveness_check = models.JSONField(default=dict, verbose_name='存活检查')
    
    # 部署状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('pending', '待部署'),
        ('deploying', '部署中'),
        ('running', '运行中'),
        ('updating', '更新中'),
        ('scaling', '扩缩容中'),
        ('stopping', '停止中'),
        ('stopped', '已停止'),
        ('error', '错误'),
    ], default='pending')
    
    # 时间信息
    deployed_at = models.DateTimeField(null=True, blank=True, verbose_name='部署时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '部署'
        verbose_name_plural = '部署'
        unique_together = ['cluster', 'namespace', 'name']
        ordering = ['-deployed_at']
        indexes = [
            models.Index(fields=['cluster', 'status']),
            models.Index(fields=['namespace', 'name']),
        ]


class Service(models.Model):
    """Kubernetes服务"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100, verbose_name='服务名称')
    description = models.TextField(verbose_name='服务描述')
    
    # 服务信息
    deployment = models.ForeignKey(Deployment, on_delete=models.CASCADE, related_name='services')
    service_type = models.CharField(max_length=20, verbose_name='服务类型', choices=[
        ('cluster_ip', 'ClusterIP'),
        ('node_port', 'NodePort'),
        ('load_balancer', 'LoadBalancer'),
        ('external_name', 'ExternalName'),
    ], default='cluster_ip')
    
    # 端口配置
    ports = models.JSONField(default=list, verbose_name='端口配置')
    selector = models.JSONField(default=dict, verbose_name='选择器')
    
    # 负载均衡
    load_balancer_config = models.JSONField(default=dict, verbose_name='负载均衡配置')
    session_affinity = models.CharField(max_length=20, verbose_name='会话亲和性', choices=[
        ('none', '无'),
        ('client_ip', '客户端IP'),
    ], default='none')
    
    # 服务状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('pending', '待创建'),
        ('creating', '创建中'),
        ('running', '运行中'),
        ('updating', '更新中'),
        ('stopping', '停止中'),
        ('stopped', '已停止'),
        ('error', '错误'),
    ], default='pending')
    
    # 端点信息
    endpoints = models.JSONField(default=list, verbose_name='端点')
    external_ip = models.GenericIPAddressField(null=True, blank=True, verbose_name='外部IP')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = 'Kubernetes服务'
        verbose_name_plural = 'Kubernetes服务'
        unique_together = ['deployment', 'name']
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['deployment', 'service_type']),
            models.Index(fields=['status']),
        ]


class Ingress(models.Model):
    """入口"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100, verbose_name='入口名称')
    description = models.TextField(verbose_name='入口描述')
    
    # 入口信息
    deployment = models.ForeignKey(Deployment, on_delete=models.CASCADE, related_name='ingresses')
    host = models.CharField(max_length=255, verbose_name='主机名')
    path = models.CharField(max_length=255, verbose_name='路径')
    
    # TLS配置
    tls_config = models.JSONField(default=dict, verbose_name='TLS配置')
    certificates = models.JSONField(default=list, verbose_name='证书')
    
    # 路由规则
    rules = models.JSONField(default=list, verbose_name='路由规则')
    annotations = models.JSONField(default=dict, verbose_name='注解')
    
    # 入口状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('pending', '待创建'),
        ('creating', '创建中'),
        ('running', '运行中'),
        ('updating', '更新中'),
        ('stopping', '停止中'),
        ('stopped', '已停止'),
        ('error', '错误'),
    ], default='pending')
    
    # 地址信息
    addresses = models.JSONField(default=list, verbose_name='地址列表')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '入口'
        verbose_name_plural = '入口'
        unique_together = ['deployment', 'name']
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['deployment', 'host']),
            models.Index(fields=['status']),
        ]


class ConfigMap(models.Model):
    """配置映射"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100, verbose_name='配置映射名称')
    description = models.TextField(verbose_name='配置映射描述')
    
    # 配置信息
    deployment = models.ForeignKey(Deployment, on_delete=models.CASCADE, related_name='config_maps')
    namespace = models.CharField(max_length=100, verbose_name='命名空间')
    
    # 配置数据
    data = models.JSONField(default=dict, verbose_name='配置数据')
    binary_data = models.JSONField(default=dict, verbose_name='二进制数据')
    
    # 状态
    is_immutable = models.BooleanField(default=False, verbose_name='是否不可变')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '配置映射'
        verbose_name_plural = '配置映射'
        unique_together = ['deployment', 'name']
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['deployment', 'namespace']),
        ]


class Secret(models.Model):
    """密钥"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100, verbose_name='密钥名称')
    description = models.TextField(verbose_name='密钥描述')
    
    # 密钥信息
    deployment = models.ForeignKey(Deployment, on_delete=models.CASCADE, related_name='secrets')
    namespace = models.CharField(max_length=100, verbose_name='命名空间')
    secret_type = models.CharField(max_length=50, verbose_name='密钥类型', choices=[
        ('opaque', '不透明'),
        ('service_account_token', '服务账户令牌'),
        ('docker_config', 'Docker配置'),
        ('tls', 'TLS'),
        ('basic_auth', '基本认证'),
        ('ssh_auth', 'SSH认证'),
    ], default='opaque')
    
    # 密钥数据
    data = models.JSONField(default=dict, verbose_name='密钥数据')
    
    # 状态
    is_immutable = models.BooleanField(default=False, verbose_name='是否不可变')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '密钥'
        verbose_name_plural = '密钥'
        unique_together = ['deployment', 'name']
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['deployment', 'namespace']),
            models.Index(fields=['secret_type']),
        ]


class Pod(models.Model):
    """Pod"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100, verbose_name='Pod名称')
    
    # Pod信息
    deployment = models.ForeignKey(Deployment, on_delete=models.CASCADE, related_name='pods')
    namespace = models.CharField(max_length=100, verbose_name='命名空间')
    node_name = models.CharField(max_length=100, verbose_name='节点名称')
    
    # Pod状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('pending', '待调度'),
        ('running', '运行中'),
        ('succeeded', '成功'),
        ('failed', '失败'),
        ('unknown', '未知'),
    ], default='pending')
    
    # 容器信息
    containers = models.JSONField(default=list, verbose_name='容器列表')
    init_containers = models.JSONField(default=list, verbose_name='初始化容器')
    
    # 资源使用
    resource_usage = models.JSONField(default=dict, verbose_name='资源使用情况')
    
    # 时间信息
    started_at = models.DateTimeField(null=True, blank=True, verbose_name='启动时间')
    finished_at = models.DateTimeField(null=True, blank=True, verbose_name='完成时间')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = 'Pod'
        verbose_name_plural = 'Pod'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['deployment', 'status']),
            models.Index(fields=['namespace', 'node_name']),
        ]
