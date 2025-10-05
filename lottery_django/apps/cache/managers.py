"""
Redis缓存管理器
"""
import json
import hashlib
import time
from typing import Any, Optional, Dict, List, Callable
from django.core.cache import cache
from django.core.cache.utils import make_template_fragment_key
from django.conf import settings
from django.utils.encoding import force_str
import logging

logger = logging.getLogger('lottery_django.cache')


class CacheKeyManager:
    """缓存键管理器"""
    
    # 缓存键前缀
    PREFIXES = {
        'user': 'user',
        'match': 'match',
        'odds': 'odds',
        'league': 'league',
        'team': 'team',
        'permission': 'perm',
        'session': 'session',
        'api': 'api',
        'static': 'static',
    }
    
    # 缓存键分隔符
    SEPARATOR = ':'
    
    @classmethod
    def generate_key(cls, prefix: str, *parts: str, version: Optional[str] = None) -> str:
        """生成缓存键"""
        if prefix not in cls.PREFIXES:
            raise ValueError(f"Unknown prefix: {prefix}")
        
        key_parts = [cls.PREFIXES[prefix]]
        key_parts.extend(str(part) for part in parts if part is not None)
        
        key = cls.SEPARATOR.join(key_parts)
        
        if version:
            key = f"{key}:v{version}"
        
        return key
    
    @classmethod
    def generate_hash_key(cls, prefix: str, data: Any) -> str:
        """生成基于数据哈希的缓存键"""
        if isinstance(data, (dict, list)):
            data_str = json.dumps(data, sort_keys=True)
        else:
            data_str = str(data)
        
        hash_value = hashlib.md5(data_str.encode()).hexdigest()[:8]
        return cls.generate_key(prefix, hash_value)
    
    @classmethod
    def generate_pattern(cls, prefix: str, *parts: str) -> str:
        """生成缓存键模式（用于批量操作）"""
        if prefix not in cls.PREFIXES:
            raise ValueError(f"Unknown prefix: {prefix}")
        
        key_parts = [cls.PREFIXES[prefix]]
        key_parts.extend(str(part) for part in parts if part is not None)
        
        return cls.SEPARATOR.join(key_parts) + '*'
    
    @classmethod
    def get_user_key(cls, user_id: int, suffix: str = '') -> str:
        """获取用户相关缓存键"""
        return cls.generate_key('user', str(user_id), suffix)
    
    @classmethod
    def get_match_key(cls, match_id: str, sport_type: str = 'football') -> str:
        """获取比赛缓存键"""
        return cls.generate_key('match', sport_type, match_id)
    
    @classmethod
    def get_odds_key(cls, match_id: str, bookmaker_id: str, market_id: str) -> str:
        """获取赔率缓存键"""
        return cls.generate_key('odds', match_id, bookmaker_id, market_id)
    
    @classmethod
    def get_league_key(cls, league_id: str) -> str:
        """获取联赛缓存键"""
        return cls.generate_key('league', league_id)
    
    @classmethod
    def get_team_key(cls, team_id: str) -> str:
        """获取球队缓存键"""
        return cls.generate_key('team', team_id)
    
    @classmethod
    def get_permission_key(cls, user_id: int) -> str:
        """获取权限缓存键"""
        return cls.generate_key('permission', str(user_id))
    
    @classmethod
    def get_api_key(cls, endpoint: str, params_hash: str) -> str:
        """获取API缓存键"""
        return cls.generate_key('api', endpoint, params_hash)


class CacheManager:
    """缓存管理器"""
    
    def __init__(self, cache_name: str = 'default'):
        self.cache_name = cache_name
        self.cache = cache
    
    def get(self, key: str, default: Any = None) -> Any:
        """获取缓存值"""
        try:
            return self.cache.get(key, default)
        except Exception as e:
            logger.error(f"Cache get error for key {key}: {e}")
            return default
    
    def set(self, key: str, value: Any, timeout: Optional[int] = None) -> bool:
        """设置缓存值"""
        try:
            return self.cache.set(key, value, timeout)
        except Exception as e:
            logger.error(f"Cache set error for key {key}: {e}")
            return False
    
    def delete(self, key: str) -> bool:
        """删除缓存值"""
        try:
            return self.cache.delete(key)
        except Exception as e:
            logger.error(f"Cache delete error for key {key}: {e}")
            return False
    
    def get_many(self, keys: List[str]) -> Dict[str, Any]:
        """批量获取缓存值"""
        try:
            return self.cache.get_many(keys)
        except Exception as e:
            logger.error(f"Cache get_many error for keys {keys}: {e}")
            return {}
    
    def set_many(self, data: Dict[str, Any], timeout: Optional[int] = None) -> bool:
        """批量设置缓存值"""
        try:
            return self.cache.set_many(data, timeout)
        except Exception as e:
            logger.error(f"Cache set_many error: {e}")
            return False
    
    def delete_many(self, keys: List[str]) -> bool:
        """批量删除缓存值"""
        try:
            return self.cache.delete_many(keys)
        except Exception as e:
            logger.error(f"Cache delete_many error for keys {keys}: {e}")
            return False
    
    def clear(self) -> bool:
        """清空所有缓存"""
        try:
            return self.cache.clear()
        except Exception as e:
            logger.error(f"Cache clear error: {e}")
            return False
    
    def touch(self, key: str, timeout: Optional[int] = None) -> bool:
        """更新缓存过期时间"""
        try:
            return self.cache.touch(key, timeout)
        except Exception as e:
            logger.error(f"Cache touch error for key {key}: {e}")
            return False
    
    def incr(self, key: str, delta: int = 1) -> Optional[int]:
        """增加缓存值"""
        try:
            return self.cache.incr(key, delta)
        except Exception as e:
            logger.error(f"Cache incr error for key {key}: {e}")
            return None
    
    def decr(self, key: str, delta: int = 1) -> Optional[int]:
        """减少缓存值"""
        try:
            return self.cache.decr(key, delta)
        except Exception as e:
            logger.error(f"Cache decr error for key {key}: {e}")
            return None
    
    def get_or_set(self, key: str, callable_func: Callable, timeout: Optional[int] = None) -> Any:
        """获取缓存值，如果不存在则调用函数设置"""
        try:
            return self.cache.get_or_set(key, callable_func, timeout)
        except Exception as e:
            logger.error(f"Cache get_or_set error for key {key}: {e}")
            return callable_func()
    
    def exists(self, key: str) -> bool:
        """检查缓存键是否存在"""
        try:
            return self.cache.has_key(key)
        except Exception as e:
            logger.error(f"Cache exists error for key {key}: {e}")
            return False
    
    def ttl(self, key: str) -> int:
        """获取缓存键的剩余生存时间"""
        try:
            return self.cache.ttl(key)
        except Exception as e:
            logger.error(f"Cache ttl error for key {key}: {e}")
            return 0


class CacheStrategy:
    """缓存策略"""
    
    # 缓存超时时间配置（秒）
    TIMEOUTS = {
        'user': 3600,  # 1小时
        'match': 300,   # 5分钟
        'odds': 60,     # 1分钟
        'league': 7200, # 2小时
        'team': 7200,   # 2小时
        'permission': 1800,  # 30分钟
        'api': 300,     # 5分钟
        'static': 86400, # 24小时
    }
    
    @classmethod
    def get_timeout(cls, cache_type: str) -> int:
        """获取缓存超时时间"""
        return cls.TIMEOUTS.get(cache_type, 300)  # 默认5分钟
    
    @classmethod
    def get_user_timeout(cls, user_type: str = 'normal') -> int:
        """获取用户缓存超时时间"""
        timeouts = {
            'normal': 3600,    # 1小时
            'vip': 7200,        # 2小时
            'admin': 1800,      # 30分钟
        }
        return timeouts.get(user_type, 3600)
    
    @classmethod
    def get_match_timeout(cls, match_status: str) -> int:
        """获取比赛缓存超时时间"""
        timeouts = {
            'upcoming': 1800,   # 30分钟
            'live': 30,         # 30秒
            'finished': 3600,   # 1小时
            'cancelled': 7200,  # 2小时
        }
        return timeouts.get(match_status, 300)
    
    @classmethod
    def get_odds_timeout(cls, odds_type: str) -> int:
        """获取赔率缓存超时时间"""
        timeouts = {
            'live': 10,         # 10秒
            'pre_match': 300,   # 5分钟
            'historical': 3600, # 1小时
        }
        return timeouts.get(odds_type, 60)


class CacheInvalidation:
    """缓存失效管理"""
    
    def __init__(self, cache_manager: CacheManager):
        self.cache_manager = cache_manager
    
    def invalidate_user_cache(self, user_id: int):
        """失效用户相关缓存"""
        patterns = [
            CacheKeyManager.get_user_key(user_id),
            CacheKeyManager.get_permission_key(user_id),
        ]
        
        for pattern in patterns:
            self._invalidate_pattern(pattern)
    
    def invalidate_match_cache(self, match_id: str, sport_type: str = 'football'):
        """失效比赛相关缓存"""
        patterns = [
            CacheKeyManager.get_match_key(match_id, sport_type),
            CacheKeyManager.generate_pattern('odds', match_id),
        ]
        
        for pattern in patterns:
            self._invalidate_pattern(pattern)
    
    def invalidate_league_cache(self, league_id: str):
        """失效联赛相关缓存"""
        patterns = [
            CacheKeyManager.get_league_key(league_id),
            CacheKeyManager.generate_pattern('match', '*', league_id),
        ]
        
        for pattern in patterns:
            self._invalidate_pattern(pattern)
    
    def invalidate_team_cache(self, team_id: str):
        """失效球队相关缓存"""
        patterns = [
            CacheKeyManager.get_team_key(team_id),
            CacheKeyManager.generate_pattern('match', '*', team_id),
        ]
        
        for pattern in patterns:
            self._invalidate_pattern(pattern)
    
    def invalidate_permission_cache(self, user_id: int):
        """失效权限缓存"""
        key = CacheKeyManager.get_permission_key(user_id)
        self.cache_manager.delete(key)
    
    def invalidate_api_cache(self, endpoint: str):
        """失效API缓存"""
        pattern = CacheKeyManager.generate_pattern('api', endpoint)
        self._invalidate_pattern(pattern)
    
    def _invalidate_pattern(self, pattern: str):
        """失效匹配模式的缓存键"""
        try:
            # 这里需要根据实际的Redis客户端实现
            # Django Redis可能不直接支持模式删除
            # 可以考虑使用Redis的SCAN命令
            logger.info(f"Invalidating cache pattern: {pattern}")
        except Exception as e:
            logger.error(f"Cache invalidation error for pattern {pattern}: {e}")


class CacheMetrics:
    """缓存指标监控"""
    
    def __init__(self, cache_manager: CacheManager):
        self.cache_manager = cache_manager
        self.metrics_key = 'cache:metrics'
    
    def record_hit(self, key: str):
        """记录缓存命中"""
        self._increment_metric('hits')
        self._record_key_access(key, 'hit')
    
    def record_miss(self, key: str):
        """记录缓存未命中"""
        self._increment_metric('misses')
        self._record_key_access(key, 'miss')
    
    def record_set(self, key: str):
        """记录缓存设置"""
        self._increment_metric('sets')
        self._record_key_access(key, 'set')
    
    def record_delete(self, key: str):
        """记录缓存删除"""
        self._increment_metric('deletes')
        self._record_key_access(key, 'delete')
    
    def get_metrics(self) -> Dict[str, Any]:
        """获取缓存指标"""
        metrics = self.cache_manager.get(self.metrics_key, {})
        return {
            'hits': metrics.get('hits', 0),
            'misses': metrics.get('misses', 0),
            'sets': metrics.get('sets', 0),
            'deletes': metrics.get('deletes', 0),
            'hit_rate': self._calculate_hit_rate(metrics),
            'total_operations': metrics.get('hits', 0) + metrics.get('misses', 0),
        }
    
    def reset_metrics(self):
        """重置指标"""
        self.cache_manager.delete(self.metrics_key)
    
    def _increment_metric(self, metric_name: str):
        """增加指标计数"""
        key = f"{self.metrics_key}:{metric_name}"
        self.cache_manager.incr(key, 1)
    
    def _record_key_access(self, key: str, operation: str):
        """记录键访问"""
        access_key = f"cache:access:{key}"
        access_data = {
            'operation': operation,
            'timestamp': time.time(),
        }
        self.cache_manager.set(access_key, access_data, 3600)  # 1小时过期
    
    def _calculate_hit_rate(self, metrics: Dict[str, Any]) -> float:
        """计算命中率"""
        hits = metrics.get('hits', 0)
        misses = metrics.get('misses', 0)
        total = hits + misses
        
        if total == 0:
            return 0.0
        
        return round(hits / total * 100, 2)


# 全局缓存管理器实例
cache_manager = CacheManager()
cache_invalidation = CacheInvalidation(cache_manager)
cache_metrics = CacheMetrics(cache_manager)
