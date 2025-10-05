"""
日志收集器模块
提供日志收集、分析和存储功能
"""
import logging
import json
import os
import time
from datetime import datetime, timedelta
from django.conf import settings
from django.core.cache import cache
from django.utils import timezone
from django.db import models
import threading
from collections import defaultdict, deque
import re
from .models import LogEntry

logger = logging.getLogger('lottery_django.monitoring')


# LogEntry模型已移动到models.py中


class LogCollector:
    """日志收集器"""
    
    def __init__(self):
        self.log_buffer = deque(maxlen=10000)  # 日志缓冲区
        self.log_stats = defaultdict(int)
        self._lock = threading.Lock()
        self.batch_size = 100  # 批量处理大小
        self.flush_interval = 30  # 刷新间隔（秒）
        self.is_running = False
        self._thread = None
        
        # 配置日志处理器
        self._setup_log_handlers()
    
    def _setup_log_handlers(self):
        """设置日志处理器"""
        # 创建自定义日志处理器
        handler = LogHandler(self)
        
        # 获取根日志器
        root_logger = logging.getLogger()
        root_logger.addHandler(handler)
        
        # 设置日志级别
        handler.setLevel(logging.INFO)
        
        # 设置格式
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        handler.setFormatter(formatter)
    
    def start_collection(self):
        """开始收集日志"""
        if not self.is_running:
            self.is_running = True
            self._thread = threading.Thread(target=self._process_logs_loop)
            self._thread.daemon = True
            self._thread.start()
            logger.info("Log collector started")
    
    def stop_collection(self):
        """停止收集日志"""
        self.is_running = False
        if self._thread:
            self._thread.join()
        logger.info("Log collector stopped")
    
    def add_log(self, level, category, message, module=None, function=None,
                line_number=None, user_id=None, ip_address=None, request_path=None,
                request_method=None, extra_data=None):
        """添加日志"""
        try:
            with self._lock:
                log_entry = {
                    'level': level,
                    'category': category,
                    'message': message,
                    'module': module or '',
                    'function': function or '',
                    'line_number': line_number,
                    'user_id': user_id,
                    'ip_address': ip_address,
                    'request_path': request_path or '',
                    'request_method': request_method or '',
                    'extra_data': extra_data,
                    'timestamp': timezone.now()
                }
                
                self.log_buffer.append(log_entry)
                self.log_stats[level] += 1
                
        except Exception as e:
            logger.error(f"添加日志失败: {e}")
    
    def _process_logs_loop(self):
        """处理日志循环"""
        while self.is_running:
            try:
                self._flush_logs()
                time.sleep(self.flush_interval)
            except Exception as e:
                logger.error(f"处理日志循环失败: {e}")
                time.sleep(5)  # 出错时等待5秒再继续
    
    def _flush_logs(self):
        """刷新日志到数据库"""
        try:
            with self._lock:
                if not self.log_buffer:
                    return
                
                # 批量创建日志条目
                log_entries = []
                batch_count = min(self.batch_size, len(self.log_buffer))
                
                for _ in range(batch_count):
                    if self.log_buffer:
                        log_data = self.log_buffer.popleft()
                        log_entries.append(LogEntry(**log_data))
                
                if log_entries:
                    LogEntry.objects.bulk_create(log_entries)
                    logger.debug(f"已刷新 {len(log_entries)} 条日志到数据库")
                
        except Exception as e:
            logger.error(f"刷新日志失败: {e}")
    
    def get_log_statistics(self, hours=24):
        """获取日志统计"""
        try:
            end_time = timezone.now()
            start_time = end_time - timedelta(hours=hours)
            
            # 按级别统计
            level_stats = {}
            for level, _ in LogEntry.LOG_LEVELS:
                count = LogEntry.objects.filter(
                    level=level,
                    timestamp__gte=start_time
                ).count()
                level_stats[level] = count
            
            # 按分类统计
            category_stats = {}
            for category, _ in LogEntry.LOG_CATEGORIES:
                count = LogEntry.objects.filter(
                    category=category,
                    timestamp__gte=start_time
                ).count()
                category_stats[category] = count
            
            # 按小时统计
            hourly_stats = []
            for i in range(hours):
                hour_start = start_time + timedelta(hours=i)
                hour_end = hour_start + timedelta(hours=1)
                
                count = LogEntry.objects.filter(
                    timestamp__gte=hour_start,
                    timestamp__lt=hour_end
                ).count()
                
                hourly_stats.append({
                    'hour': hour_start.strftime('%H:00'),
                    'count': count
                })
            
            # 最近日志
            recent_logs = LogEntry.objects.filter(
                timestamp__gte=start_time
            ).order_by('-timestamp')[:50]
            
            recent_logs_data = []
            for log in recent_logs:
                recent_logs_data.append({
                    'id': log.id,
                    'level': log.level,
                    'category': log.category,
                    'message': log.message[:100],
                    'module': log.module,
                    'timestamp': log.timestamp.isoformat(),
                    'user_id': log.user_id,
                    'ip_address': log.ip_address
                })
            
            return {
                'period_hours': hours,
                'total_logs': sum(level_stats.values()),
                'level_stats': level_stats,
                'category_stats': category_stats,
                'hourly_stats': hourly_stats,
                'recent_logs': recent_logs_data,
                'timestamp': timezone.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"获取日志统计失败: {e}")
            return None
    
    def search_logs(self, query, level=None, category=None, user_id=None,
                   ip_address=None, start_time=None, end_time=None, limit=100):
        """搜索日志"""
        try:
            queryset = LogEntry.objects.all()
            
            # 时间范围
            if start_time:
                queryset = queryset.filter(timestamp__gte=start_time)
            if end_time:
                queryset = queryset.filter(timestamp__lte=end_time)
            
            # 级别过滤
            if level:
                queryset = queryset.filter(level=level)
            
            # 分类过滤
            if category:
                queryset = queryset.filter(category=category)
            
            # 用户过滤
            if user_id:
                queryset = queryset.filter(user_id=user_id)
            
            # IP过滤
            if ip_address:
                queryset = queryset.filter(ip_address=ip_address)
            
            # 消息搜索
            if query:
                queryset = queryset.filter(message__icontains=query)
            
            # 排序和限制
            logs = queryset.order_by('-timestamp')[:limit]
            
            # 序列化结果
            results = []
            for log in logs:
                results.append({
                    'id': log.id,
                    'level': log.level,
                    'category': log.category,
                    'message': log.message,
                    'module': log.module,
                    'function': log.function,
                    'line_number': log.line_number,
                    'user_id': log.user_id,
                    'ip_address': log.ip_address,
                    'request_path': log.request_path,
                    'request_method': log.request_method,
                    'extra_data': log.extra_data,
                    'timestamp': log.timestamp.isoformat()
                })
            
            return {
                'query': query,
                'total': queryset.count(),
                'results': results,
                'timestamp': timezone.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"搜索日志失败: {e}")
            return None
    
    def get_log_patterns(self, hours=24):
        """获取日志模式分析"""
        try:
            end_time = timezone.now()
            start_time = end_time - timedelta(hours=hours)
            
            # 获取错误和警告日志
            error_logs = LogEntry.objects.filter(
                level__in=['ERROR', 'CRITICAL', 'WARNING'],
                timestamp__gte=start_time
            ).values_list('message', flat=True)
            
            # 分析日志模式
            patterns = defaultdict(int)
            for message in error_logs:
                # 提取模式（简化版本）
                pattern = self._extract_log_pattern(message)
                patterns[pattern] += 1
            
            # 排序并返回前20个模式
            sorted_patterns = sorted(patterns.items(), key=lambda x: x[1], reverse=True)[:20]
            
            return {
                'period_hours': hours,
                'patterns': [{'pattern': pattern, 'count': count} for pattern, count in sorted_patterns],
                'timestamp': timezone.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"获取日志模式失败: {e}")
            return None
    
    def _extract_log_pattern(self, message):
        """提取日志模式"""
        # 移除动态内容，保留模式
        # 例如：将 "User 123 not found" 转换为 "User * not found"
        
        # 移除数字
        pattern = re.sub(r'\d+', '*', message)
        
        # 移除UUID
        pattern = re.sub(r'[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}', '*', pattern, flags=re.IGNORECASE)
        
        # 移除IP地址
        pattern = re.sub(r'\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b', '*', pattern)
        
        # 移除时间戳
        pattern = re.sub(r'\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}', '*', pattern)
        
        return pattern[:100]  # 限制长度


class LogHandler(logging.Handler):
    """自定义日志处理器"""
    
    def __init__(self, collector):
        super().__init__()
        self.collector = collector
    
    def emit(self, record):
        """发出日志记录"""
        try:
            # 确定分类
            category = self._determine_category(record)
            
            # 获取额外数据
            extra_data = {}
            if hasattr(record, 'user_id'):
                extra_data['user_id'] = record.user_id
            if hasattr(record, 'ip_address'):
                extra_data['ip_address'] = record.ip_address
            if hasattr(record, 'request_path'):
                extra_data['request_path'] = record.request_path
            if hasattr(record, 'request_method'):
                extra_data['request_method'] = record.request_method
            
            # 添加日志
            self.collector.add_log(
                level=record.levelname,
                category=category,
                message=record.getMessage(),
                module=record.module,
                function=record.funcName,
                line_number=record.lineno,
                extra_data=extra_data
            )
            
        except Exception as e:
            # 避免递归错误
            print(f"日志处理器错误: {e}")
    
    def _determine_category(self, record):
        """确定日志分类"""
        name = record.name.lower()
        
        if 'security' in name:
            return 'security'
        elif 'database' in name or 'db' in name:
            return 'database'
        elif 'cache' in name or 'redis' in name:
            return 'cache'
        elif 'api' in name:
            return 'api'
        elif 'performance' in name:
            return 'performance'
        elif 'business' in name:
            return 'business'
        elif 'system' in name:
            return 'system'
        else:
            return 'application'


class LogMiddleware:
    """日志中间件"""
    
    def __init__(self, get_response=None):
        self.get_response = get_response
        self.async_mode = False
        self.logger = logging.getLogger('lottery_django.request')
    
    def __call__(self, request):
        start_time = time.time()
        
        # 记录请求开始
        self.logger.info(
            f"Request started: {request.method} {request.path}",
            extra={
                'user_id': request.user.id if hasattr(request, 'user') and request.user.is_authenticated else None,
                'ip_address': request.META.get('REMOTE_ADDR'),
                'request_path': request.path,
                'request_method': request.method,
                'category': 'api'
            }
        )
        
        response = self.get_response(request)
        
        # 记录请求结束
        duration = time.time() - start_time
        self.logger.info(
            f"Request completed: {request.method} {request.path} - Status: {response.status_code} - Duration: {duration:.3f}s",
            extra={
                'user_id': request.user.id if hasattr(request, 'user') and request.user.is_authenticated else None,
                'ip_address': request.META.get('REMOTE_ADDR'),
                'request_path': request.path,
                'request_method': request.method,
                'category': 'api',
                'extra_data': {
                    'status_code': response.status_code,
                    'duration': duration
                }
            }
        )
        
        return response


# 全局日志收集器实例
log_collector = LogCollector()


def start_log_collection():
    """启动日志收集"""
    log_collector.start_collection()
    logger.info("Log collection started")


def stop_log_collection():
    """停止日志收集"""
    log_collector.stop_collection()
    logger.info("Log collection stopped")


def log_info(message, category='application', **kwargs):
    """记录信息日志"""
    log_collector.add_log('INFO', category, message, **kwargs)


def log_warning(message, category='application', **kwargs):
    """记录警告日志"""
    log_collector.add_log('WARNING', category, message, **kwargs)


def log_error(message, category='application', **kwargs):
    """记录错误日志"""
    log_collector.add_log('ERROR', category, message, **kwargs)


def log_critical(message, category='application', **kwargs):
    """记录严重日志"""
    log_collector.add_log('CRITICAL', category, message, **kwargs)
