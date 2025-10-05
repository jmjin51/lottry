"""
缓存管理命令
"""
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone
from apps.cache.managers import cache_manager, cache_metrics
from apps.cache.warmup import cache_warmup_service, cache_preloader
from apps.cache.monitoring import cache_monitor, cache_alert
import logging

logger = logging.getLogger('lottery_django.cache')


class Command(BaseCommand):
    help = '缓存管理命令'
    
    def add_arguments(self, parser):
        parser.add_argument(
            'action',
            type=str,
            choices=['stats', 'health', 'clear', 'warmup', 'preload', 'alerts', 'performance'],
            help='要执行的操作'
        )
        parser.add_argument(
            '--type',
            type=str,
            help='操作类型（如warmup的data_type，preload的preload_type）'
        )
        parser.add_argument(
            '--id',
            type=str,
            help='目标ID（用于preload操作）'
        )
        parser.add_argument(
            '--pattern',
            type=str,
            default='*',
            help='缓存键模式（用于clear操作）'
        )
        parser.add_argument(
            '--limit',
            type=int,
            default=100,
            help='限制数量'
        )
        parser.add_argument(
            '--sport-type',
            type=str,
            choices=['football', 'basketball'],
            default='football',
            help='运动类型'
        )
    
    def handle(self, *args, **options):
        """执行命令"""
        action = options['action']
        
        try:
            if action == 'stats':
                self._show_cache_stats()
            elif action == 'health':
                self._show_cache_health()
            elif action == 'clear':
                self._clear_cache(options)
            elif action == 'warmup':
                self._warmup_cache(options)
            elif action == 'preload':
                self._preload_cache(options)
            elif action == 'alerts':
                self._show_alerts()
            elif action == 'performance':
                self._show_performance()
            
        except Exception as e:
            logger.error(f'缓存管理命令执行失败: {e}')
            raise CommandError(f'缓存管理命令执行失败: {e}')
    
    def _show_cache_stats(self):
        """显示缓存统计信息"""
        self.stdout.write('=== 缓存统计信息 ===')
        
        stats = cache_monitor.get_cache_stats()
        
        if 'error' in stats:
            self.stdout.write(self.style.ERROR(f'获取统计信息失败: {stats["error"]}'))
            return
        
        # 显示指标
        metrics = stats.get('metrics', {})
        self.stdout.write(f'命中率: {metrics.get("hit_rate", 0)}%')
        self.stdout.write(f'总操作数: {metrics.get("total_operations", 0)}')
        self.stdout.write(f'命中次数: {metrics.get("hits", 0)}')
        self.stdout.write(f'未命中次数: {metrics.get("misses", 0)}')
        self.stdout.write(f'设置次数: {metrics.get("sets", 0)}')
        self.stdout.write(f'删除次数: {metrics.get("deletes", 0)}')
        
        # 显示Redis信息
        redis_info = stats.get('redis_info', {})
        if redis_info and 'error' not in redis_info:
            self.stdout.write(f'Redis版本: {redis_info.get("version", "unknown")}')
            self.stdout.write(f'内存使用: {redis_info.get("memory_used", 0)} bytes')
            self.stdout.write(f'连接客户端: {redis_info.get("connected_clients", 0)}')
        
        self.stdout.write('==================')
    
    def _show_cache_health(self):
        """显示缓存健康状态"""
        self.stdout.write('=== 缓存健康状态 ===')
        
        health = cache_monitor.get_cache_health()
        
        if 'error' in health:
            self.stdout.write(self.style.ERROR(f'获取健康状态失败: {health["error"]}'))
            return
        
        health_score = health.get('health_score', 0)
        status = health.get('status', 'unknown')
        
        # 根据健康分数选择颜色
        if health_score >= 80:
            color = self.style.SUCCESS
        elif health_score >= 60:
            color = self.style.WARNING
        else:
            color = self.style.ERROR
        
        self.stdout.write(color(f'健康分数: {health_score}'))
        self.stdout.write(color(f'状态: {status}'))
        
        # 显示连接测试结果
        connection_test = health.get('connection_test', {})
        if connection_test.get('success'):
            self.stdout.write(self.style.SUCCESS('连接测试: 通过'))
            self.stdout.write(f'响应时间: {connection_test.get("response_time", 0)}ms')
        else:
            self.stdout.write(self.style.ERROR('连接测试: 失败'))
            if connection_test.get('error'):
                self.stdout.write(self.style.ERROR(f'错误: {connection_test["error"]}'))
        
        # 显示读写测试结果
        read_write_test = health.get('read_write_test', {})
        if read_write_test.get('success'):
            self.stdout.write(self.style.SUCCESS('读写测试: 通过'))
            self.stdout.write(f'写入时间: {read_write_test.get("write_time", 0)}ms')
            self.stdout.write(f'读取时间: {read_write_test.get("read_time", 0)}ms')
        else:
            self.stdout.write(self.style.ERROR('读写测试: 失败'))
            if read_write_test.get('error'):
                self.stdout.write(self.style.ERROR(f'错误: {read_write_test["error"]}'))
        
        self.stdout.write('==================')
    
    def _clear_cache(self, options):
        """清理缓存"""
        pattern = options['pattern']
        
        self.stdout.write(f'清理缓存模式: {pattern}')
        
        if pattern == '*':
            # 清理所有缓存
            result = cache_manager.clear()
            if result:
                self.stdout.write(self.style.SUCCESS('清理所有缓存成功'))
            else:
                self.stdout.write(self.style.ERROR('清理所有缓存失败'))
        else:
            # 根据模式清理缓存
            result = cache_monitor.clear_cache_by_pattern(pattern)
            if result.get('success'):
                self.stdout.write(self.style.SUCCESS(f'清理缓存模式成功: {pattern}'))
            else:
                self.stdout.write(self.style.ERROR(f'清理缓存模式失败: {pattern}'))
                if result.get('error'):
                    self.stdout.write(self.style.ERROR(f'错误: {result["error"]}'))
    
    def _warmup_cache(self, options):
        """预热缓存"""
        warmup_type = options.get('type', 'all')
        
        self.stdout.write(f'开始预热缓存: {warmup_type}')
        
        if warmup_type == 'all':
            result = cache_warmup_service.warmup_all()
        else:
            cache_warmup_service.warmup_specific_data(warmup_type)
            result = {
                'success': True,
                'message': f'预热 {warmup_type} 缓存成功',
                'stats': cache_warmup_service.get_warmup_stats()
            }
        
        if result['success']:
            self.stdout.write(self.style.SUCCESS(result['message']))
            
            # 显示统计信息
            stats = result.get('stats', {})
            self.stdout.write(f'总键数: {stats.get("total_keys", 0)}')
            self.stdout.write(f'成功键数: {stats.get("successful_keys", 0)}')
            self.stdout.write(f'失败键数: {stats.get("failed_keys", 0)}')
            
            if stats.get('duration'):
                self.stdout.write(f'耗时: {stats["duration"]:.2f}秒')
        else:
            self.stdout.write(self.style.ERROR(result['message']))
    
    def _preload_cache(self, options):
        """预加载缓存"""
        preload_type = options.get('type')
        target_id = options.get('id')
        sport_type = options.get('sport_type', 'football')
        
        if not preload_type or not target_id:
            self.stdout.write(self.style.ERROR('缺少预加载类型或目标ID'))
            return
        
        self.stdout.write(f'开始预加载缓存: {preload_type} - {target_id}')
        
        try:
            if preload_type == 'user_permissions':
                cache_preloader.preload_user_permissions(int(target_id))
                self.stdout.write(self.style.SUCCESS(f'预加载用户权限成功: {target_id}'))
            elif preload_type == 'match_odds':
                cache_preloader.preload_match_odds(target_id, sport_type)
                self.stdout.write(self.style.SUCCESS(f'预加载比赛赔率成功: {target_id}'))
            elif preload_type == 'team_statistics':
                cache_preloader.preload_team_statistics(target_id, sport_type)
                self.stdout.write(self.style.SUCCESS(f'预加载球队统计成功: {target_id}'))
            else:
                self.stdout.write(self.style.ERROR(f'不支持的预加载类型: {preload_type}'))
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'预加载缓存失败: {e}'))
    
    def _show_alerts(self):
        """显示告警信息"""
        self.stdout.write('=== 缓存告警信息 ===')
        
        alerts = cache_alert.check_alerts()
        
        if not alerts:
            self.stdout.write(self.style.SUCCESS('没有告警'))
        else:
            for alert in alerts:
                level = alert.get('level', 'info')
                message = alert.get('message', '')
                
                if level == 'critical':
                    self.stdout.write(self.style.ERROR(f'严重: {message}'))
                elif level == 'warning':
                    self.stdout.write(self.style.WARNING(f'警告: {message}'))
                else:
                    self.stdout.write(f'信息: {message}')
        
        self.stdout.write('==================')
    
    def _show_performance(self):
        """显示性能指标"""
        self.stdout.write('=== 缓存性能指标 ===')
        
        performance = cache_monitor.get_cache_performance()
        
        if 'error' in performance:
            self.stdout.write(self.style.ERROR(f'获取性能指标失败: {performance["error"]}'))
            return
        
        perf_data = performance.get('performance', {})
        
        if 'error' in perf_data:
            self.stdout.write(self.style.ERROR(f'性能测试失败: {perf_data["error"]}'))
            return
        
        self.stdout.write(f'批量写入时间: {perf_data.get("batch_write_time", 0)}ms')
        self.stdout.write(f'批量读取时间: {perf_data.get("batch_read_time", 0)}ms')
        self.stdout.write(f'批量大小: {perf_data.get("batch_size", 0)}')
        self.stdout.write(f'测试成功: {"是" if perf_data.get("success") else "否"}')
        
        self.stdout.write('==================')
