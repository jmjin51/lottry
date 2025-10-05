"""
智能客服系统模型
"""
from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone
import uuid
import json

User = get_user_model()


class CustomerServiceSystem(models.Model):
    """客服系统"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200, verbose_name='客服系统名称')
    description = models.TextField(verbose_name='客服系统描述')
    
    # 系统配置
    system_type = models.CharField(max_length=50, verbose_name='系统类型', choices=[
        ('chatbot', '聊天机器人'),
        ('voice_assistant', '语音助手'),
        ('email_automation', '邮件自动化'),
        ('ticket_system', '工单系统'),
        ('knowledge_base', '知识库'),
        ('faq_system', 'FAQ系统'),
        ('live_chat', '在线客服'),
        ('comprehensive', '综合客服'),
    ])
    
    # 系统配置
    config = models.JSONField(default=dict, verbose_name='系统配置')
    capabilities = models.JSONField(default=list, verbose_name='系统能力')
    
    # 系统状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('active', '活跃'),
        ('inactive', '非活跃'),
        ('maintenance', '维护中'),
        ('error', '错误'),
    ], default='active')
    
    # 性能指标
    response_time = models.FloatField(default=0, verbose_name='响应时间(秒)')
    resolution_rate = models.FloatField(default=0, verbose_name='解决率')
    satisfaction_score = models.FloatField(default=0, verbose_name='满意度分数')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '客服系统'
        verbose_name_plural = '客服系统'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['system_type', 'status']),
            models.Index(fields=['status', 'satisfaction_score']),
        ]


class CustomerInquiry(models.Model):
    """客户咨询"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    system = models.ForeignKey(CustomerServiceSystem, on_delete=models.CASCADE, related_name='customer_inquiries')
    customer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='customer_inquiries')
    
    # 咨询信息
    inquiry_type = models.CharField(max_length=50, verbose_name='咨询类型', choices=[
        ('question', '问题'),
        ('complaint', '投诉'),
        ('suggestion', '建议'),
        ('feedback', '反馈'),
        ('support', '技术支持'),
        ('billing', '账单问题'),
        ('account', '账户问题'),
        ('general', '一般咨询'),
    ])
    
    # 咨询内容
    subject = models.CharField(max_length=200, verbose_name='咨询主题')
    content = models.TextField(verbose_name='咨询内容')
    priority = models.CharField(max_length=20, verbose_name='优先级', choices=[
        ('low', '低'),
        ('medium', '中'),
        ('high', '高'),
        ('urgent', '紧急'),
    ], default='medium')
    
    # 咨询状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('open', '开放'),
        ('in_progress', '处理中'),
        ('resolved', '已解决'),
        ('closed', '已关闭'),
        ('escalated', '已升级'),
    ], default='open')
    
    # 咨询结果
    resolution = models.TextField(null=True, blank=True, verbose_name='解决方案')
    satisfaction_rating = models.IntegerField(null=True, blank=True, verbose_name='满意度评分')
    feedback = models.TextField(null=True, blank=True, verbose_name='反馈')
    
    # 时间信息
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    resolved_at = models.DateTimeField(null=True, blank=True, verbose_name='解决时间')
    
    # 处理人
    assigned_to = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='assigned_inquiries', verbose_name='处理人')
    
    class Meta:
        verbose_name = '客户咨询'
        verbose_name_plural = '客户咨询'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['system', 'customer']),
            models.Index(fields=['inquiry_type', 'status']),
            models.Index(fields=['priority', 'status']),
        ]


class ChatSession(models.Model):
    """聊天会话"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    system = models.ForeignKey(CustomerServiceSystem, on_delete=models.CASCADE, related_name='chat_sessions')
    customer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='chat_sessions')
    
    # 会话信息
    session_id = models.CharField(max_length=100, unique=True, verbose_name='会话ID')
    channel = models.CharField(max_length=50, verbose_name='渠道', choices=[
        ('web', '网页'),
        ('mobile', '移动端'),
        ('api', 'API'),
        ('email', '邮件'),
        ('phone', '电话'),
        ('social', '社交媒体'),
        ('custom', '自定义'),
    ])
    
    # 会话状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('active', '活跃'),
        ('inactive', '非活跃'),
        ('closed', '已关闭'),
        ('timeout', '超时'),
    ], default='active')
    
    # 会话统计
    message_count = models.IntegerField(default=0, verbose_name='消息数量')
    response_time_avg = models.FloatField(default=0, verbose_name='平均响应时间(秒)')
    satisfaction_score = models.FloatField(null=True, blank=True, verbose_name='满意度分数')
    
    # 时间信息
    started_at = models.DateTimeField(auto_now_add=True, verbose_name='开始时间')
    ended_at = models.DateTimeField(null=True, blank=True, verbose_name='结束时间')
    last_activity = models.DateTimeField(auto_now=True, verbose_name='最后活动时间')
    
    class Meta:
        verbose_name = '聊天会话'
        verbose_name_plural = '聊天会话'
        ordering = ['-started_at']
        indexes = [
            models.Index(fields=['system', 'customer']),
            models.Index(fields=['status', 'started_at']),
            models.Index(fields=['channel', 'status']),
        ]


class ChatMessage(models.Model):
    """聊天消息"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    session = models.ForeignKey(ChatSession, on_delete=models.CASCADE, related_name='chat_messages')
    
    # 消息信息
    message_type = models.CharField(max_length=20, verbose_name='消息类型', choices=[
        ('text', '文本'),
        ('image', '图片'),
        ('file', '文件'),
        ('audio', '音频'),
        ('video', '视频'),
        ('location', '位置'),
        ('sticker', '表情'),
        ('system', '系统消息'),
    ])
    
    # 消息内容
    content = models.TextField(verbose_name='消息内容')
    sender_type = models.CharField(max_length=20, verbose_name='发送者类型', choices=[
        ('customer', '客户'),
        ('agent', '客服'),
        ('bot', '机器人'),
        ('system', '系统'),
    ])
    
    # 发送者
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sent_messages', null=True, blank=True, verbose_name='发送者')
    
    # 消息状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('sent', '已发送'),
        ('delivered', '已送达'),
        ('read', '已读'),
        ('failed', '发送失败'),
    ], default='sent')
    
    # 消息元数据
    metadata = models.JSONField(default=dict, verbose_name='元数据')
    
    # 时间信息
    sent_at = models.DateTimeField(auto_now_add=True, verbose_name='发送时间')
    read_at = models.DateTimeField(null=True, blank=True, verbose_name='阅读时间')
    
    class Meta:
        verbose_name = '聊天消息'
        verbose_name_plural = '聊天消息'
        ordering = ['sent_at']
        indexes = [
            models.Index(fields=['session', 'sender_type']),
            models.Index(fields=['message_type', 'status']),
            models.Index(fields=['sent_at']),
        ]


class KnowledgeBase(models.Model):
    """知识库"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    system = models.ForeignKey(CustomerServiceSystem, on_delete=models.CASCADE, related_name='knowledge_bases')
    
    # 知识信息
    title = models.CharField(max_length=200, verbose_name='知识标题')
    content = models.TextField(verbose_name='知识内容')
    category = models.CharField(max_length=50, verbose_name='知识分类', choices=[
        ('faq', '常见问题'),
        ('troubleshooting', '故障排除'),
        ('user_guide', '用户指南'),
        ('policy', '政策'),
        ('procedure', '程序'),
        ('product_info', '产品信息'),
        ('technical', '技术文档'),
        ('general', '一般知识'),
    ])
    
    # 知识配置
    tags = models.JSONField(default=list, verbose_name='标签')
    keywords = models.JSONField(default=list, verbose_name='关键词')
    language = models.CharField(max_length=10, verbose_name='语言', choices=[
        ('zh', '中文'),
        ('en', '英文'),
        ('ja', '日文'),
        ('ko', '韩文'),
        ('fr', '法文'),
        ('de', '德文'),
        ('es', '西班牙文'),
        ('multi', '多语言'),
    ], default='zh')
    
    # 知识状态
    is_active = models.BooleanField(default=True, verbose_name='是否启用')
    is_public = models.BooleanField(default=True, verbose_name='是否公开')
    
    # 使用统计
    view_count = models.IntegerField(default=0, verbose_name='浏览次数')
    helpful_count = models.IntegerField(default=0, verbose_name='有用次数')
    not_helpful_count = models.IntegerField(default=0, verbose_name='无用次数')
    
    # 创建者
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_knowledge')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '知识库'
        verbose_name_plural = '知识库'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['system', 'category']),
            models.Index(fields=['is_active', 'is_public']),
            models.Index(fields=['view_count']),
        ]


class FAQ(models.Model):
    """常见问题"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    system = models.ForeignKey(CustomerServiceSystem, on_delete=models.CASCADE, related_name='faqs')
    
    # 问题信息
    question = models.TextField(verbose_name='问题')
    answer = models.TextField(verbose_name='答案')
    category = models.CharField(max_length=50, verbose_name='问题分类', choices=[
        ('account', '账户问题'),
        ('billing', '账单问题'),
        ('technical', '技术问题'),
        ('product', '产品问题'),
        ('service', '服务问题'),
        ('policy', '政策问题'),
        ('general', '一般问题'),
    ])
    
    # 问题配置
    tags = models.JSONField(default=list, verbose_name='标签')
    keywords = models.JSONField(default=list, verbose_name='关键词')
    priority = models.IntegerField(default=0, verbose_name='优先级')
    
    # 问题状态
    is_active = models.BooleanField(default=True, verbose_name='是否启用')
    is_featured = models.BooleanField(default=False, verbose_name='是否推荐')
    
    # 使用统计
    view_count = models.IntegerField(default=0, verbose_name='浏览次数')
    helpful_count = models.IntegerField(default=0, verbose_name='有用次数')
    not_helpful_count = models.IntegerField(default=0, verbose_name='无用次数')
    
    # 创建者
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_faqs')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '常见问题'
        verbose_name_plural = '常见问题'
        ordering = ['-priority', '-created_at']
        indexes = [
            models.Index(fields=['system', 'category']),
            models.Index(fields=['is_active', 'is_featured']),
            models.Index(fields=['priority', 'view_count']),
        ]


class BotResponse(models.Model):
    """机器人回复"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    system = models.ForeignKey(CustomerServiceSystem, on_delete=models.CASCADE, related_name='bot_responses')
    
    # 回复信息
    intent = models.CharField(max_length=100, verbose_name='意图')
    response_text = models.TextField(verbose_name='回复文本')
    response_type = models.CharField(max_length=50, verbose_name='回复类型', choices=[
        ('text', '文本回复'),
        ('quick_reply', '快速回复'),
        ('button', '按钮回复'),
        ('card', '卡片回复'),
        ('list', '列表回复'),
        ('carousel', '轮播回复'),
        ('custom', '自定义回复'),
    ])
    
    # 回复配置
    conditions = models.JSONField(default=dict, verbose_name='触发条件')
    actions = models.JSONField(default=list, verbose_name='执行动作')
    parameters = models.JSONField(default=dict, verbose_name='参数')
    
    # 回复状态
    is_active = models.BooleanField(default=True, verbose_name='是否启用')
    confidence_threshold = models.FloatField(default=0.8, verbose_name='置信度阈值')
    
    # 使用统计
    usage_count = models.IntegerField(default=0, verbose_name='使用次数')
    success_count = models.IntegerField(default=0, verbose_name='成功次数')
    failure_count = models.IntegerField(default=0, verbose_name='失败次数')
    success_rate = models.FloatField(default=0, verbose_name='成功率')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '机器人回复'
        verbose_name_plural = '机器人回复'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['system', 'intent']),
            models.Index(fields=['is_active', 'confidence_threshold']),
            models.Index(fields=['success_rate']),
        ]


class CustomerSatisfaction(models.Model):
    """客户满意度"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    system = models.ForeignKey(CustomerServiceSystem, on_delete=models.CASCADE, related_name='customer_satisfactions')
    customer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='customer_satisfactions')
    inquiry = models.ForeignKey(CustomerInquiry, on_delete=models.CASCADE, related_name='satisfactions', null=True, blank=True)
    
    # 满意度信息
    rating = models.IntegerField(verbose_name='评分', choices=[
        (1, '1分'),
        (2, '2分'),
        (3, '3分'),
        (4, '4分'),
        (5, '5分'),
    ])
    feedback = models.TextField(null=True, blank=True, verbose_name='反馈')
    
    # 满意度维度
    response_time = models.IntegerField(null=True, blank=True, verbose_name='响应时间评分')
    solution_quality = models.IntegerField(null=True, blank=True, verbose_name='解决方案质量评分')
    agent_attitude = models.IntegerField(null=True, blank=True, verbose_name='客服态度评分')
    overall_experience = models.IntegerField(null=True, blank=True, verbose_name='整体体验评分')
    
    # 时间信息
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    
    class Meta:
        verbose_name = '客户满意度'
        verbose_name_plural = '客户满意度'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['system', 'customer']),
            models.Index(fields=['rating', 'created_at']),
        ]


class ServiceMetric(models.Model):
    """服务指标"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    system = models.ForeignKey(CustomerServiceSystem, on_delete=models.CASCADE, related_name='service_metrics')
    
    # 指标信息
    metric_name = models.CharField(max_length=100, verbose_name='指标名称')
    metric_value = models.FloatField(verbose_name='指标值')
    metric_unit = models.CharField(max_length=20, verbose_name='单位')
    
    # 指标类型
    metric_type = models.CharField(max_length=50, verbose_name='指标类型', choices=[
        ('response_time', '响应时间'),
        ('resolution_time', '解决时间'),
        ('satisfaction_score', '满意度分数'),
        ('first_contact_resolution', '首次联系解决率'),
        ('escalation_rate', '升级率'),
        ('abandonment_rate', '放弃率'),
        ('throughput', '吞吐量'),
        ('availability', '可用性'),
    ])
    
    # 指标标签
    tags = models.JSONField(default=dict, verbose_name='标签')
    
    # 时间信息
    timestamp = models.DateTimeField(auto_now_add=True, verbose_name='时间戳')
    
    class Meta:
        verbose_name = '服务指标'
        verbose_name_plural = '服务指标'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['system', 'metric_name']),
            models.Index(fields=['metric_type', 'timestamp']),
            models.Index(fields=['timestamp']),
        ]
