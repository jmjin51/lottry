"""
安全配置
"""
import os
from pathlib import Path

# 基础目录
BASE_DIR = Path(__file__).resolve().parent

# 安全配置
SECURITY_CONFIG = {
    # 密码策略
    'PASSWORD_MIN_LENGTH': 8,
    'PASSWORD_REQUIRE_UPPERCASE': True,
    'PASSWORD_REQUIRE_LOWERCASE': True,
    'PASSWORD_REQUIRE_NUMBERS': True,
    'PASSWORD_REQUIRE_SYMBOLS': True,
    'PASSWORD_MAX_AGE_DAYS': 90,
    
    # 会话安全
    'SESSION_COOKIE_SECURE': True,
    'SESSION_COOKIE_HTTPONLY': True,
    'SESSION_COOKIE_SAMESITE': 'Strict',
    'SESSION_EXPIRE_AT_BROWSER_CLOSE': True,
    'SESSION_COOKIE_AGE': 3600,  # 1小时
    
    # CSRF保护
    'CSRF_COOKIE_SECURE': True,
    'CSRF_COOKIE_HTTPONLY': True,
    'CSRF_COOKIE_SAMESITE': 'Strict',
    'CSRF_TRUSTED_ORIGINS': [
        'https://lottery.example.com',
        'https://www.lottery.example.com',
    ],
    
    # 安全头
    'SECURE_BROWSER_XSS_FILTER': True,
    'SECURE_CONTENT_TYPE_NOSNIFF': True,
    'X_FRAME_OPTIONS': 'DENY',
    
    # HTTPS重定向
    'SECURE_SSL_REDIRECT': True,
    'SECURE_HSTS_SECONDS': 31536000,  # 1年
    'SECURE_HSTS_INCLUDE_SUBDOMAINS': True,
    'SECURE_HSTS_PRELOAD': True,
    
    # 内容安全策略
    'CSP_DEFAULT_SRC': "'self'",
    'CSP_SCRIPT_SRC': "'self' 'unsafe-inline' 'unsafe-eval'",
    'CSP_STYLE_SRC': "'self' 'unsafe-inline'",
    'CSP_IMG_SRC': "'self' data: https:",
    'CSP_FONT_SRC': "'self' data:",
    'CSP_CONNECT_SRC': "'self' ws: wss:",
    'CSP_FRAME_ANCESTORS': "'none'",
    
    # 速率限制
    'RATE_LIMIT_ENABLED': True,
    'RATE_LIMIT_DEFAULT': (100, 60),  # 100次/分钟
    'RATE_LIMIT_LOGIN': (5, 60),      # 5次/分钟
    'RATE_LIMIT_PAYMENT': (10, 60),   # 10次/分钟
    'RATE_LIMIT_API': (30, 60),       # 30次/分钟
    
    # IP限制
    'IP_WHITELIST_ENABLED': True,
    'ADMIN_IPS': [
        '127.0.0.1',
        '::1',
        # 添加管理员IP
    ],
    'BLOCKED_IPS': [
        # 添加需要屏蔽的IP
    ],
    
    # 文件上传安全
    'FILE_UPLOAD_MAX_SIZE': 5 * 1024 * 1024,  # 5MB
    'ALLOWED_FILE_TYPES': [
        'image/jpeg',
        'image/png',
        'image/gif',
        'application/pdf',
    ],
    'FILE_UPLOAD_SCAN_VIRUS': True,
    
    # 数据库安全
    'DATABASE_ENCRYPTION': True,
    'SENSITIVE_FIELD_ENCRYPTION': True,
    
    # 日志安全
    'LOG_SENSITIVE_DATA': False,
    'AUDIT_LOG_ENABLED': True,
    'SECURITY_LOG_RETENTION_DAYS': 90,
    
    # 加密配置
    'ENCRYPTION_KEY': os.environ.get('ENCRYPTION_KEY', 'your-secret-key-here'),
    'JWT_SECRET_KEY': os.environ.get('JWT_SECRET_KEY', 'your-jwt-secret-key-here'),
    'JWT_ALGORITHM': 'HS256',
    'JWT_ACCESS_TOKEN_LIFETIME': 3600,  # 1小时
    'JWT_REFRESH_TOKEN_LIFETIME': 604800,  # 7天
    
    # 双因素认证
    'TWO_FACTOR_ENABLED': True,
    'TOTP_ISSUER_NAME': 'Lottery System',
    'TOTP_VALIDITY_WINDOW': 1,
    
    # 账户锁定
    'ACCOUNT_LOCKOUT_ENABLED': True,
    'MAX_LOGIN_ATTEMPTS': 5,
    'LOCKOUT_DURATION_MINUTES': 30,
    
    # 密码重置
    'PASSWORD_RESET_TOKEN_EXPIRY': 3600,  # 1小时
    'PASSWORD_RESET_EMAIL_TEMPLATE': 'security/password_reset_email.html',
    
    # 安全通知
    'SECURITY_NOTIFICATIONS_ENABLED': True,
    'NOTIFY_ON_LOGIN': True,
    'NOTIFY_ON_PASSWORD_CHANGE': True,
    'NOTIFY_ON_SUSPICIOUS_ACTIVITY': True,
    
    # API安全
    'API_RATE_LIMIT_ENABLED': True,
    'API_KEY_REQUIRED': True,
    'API_VERSIONING_ENABLED': True,
    
    # WebSocket安全
    'WEBSOCKET_AUTH_REQUIRED': True,
    'WEBSOCKET_RATE_LIMIT': (20, 60),  # 20次/分钟
    
    # 支付安全
    'PAYMENT_FRAUD_DETECTION': True,
    'PAYMENT_AMOUNT_LIMITS': {
        'daily': 10000,
        'weekly': 50000,
        'monthly': 200000,
    },
    'PAYMENT_IP_WHITELIST': True,
    
    # 数据脱敏
    'DATA_MASKING_ENABLED': True,
    'MASK_PHONE_NUMBER': True,
    'MASK_EMAIL': True,
    'MASK_ID_CARD': True,
    
    # 备份安全
    'BACKUP_ENCRYPTION': True,
    'BACKUP_RETENTION_DAYS': 30,
    'BACKUP_STORAGE_ENCRYPTED': True,
    
    # 监控安全
    'SECURITY_MONITORING_ENABLED': True,
    'INTRUSION_DETECTION_ENABLED': True,
    'ANOMALY_DETECTION_ENABLED': True,
    
    # 合规性
    'GDPR_COMPLIANCE': True,
    'DATA_RETENTION_DAYS': 2555,  # 7年
    'RIGHT_TO_BE_FORGOTTEN': True,
    'DATA_EXPORT_FORMAT': 'JSON',
    
    # 审计
    'AUDIT_TRAIL_ENABLED': True,
    'AUDIT_LOG_LEVEL': 'INFO',
    'AUDIT_RETENTION_DAYS': 2555,  # 7年
    
    # 安全扫描
    'VULNERABILITY_SCANNING': True,
    'DEPENDENCY_CHECK': True,
    'SECURITY_HEADERS_CHECK': True,
    
    # 错误处理
    'SECURE_ERROR_MESSAGES': True,
    'DEBUG_MODE_SECURE': False,
    'SENSITIVE_ERROR_HANDLING': True,
}
