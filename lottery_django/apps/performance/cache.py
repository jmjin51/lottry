"""
缓存性能优化
"""
import logging
import json
import hashlib
from typing import Any, Dict, List, Optional, Callable
from django.core.cache import cache
from django.core.cache.utils import make_template_fragment_key
from django.conf import settings
from django.utils.encoding import force_str
from django.core.cache.backends.base import BaseCache
import time

logger = logging.getLogger('lottery_django.performance')


class CacheOptimizer:
    """缓存优化器"""
    
    def __init__(self):
        self.cache_stats = {
            'hits': 0,
            'misses': 0,
            'sets': 0,
            'deletes': 0,
            'errors': 0
        }
        self.cache_prefixes = {
            'user': 'user',
            'sports': 'sports',
            'betting': 'betting',
            'lottery': 'lottery',
            'system': 'system'
        }
    
    def generate_cache_key(self, prefix: str, *args, **kwargs) -> str:
        """
        生成缓存键
        
        Args:
            prefix: 缓存前缀
            *args: 位置参数
            **kwargs: 关键字参数
            
        Returns:
            缓存键
        """
        try:
            # 构建键的组成部分
            key_parts = [prefix]
            
            # 添加位置参数
            for arg in args:
                key_parts.append(str(arg))
            
            # 添加关键字参数（排序以确保一致性）
            for key, value in sorted(kwargs.items()):
                key_parts.append(f"{key}:{value}")
            
            # 生成MD5哈希
            key_string = ":".join(key_parts)
            key_hash = hashlib.md5(key_string.encode()).hexdigest()
            
            return f"{prefix}:{key_hash}"
            
        except Exception as e:
            logger.error(f"生成缓存键失败: {e}")
            return f"{prefix}:error"
    
    def cache_with_fallback(self, cache_key: str, func: Callable, 
                          timeout: int = 300, fallback_value: Any = None):
        """
        带降级策略的缓存
        
        Args:
            cache_key: 缓存键
            func: 获取数据的函数
            timeout: 缓存超时时间
            fallback_value: 降级值
            
        Returns:
            缓存或函数结果
        """
        try:
            # 尝试从缓存获取
            cached_value = cache.get(cache_key)
            if cached_value is not None:
                self.cache_stats['hits'] += 1
                logger.debug(f"缓存命中: {cache_key}")
                return cached_value
            
            # 缓存未命中，执行函数
            self.cache_stats['misses'] += 1
            try:
                result = func()
                cache.set(cache_key, result, timeout)
                self.cache_stats['sets'] += 1
                logger.debug(f"缓存设置: {cache_key}")
                return result
            except Exception as e:
                logger.error(f"函数执行失败: {e}")
                if fallback_value is not None:
                    cache.set(cache_key, fallback_value, timeout)
                    self.cache_stats['sets'] += 1
                return fallback_value
                
        except Exception as e:
            logger.error(f"缓存降级策略失败: {e}")
            self.cache_stats['errors'] += 1
            return fallback_value
    
    def cache_many(self, cache_data: Dict[str, Any], timeout: int = 300):
        """
        批量设置缓存
        
        Args:
            cache_data: 缓存数据字典
            timeout: 缓存超时时间
        """
        try:
            cache.set_many(cache_data, timeout)
            self.cache_stats['sets'] += len(cache_data)
            logger.debug(f"批量缓存设置: {len(cache_data)} 项")
            
        except Exception as e:
            logger.error(f"批量缓存设置失败: {e}")
            self.cache_stats['errors'] += 1
    
    def get_many(self, cache_keys: List[str]) -> Dict[str, Any]:
        """
        批量获取缓存
        
        Args:
            cache_keys: 缓存键列表
            
        Returns:
            缓存数据字典
        """
        try:
            result = cache.get_many(cache_keys)
            self.cache_stats['hits'] += len(result)
            self.cache_stats['misses'] += len(cache_keys) - len(result)
            logger.debug(f"批量缓存获取: {len(result)}/{len(cache_keys)} 命中")
            return result
            
        except Exception as e:
            logger.error(f"批量缓存获取失败: {e}")
            self.cache_stats['errors'] += 1
            return {}
    
    def invalidate_pattern(self, pattern: str):
        """
        按模式失效缓存
        
        Args:
            pattern: 缓存键模式
        """
        try:
            # 这里需要根据具体的缓存后端实现
            # Redis支持模式匹配，Memcached不支持
            if hasattr(cache, '_cache') and hasattr(cache._cache, 'delete_pattern'):
                cache._cache.delete_pattern(pattern)
                logger.debug(f"模式缓存失效: {pattern}")
            else:
                logger.warning(f"缓存后端不支持模式失效: {pattern}")
                
        except Exception as e:
            logger.error(f"模式缓存失效失败: {e}")
            self.cache_stats['errors'] += 1
    
    def warm_up_cache(self, warm_up_funcs: Dict[str, Callable]):
        """
        缓存预热
        
        Args:
            warm_up_funcs: 预热函数字典
        """
        try:
            for name, func in warm_up_funcs.items():
                start_time = time.time()
                func()
                warm_up_time = time.time() - start_time
                logger.info(f"缓存预热完成: {name}, 耗时: {warm_up_time:.3f}s")
                
        except Exception as e:
            logger.error(f"缓存预热失败: {e}")
    
    def get_cache_stats(self) -> Dict[str, Any]:
        """
        获取缓存统计信息
        
        Returns:
            缓存统计信息
        """
        try:
            total_requests = self.cache_stats['hits'] + self.cache_stats['misses']
            hit_rate = (self.cache_stats['hits'] / total_requests * 100) if total_requests > 0 else 0
            
            return {
                **self.cache_stats,
                'hit_rate': hit_rate,
                'total_requests': total_requests
            }
            
        except Exception as e:
            logger.error(f"获取缓存统计信息失败: {e}")
            return self.cache_stats.copy()
    
    def optimize_cache_config(self) -> Dict[str, Any]:
        """
        优化缓存配置
        
        Returns:
            优化后的缓存配置
        """
        try:
            # 获取当前缓存配置
            cache_config = settings.CACHES.get('default', {})
            
            # 优化配置
            optimized_config = {
                'BACKEND': 'django_redis.cache.RedisCache',
                'LOCATION': 'redis://localhost:6379/1',
                'OPTIONS': {
                    'CLIENT_CLASS': 'django_redis.client.DefaultClient',
                    'CONNECTION_POOL_KWARGS': {
                        'max_connections': 50,
                        'retry_on_timeout': True,
                    },
                    'COMPRESSOR': 'django_redis.compressors.zlib.ZlibCompressor',
                    'SERIALIZER': 'django_redis.serializers.json.JSONSerializer',
                    'PARSER_CLASS': 'redis.connection.HiredisParser',
                },
                'KEY_PREFIX': 'lottery_django',
                'TIMEOUT': 300,
                'VERSION': 1,
            }
            
            logger.info("缓存配置优化完成")
            return optimized_config
            
        except Exception as e:
            logger.error(f"优化缓存配置失败: {e}")
            return {}


class UserCacheOptimizer:
    """用户缓存优化器"""
    
    def __init__(self):
        self.cache_optimizer = CacheOptimizer()
        self.user_cache_timeout = 600  # 10分钟
        self.user_config_cache_timeout = 1800  # 30分钟
    
    def get_user_cache_key(self, user_id: int) -> str:
        """获取用户缓存键"""
        return self.cache_optimizer.generate_cache_key('user', 'profile', user_id=user_id)
    
    def get_user_config_cache_key(self, user_id: int) -> str:
        """获取用户配置缓存键"""
        return self.cache_optimizer.generate_cache_key('user', 'config', user_id=user_id)
    
    def cache_user_profile(self, user_id: int, user_data: Dict[str, Any]):
        """缓存用户资料"""
        cache_key = self.get_user_cache_key(user_id)
        cache.set(cache_key, user_data, self.user_cache_timeout)
        logger.debug(f"用户资料缓存: {user_id}")
    
    def get_cached_user_profile(self, user_id: int) -> Optional[Dict[str, Any]]:
        """获取缓存的用户资料"""
        cache_key = self.get_user_cache_key(user_id)
        return cache.get(cache_key)
    
    def invalidate_user_cache(self, user_id: int):
        """失效用户缓存"""
        cache_keys = [
            self.get_user_cache_key(user_id),
            self.get_user_config_cache_key(user_id)
        ]
        cache.delete_many(cache_keys)
        logger.debug(f"用户缓存失效: {user_id}")


class SportsCacheOptimizer:
    """体育数据缓存优化器"""
    
    def __init__(self):
        self.cache_optimizer = CacheOptimizer()
        self.match_cache_timeout = 300  # 5分钟
        self_league_cache_timeout = 1800  # 30分钟
        self.odds_cache_timeout = 60  # 1分钟
    
    def get_match_cache_key(self, match_id: int) -> str:
        """获取比赛缓存键"""
        return self.cache_optimizer.generate_cache_key('sports', 'match', match_id=match_id)
    
    def get_league_cache_key(self, league_id: int) -> str:
        """获取联赛缓存键"""
        return self.cache_optimizer.generate_cache_key('sports', 'league', league_id=league_id)
    
    def get_odds_cache_key(self, match_id: int, market_type: str) -> str:
        """获取赔率缓存键"""
        return self.cache_optimizer.generate_cache_key('sports', 'odds', 
                                                      match_id=match_id, 
                                                      market_type=market_type)
    
    def cache_match_data(self, match_id: int, match_data: Dict[str, Any]):
        """缓存比赛数据"""
        cache_key = self.get_match_cache_key(match_id)
        cache.set(cache_key, match_data, self.match_cache_timeout)
        logger.debug(f"比赛数据缓存: {match_id}")
    
    def cache_odds_data(self, match_id: int, market_type: str, odds_data: Dict[str, Any]):
        """缓存赔率数据"""
        cache_key = self.get_odds_cache_key(match_id, market_type)
        cache.set(cache_key, odds_data, self.odds_cache_timeout)
        logger.debug(f"赔率数据缓存: {match_id} - {market_type}")
    
    def invalidate_match_cache(self, match_id: int):
        """失效比赛缓存"""
        cache_key = self.get_match_cache_key(match_id)
        cache.delete(cache_key)
        logger.debug(f"比赛缓存失效: {match_id}")


class BettingCacheOptimizer:
    """投注缓存优化器"""
    
    def __init__(self):
        self.cache_optimizer = CacheOptimizer()
        self.bet_cache_timeout = 600  # 10分钟
        self.balance_cache_timeout = 300  # 5分钟
    
    def get_user_bets_cache_key(self, user_id: int, status: str = 'all') -> str:
        """获取用户投注缓存键"""
        return self.cache_optimizer.generate_cache_key('betting', 'user_bets', 
                                                      user_id=user_id, status=status)
    
    def get_user_balance_cache_key(self, user_id: int) -> str:
        """获取用户余额缓存键"""
        return self.cache_optimizer.generate_cache_key('betting', 'balance', user_id=user_id)
    
    def cache_user_bets(self, user_id: int, status: str, bets_data: List[Dict[str, Any]]):
        """缓存用户投注"""
        cache_key = self.get_user_bets_cache_key(user_id, status)
        cache.set(cache_key, bets_data, self.bet_cache_timeout)
        logger.debug(f"用户投注缓存: {user_id} - {status}")
    
    def cache_user_balance(self, user_id: int, balance_data: Dict[str, Any]):
        """缓存用户余额"""
        cache_key = self.get_user_balance_cache_key(user_id)
        cache.set(cache_key, balance_data, self.balance_cache_timeout)
        logger.debug(f"用户余额缓存: {user_id}")
    
    def invalidate_user_betting_cache(self, user_id: int):
        """失效用户投注相关缓存"""
        cache_keys = [
            self.get_user_bets_cache_key(user_id, 'all'),
            self.get_user_bets_cache_key(user_id, 'pending'),
            self.get_user_bets_cache_key(user_id, 'won'),
            self.get_user_bets_cache_key(user_id, 'lost'),
            self.get_user_balance_cache_key(user_id)
        ]
        cache.delete_many(cache_keys)
        logger.debug(f"用户投注缓存失效: {user_id}")


class LotteryCacheOptimizer:
    """彩票缓存优化器"""
    
    def __init__(self):
        self.cache_optimizer = CacheOptimizer()
        self.result_cache_timeout = 3600  # 1小时
        self.history_cache_timeout = 1800  # 30分钟
    
    def get_lottery_result_cache_key(self, lottery_type: str, draw_number: str) -> str:
        """获取彩票结果缓存键"""
        return self.cache_optimizer.generate_cache_key('lottery', 'result', 
                                                      lottery_type=lottery_type, 
                                                      draw_number=draw_number)
    
    def get_lottery_history_cache_key(self, lottery_type: str, limit: int) -> str:
        """获取彩票历史缓存键"""
        return self.cache_optimizer.generate_cache_key('lottery', 'history', 
                                                      lottery_type=lottery_type, 
                                                      limit=limit)
    
    def cache_lottery_result(self, lottery_type: str, draw_number: str, 
                           result_data: Dict[str, Any]):
        """缓存彩票结果"""
        cache_key = self.get_lottery_result_cache_key(lottery_type, draw_number)
        cache.set(cache_key, result_data, self.result_cache_timeout)
        logger.debug(f"彩票结果缓存: {lottery_type} - {draw_number}")
    
    def cache_lottery_history(self, lottery_type: str, limit: int, 
                            history_data: List[Dict[str, Any]]):
        """缓存彩票历史"""
        cache_key = self.get_lottery_history_cache_key(lottery_type, limit)
        cache.set(cache_key, history_data, self.history_cache_timeout)
        logger.debug(f"彩票历史缓存: {lottery_type} - {limit}")
    
    def invalidate_lottery_cache(self, lottery_type: str):
        """失效彩票缓存"""
        pattern = f"lottery:*:{lottery_type}:*"
        self.cache_optimizer.invalidate_pattern(pattern)
        logger.debug(f"彩票缓存失效: {lottery_type}")


# 全局缓存优化器实例
cache_optimizer = CacheOptimizer()
user_cache_optimizer = UserCacheOptimizer()
sports_cache_optimizer = SportsCacheOptimizer()
betting_cache_optimizer = BettingCacheOptimizer()
lottery_cache_optimizer = LotteryCacheOptimizer()
