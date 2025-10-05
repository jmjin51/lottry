"""
缓存装饰器
"""
import functools
import hashlib
import json
import time
from typing import Any, Callable, Optional, Dict, List
from django.core.cache import cache
from django.utils.encoding import force_str
from .managers import CacheKeyManager, CacheManager, CacheStrategy, cache_metrics
import logging

logger = logging.getLogger('lottery_django.cache')


def cached_method(
    timeout: Optional[int] = None,
    key_prefix: str = '',
    cache_type: str = 'default',
    version: Optional[str] = None,
    condition: Optional[Callable] = None
):
    """
    方法缓存装饰器
    
    Args:
        timeout: 缓存超时时间（秒）
        key_prefix: 缓存键前缀
        cache_type: 缓存类型
        version: 缓存版本
        condition: 缓存条件函数
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(self, *args, **kwargs):
            # 生成缓存键
            cache_key = _generate_method_cache_key(
                func, self, args, kwargs, key_prefix, version
            )
            
            # 检查缓存条件
            if condition and not condition(self, *args, **kwargs):
                return func(self, *args, **kwargs)
            
            # 获取缓存超时时间
            cache_timeout = timeout or CacheStrategy.get_timeout(cache_type)
            
            # 尝试从缓存获取
            cached_result = cache.get(cache_key)
            if cached_result is not None:
                cache_metrics.record_hit(cache_key)
                logger.debug(f"Cache hit for method {func.__name__}: {cache_key}")
                return cached_result
            
            # 缓存未命中，执行方法
            cache_metrics.record_miss(cache_key)
            logger.debug(f"Cache miss for method {func.__name__}: {cache_key}")
            
            result = func(self, *args, **kwargs)
            
            # 设置缓存
            cache.set(cache_key, result, cache_timeout)
            cache_metrics.record_set(cache_key)
            
            return result
        
        return wrapper
    return decorator


def cached_function(
    timeout: Optional[int] = None,
    key_prefix: str = '',
    cache_type: str = 'default',
    version: Optional[str] = None,
    condition: Optional[Callable] = None
):
    """
    函数缓存装饰器
    
    Args:
        timeout: 缓存超时时间（秒）
        key_prefix: 缓存键前缀
        cache_type: 缓存类型
        version: 缓存版本
        condition: 缓存条件函数
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            # 生成缓存键
            cache_key = _generate_function_cache_key(
                func, args, kwargs, key_prefix, version
            )
            
            # 检查缓存条件
            if condition and not condition(*args, **kwargs):
                return func(*args, **kwargs)
            
            # 获取缓存超时时间
            cache_timeout = timeout or CacheStrategy.get_timeout(cache_type)
            
            # 尝试从缓存获取
            cached_result = cache.get(cache_key)
            if cached_result is not None:
                cache_metrics.record_hit(cache_key)
                logger.debug(f"Cache hit for function {func.__name__}: {cache_key}")
                return cached_result
            
            # 缓存未命中，执行函数
            cache_metrics.record_miss(cache_key)
            logger.debug(f"Cache miss for function {func.__name__}: {cache_key}")
            
            result = func(*args, **kwargs)
            
            # 设置缓存
            cache.set(cache_key, result, cache_timeout)
            cache_metrics.record_set(cache_key)
            
            return result
        
        return wrapper
    return decorator


def cached_view(
    timeout: Optional[int] = None,
    key_prefix: str = '',
    cache_type: str = 'api',
    version: Optional[str] = None,
    vary_on_headers: Optional[List[str]] = None,
    vary_on_cookies: Optional[List[str]] = None,
    condition: Optional[Callable] = None
):
    """
    视图缓存装饰器
    
    Args:
        timeout: 缓存超时时间（秒）
        key_prefix: 缓存键前缀
        cache_type: 缓存类型
        version: 缓存版本
        vary_on_headers: 影响缓存的请求头
        vary_on_cookies: 影响缓存的Cookie
        condition: 缓存条件函数
    """
    def decorator(view_func: Callable) -> Callable:
        @functools.wraps(view_func)
        def wrapper(request, *args, **kwargs):
            # 生成缓存键
            cache_key = _generate_view_cache_key(
                view_func, request, args, kwargs, key_prefix, version,
                vary_on_headers, vary_on_cookies
            )
            
            # 检查缓存条件
            if condition and not condition(request, *args, **kwargs):
                return view_func(request, *args, **kwargs)
            
            # 获取缓存超时时间
            cache_timeout = timeout or CacheStrategy.get_timeout(cache_type)
            
            # 尝试从缓存获取
            cached_result = cache.get(cache_key)
            if cached_result is not None:
                cache_metrics.record_hit(cache_key)
                logger.debug(f"Cache hit for view {view_func.__name__}: {cache_key}")
                return cached_result
            
            # 缓存未命中，执行视图
            cache_metrics.record_miss(cache_key)
            logger.debug(f"Cache miss for view {view_func.__name__}: {cache_key}")
            
            result = view_func(request, *args, **kwargs)
            
            # 设置缓存
            cache.set(cache_key, result, cache_timeout)
            cache_metrics.record_set(cache_key)
            
            return result
        
        return wrapper
    return decorator


def cache_invalidate(
    cache_keys: Optional[List[str]] = None,
    cache_patterns: Optional[List[str]] = None,
    invalidate_on_success: bool = True
):
    """
    缓存失效装饰器
    
    Args:
        cache_keys: 要失效的缓存键列表
        cache_patterns: 要失效的缓存模式列表
        invalidate_on_success: 只在成功时失效缓存
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            result = func(*args, **kwargs)
            
            # 检查是否需要失效缓存
            should_invalidate = True
            if invalidate_on_success:
                # 检查函数执行是否成功
                # 这里可以根据具体的返回值判断
                should_invalidate = result is not None
            
            if should_invalidate:
                # 失效指定的缓存键
                if cache_keys:
                    for key in cache_keys:
                        cache.delete(key)
                        cache_metrics.record_delete(key)
                
                # 失效匹配模式的缓存键
                if cache_patterns:
                    for pattern in cache_patterns:
                        _invalidate_pattern(pattern)
            
            return result
        
        return wrapper
    return decorator


def cache_warmup(
    cache_keys: List[str],
    timeout: Optional[int] = None
):
    """
    缓存预热装饰器
    
    Args:
        cache_keys: 要预热的缓存键列表
        timeout: 缓存超时时间
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            # 执行函数
            result = func(*args, **kwargs)
            
            # 预热缓存
            if result is not None:
                cache_data = {}
                for key in cache_keys:
                    cache_data[key] = result
                
                cache.set_many(cache_data, timeout)
                logger.info(f"Cache warmed up for keys: {cache_keys}")
            
            return result
        
        return wrapper
    return decorator


def cache_conditional(
    condition: Callable,
    timeout: Optional[int] = None,
    cache_type: str = 'default'
):
    """
    条件缓存装饰器
    
    Args:
        condition: 缓存条件函数
        timeout: 缓存超时时间
        cache_type: 缓存类型
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            # 检查缓存条件
            if not condition(*args, **kwargs):
                return func(*args, **kwargs)
            
            # 生成缓存键
            cache_key = _generate_function_cache_key(func, args, kwargs)
            
            # 获取缓存超时时间
            cache_timeout = timeout or CacheStrategy.get_timeout(cache_type)
            
            # 尝试从缓存获取
            cached_result = cache.get(cache_key)
            if cached_result is not None:
                cache_metrics.record_hit(cache_key)
                return cached_result
            
            # 缓存未命中，执行函数
            cache_metrics.record_miss(cache_key)
            result = func(*args, **kwargs)
            
            # 设置缓存
            cache.set(cache_key, result, cache_timeout)
            cache_metrics.record_set(cache_key)
            
            return result
        
        return wrapper
    return decorator


def cache_with_fallback(
    fallback_func: Callable,
    timeout: Optional[int] = None,
    cache_type: str = 'default'
):
    """
    带降级的缓存装饰器
    
    Args:
        fallback_func: 降级函数
        timeout: 缓存超时时间
        cache_type: 缓存类型
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            # 生成缓存键
            cache_key = _generate_function_cache_key(func, args, kwargs)
            
            # 获取缓存超时时间
            cache_timeout = timeout or CacheStrategy.get_timeout(cache_type)
            
            try:
                # 尝试从缓存获取
                cached_result = cache.get(cache_key)
                if cached_result is not None:
                    cache_metrics.record_hit(cache_key)
                    return cached_result
                
                # 缓存未命中，执行函数
                cache_metrics.record_miss(cache_key)
                result = func(*args, **kwargs)
                
                # 设置缓存
                cache.set(cache_key, result, cache_timeout)
                cache_metrics.record_set(cache_key)
                
                return result
                
            except Exception as e:
                logger.error(f"Cache error for {func.__name__}: {e}")
                # 使用降级函数
                return fallback_func(*args, **kwargs)
        
        return wrapper
    return decorator


def _generate_method_cache_key(
    func: Callable,
    instance: Any,
    args: tuple,
    kwargs: dict,
    key_prefix: str = '',
    version: Optional[str] = None
) -> str:
    """生成方法缓存键"""
    # 获取实例的标识
    instance_id = getattr(instance, 'id', None) or id(instance)
    
    # 生成参数哈希
    args_hash = _generate_args_hash(args, kwargs)
    
    # 构建缓存键
    key_parts = [
        'method',
        func.__name__,
        str(instance_id),
        args_hash
    ]
    
    if key_prefix:
        key_parts.insert(0, key_prefix)
    
    cache_key = ':'.join(key_parts)
    
    if version:
        cache_key = f"{cache_key}:v{version}"
    
    return cache_key


def _generate_function_cache_key(
    func: Callable,
    args: tuple,
    kwargs: dict,
    key_prefix: str = '',
    version: Optional[str] = None
) -> str:
    """生成函数缓存键"""
    # 生成参数哈希
    args_hash = _generate_args_hash(args, kwargs)
    
    # 构建缓存键
    key_parts = [
        'function',
        func.__name__,
        args_hash
    ]
    
    if key_prefix:
        key_parts.insert(0, key_prefix)
    
    cache_key = ':'.join(key_parts)
    
    if version:
        cache_key = f"{cache_key}:v{version}"
    
    return cache_key


def _generate_view_cache_key(
    view_func: Callable,
    request,
    args: tuple,
    kwargs: dict,
    key_prefix: str = '',
    version: Optional[str] = None,
    vary_on_headers: Optional[List[str]] = None,
    vary_on_cookies: Optional[List[str]] = None
) -> str:
    """生成视图缓存键"""
    # 生成参数哈希
    args_hash = _generate_args_hash(args, kwargs)
    
    # 获取请求相关信息
    request_info = []
    
    # 添加请求方法
    request_info.append(request.method)
    
    # 添加请求路径
    request_info.append(request.path)
    
    # 添加查询参数
    if request.GET:
        query_string = request.GET.urlencode()
        request_info.append(f"query:{hashlib.md5(query_string.encode()).hexdigest()[:8]}")
    
    # 添加指定的请求头
    if vary_on_headers:
        for header in vary_on_headers:
            header_value = request.META.get(f'HTTP_{header.upper().replace("-", "_")}', '')
            if header_value:
                request_info.append(f"{header}:{header_value}")
    
    # 添加指定的Cookie
    if vary_on_cookies:
        for cookie in vary_on_cookies:
            cookie_value = request.COOKIES.get(cookie, '')
            if cookie_value:
                request_info.append(f"{cookie}:{cookie_value}")
    
    # 构建缓存键
    key_parts = [
        'view',
        view_func.__name__,
        args_hash,
        ':'.join(request_info)
    ]
    
    if key_prefix:
        key_parts.insert(0, key_prefix)
    
    cache_key = ':'.join(key_parts)
    
    if version:
        cache_key = f"{cache_key}:v{version}"
    
    return cache_key


def _generate_args_hash(args: tuple, kwargs: dict) -> str:
    """生成参数哈希"""
    # 序列化参数
    args_data = {
        'args': args,
        'kwargs': kwargs
    }
    
    args_str = json.dumps(args_data, sort_keys=True, default=str)
    return hashlib.md5(args_str.encode()).hexdigest()[:8]


def _invalidate_pattern(pattern: str):
    """失效匹配模式的缓存键"""
    try:
        # 这里需要根据实际的Redis客户端实现
        # Django Redis可能不直接支持模式删除
        logger.info(f"Invalidating cache pattern: {pattern}")
    except Exception as e:
        logger.error(f"Cache pattern invalidation error: {e}")


# 便捷的缓存装饰器
def cache_user(timeout: int = 3600):
    """用户缓存装饰器"""
    return cached_method(timeout=timeout, cache_type='user')


def cache_match(timeout: int = 300):
    """比赛缓存装饰器"""
    return cached_method(timeout=timeout, cache_type='match')


def cache_odds(timeout: int = 60):
    """赔率缓存装饰器"""
    return cached_method(timeout=timeout, cache_type='odds')


def cache_api(timeout: int = 300):
    """API缓存装饰器"""
    return cached_view(timeout=timeout, cache_type='api')


def cache_static(timeout: int = 86400):
    """静态数据缓存装饰器"""
    return cached_function(timeout=timeout, cache_type='static')
