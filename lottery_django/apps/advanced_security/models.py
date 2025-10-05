"""
高级安全防护模型
"""
from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone
import uuid
import json

User = get_user_model()


class SecurityThreat(models.Model):
    """安全威胁"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    threat_type = models.CharField(max_length=50, verbose_name='威胁类型', choices=[
        ('ddos', 'DDoS攻击'),
        ('brute_force', '暴力破解'),
        ('sql_injection', 'SQL注入'),
        ('xss', 'XSS攻击'),
        ('csrf', 'CSRF攻击'),
        ('malware', '恶意软件'),
        ('phishing', '钓鱼攻击'),
        ('data_breach', '数据泄露'),
        ('insider_threat', '内部威胁'),
        ('bot_attack', '机器人攻击'),
    ])
    
    # 威胁信息
    title = models.CharField(max_length=200, verbose_name='威胁标题')
    description = models.TextField(verbose_name='威胁描述')
    severity = models.CharField(max_length=20, verbose_name='严重程度', choices=[
        ('low', '低'),
        ('medium', '中'),
        ('high', '高'),
        ('critical', '严重'),
    ])
    
    # 攻击信息
    source_ip = models.GenericIPAddressField(verbose_name='源IP')
    target_ip = models.GenericIPAddressField(verbose_name='目标IP')
    user_agent = models.TextField(verbose_name='用户代理')
    attack_vector = models.CharField(max_length=100, verbose_name='攻击向量')
    
    # 威胁数据
    threat_data = models.JSONField(default=dict, verbose_name='威胁数据')
    indicators = models.JSONField(default=list, verbose_name='威胁指标')
    
    # 状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('detected', '已检测'),
        ('analyzing', '分析中'),
        ('confirmed', '已确认'),
        ('mitigated', '已缓解'),
        ('resolved', '已解决'),
        ('false_positive', '误报'),
    ], default='detected')
    
    # 时间信息
    detected_at = models.DateTimeField(auto_now_add=True, verbose_name='检测时间')
    resolved_at = models.DateTimeField(null=True, blank=True, verbose_name='解决时间')
    
    class Meta:
        verbose_name = '安全威胁'
        verbose_name_plural = '安全威胁'
        ordering = ['-detected_at']
        indexes = [
            models.Index(fields=['threat_type', 'severity']),
            models.Index(fields=['source_ip', 'detected_at']),
            models.Index(fields=['status', 'detected_at']),
        ]


class SecurityRule(models.Model):
    """安全规则"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200, verbose_name='规则名称')
    description = models.TextField(verbose_name='规则描述')
    
    # 规则类型
    rule_type = models.CharField(max_length=50, verbose_name='规则类型', choices=[
        ('ip_whitelist', 'IP白名单'),
        ('ip_blacklist', 'IP黑名单'),
        ('rate_limit', '频率限制'),
        ('geo_block', '地理位置阻止'),
        ('user_agent_block', '用户代理阻止'),
        ('sql_injection_detection', 'SQL注入检测'),
        ('xss_detection', 'XSS检测'),
        ('csrf_protection', 'CSRF保护'),
        ('file_upload_scan', '文件上传扫描'),
        ('login_anomaly', '登录异常检测'),
    ])
    
    # 规则配置
    conditions = models.JSONField(verbose_name='规则条件')
    actions = models.JSONField(verbose_name='规则动作')
    priority = models.IntegerField(default=0, verbose_name='优先级')
    
    # 状态
    is_active = models.BooleanField(default=True, verbose_name='是否启用')
    is_global = models.BooleanField(default=False, verbose_name='是否全局规则')
    
    # 统计信息
    match_count = models.BigIntegerField(default=0, verbose_name='匹配次数')
    last_matched = models.DateTimeField(null=True, blank=True, verbose_name='最后匹配时间')
    
    # 创建者
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='security_rules')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '安全规则'
        verbose_name_plural = '安全规则'
        ordering = ['-priority', '-created_at']
        indexes = [
            models.Index(fields=['rule_type', 'is_active']),
            models.Index(fields=['created_by']),
        ]


class SecurityIncident(models.Model):
    """安全事件"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    incident_type = models.CharField(max_length=50, verbose_name='事件类型', choices=[
        ('data_breach', '数据泄露'),
        ('unauthorized_access', '未授权访问'),
        ('malware_detection', '恶意软件检测'),
        ('suspicious_activity', '可疑活动'),
        ('system_compromise', '系统被入侵'),
        ('privilege_escalation', '权限提升'),
        ('data_exfiltration', '数据外泄'),
        ('account_takeover', '账户劫持'),
    ])
    
    # 事件信息
    title = models.CharField(max_length=200, verbose_name='事件标题')
    description = models.TextField(verbose_name='事件描述')
    severity = models.CharField(max_length=20, verbose_name='严重程度', choices=[
        ('low', '低'),
        ('medium', '中'),
        ('high', '高'),
        ('critical', '严重'),
    ])
    
    # 影响范围
    affected_users = models.IntegerField(default=0, verbose_name='受影响用户数')
    affected_systems = models.JSONField(default=list, verbose_name='受影响系统')
    data_compromised = models.BooleanField(default=False, verbose_name='数据是否泄露')
    
    # 事件数据
    incident_data = models.JSONField(default=dict, verbose_name='事件数据')
    evidence = models.JSONField(default=list, verbose_name='证据')
    
    # 状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('open', '开放'),
        ('investigating', '调查中'),
        ('contained', '已控制'),
        ('resolved', '已解决'),
        ('closed', '已关闭'),
    ], default='open')
    
    # 时间信息
    occurred_at = models.DateTimeField(verbose_name='发生时间')
    detected_at = models.DateTimeField(auto_now_add=True, verbose_name='检测时间')
    resolved_at = models.DateTimeField(null=True, blank=True, verbose_name='解决时间')
    
    # 处理人
    assigned_to = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, verbose_name='分配给')
    resolved_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='resolved_incidents', verbose_name='解决人')
    
    class Meta:
        verbose_name = '安全事件'
        verbose_name_plural = '安全事件'
        ordering = ['-detected_at']
        indexes = [
            models.Index(fields=['incident_type', 'severity']),
            models.Index(fields=['status', 'detected_at']),
            models.Index(fields=['assigned_to']),
        ]


class SecurityLog(models.Model):
    """安全日志"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='security_logs')
    
    # 日志信息
    event_type = models.CharField(max_length=50, verbose_name='事件类型', choices=[
        ('login', '登录'),
        ('logout', '登出'),
        ('failed_login', '登录失败'),
        ('password_change', '密码修改'),
        ('permission_change', '权限修改'),
        ('data_access', '数据访问'),
        ('data_modification', '数据修改'),
        ('system_access', '系统访问'),
        ('api_access', 'API访问'),
        ('file_upload', '文件上传'),
        ('file_download', '文件下载'),
    ])
    
    # 请求信息
    ip_address = models.GenericIPAddressField(verbose_name='IP地址')
    user_agent = models.TextField(verbose_name='用户代理')
    request_method = models.CharField(max_length=10, verbose_name='请求方法')
    request_path = models.CharField(max_length=500, verbose_name='请求路径')
    request_data = models.JSONField(default=dict, verbose_name='请求数据')
    
    # 响应信息
    response_status = models.IntegerField(verbose_name='响应状态')
    response_time = models.FloatField(verbose_name='响应时间(毫秒)')
    
    # 安全信息
    risk_level = models.CharField(max_length=20, verbose_name='风险级别', choices=[
        ('low', '低'),
        ('medium', '中'),
        ('high', '高'),
        ('critical', '严重'),
    ], default='low')
    
    # 地理位置
    country = models.CharField(max_length=100, null=True, blank=True, verbose_name='国家')
    region = models.CharField(max_length=100, null=True, blank=True, verbose_name='地区')
    city = models.CharField(max_length=100, null=True, blank=True, verbose_name='城市')
    
    # 时间戳
    timestamp = models.DateTimeField(auto_now_add=True, verbose_name='时间戳')
    
    class Meta:
        verbose_name = '安全日志'
        verbose_name_plural = '安全日志'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['event_type', 'timestamp']),
            models.Index(fields=['ip_address', 'timestamp']),
            models.Index(fields=['user', 'timestamp']),
            models.Index(fields=['risk_level', 'timestamp']),
        ]


class SecurityPolicy(models.Model):
    """安全策略"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200, verbose_name='策略名称')
    description = models.TextField(verbose_name='策略描述')
    
    # 策略类型
    policy_type = models.CharField(max_length=50, verbose_name='策略类型', choices=[
        ('password_policy', '密码策略'),
        ('access_control', '访问控制'),
        ('data_protection', '数据保护'),
        ('network_security', '网络安全'),
        ('incident_response', '事件响应'),
        ('backup_policy', '备份策略'),
        ('encryption_policy', '加密策略'),
        ('audit_policy', '审计策略'),
    ])
    
    # 策略配置
    policy_config = models.JSONField(verbose_name='策略配置')
    enforcement_level = models.CharField(max_length=20, verbose_name='执行级别', choices=[
        ('advisory', '建议'),
        ('mandatory', '强制'),
        ('critical', '关键'),
    ])
    
    # 适用范围
    scope = models.CharField(max_length=50, verbose_name='适用范围', choices=[
        ('global', '全局'),
        ('department', '部门'),
        ('user_group', '用户组'),
        ('individual', '个人'),
    ])
    
    # 状态
    is_active = models.BooleanField(default=True, verbose_name='是否启用')
    is_approved = models.BooleanField(default=False, verbose_name='是否已批准')
    
    # 时间信息
    effective_date = models.DateTimeField(verbose_name='生效日期')
    expiry_date = models.DateTimeField(null=True, blank=True, verbose_name='过期日期')
    
    # 创建者
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='security_policies')
    approved_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='approved_policies', verbose_name='批准人')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '安全策略'
        verbose_name_plural = '安全策略'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['policy_type', 'is_active']),
            models.Index(fields=['scope', 'effective_date']),
            models.Index(fields=['created_by']),
        ]


class SecurityAudit(models.Model):
    """安全审计"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    audit_type = models.CharField(max_length=50, verbose_name='审计类型', choices=[
        ('compliance', '合规审计'),
        ('security', '安全审计'),
        ('access', '访问审计'),
        ('data', '数据审计'),
        ('system', '系统审计'),
        ('network', '网络审计'),
    ])
    
    # 审计信息
    title = models.CharField(max_length=200, verbose_name='审计标题')
    description = models.TextField(verbose_name='审计描述')
    scope = models.JSONField(verbose_name='审计范围')
    
    # 审计结果
    findings = models.JSONField(default=list, verbose_name='发现的问题')
    recommendations = models.JSONField(default=list, verbose_name='建议')
    risk_assessment = models.JSONField(default=dict, verbose_name='风险评估')
    
    # 状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('planned', '计划中'),
        ('in_progress', '进行中'),
        ('completed', '已完成'),
        ('cancelled', '已取消'),
    ], default='planned')
    
    # 时间信息
    start_date = models.DateTimeField(verbose_name='开始日期')
    end_date = models.DateTimeField(null=True, blank=True, verbose_name='结束日期')
    due_date = models.DateTimeField(verbose_name='截止日期')
    
    # 审计员
    auditor = models.ForeignKey(User, on_delete=models.CASCADE, related_name='security_audits')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '安全审计'
        verbose_name_plural = '安全审计'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['audit_type', 'status']),
            models.Index(fields=['auditor', 'start_date']),
        ]


class SecurityCompliance(models.Model):
    """安全合规"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    framework = models.CharField(max_length=50, verbose_name='合规框架', choices=[
        ('iso27001', 'ISO 27001'),
        ('pci_dss', 'PCI DSS'),
        ('gdpr', 'GDPR'),
        ('sox', 'SOX'),
        ('hipaa', 'HIPAA'),
        ('nist', 'NIST'),
        ('cobit', 'COBIT'),
    ])
    
    # 合规信息
    requirement = models.CharField(max_length=200, verbose_name='合规要求')
    description = models.TextField(verbose_name='要求描述')
    control_id = models.CharField(max_length=100, verbose_name='控制ID')
    
    # 合规状态
    compliance_status = models.CharField(max_length=20, verbose_name='合规状态', choices=[
        ('compliant', '合规'),
        ('non_compliant', '不合规'),
        ('partially_compliant', '部分合规'),
        ('not_applicable', '不适用'),
    ])
    
    # 证据
    evidence = models.JSONField(default=list, verbose_name='合规证据')
    gaps = models.JSONField(default=list, verbose_name='合规差距')
    remediation_plan = models.TextField(null=True, blank=True, verbose_name='补救计划')
    
    # 评估信息
    last_assessment = models.DateTimeField(verbose_name='最后评估时间')
    next_assessment = models.DateTimeField(verbose_name='下次评估时间')
    assessor = models.ForeignKey(User, on_delete=models.CASCADE, related_name='compliance_assessments')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '安全合规'
        verbose_name_plural = '安全合规'
        ordering = ['framework', 'control_id']
        indexes = [
            models.Index(fields=['framework', 'compliance_status']),
            models.Index(fields=['assessor', 'last_assessment']),
        ]
