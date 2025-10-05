"""
安全工具类
"""
import hashlib
import hmac
import secrets
import string
import re
import time
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from django.conf import settings
from django.core.cache import cache
from django.contrib.auth import get_user_model
from django.utils import timezone
from django.core.mail import send_mail
from django.template.loader import render_to_string
import pyotp
import qrcode
from io import BytesIO
import base64

User = get_user_model()


class PasswordValidator:
    """密码验证器"""
    
    @staticmethod
    def validate_password(password: str) -> Dict[str, Any]:
        """验证密码强度"""
        result = {
            'valid': True,
            'errors': [],
            'strength': 'weak'
        }
        
        # 长度检查
        if len(password) < 8:
            result['valid'] = False
            result['errors'].append('密码长度至少8位')
        
        # 大写字母检查
        if not re.search(r'[A-Z]', password):
            result['valid'] = False
            result['errors'].append('密码必须包含大写字母')
        
        # 小写字母检查
        if not re.search(r'[a-z]', password):
            result['valid'] = False
            result['errors'].append('密码必须包含小写字母')
        
        # 数字检查
        if not re.search(r'\d', password):
            result['valid'] = False
            result['errors'].append('密码必须包含数字')
        
        # 特殊字符检查
        if not re.search(r'[!@#$%^&*(),.?":{}|<>]', password):
            result['valid'] = False
            result['errors'].append('密码必须包含特殊字符')
        
        # 常见密码检查
        common_passwords = [
            'password', '123456', '123456789', 'qwerty', 'abc123',
            'password123', 'admin', 'letmein', 'welcome', 'monkey'
        ]
        if password.lower() in common_passwords:
            result['valid'] = False
            result['errors'].append('密码过于简单')
        
        # 计算密码强度
        if result['valid']:
            strength_score = 0
            if len(password) >= 12:
                strength_score += 1
            if re.search(r'[A-Z]', password):
                strength_score += 1
            if re.search(r'[a-z]', password):
                strength_score += 1
            if re.search(r'\d', password):
                strength_score += 1
            if re.search(r'[!@#$%^&*(),.?":{}|<>]', password):
                strength_score += 1
            
            if strength_score >= 4:
                result['strength'] = 'strong'
            elif strength_score >= 3:
                result['strength'] = 'medium'
            else:
                result['strength'] = 'weak'
        
        return result
    
    @staticmethod
    def generate_strong_password(length: int = 12) -> str:
        """生成强密码"""
        characters = string.ascii_letters + string.digits + '!@#$%^&*'
        password = ''.join(secrets.choice(characters) for _ in range(length))
        return password


class TwoFactorAuth:
    """双因素认证"""
    
    @staticmethod
    def generate_secret() -> str:
        """生成TOTP密钥"""
        return pyotp.random_base32()
    
    @staticmethod
    def generate_qr_code(user: User, secret: str) -> str:
        """生成二维码"""
        totp_uri = pyotp.totp.TOTP(secret).provisioning_uri(
            name=user.username,
            issuer_name=settings.SECURITY_CONFIG.get('TOTP_ISSUER_NAME', 'Lottery System')
        )
        
        qr = qrcode.QRCode(version=1, box_size=10, border=5)
        qr.add_data(totp_uri)
        qr.make(fit=True)
        
        img = qr.make_image(fill_color="black", back_color="white")
        buffer = BytesIO()
        img.save(buffer, format='PNG')
        buffer.seek(0)
        
        return base64.b64encode(buffer.getvalue()).decode()
    
    @staticmethod
    def verify_token(secret: str, token: str) -> bool:
        """验证TOTP令牌"""
        totp = pyotp.TOTP(secret)
        return totp.verify(token, valid_window=1)
    
    @staticmethod
    def get_current_token(secret: str) -> str:
        """获取当前TOTP令牌"""
        totp = pyotp.TOTP(secret)
        return totp.now()


class AccountLockout:
    """账户锁定管理"""
    
    @staticmethod
    def record_failed_attempt(user: User, ip_address: str) -> None:
        """记录失败尝试"""
        cache_key = f"failed_attempts:{user.id}:{ip_address}"
        attempts = cache.get(cache_key, 0) + 1
        cache.set(cache_key, attempts, 3600)  # 1小时过期
        
        # 检查是否达到最大尝试次数
        max_attempts = settings.SECURITY_CONFIG.get('MAX_LOGIN_ATTEMPTS', 5)
        if attempts >= max_attempts:
            AccountLockout.lock_account(user, ip_address)
    
    @staticmethod
    def lock_account(user: User, ip_address: str) -> None:
        """锁定账户"""
        lockout_duration = settings.SECURITY_CONFIG.get('LOCKOUT_DURATION_MINUTES', 30)
        cache_key = f"account_locked:{user.id}"
        cache.set(cache_key, True, lockout_duration * 60)
        
        # 记录锁定事件
        logger.warning(f"账户 {user.username} 被锁定，IP: {ip_address}")
    
    @staticmethod
    def is_account_locked(user: User) -> bool:
        """检查账户是否被锁定"""
        cache_key = f"account_locked:{user.id}"
        return cache.get(cache_key, False)
    
    @staticmethod
    def clear_failed_attempts(user: User, ip_address: str) -> None:
        """清除失败尝试记录"""
        cache_key = f"failed_attempts:{user.id}:{ip_address}"
        cache.delete(cache_key)


class SecurityAudit:
    """安全审计"""
    
    @staticmethod
    def log_security_event(event_type: str, user: Optional[User], 
                          ip_address: str, details: Dict[str, Any]) -> None:
        """记录安全事件"""
        event = {
            'timestamp': timezone.now().isoformat(),
            'event_type': event_type,
            'user_id': user.id if user else None,
            'username': user.username if user else None,
            'ip_address': ip_address,
            'details': details
        }
        
        # 记录到日志
        logger.info(f"安全事件: {event}")
        
        # 可以发送到外部安全系统
        if settings.SECURITY_CONFIG.get('SECURITY_NOTIFICATIONS_ENABLED'):
            SecurityAudit.send_security_alert(event)
    
    @staticmethod
    def send_security_alert(event: Dict[str, Any]) -> None:
        """发送安全告警"""
        # 实现安全告警逻辑
        pass


class DataMasking:
    """数据脱敏"""
    
    @staticmethod
    def mask_phone_number(phone: str) -> str:
        """脱敏手机号"""
        if len(phone) >= 11:
            return phone[:3] + '****' + phone[-4:]
        return phone
    
    @staticmethod
    def mask_email(email: str) -> str:
        """脱敏邮箱"""
        if '@' in email:
            local, domain = email.split('@', 1)
            if len(local) > 2:
                masked_local = local[0] + '*' * (len(local) - 2) + local[-1]
            else:
                masked_local = local[0] + '*'
            return f"{masked_local}@{domain}"
        return email
    
    @staticmethod
    def mask_id_card(id_card: str) -> str:
        """脱敏身份证号"""
        if len(id_card) >= 18:
            return id_card[:6] + '********' + id_card[-4:]
        return id_card
    
    @staticmethod
    def mask_bank_card(card_number: str) -> str:
        """脱敏银行卡号"""
        if len(card_number) >= 16:
            return card_number[:4] + ' **** **** ' + card_number[-4:]
        return card_number


class EncryptionUtils:
    """加密工具"""
    
    @staticmethod
    def encrypt_data(data: str, key: Optional[str] = None) -> str:
        """加密数据"""
        if not key:
            key = settings.SECURITY_CONFIG.get('ENCRYPTION_KEY')
        
        # 使用HMAC进行加密
        return hmac.new(
            key.encode(),
            data.encode(),
            hashlib.sha256
        ).hexdigest()
    
    @staticmethod
    def generate_api_key() -> str:
        """生成API密钥"""
        return secrets.token_urlsafe(32)
    
    @staticmethod
    def generate_session_token() -> str:
        """生成会话令牌"""
        return secrets.token_urlsafe(64)


class VulnerabilityScanner:
    """漏洞扫描器"""
    
    @staticmethod
    def scan_sql_injection(query: str) -> bool:
        """扫描SQL注入"""
        sql_patterns = [
            r'union\s+select',
            r'select\s+.*\s+from',
            r'insert\s+into',
            r'update\s+.*\s+set',
            r'delete\s+from',
            r'drop\s+table',
            r'create\s+table',
            r'alter\s+table',
            r'exec\s*\(',
            r'execute\s*\(',
        ]
        
        for pattern in sql_patterns:
            if re.search(pattern, query, re.IGNORECASE):
                return True
        return False
    
    @staticmethod
    def scan_xss(content: str) -> bool:
        """扫描XSS攻击"""
        xss_patterns = [
            r'<script[^>]*>.*?</script>',
            r'javascript:',
            r'on\w+\s*=',
            r'<iframe[^>]*>',
            r'<object[^>]*>',
            r'<embed[^>]*>',
        ]
        
        for pattern in xss_patterns:
            if re.search(pattern, content, re.IGNORECASE):
                return True
        return False
    
    @staticmethod
    def scan_path_traversal(path: str) -> bool:
        """扫描路径遍历攻击"""
        traversal_patterns = [
            r'\.\./',
            r'\.\.\\',
            r'%2e%2e%2f',
            r'%2e%2e%5c',
            r'\.\.%2f',
            r'\.\.%5c',
        ]
        
        for pattern in traversal_patterns:
            if re.search(pattern, path, re.IGNORECASE):
                return True
        return False


class SecurityHeaders:
    """安全头管理"""
    
    @staticmethod
    def get_security_headers() -> Dict[str, str]:
        """获取安全头配置"""
        return {
            'X-Frame-Options': 'DENY',
            'X-Content-Type-Options': 'nosniff',
            'X-XSS-Protection': '1; mode=block',
            'Referrer-Policy': 'strict-origin-when-cross-origin',
            'Content-Security-Policy': (
                "default-src 'self'; "
                "script-src 'self' 'unsafe-inline' 'unsafe-eval'; "
                "style-src 'self' 'unsafe-inline'; "
                "img-src 'self' data: https:; "
                "font-src 'self' data:; "
                "connect-src 'self' ws: wss:; "
                "frame-ancestors 'none';"
            ),
            'Permissions-Policy': (
                "geolocation=(), "
                "microphone=(), "
                "camera=(), "
                "payment=(), "
                "usb=(), "
                "magnetometer=(), "
                "gyroscope=(), "
                "speaker=()"
            ),
            'Strict-Transport-Security': 'max-age=31536000; includeSubDomains; preload',
        }


class DeviceFingerprint:
    """设备指纹管理"""
    
    @staticmethod
    def generate_fingerprint(user_agent: str, screen_resolution: str, 
                           timezone: str, language: str, additional_data: Dict[str, Any] = None) -> str:
        """生成设备指纹"""
        # 基础指纹数据
        fingerprint_data = f"{user_agent}|{screen_resolution}|{timezone}|{language}"
        
        # 添加额外数据
        if additional_data:
            for key, value in sorted(additional_data.items()):
                fingerprint_data += f"|{key}:{value}"
        
        # 生成SHA256哈希
        return hashlib.sha256(fingerprint_data.encode('utf-8')).hexdigest()
    
    @staticmethod
    def generate_device_hash(device_fingerprint: str) -> str:
        """生成设备哈希（用于快速比较）"""
        return hashlib.md5(device_fingerprint.encode('utf-8')).hexdigest()
    
    @staticmethod
    def validate_fingerprint(fingerprint: str) -> bool:
        """验证设备指纹格式"""
        # 检查指纹长度（SHA256应该是64位十六进制）
        if len(fingerprint) != 64:
            return False
        
        # 检查是否为有效的十六进制字符串
        try:
            int(fingerprint, 16)
            return True
        except ValueError:
            return False
    
    @staticmethod
    def detect_device_type(user_agent: str) -> str:
        """检测设备类型"""
        user_agent_lower = user_agent.lower()
        
        # 移动设备检测
        mobile_keywords = ['mobile', 'android', 'iphone', 'ipad', 'blackberry', 'windows phone']
        if any(keyword in user_agent_lower for keyword in mobile_keywords):
            if 'ipad' in user_agent_lower:
                return 'tablet'
            return 'mobile'
        
        # 平板设备检测
        tablet_keywords = ['tablet', 'ipad', 'kindle', 'silk']
        if any(keyword in user_agent_lower for keyword in tablet_keywords):
            return 'tablet'
        
        # 桌面设备检测
        desktop_keywords = ['windows', 'macintosh', 'linux', 'x11']
        if any(keyword in user_agent_lower for keyword in desktop_keywords):
            if 'macintosh' in user_agent_lower:
                return 'laptop'
            return 'desktop'
        
        # 智能电视检测
        tv_keywords = ['smart-tv', 'smarttv', 'tv', 'roku', 'chromecast']
        if any(keyword in user_agent_lower for keyword in tv_keywords):
            return 'tv'
        
        # 智能手表检测
        watch_keywords = ['watch', 'wearable', 'smartwatch']
        if any(keyword in user_agent_lower for keyword in watch_keywords):
            return 'watch'
        
        return 'other'
    
    @staticmethod
    def extract_browser_info(user_agent: str) -> Dict[str, str]:
        """提取浏览器信息"""
        browser_info = {
            'browser': 'Unknown',
            'version': 'Unknown',
            'os': 'Unknown'
        }
        
        user_agent_lower = user_agent.lower()
        
        # Chrome检测
        if 'chrome' in user_agent_lower and 'edge' not in user_agent_lower:
            browser_info['browser'] = 'Chrome'
            # 提取版本号
            chrome_match = re.search(r'chrome/(\d+\.\d+)', user_agent_lower)
            if chrome_match:
                browser_info['version'] = chrome_match.group(1)
        
        # Firefox检测
        elif 'firefox' in user_agent_lower:
            browser_info['browser'] = 'Firefox'
            firefox_match = re.search(r'firefox/(\d+\.\d+)', user_agent_lower)
            if firefox_match:
                browser_info['version'] = firefox_match.group(1)
        
        # Safari检测
        elif 'safari' in user_agent_lower and 'chrome' not in user_agent_lower:
            browser_info['browser'] = 'Safari'
            safari_match = re.search(r'version/(\d+\.\d+)', user_agent_lower)
            if safari_match:
                browser_info['version'] = safari_match.group(1)
        
        # Edge检测
        elif 'edge' in user_agent_lower:
            browser_info['browser'] = 'Edge'
            edge_match = re.search(r'edge/(\d+\.\d+)', user_agent_lower)
            if edge_match:
                browser_info['version'] = edge_match.group(1)
        
        # 操作系统检测
        if 'windows' in user_agent_lower:
            browser_info['os'] = 'Windows'
        elif 'macintosh' in user_agent_lower or 'mac os' in user_agent_lower:
            browser_info['os'] = 'macOS'
        elif 'linux' in user_agent_lower:
            browser_info['os'] = 'Linux'
        elif 'android' in user_agent_lower:
            browser_info['os'] = 'Android'
        elif 'iphone' in user_agent_lower or 'ipad' in user_agent_lower:
            browser_info['os'] = 'iOS'
        
        return browser_info
    
    @staticmethod
    def is_suspicious_device(fingerprint: str, user_agent: str, ip_address: str) -> bool:
        """检测可疑设备"""
        # 检查设备指纹是否异常
        if not DeviceFingerprint.validate_fingerprint(fingerprint):
            return True
        
        # 检查用户代理是否异常
        if len(user_agent) < 10 or len(user_agent) > 1000:
            return True
        
        # 检查是否包含可疑关键词
        suspicious_keywords = ['bot', 'crawler', 'spider', 'scraper', 'automation']
        if any(keyword in user_agent.lower() for keyword in suspicious_keywords):
            return True
        
        # 检查IP地址是否异常
        if not DeviceFingerprint.is_valid_ip(ip_address):
            return True
        
        return False
    
    @staticmethod
    def is_valid_ip(ip_address: str) -> bool:
        """验证IP地址格式"""
        import ipaddress
        try:
            ipaddress.ip_address(ip_address)
            return True
        except ValueError:
            return False
    
    @staticmethod
    def get_device_risk_score(fingerprint: str, user_agent: str, ip_address: str, 
                            login_count: int, failed_attempts: int) -> int:
        """计算设备风险评分（0-100）"""
        risk_score = 0
        
        # 基础风险评分
        if DeviceFingerprint.is_suspicious_device(fingerprint, user_agent, ip_address):
            risk_score += 50
        
        # 登录次数风险
        if login_count == 0:
            risk_score += 20  # 新设备
        elif login_count < 5:
            risk_score += 10  # 新设备但有过登录
        
        # 失败次数风险
        if failed_attempts > 0:
            risk_score += min(failed_attempts * 5, 30)
        
        # IP地址风险（简单检查）
        if ip_address.startswith('127.') or ip_address.startswith('192.168.'):
            risk_score += 5  # 内网IP
        
        return min(risk_score, 100)
    
    @staticmethod
    def should_require_verification(risk_score: int, trust_level: str) -> bool:
        """判断是否需要额外验证"""
        # 高风险设备总是需要验证
        if risk_score >= 70:
            return True
        
        # 未知信任级别的设备需要验证
        if trust_level == 'unknown' and risk_score >= 30:
            return True
        
        # 可疑设备需要验证
        if trust_level == 'suspicious':
            return True
        
        return False
