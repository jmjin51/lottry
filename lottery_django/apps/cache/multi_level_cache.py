"""
多级缓存架构实现
"""
import time
import json
import hashlib
from typing import Any, Optional, Dict, List, Callable, Union
from django.core.cache import cache
from django.core.cache.utils import make_template_fragment_key
from django.conf import settings
from django.utils.encoding import force_str
import logging

logger = logging.getLogger('lottery_django.cache')


class MultiLevelCache:
    """多级缓存架构"""
    
    def __init__(self):
        self.levels = {
            'l1': 'local',      # 本地内存缓存
            'l2': 'redis',      # Redis缓存
            'l3': 'database',   # 数据库缓存
        }
        self.cache_managers = {
            'local': LocalCacheManager(),
            'redis': RedisCacheManager(),
            'database': DatabaseCacheManager(),
        }
    
    def get(self, key: str, default: Any = None, level: Optional[str] = None) -> Any:
        """多级缓存获取"""
        if level:
            # 指定级别获取
            return self._get_from_level(key, level, default)
        
        # 按级别顺序获取
        for level_name in ['l1', 'l2', 'l3']:
            value = self._get_from_level(key, level_name, None)
            if value is not None:
                # 回写到上级缓存
                self._write_back_to_upper_levels(key, value, level_name)
                return value
        
        return default
    
    def set(self, key: str, value: Any, timeout: Optional[int] = None, 
            level: Optional[str] = None, write_through: bool = True) -> bool:
        """多级缓存设置"""
        if level:
            # 指定级别设置
            return self._set_to_level(key, value, timeout, level)
        
        # 写入所有级别
        success = True
        for level_name in ['l1', 'l2', 'l3']:
            if not self._set_to_level(key, value, timeout, level_name):
                success = False
        
        return success
    
    def delete(self, key: str, level: Optional[str] = None) -> bool:
        """多级缓存删除"""
        if level:
            # 指定级别删除
            return self._delete_from_level(key, level)
        
        # 删除所有级别
        success = True
        for level_name in ['l1', 'l2', 'l3']:
            if not self._delete_from_level(key, level_name):
                success = False
        
        return success
    
    def get_or_set(self, key: str, callable_func: Callable, timeout: Optional[int] = None,
                   level: Optional[str] = None) -> Any:
        """多级缓存获取或设置"""
        # 先尝试获取
        value = self.get(key, level=level)
        if value is not None:
            return value
        
        # 获取失败，调用函数生成值
        value = callable_func()
        
        # 设置到缓存
        self.set(key, value, timeout, level)
        
        return value
    
    def _get_from_level(self, key: str, level: str, default: Any = None) -> Any:
        """从指定级别获取"""
        try:
            manager = self.cache_managers[self.levels[level]]
            return manager.get(key, default)
        except Exception as e:
            logger.error(f"从{level}级别获取缓存失败 {key}: {e}")
            return default
    
    def _set_to_level(self, key: str, value: Any, timeout: Optional[int], level: str) -> bool:
        """设置到指定级别"""
        try:
            manager = self.cache_managers[self.levels[level]]
            return manager.set(key, value, timeout)
        except Exception as e:
            logger.error(f"设置{level}级别缓存失败 {key}: {e}")
            return False
    
    def _delete_from_level(self, key: str, level: str) -> bool:
        """从指定级别删除"""
        try:
            manager = self.cache_managers[self.levels[level]]
            return manager.delete(key)
        except Exception as e:
            logger.error(f"删除{level}级别缓存失败 {key}: {e}")
            return False
    
    def _write_back_to_upper_levels(self, key: str, value: Any, current_level: str):
        """回写到上级缓存"""
        try:
            level_order = ['l1', 'l2', 'l3']
            current_index = level_order.index(current_level)
            
            # 回写到上级缓存
            for i in range(current_index):
                upper_level = level_order[i]
                self._set_to_level(key, value, None, upper_level)
        except Exception as e:
            logger.error(f"回写上级缓存失败 {key}: {e}")


class LocalCacheManager:
    """本地内存缓存管理器"""
    
    def __init__(self):
        self.cache = {}
        self.timestamps = {}
        self.max_size = getattr(settings, 'LOCAL_CACHE_MAX_SIZE', 1000)
        self.default_timeout = getattr(settings, 'LOCAL_CACHE_TIMEOUT', 300)
    
    def get(self, key: str, default: Any = None) -> Any:
        """获取缓存值"""
        if key not in self.cache:
            return default
        
        # 检查是否过期
        if self._is_expired(key):
            self.delete(key)
            return default
        
        return self.cache[key]
    
    def set(self, key: str, value: Any, timeout: Optional[int] = None) -> bool:
        """设置缓存值"""
        try:
            # 检查缓存大小
            if len(self.cache) >= self.max_size:
                self._evict_oldest()
            
            self.cache[key] = value
            self.timestamps[key] = time.time() + (timeout or self.default_timeout)
            return True
        except Exception as e:
            logger.error(f"本地缓存设置失败 {key}: {e}")
            return False
    
    def delete(self, key: str) -> bool:
        """删除缓存值"""
        try:
            self.cache.pop(key, None)
            self.timestamps.pop(key, None)
            return True
        except Exception as e:
            logger.error(f"本地缓存删除失败 {key}: {e}")
            return False
    
    def clear(self) -> bool:
        """清空缓存"""
        try:
            self.cache.clear()
            self.timestamps.clear()
            return True
        except Exception as e:
            logger.error(f"本地缓存清空失败: {e}")
            return False
    
    def _is_expired(self, key: str) -> bool:
        """检查是否过期"""
        if key not in self.timestamps:
            return True
        
        return time.time() > self.timestamps[key]
    
    def _evict_oldest(self):
        """淘汰最旧的缓存"""
        if not self.timestamps:
            return
        
        # 找到最旧的键
        oldest_key = min(self.timestamps.keys(), key=lambda k: self.timestamps[k])
        self.delete(oldest_key)


class RedisCacheManager:
    """Redis缓存管理器"""
    
    def __init__(self):
        self.cache = cache
    
    def get(self, key: str, default: Any = None) -> Any:
        """获取缓存值"""
        try:
            return self.cache.get(key, default)
        except Exception as e:
            logger.error(f"Redis缓存获取失败 {key}: {e}")
            return default
    
    def set(self, key: str, value: Any, timeout: Optional[int] = None) -> bool:
        """设置缓存值"""
        try:
            return self.cache.set(key, value, timeout)
        except Exception as e:
            logger.error(f"Redis缓存设置失败 {key}: {e}")
            return False
    
    def delete(self, key: str) -> bool:
        """删除缓存值"""
        try:
            return self.cache.delete(key)
        except Exception as e:
            logger.error(f"Redis缓存删除失败 {key}: {e}")
            return False
    
    def get_many(self, keys: List[str]) -> Dict[str, Any]:
        """批量获取"""
        try:
            return self.cache.get_many(keys)
        except Exception as e:
            logger.error(f"Redis批量获取失败: {e}")
            return {}
    
    def set_many(self, data: Dict[str, Any], timeout: Optional[int] = None) -> bool:
        """批量设置"""
        try:
            return self.cache.set_many(data, timeout)
        except Exception as e:
            logger.error(f"Redis批量设置失败: {e}")
            return False


class DatabaseCacheManager:
    """数据库缓存管理器"""
    
    def __init__(self):
        from apps.cache.models import CacheEntry
        self.CacheEntry = CacheEntry
    
    def get(self, key: str, default: Any = None) -> Any:
        """获取缓存值"""
        try:
            cache_entry = self.CacheEntry.objects.filter(
                key=key, 
                expires_at__gt=timezone.now()
            ).first()
            
            if cache_entry:
                return json.loads(cache_entry.value)
            return default
        except Exception as e:
            logger.error(f"数据库缓存获取失败 {key}: {e}")
            return default
    
    def set(self, key: str, value: Any, timeout: Optional[int] = None) -> bool:
        """设置缓存值"""
        try:
            from django.utils import timezone
            from datetime import timedelta
            
            expires_at = timezone.now() + timedelta(seconds=timeout or 300)
            
            self.CacheEntry.objects.update_or_create(
                key=key,
                defaults={
                    'value': json.dumps(value),
                    'expires_at': expires_at,
                }
            )
            return True
        except Exception as e:
            logger.error(f"数据库缓存设置失败 {key}: {e}")
            return False
    
    def delete(self, key: str) -> bool:
        """删除缓存值"""
        try:
            self.CacheEntry.objects.filter(key=key).delete()
            return True
        except Exception as e:
            logger.error(f"数据库缓存删除失败 {key}: {e}")
            return False


class CacheConsistencyManager:
    """缓存一致性管理器"""
    
    def __init__(self):
        self.cache = cache
        self.version_key_prefix = 'cache_version:'
        self.invalidation_events = []
    
    def get_versioned_key(self, key: str) -> str:
        """获取版本化缓存键"""
        version = self.get_cache_version(key)
        return f"{key}:v{version}"
    
    def get_cache_version(self, key: str) -> int:
        """获取缓存版本号"""
        version_key = f"{self.version_key_prefix}{key}"
        version = self.cache.get(version_key, 1)
        return version
    
    def increment_cache_version(self, key: str) -> int:
        """增加缓存版本号"""
        version_key = f"{self.version_key_prefix}{key}"
        version = self.cache.incr(version_key, 1)
        return version
    
    def invalidate_cache(self, key: str, pattern: Optional[str] = None):
        """失效缓存"""
        try:
            if pattern:
                # 模式失效
                self._invalidate_by_pattern(pattern)
            else:
                # 单键失效
                self._invalidate_single_key(key)
            
            # 记录失效事件
            self._record_invalidation_event(key, pattern)
            
        except Exception as e:
            logger.error(f"缓存失效失败 {key}: {e}")
    
    def _invalidate_single_key(self, key: str):
        """失效单个缓存键"""
        # 增加版本号
        self.increment_cache_version(key)
        
        # 删除当前版本的缓存
        versioned_key = self.get_versioned_key(key)
        self.cache.delete(versioned_key)
    
    def _invalidate_by_pattern(self, pattern: str):
        """按模式失效缓存"""
        # 这里需要根据实际的Redis客户端实现
        # 可以使用SCAN命令来查找匹配的键
        logger.info(f"按模式失效缓存: {pattern}")
    
    def _record_invalidation_event(self, key: str, pattern: Optional[str]):
        """记录失效事件"""
        event = {
            'key': key,
            'pattern': pattern,
            'timestamp': time.time(),
            'type': 'invalidation',
        }
        self.invalidation_events.append(event)
        
        # 只保留最近1000个事件
        if len(self.invalidation_events) > 1000:
            self.invalidation_events = self.invalidation_events[-1000:]


class CacheWarmupManager:
    """缓存预热管理器"""
    
    def __init__(self):
        self.multi_cache = MultiLevelCache()
        self.warmup_strategies = {
            'user_data': self._warmup_user_data,
            'sports_data': self._warmup_sports_data,
            'permissions': self._warmup_permissions,
            'static_data': self._warmup_static_data,
        }
    
    def warmup_all(self) -> Dict[str, Any]:
        """预热所有缓存"""
        start_time = time.time()
        results = {}
        
        for strategy_name, strategy_func in self.warmup_strategies.items():
            try:
                result = strategy_func()
                results[strategy_name] = {
                    'success': True,
                    'keys_warmed': result.get('keys_warmed', 0),
                    'duration': result.get('duration', 0),
                }
            except Exception as e:
                logger.error(f"缓存预热失败 {strategy_name}: {e}")
                results[strategy_name] = {
                    'success': False,
                    'error': str(e),
                }
        
        total_duration = time.time() - start_time
        
        return {
            'total_duration': total_duration,
            'strategies': results,
            'success': all(r.get('success', False) for r in results.values()),
        }
    
    def _warmup_user_data(self) -> Dict[str, Any]:
        """预热用户数据"""
        start_time = time.time()
        keys_warmed = 0
        
        try:
            from apps.users.models import User
            
            # 预热活跃用户
            active_users = User.objects.filter(is_active=True)[:100]
            
            for user in active_users:
                key = f"user:{user.id}:profile"
                user_data = {
                    'id': user.id,
                    'username': user.username,
                    'email': user.email,
                    'is_active': user.is_active,
                    'is_staff': user.is_staff,
                }
                
                self.multi_cache.set(key, user_data, 3600)
                keys_warmed += 1
            
            duration = time.time() - start_time
            return {'keys_warmed': keys_warmed, 'duration': duration}
            
        except Exception as e:
            logger.error(f"用户数据预热失败: {e}")
            return {'keys_warmed': 0, 'duration': 0}
    
    def _warmup_sports_data(self) -> Dict[str, Any]:
        """预热体育数据"""
        start_time = time.time()
        keys_warmed = 0
        
        try:
            from apps.sports.models import League, Team
            
            # 预热联赛数据
            leagues = League.objects.all()[:50]
            for league in leagues:
                key = f"league:{league.id}"
                league_data = {
                    'id': league.id,
                    'name': league.name,
                    'country': league.country,
                    'sport_type': league.sport_type,
                }
                
                self.multi_cache.set(key, league_data, 7200)
                keys_warmed += 1
            
            # 预热球队数据
            teams = Team.objects.all()[:100]
            for team in teams:
                key = f"team:{team.id}"
                team_data = {
                    'id': team.id,
                    'name': team.name,
                    'country': team.country,
                    'sport_type': team.sport_type,
                }
                
                self.multi_cache.set(key, team_data, 7200)
                keys_warmed += 1
            
            duration = time.time() - start_time
            return {'keys_warmed': keys_warmed, 'duration': duration}
            
        except Exception as e:
            logger.error(f"体育数据预热失败: {e}")
            return {'keys_warmed': 0, 'duration': 0}
    
    def _warmup_permissions(self) -> Dict[str, Any]:
        """预热权限数据"""
        start_time = time.time()
        keys_warmed = 0
        
        try:
            from apps.permissions.models import PermissionGroup, PermissionRule
            
            # 预热权限组
            groups = PermissionGroup.objects.all()
            for group in groups:
                key = f"permission_group:{group.id}"
                group_data = {
                    'id': group.id,
                    'name': group.name,
                    'rules': group.rules,
                }
                
                self.multi_cache.set(key, group_data, 1800)
                keys_warmed += 1
            
            # 预热权限规则
            rules = PermissionRule.objects.all()
            for rule in rules:
                key = f"permission_rule:{rule.id}"
                rule_data = {
                    'id': rule.id,
                    'name': rule.name,
                    'url': rule.url,
                    'type': rule.type,
                }
                
                self.multi_cache.set(key, rule_data, 1800)
                keys_warmed += 1
            
            duration = time.time() - start_time
            return {'keys_warmed': keys_warmed, 'duration': duration}
            
        except Exception as e:
            logger.error(f"权限数据预热失败: {e}")
            return {'keys_warmed': 0, 'duration': 0}
    
    def _warmup_static_data(self) -> Dict[str, Any]:
        """预热静态数据"""
        start_time = time.time()
        keys_warmed = 0
        
        try:
            # 预热系统配置
            system_config = {
                'site_name': getattr(settings, 'SITE_NAME', '彩票系统'),
                'version': getattr(settings, 'VERSION', '1.0.0'),
                'maintenance_mode': getattr(settings, 'MAINTENANCE_MODE', False),
            }
            
            self.multi_cache.set('system:config', system_config, 86400)
            keys_warmed += 1
            
            # 预热API配置
            api_config = {
                'rate_limit': getattr(settings, 'API_RATE_LIMIT', 1000),
                'timeout': getattr(settings, 'API_TIMEOUT', 30),
                'max_retries': getattr(settings, 'API_MAX_RETRIES', 3),
            }
            
            self.multi_cache.set('api:config', api_config, 86400)
            keys_warmed += 1
            
            duration = time.time() - start_time
            return {'keys_warmed': keys_warmed, 'duration': duration}
            
        except Exception as e:
            logger.error(f"静态数据预热失败: {e}")
            return {'keys_warmed': 0, 'duration': 0}


# 全局多级缓存实例
multi_level_cache = MultiLevelCache()
cache_consistency = CacheConsistencyManager()
cache_warmup_manager = CacheWarmupManager()
