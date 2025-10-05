"""
性能优化器
"""
import logging
import time
import gzip
import json
from typing import Any, Dict, List, Optional, Callable
from django.http import HttpResponse, JsonResponse
from django.core.serializers.json import DjangoJSONEncoder
from django.utils.decorators import method_decorator
from django.views.decorators.cache import cache_page
from django.views.decorators.vary import vary_on_headers
from django.views.decorators.gzip import gzip_page
from django.core.cache import cache
from django.conf import settings
from functools import wraps
import threading

logger = logging.getLogger('lottery_django.performance')


class ResponseOptimizer:
    """响应优化器"""
    
    def __init__(self):
        self.response_stats = {
            'total_requests': 0,
            'cached_responses': 0,
            'compressed_responses': 0,
            'avg_response_time': 0,
            'slow_responses': 0
        }
        self.slow_response_threshold = 1.0  # 慢响应阈值（秒）
        self.max_response_size = 1024 * 1024  # 最大响应大小（1MB）
    
    def optimize_json_response(self, data: Any, status: int = 200, 
                             compress: bool = True) -> JsonResponse:
        """
        优化JSON响应
        
        Args:
            data: 响应数据
            status: HTTP状态码
            compress: 是否压缩
            
        Returns:
            优化后的JSON响应
        """
        try:
            # 创建JSON响应
            response = JsonResponse(data, status=status, encoder=DjangoJSONEncoder)
            
            # 添加性能相关头部
            response['X-Response-Time'] = str(time.time())
            response['X-Cache-Status'] = 'MISS'
            
            # 压缩响应
            if compress and self._should_compress(data):
                response = self._compress_response(response)
                self.response_stats['compressed_responses'] += 1
            
            # 添加缓存控制头部
            response['Cache-Control'] = 'public, max-age=300'
            response['ETag'] = self._generate_etag(data)
            
            return response
            
        except Exception as e:
            logger.error(f"优化JSON响应失败: {e}")
            return JsonResponse({'error': 'Internal Server Error'}, status=500)
    
    def _should_compress(self, data: Any) -> bool:
        """判断是否应该压缩响应"""
        try:
            # 序列化数据以获取大小
            json_data = json.dumps(data, cls=DjangoJSONEncoder)
            return len(json_data.encode('utf-8')) > 1024  # 大于1KB才压缩
            
        except Exception:
            return False
    
    def _compress_response(self, response: HttpResponse) -> HttpResponse:
        """压缩响应"""
        try:
            # 获取响应内容
            content = response.content
            
            # 压缩内容
            compressed_content = gzip.compress(content)
            
            # 创建新的响应
            compressed_response = HttpResponse(
                compressed_content,
                content_type=response.get('Content-Type', 'application/json')
            )
            
            # 复制头部
            for key, value in response.items():
                compressed_response[key] = value
            
            # 添加压缩头部
            compressed_response['Content-Encoding'] = 'gzip'
            compressed_response['Content-Length'] = str(len(compressed_content))
            
            return compressed_response
            
        except Exception as e:
            logger.error(f"压缩响应失败: {e}")
            return response
    
    def _generate_etag(self, data: Any) -> str:
        """生成ETag"""
        try:
            import hashlib
            json_data = json.dumps(data, cls=DjangoJSONEncoder, sort_keys=True)
            return hashlib.md5(json_data.encode('utf-8')).hexdigest()
            
        except Exception:
            return str(time.time())
    
    def cache_response(self, cache_key: str, timeout: int = 300):
        """
        响应缓存装饰器
        
        Args:
            cache_key: 缓存键
            timeout: 缓存超时时间
        """
        def decorator(view_func):
            @wraps(view_func)
            def wrapper(request, *args, **kwargs):
                try:
                    # 尝试从缓存获取响应
                    cached_response = cache.get(cache_key)
                    if cached_response is not None:
                        self.response_stats['cached_responses'] += 1
                        logger.debug(f"响应缓存命中: {cache_key}")
                        return cached_response
                    
                    # 缓存未命中，执行视图函数
                    start_time = time.time()
                    response = view_func(request, *args, **kwargs)
                    response_time = time.time() - start_time
                    
                    # 更新统计
                    self.response_stats['total_requests'] += 1
                    self._update_avg_response_time(response_time)
                    
                    if response_time > self.slow_response_threshold:
                        self.response_stats['slow_responses'] += 1
                        logger.warning(f"慢响应检测: {cache_key}, 耗时: {response_time:.3f}s")
                    
                    # 缓存响应
                    if isinstance(response, HttpResponse):
                        cache.set(cache_key, response, timeout)
                        logger.debug(f"响应缓存设置: {cache_key}")
                    
                    return response
                    
                except Exception as e:
                    logger.error(f"响应缓存装饰器失败: {e}")
                    return view_func(request, *args, **kwargs)
            
            return wrapper
        return decorator
    
    def _update_avg_response_time(self, response_time: float):
        """更新平均响应时间"""
        total = self.response_stats['total_requests']
        current_avg = self.response_stats['avg_response_time']
        self.response_stats['avg_response_time'] = (
            (current_avg * (total - 1) + response_time) / total
        )
    
    def optimize_pagination(self, queryset, page: int = 1, page_size: int = 20):
        """
        优化分页
        
        Args:
            queryset: QuerySet对象
            page: 页码
            page_size: 每页大小
            
        Returns:
            分页结果
        """
        try:
            # 限制每页大小
            page_size = min(page_size, 100)  # 最大100条
            
            # 计算偏移量
            offset = (page - 1) * page_size
            
            # 获取总数
            total_count = queryset.count()
            
            # 获取数据
            items = list(queryset[offset:offset + page_size])
            
            # 计算分页信息
            total_pages = (total_count + page_size - 1) // page_size
            has_next = page < total_pages
            has_previous = page > 1
            
            return {
                'items': items,
                'pagination': {
                    'page': page,
                    'page_size': page_size,
                    'total_count': total_count,
                    'total_pages': total_pages,
                    'has_next': has_next,
                    'has_previous': has_previous,
                    'next_page': page + 1 if has_next else None,
                    'previous_page': page - 1 if has_previous else None
                }
            }
            
        except Exception as e:
            logger.error(f"优化分页失败: {e}")
            return {
                'items': [],
                'pagination': {
                    'page': page,
                    'page_size': page_size,
                    'total_count': 0,
                    'total_pages': 0,
                    'has_next': False,
                    'has_previous': False,
                    'next_page': None,
                    'previous_page': None
                }
            }
    
    def optimize_serialization(self, data: Any) -> Dict[str, Any]:
        """
        优化序列化
        
        Args:
            data: 要序列化的数据
            
        Returns:
            优化后的数据
        """
        try:
            if isinstance(data, list):
                # 列表数据优化
                return {
                    'type': 'list',
                    'count': len(data),
                    'items': data[:100] if len(data) > 100 else data,  # 限制数量
                    'truncated': len(data) > 100
                }
            elif isinstance(data, dict):
                # 字典数据优化
                optimized_data = {}
                for key, value in data.items():
                    if isinstance(value, str) and len(value) > 1000:
                        # 长字符串截断
                        optimized_data[key] = value[:1000] + '...'
                    else:
                        optimized_data[key] = value
                return optimized_data
            else:
                return data
                
        except Exception as e:
            logger.error(f"优化序列化失败: {e}")
            return data
    
    def get_response_stats(self) -> Dict[str, Any]:
        """获取响应统计信息"""
        return self.response_stats.copy()


class DatabaseQueryOptimizer:
    """数据库查询优化器"""
    
    def __init__(self):
        self.query_cache = {}
        self.slow_query_threshold = 0.5  # 慢查询阈值（秒）
    
    def optimize_queryset(self, queryset, select_related: List[str] = None, 
                         prefetch_related: List[str] = None):
        """
        优化QuerySet
        
        Args:
            queryset: 原始QuerySet
            select_related: select_related字段
            prefetch_related: prefetch_related字段
            
        Returns:
            优化后的QuerySet
        """
        try:
            # 应用select_related
            if select_related:
                for field in select_related:
                    queryset = queryset.select_related(field)
            
            # 应用prefetch_related
            if prefetch_related:
                for field in prefetch_related:
                    queryset = queryset.prefetch_related(field)
            
            return queryset
            
        except Exception as e:
            logger.error(f"优化QuerySet失败: {e}")
            return queryset
    
    def cache_queryset(self, cache_key: str, queryset_func: Callable, 
                      timeout: int = 300):
        """
        缓存QuerySet结果
        
        Args:
            cache_key: 缓存键
            queryset_func: 查询函数
            timeout: 缓存超时时间
            
        Returns:
            查询结果
        """
        try:
            # 尝试从缓存获取
            cached_result = cache.get(cache_key)
            if cached_result is not None:
                logger.debug(f"QuerySet缓存命中: {cache_key}")
                return cached_result
            
            # 缓存未命中，执行查询
            start_time = time.time()
            result = queryset_func()
            query_time = time.time() - start_time
            
            # 记录慢查询
            if query_time > self.slow_query_threshold:
                logger.warning(f"慢查询检测: {cache_key}, 耗时: {query_time:.3f}s")
            
            # 缓存结果
            cache.set(cache_key, result, timeout)
            logger.debug(f"QuerySet缓存设置: {cache_key}")
            
            return result
            
        except Exception as e:
            logger.error(f"缓存QuerySet失败: {e}")
            return queryset_func()


class StaticFileOptimizer:
    """静态文件优化器"""
    
    def __init__(self):
        self.static_cache_timeout = 86400  # 24小时
        self.compression_enabled = True
    
    def optimize_static_response(self, response: HttpResponse, 
                               file_path: str) -> HttpResponse:
        """
        优化静态文件响应
        
        Args:
            response: 原始响应
            file_path: 文件路径
            
        Returns:
            优化后的响应
        """
        try:
            # 添加缓存头部
            response['Cache-Control'] = f'public, max-age={self.static_cache_timeout}'
            response['Expires'] = self._get_expires_header()
            
            # 添加ETag
            response['ETag'] = self._generate_file_etag(file_path)
            
            # 压缩静态文件
            if self.compression_enabled and self._should_compress_file(file_path):
                response = self._compress_static_response(response)
            
            return response
            
        except Exception as e:
            logger.error(f"优化静态文件响应失败: {e}")
            return response
    
    def _get_expires_header(self) -> str:
        """获取Expires头部"""
        import datetime
        expires_time = datetime.datetime.now() + datetime.timedelta(seconds=self.static_cache_timeout)
        return expires_time.strftime('%a, %d %b %Y %H:%M:%S GMT')
    
    def _generate_file_etag(self, file_path: str) -> str:
        """生成文件ETag"""
        try:
            import hashlib
            import os
            
            # 使用文件修改时间和大小生成ETag
            stat = os.stat(file_path)
            etag_data = f"{stat.st_mtime}-{stat.st_size}"
            return hashlib.md5(etag_data.encode()).hexdigest()
            
        except Exception:
            return str(time.time())
    
    def _should_compress_file(self, file_path: str) -> bool:
        """判断是否应该压缩文件"""
        compressible_extensions = ['.js', '.css', '.html', '.json', '.xml', '.txt']
        return any(file_path.endswith(ext) for ext in compressible_extensions)
    
    def _compress_static_response(self, response: HttpResponse) -> HttpResponse:
        """压缩静态文件响应"""
        try:
            # 获取响应内容
            content = response.content
            
            # 压缩内容
            compressed_content = gzip.compress(content)
            
            # 创建新的响应
            compressed_response = HttpResponse(
                compressed_content,
                content_type=response.get('Content-Type', 'text/plain')
            )
            
            # 复制头部
            for key, value in response.items():
                compressed_response[key] = value
            
            # 添加压缩头部
            compressed_response['Content-Encoding'] = 'gzip'
            compressed_response['Content-Length'] = str(len(compressed_content))
            
            return compressed_response
            
        except Exception as e:
            logger.error(f"压缩静态文件响应失败: {e}")
            return response


class PerformanceMiddleware:
    """性能中间件"""
    
    def __init__(self, get_response):
        self.get_response = get_response
        self.request_stats = {
            'total_requests': 0,
            'avg_response_time': 0,
            'slow_requests': 0
        }
        self.slow_request_threshold = 1.0  # 慢请求阈值（秒）
    
    def __call__(self, request):
        start_time = time.time()
        
        # 处理请求
        response = self.get_response(request)
        
        # 计算响应时间
        response_time = time.time() - start_time
        
        # 更新统计
        self._update_stats(response_time)
        
        # 添加性能头部
        response['X-Response-Time'] = f"{response_time:.3f}s"
        response['X-Request-ID'] = self._generate_request_id()
        
        # 记录慢请求
        if response_time > self.slow_request_threshold:
            logger.warning(f"慢请求检测: {request.path}, 耗时: {response_time:.3f}s")
        
        return response
    
    def _update_stats(self, response_time: float):
        """更新统计信息"""
        self.request_stats['total_requests'] += 1
        
        # 更新平均响应时间
        total = self.request_stats['total_requests']
        current_avg = self.request_stats['avg_response_time']
        self.request_stats['avg_response_time'] = (
            (current_avg * (total - 1) + response_time) / total
        )
        
        # 更新慢请求计数
        if response_time > self.slow_request_threshold:
            self.request_stats['slow_requests'] += 1
    
    def _generate_request_id(self) -> str:
        """生成请求ID"""
        import uuid
        return str(uuid.uuid4())


# 全局优化器实例
response_optimizer = ResponseOptimizer()
db_query_optimizer = DatabaseQueryOptimizer()
static_file_optimizer = StaticFileOptimizer()
