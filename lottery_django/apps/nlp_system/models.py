"""
自然语言处理系统模型
"""
from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone
import uuid
import json

User = get_user_model()


class NLPSystem(models.Model):
    """NLP系统"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200, verbose_name='NLP系统名称')
    description = models.TextField(verbose_name='NLP系统描述')
    
    # 系统配置
    system_type = models.CharField(max_length=50, verbose_name='系统类型', choices=[
        ('text_analysis', '文本分析'),
        ('sentiment_analysis', '情感分析'),
        ('named_entity_recognition', '命名实体识别'),
        ('text_classification', '文本分类'),
        ('text_summarization', '文本摘要'),
        ('machine_translation', '机器翻译'),
        ('question_answering', '问答系统'),
        ('chatbot', '聊天机器人'),
    ])
    
    # NLP配置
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
    
    # 系统配置
    config = models.JSONField(default=dict, verbose_name='系统配置')
    parameters = models.JSONField(default=dict, verbose_name='系统参数')
    
    # 系统状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('active', '活跃'),
        ('inactive', '非活跃'),
        ('training', '训练中'),
        ('error', '错误'),
    ], default='active')
    
    # 性能指标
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
        verbose_name = 'NLP系统'
        verbose_name_plural = 'NLP系统'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['system_type', 'language']),
            models.Index(fields=['status', 'accuracy']),
        ]


class TextDocument(models.Model):
    """文本文档"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField(max_length=200, verbose_name='文档标题')
    content = models.TextField(verbose_name='文档内容')
    
    # 文档信息
    document_type = models.CharField(max_length=50, verbose_name='文档类型', choices=[
        ('article', '文章'),
        ('comment', '评论'),
        ('review', '评论'),
        ('feedback', '反馈'),
        ('question', '问题'),
        ('answer', '答案'),
        ('description', '描述'),
        ('custom', '自定义'),
    ])
    
    # 文档配置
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
    
    # 文档状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('draft', '草稿'),
        ('published', '已发布'),
        ('archived', '已归档'),
        ('deleted', '已删除'),
    ], default='draft')
    
    # 文档统计
    word_count = models.IntegerField(default=0, verbose_name='词数')
    character_count = models.IntegerField(default=0, verbose_name='字符数')
    sentence_count = models.IntegerField(default=0, verbose_name='句子数')
    
    # 时间信息
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    # 创建者
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_documents', verbose_name='创建者')
    
    class Meta:
        verbose_name = '文本文档'
        verbose_name_plural = '文本文档'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['document_type', 'language']),
            models.Index(fields=['status', 'created_at']),
            models.Index(fields=['created_by', 'created_at']),
        ]


class TextAnalysis(models.Model):
    """文本分析"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    system = models.ForeignKey(NLPSystem, on_delete=models.CASCADE, related_name='text_analyses')
    document = models.ForeignKey(TextDocument, on_delete=models.CASCADE, related_name='text_analyses')
    
    # 分析信息
    analysis_type = models.CharField(max_length=50, verbose_name='分析类型', choices=[
        ('sentiment', '情感分析'),
        ('entity', '实体识别'),
        ('classification', '文本分类'),
        ('summary', '文本摘要'),
        ('keywords', '关键词提取'),
        ('topics', '主题分析'),
        ('similarity', '相似度分析'),
        ('custom', '自定义分析'),
    ])
    
    # 分析结果
    result = models.JSONField(default=dict, verbose_name='分析结果')
    confidence = models.FloatField(null=True, blank=True, verbose_name='置信度')
    metadata = models.JSONField(default=dict, verbose_name='元数据')
    
    # 分析状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('pending', '待分析'),
        ('processing', '分析中'),
        ('completed', '已完成'),
        ('failed', '失败'),
    ], default='pending')
    
    # 时间信息
    analyzed_at = models.DateTimeField(auto_now_add=True, verbose_name='分析时间')
    processing_time = models.FloatField(null=True, blank=True, verbose_name='处理时间(秒)')
    
    class Meta:
        verbose_name = '文本分析'
        verbose_name_plural = '文本分析'
        ordering = ['-analyzed_at']
        indexes = [
            models.Index(fields=['system', 'document']),
            models.Index(fields=['analysis_type', 'status']),
            models.Index(fields=['analyzed_at']),
        ]


class SentimentAnalysis(models.Model):
    """情感分析"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    text_analysis = models.OneToOneField(TextAnalysis, on_delete=models.CASCADE, related_name='sentiment_analysis')
    
    # 情感信息
    sentiment = models.CharField(max_length=20, verbose_name='情感', choices=[
        ('positive', '正面'),
        ('negative', '负面'),
        ('neutral', '中性'),
        ('mixed', '混合'),
    ])
    
    # 情感分数
    positive_score = models.FloatField(default=0, verbose_name='正面分数')
    negative_score = models.FloatField(default=0, verbose_name='负面分数')
    neutral_score = models.FloatField(default=0, verbose_name='中性分数')
    confidence = models.FloatField(verbose_name='置信度')
    
    # 情感强度
    intensity = models.FloatField(default=0, verbose_name='情感强度')
    polarity = models.FloatField(default=0, verbose_name='极性')
    
    # 时间信息
    analyzed_at = models.DateTimeField(auto_now_add=True, verbose_name='分析时间')
    
    class Meta:
        verbose_name = '情感分析'
        verbose_name_plural = '情感分析'
        ordering = ['-analyzed_at']
        indexes = [
            models.Index(fields=['sentiment', 'confidence']),
            models.Index(fields=['analyzed_at']),
        ]


class NamedEntity(models.Model):
    """命名实体"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    text_analysis = models.ForeignKey(TextAnalysis, on_delete=models.CASCADE, related_name='named_entities')
    
    # 实体信息
    text = models.CharField(max_length=200, verbose_name='实体文本')
    entity_type = models.CharField(max_length=50, verbose_name='实体类型', choices=[
        ('person', '人物'),
        ('organization', '组织'),
        ('location', '地点'),
        ('date', '日期'),
        ('time', '时间'),
        ('money', '金额'),
        ('percentage', '百分比'),
        ('email', '邮箱'),
        ('phone', '电话'),
        ('url', '网址'),
        ('custom', '自定义'),
    ])
    
    # 实体位置
    start_position = models.IntegerField(verbose_name='开始位置')
    end_position = models.IntegerField(verbose_name='结束位置')
    
    # 实体信息
    confidence = models.FloatField(verbose_name='置信度')
    metadata = models.JSONField(default=dict, verbose_name='元数据')
    
    class Meta:
        verbose_name = '命名实体'
        verbose_name_plural = '命名实体'
        ordering = ['start_position']
        indexes = [
            models.Index(fields=['text_analysis', 'entity_type']),
            models.Index(fields=['entity_type', 'confidence']),
        ]


class TextClassification(models.Model):
    """文本分类"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    text_analysis = models.OneToOneField(TextAnalysis, on_delete=models.CASCADE, related_name='text_classification')
    
    # 分类信息
    category = models.CharField(max_length=100, verbose_name='分类')
    subcategory = models.CharField(max_length=100, null=True, blank=True, verbose_name='子分类')
    
    # 分类分数
    confidence = models.FloatField(verbose_name='置信度')
    probabilities = models.JSONField(default=dict, verbose_name='概率分布')
    
    # 分类标签
    tags = models.JSONField(default=list, verbose_name='标签')
    
    class Meta:
        verbose_name = '文本分类'
        verbose_name_plural = '文本分类'
        ordering = ['-confidence']
        indexes = [
            models.Index(fields=['category', 'subcategory']),
            models.Index(fields=['confidence']),
        ]


class TextSummary(models.Model):
    """文本摘要"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    text_analysis = models.OneToOneField(TextAnalysis, on_delete=models.CASCADE, related_name='text_summary')
    
    # 摘要信息
    summary = models.TextField(verbose_name='摘要内容')
    summary_type = models.CharField(max_length=20, verbose_name='摘要类型', choices=[
        ('extractive', '抽取式'),
        ('abstractive', '生成式'),
        ('hybrid', '混合式'),
    ])
    
    # 摘要配置
    max_length = models.IntegerField(default=200, verbose_name='最大长度')
    min_length = models.IntegerField(default=50, verbose_name='最小长度')
    
    # 摘要质量
    compression_ratio = models.FloatField(verbose_name='压缩比')
    coverage = models.FloatField(verbose_name='覆盖率')
    coherence = models.FloatField(verbose_name='连贯性')
    
    class Meta:
        verbose_name = '文本摘要'
        verbose_name_plural = '文本摘要'
        ordering = ['-compression_ratio']
        indexes = [
            models.Index(fields=['summary_type', 'compression_ratio']),
        ]


class Keyword(models.Model):
    """关键词"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    text_analysis = models.ForeignKey(TextAnalysis, on_delete=models.CASCADE, related_name='keywords')
    
    # 关键词信息
    word = models.CharField(max_length=100, verbose_name='关键词')
    frequency = models.IntegerField(verbose_name='频率')
    importance = models.FloatField(verbose_name='重要性')
    
    # 关键词类型
    word_type = models.CharField(max_length=20, verbose_name='词性', choices=[
        ('noun', '名词'),
        ('verb', '动词'),
        ('adjective', '形容词'),
        ('adverb', '副词'),
        ('pronoun', '代词'),
        ('preposition', '介词'),
        ('conjunction', '连词'),
        ('interjection', '感叹词'),
    ])
    
    # 关键词位置
    positions = models.JSONField(default=list, verbose_name='位置')
    
    class Meta:
        verbose_name = '关键词'
        verbose_name_plural = '关键词'
        ordering = ['-importance']
        indexes = [
            models.Index(fields=['text_analysis', 'word_type']),
            models.Index(fields=['importance', 'frequency']),
        ]


class NLPMetric(models.Model):
    """NLP指标"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    system = models.ForeignKey(NLPSystem, on_delete=models.CASCADE, related_name='nlp_metrics')
    
    # 指标信息
    metric_name = models.CharField(max_length=100, verbose_name='指标名称')
    metric_value = models.FloatField(verbose_name='指标值')
    metric_unit = models.CharField(max_length=20, verbose_name='单位')
    
    # 指标类型
    metric_type = models.CharField(max_length=50, verbose_name='指标类型', choices=[
        ('accuracy', '准确率'),
        ('precision', '精确率'),
        ('recall', '召回率'),
        ('f1_score', 'F1分数'),
        ('bleu_score', 'BLEU分数'),
        ('rouge_score', 'ROUGE分数'),
        ('perplexity', '困惑度'),
        ('response_time', '响应时间'),
    ])
    
    # 指标标签
    tags = models.JSONField(default=dict, verbose_name='标签')
    
    # 时间信息
    timestamp = models.DateTimeField(auto_now_add=True, verbose_name='时间戳')
    
    class Meta:
        verbose_name = 'NLP指标'
        verbose_name_plural = 'NLP指标'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['system', 'metric_name']),
            models.Index(fields=['metric_type', 'timestamp']),
            models.Index(fields=['timestamp']),
        ]


class NLPLog(models.Model):
    """NLP日志"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    system = models.ForeignKey(NLPSystem, on_delete=models.CASCADE, related_name='nlp_logs')
    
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
        verbose_name = 'NLP日志'
        verbose_name_plural = 'NLP日志'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['system', 'level']),
            models.Index(fields=['source', 'component']),
            models.Index(fields=['timestamp']),
        ]
