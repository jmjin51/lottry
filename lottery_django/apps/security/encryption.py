"""
数据加密模块
提供数据加密和解密功能
"""
import hashlib
import hmac
import base64
import secrets
import logging
import time
import json
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from django.conf import settings
from django.core.cache import cache

logger = logging.getLogger('lottery_django.security')


class EncryptionService:
    """加密服务"""
    
    def __init__(self):
        self.secret_key = settings.SECRET_KEY.encode('utf-8')
        self.salt = b'lottery_django_salt'  # 在生产环境中应该使用随机盐
    
    def generate_key(self):
        """生成加密密钥"""
        return Fernet.generate_key()
    
    def derive_key(self, password, salt=None):
        """从密码派生密钥"""
        if salt is None:
            salt = secrets.token_bytes(16)
        
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100000,
        )
        key = base64.urlsafe_b64encode(kdf.derive(password.encode('utf-8')))
        return key, salt
    
    def encrypt_data(self, data, key=None):
        """加密数据"""
        try:
            if key is None:
                key = self.generate_key()
            
            f = Fernet(key)
            
            # 如果数据是字典或列表，先转换为JSON
            if isinstance(data, (dict, list)):
                data = json.dumps(data, ensure_ascii=False)
            elif not isinstance(data, str):
                data = str(data)
            
            encrypted_data = f.encrypt(data.encode('utf-8'))
            return base64.urlsafe_b64encode(encrypted_data).decode('utf-8')
        except Exception as e:
            logger.error(f"Data encryption failed: {e}")
            raise
    
    def decrypt_data(self, encrypted_data, key):
        """解密数据"""
        try:
            f = Fernet(key)
            encrypted_bytes = base64.urlsafe_b64decode(encrypted_data.encode('utf-8'))
            decrypted_data = f.decrypt(encrypted_bytes)
            return decrypted_data.decode('utf-8')
        except Exception as e:
            logger.error(f"Data decryption failed: {e}")
            raise
    
    def encrypt_sensitive_field(self, value):
        """加密敏感字段"""
        if not value:
            return value
        
        # 使用项目密钥加密
        key, _ = self.derive_key(settings.SECRET_KEY, self.salt)
        return self.encrypt_data(value, key)
    
    def decrypt_sensitive_field(self, encrypted_value):
        """解密敏感字段"""
        if not encrypted_value:
            return encrypted_value
        
        try:
            key, _ = self.derive_key(settings.SECRET_KEY, self.salt)
            return self.decrypt_data(encrypted_value, key)
        except Exception:
            # 如果解密失败，返回原值（可能是未加密的数据）
            return encrypted_value


class PasswordEncryption:
    """密码加密"""
    
    @staticmethod
    def hash_password(password, salt=None):
        """哈希密码"""
        if salt is None:
            salt = secrets.token_hex(16)
        
        # 使用PBKDF2进行密码哈希
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt.encode('utf-8'),
            iterations=100000,
        )
        key = base64.urlsafe_b64encode(kdf.derive(password.encode('utf-8')))
        return key.decode('utf-8'), salt
    
    @staticmethod
    def verify_password(password, hashed_password, salt):
        """验证密码"""
        try:
            new_hash, _ = PasswordEncryption.hash_password(password, salt)
            return hmac.compare_digest(new_hash, hashed_password)
        except Exception as e:
            logger.error(f"Password verification failed: {e}")
            return False


class TokenEncryption:
    """Token加密"""
    
    def __init__(self):
        self.secret_key = settings.SECRET_KEY.encode('utf-8')
    
    def generate_token(self, data):
        """生成加密Token"""
        try:
            # 将数据转换为JSON
            if isinstance(data, dict):
                data_str = json.dumps(data, sort_keys=True)
            else:
                data_str = str(data)
            
            # 生成HMAC签名
            signature = hmac.new(
                self.secret_key,
                data_str.encode('utf-8'),
                hashlib.sha256
            ).hexdigest()
            
            # 组合数据和签名
            token_data = {
                'data': data_str,
                'signature': signature,
                'timestamp': int(time.time())
            }
            
            # 编码Token
            token_str = json.dumps(token_data)
            return base64.urlsafe_b64encode(token_str.encode('utf-8')).decode('utf-8')
        except Exception as e:
            logger.error(f"Token generation failed: {e}")
            raise
    
    def verify_token(self, token):
        """验证Token"""
        try:
            # 解码Token
            token_str = base64.urlsafe_b64decode(token.encode('utf-8')).decode('utf-8')
            token_data = json.loads(token_str)
            
            # 验证签名
            expected_signature = hmac.new(
                self.secret_key,
                token_data['data'].encode('utf-8'),
                hashlib.sha256
            ).hexdigest()
            
            if not hmac.compare_digest(token_data['signature'], expected_signature):
                return None
            
            # 验证时间戳（可选）
            import time
            if 'timestamp' in token_data:
                current_time = int(time.time())
                token_time = token_data['timestamp']
                # Token有效期24小时
                if current_time - token_time > 86400:
                    return None
            
            return json.loads(token_data['data'])
        except Exception as e:
            logger.error(f"Token verification failed: {e}")
            return None


class DatabaseEncryption:
    """数据库加密"""
    
    def __init__(self):
        self.encryption_service = EncryptionService()
    
    def encrypt_field(self, field_name, value):
        """加密数据库字段"""
        if not value:
            return value
        
        # 根据字段类型选择加密方式
        if field_name in ['password', 'secret_key', 'api_key']:
            # 敏感字段使用强加密
            return self.encryption_service.encrypt_sensitive_field(value)
        elif field_name in ['email', 'mobile', 'id_card']:
            # 个人信息使用中等加密
            return self.encryption_service.encrypt_data(value)
        else:
            # 其他字段不加密
            return value
    
    def decrypt_field(self, field_name, encrypted_value):
        """解密数据库字段"""
        if not encrypted_value:
            return encrypted_value
        
        try:
            if field_name in ['password', 'secret_key', 'api_key']:
                return self.encryption_service.decrypt_sensitive_field(encrypted_value)
            elif field_name in ['email', 'mobile', 'id_card']:
                return self.encryption_service.decrypt_data(encrypted_value, None)
            else:
                return encrypted_value
        except Exception:
            return encrypted_value


class FileEncryption:
    """文件加密"""
    
    def __init__(self):
        self.encryption_service = EncryptionService()
    
    def encrypt_file(self, file_path, output_path=None):
        """加密文件"""
        try:
            with open(file_path, 'rb') as f:
                file_data = f.read()
            
            # 生成文件密钥
            key = self.encryption_service.generate_key()
            encrypted_data = self.encryption_service.encrypt_data(file_data.decode('utf-8'), key)
            
            if output_path is None:
                output_path = file_path + '.enc'
            
            with open(output_path, 'w') as f:
                f.write(encrypted_data)
            
            return output_path, key
        except Exception as e:
            logger.error(f"File encryption failed: {e}")
            raise
    
    def decrypt_file(self, encrypted_file_path, key, output_path=None):
        """解密文件"""
        try:
            with open(encrypted_file_path, 'r') as f:
                encrypted_data = f.read()
            
            decrypted_data = self.encryption_service.decrypt_data(encrypted_data, key)
            
            if output_path is None:
                output_path = encrypted_file_path.replace('.enc', '')
            
            with open(output_path, 'w') as f:
                f.write(decrypted_data)
            
            return output_path
        except Exception as e:
            logger.error(f"File decryption failed: {e}")
            raise


class CacheEncryption:
    """缓存加密"""
    
    def __init__(self):
        self.encryption_service = EncryptionService()
        self.cache_key_prefix = 'encrypted_cache:'
    
    def set_encrypted(self, key, value, timeout=None):
        """设置加密缓存"""
        try:
            encrypted_value = self.encryption_service.encrypt_data(value)
            cache_key = f"{self.cache_key_prefix}{key}"
            cache.set(cache_key, encrypted_value, timeout)
        except Exception as e:
            logger.error(f"Encrypted cache set failed: {e}")
            raise
    
    def get_encrypted(self, key):
        """获取加密缓存"""
        try:
            cache_key = f"{self.cache_key_prefix}{key}"
            encrypted_value = cache.get(cache_key)
            
            if encrypted_value is None:
                return None
            
            return self.encryption_service.decrypt_data(encrypted_value, None)
        except Exception as e:
            logger.error(f"Encrypted cache get failed: {e}")
            return None
    
    def delete_encrypted(self, key):
        """删除加密缓存"""
        try:
            cache_key = f"{self.cache_key_prefix}{key}"
            cache.delete(cache_key)
        except Exception as e:
            logger.error(f"Encrypted cache delete failed: {e}")


# 全局加密服务实例
encryption_service = EncryptionService()
password_encryption = PasswordEncryption()
token_encryption = TokenEncryption()
database_encryption = DatabaseEncryption()
file_encryption = FileEncryption()
cache_encryption = CacheEncryption()


def encrypt_sensitive_data(data):
    """加密敏感数据"""
    return encryption_service.encrypt_sensitive_field(data)


def decrypt_sensitive_data(encrypted_data):
    """解密敏感数据"""
    return encryption_service.decrypt_sensitive_field(encrypted_data)


def generate_secure_token(data):
    """生成安全Token"""
    return token_encryption.generate_token(data)


def verify_secure_token(token):
    """验证安全Token"""
    return token_encryption.verify_token(token)
