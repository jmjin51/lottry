"""
缓存策略升级管理命令
"""
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone
from apps.cache.enhanced_warmup import enhanced_cache_warmup
from apps.cache.enhanced_monitoring import enhanced_cache_monitor, enhanced_cache_alert
from apps.cache.multi_level_cache import multi_level_cache, cache_warmup_manager
from apps.cache.models import CacheWarmupLog, CacheMetrics


class Command(BaseCommand):
    help = '缓存策略升级管理命令'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--action',
            type=str,
            choices=['warmup', 'monitor', 'alert', 'stats', 'health', 'all'],
            default='all',
            help='执行的操作类型'
        )
        parser.add_argument(
            '--strategy',
            type=str,
            help='预热策略名称'
        )
        parser.add_argument(
            '--filters',
            type=str,
            help='过滤器JSON字符串'
        )
        parser.add_argument(
            '--force',
            action='store_true',
            help='强制执行，忽略警告'
        )
        parser.add_argument(
            '--verbose',
            action='store_true',
            help='详细输出'
        )
    
    def handle(self, *args, **options):
        action = options['action']
        strategy = options.get('strategy')
        filters = options.get('filters')
        force = options.get('force', False)
        verbose = options.get('verbose', False)
        
        if verbose:
            self.stdout.write(self.style.SUCCESS('开始执行缓存策略升级...'))
        
        try:
            if action == 'warmup' or action == 'all':
                self._handle_warmup(strategy, filters, force, verbose)
            
            if action == 'monitor' or action == 'all':
                self._handle_monitor(verbose)
            
            if action == 'alert' or action == 'all':
                self._handle_alert(verbose)
            
            if action == 'stats' or action == 'all':
                self._handle_stats(verbose)
            
            if action == 'health' or action == 'all':
                self._handle_health(verbose)
            
            if action == 'all':
                self.stdout.write(self.style.SUCCESS('缓存策略升级完成！'))
            
        except Exception as e:
            raise CommandError(f'缓存策略升级失败: {e}')
    
    def _handle_warmup(self, strategy, filters, force, verbose):
        """处理缓存预热"""
        if verbose:
            self.stdout.write('开始缓存预热...')
        
        try:
            if strategy:
                # 执行特定策略预热
                if filters:
                    import json
                    filters_dict = json.loads(filters)
                else:
                    filters_dict = None
                
                result = enhanced_cache_warmup.warmup_strategy(strategy, filters_dict)
                
                if result['success']:
                    self.stdout.write(
                        self.style.SUCCESS(
                            f'策略预热成功: {strategy}, '
                            f'预热键数: {result["keys_warmed"]}, '
                            f'耗时: {result["duration"]:.2f}秒'
                        )
                    )
                else:
                    self.stdout.write(
                        self.style.ERROR(f'策略预热失败: {result["error"]}')
                    )
            else:
                # 执行全量预热
                result = enhanced_cache_warmup.warmup_all()
                
                if result['success']:
                    self.stdout.write(
                        self.style.SUCCESS(
                            f'全量预热成功, '
                            f'总耗时: {result["total_duration"]:.2f}秒, '
                            f'日志ID: {result["log_id"]}'
                        )
                    )
                    
                    if verbose:
                        for strategy_name, strategy_result in result['strategies'].items():
                            if strategy_result['success']:
                                self.stdout.write(
                                    f'  ✓ {strategy_name}: '
                                    f'{strategy_result["keys_warmed"]} 键, '
                                    f'{strategy_result["duration"]:.2f}秒'
                                )
                            else:
                                self.stdout.write(
                                    self.style.ERROR(
                                        f'  ✗ {strategy_name}: {strategy_result["error"]}'
                                    )
                                )
                else:
                    self.stdout.write(
                        self.style.ERROR(f'全量预热失败: {result["error"]}')
                    )
        
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'缓存预热失败: {e}'))
    
    def _handle_monitor(self, verbose):
        """处理缓存监控"""
        if verbose:
            self.stdout.write('开始缓存监控...')
        
        try:
            stats = enhanced_cache_monitor.get_comprehensive_stats()
            
            if 'error' in stats:
                self.stdout.write(self.style.ERROR(f'监控失败: {stats["error"]}'))
                return
            
            # 显示基础指标
            basic = stats.get('basic', {})
            self.stdout.write(f'命中率: {basic.get("hit_rate", 0):.2f}%')
            self.stdout.write(f'总操作数: {basic.get("total_operations", 0)}')
            self.stdout.write(f'命中次数: {basic.get("hits", 0)}')
            self.stdout.write(f'未命中次数: {basic.get("misses", 0)}')
            
            # 显示性能指标
            performance = stats.get('performance', {})
            self.stdout.write(f'平均响应时间: {performance.get("response_time_avg", 0):.2f}ms')
            self.stdout.write(f'吞吐量: {performance.get("throughput", 0):.2f} ops/s')
            
            # 显示健康指标
            health = stats.get('health', {})
            self.stdout.write(f'健康分数: {health.get("health_score", 0)}')
            self.stdout.write(f'健康状态: {health.get("status", "unknown")}')
            
            # 显示容量指标
            capacity = stats.get('capacity', {})
            self.stdout.write(f'缓存条目数: {capacity.get("cache_entries", 0)}')
            self.stdout.write(f'内存使用率: {capacity.get("memory_usage_percent", 0):.2f}%')
            
            if verbose:
                # 显示详细指标
                self.stdout.write('\n详细指标:')
                self.stdout.write(f'写入次数: {basic.get("sets", 0)}')
                self.stdout.write(f'删除次数: {basic.get("deletes", 0)}')
                self.stdout.write(f'最大响应时间: {performance.get("response_time_max", 0):.2f}ms')
                self.stdout.write(f'最小响应时间: {performance.get("response_time_min", 0):.2f}ms')
                self.stdout.write(f'键空间大小: {capacity.get("key_space_size", 0)}')
                self.stdout.write(f'平均键大小: {capacity.get("avg_key_size", 0)} bytes')
        
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'缓存监控失败: {e}'))
    
    def _handle_alert(self, verbose):
        """处理缓存告警"""
        if verbose:
            self.stdout.write('开始检查缓存告警...')
        
        try:
            alerts = enhanced_cache_alert.check_all_alerts()
            
            if not alerts:
                self.stdout.write(self.style.SUCCESS('无告警'))
            else:
                self.stdout.write(f'发现 {len(alerts)} 个告警:')
                
                for alert in alerts:
                    level_style = self.style.ERROR if alert['level'] == 'critical' else self.style.WARNING
                    self.stdout.write(
                        level_style(
                            f'  {alert["level"].upper()}: {alert["message"]} '
                            f'(当前值: {alert["current_value"]}, 阈值: {alert["threshold"]})'
                        )
                    )
                    
                    if verbose and 'recommendation' in alert:
                        self.stdout.write(f'    建议: {alert["recommendation"]}')
        
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'缓存告警检查失败: {e}'))
    
    def _handle_stats(self, verbose):
        """处理缓存统计"""
        if verbose:
            self.stdout.write('开始生成缓存统计...')
        
        try:
            # 获取今日统计
            today = timezone.now().date()
            today_metrics = CacheMetrics.objects.filter(date=today).first()
            
            if today_metrics:
                self.stdout.write(f'今日统计 (日期: {today}):')
                self.stdout.write(f'  命中率: {today_metrics.hit_rate:.2f}%')
                self.stdout.write(f'  命中次数: {today_metrics.hits}')
                self.stdout.write(f'  未命中次数: {today_metrics.misses}')
                self.stdout.write(f'  总操作数: {today_metrics.total_operations}')
                self.stdout.write(f'  平均响应时间: {today_metrics.avg_response_time:.2f}ms')
                self.stdout.write(f'  内存使用量: {today_metrics.memory_usage} bytes')
            else:
                self.stdout.write('今日无统计数据')
            
            # 获取预热日志
            recent_warmups = CacheWarmupLog.objects.filter(
                started_at__gte=timezone.now().replace(hour=0, minute=0, second=0, microsecond=0)
            ).order_by('-started_at')[:5]
            
            if recent_warmups:
                self.stdout.write(f'\n最近预热记录:')
                for warmup in recent_warmups:
                    status_style = self.style.SUCCESS if warmup.status == 'completed' else self.style.ERROR
                    self.stdout.write(
                        f'  {warmup.strategy} - {warmup.status} '
                        f'({warmup.successful_keys}/{warmup.total_keys} 键, '
                        f'{warmup.duration:.2f}秒)'
                    )
            
            if verbose:
                # 显示历史统计
                self.stdout.write('\n历史统计:')
                historical_metrics = CacheMetrics.objects.filter(
                    date__gte=timezone.now().date() - timezone.timedelta(days=7)
                ).order_by('-date')[:7]
                
                for metrics in historical_metrics:
                    self.stdout.write(
                        f'  {metrics.date}: 命中率 {metrics.hit_rate:.2f}%, '
                        f'操作数 {metrics.total_operations}'
                    )
        
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'缓存统计生成失败: {e}'))
    
    def _handle_health(self, verbose):
        """处理缓存健康检查"""
        if verbose:
            self.stdout.write('开始缓存健康检查...')
        
        try:
            stats = enhanced_cache_monitor.get_comprehensive_stats()
            health = stats.get('health', {})
            
            health_score = health.get('health_score', 0)
            status = health.get('status', 'unknown')
            
            if health_score >= 80:
                self.stdout.write(self.style.SUCCESS(f'缓存健康状态: {status} (分数: {health_score})'))
            elif health_score >= 60:
                self.stdout.write(self.style.WARNING(f'缓存健康状态: {status} (分数: {health_score})'))
            else:
                self.stdout.write(self.style.ERROR(f'缓存健康状态: {status} (分数: {health_score})'))
            
            # 显示健康详情
            connection_health = health.get('connection_health', {})
            if connection_health:
                conn_status = connection_health.get('status', 'unknown')
                if conn_status == 'healthy':
                    self.stdout.write('  ✓ 连接状态: 健康')
                else:
                    self.stdout.write(f'  ✗ 连接状态: {conn_status}')
            
            consistency_health = health.get('consistency_health', {})
            if consistency_health:
                consistency_status = consistency_health.get('status', 'unknown')
                if consistency_status == 'consistent':
                    self.stdout.write('  ✓ 数据一致性: 正常')
                else:
                    self.stdout.write(f'  ✗ 数据一致性: {consistency_status}')
            
            error_rate = health.get('error_rate', 0)
            if error_rate < 1:
                self.stdout.write(f'  ✓ 错误率: {error_rate}% (正常)')
            elif error_rate < 5:
                self.stdout.write(f'  ⚠ 错误率: {error_rate}% (警告)')
            else:
                self.stdout.write(f'  ✗ 错误率: {error_rate}% (异常)')
            
            if verbose:
                # 显示详细健康信息
                self.stdout.write('\n详细健康信息:')
                if connection_health.get('total_time_ms'):
                    self.stdout.write(f'  连接响应时间: {connection_health["total_time_ms"]:.2f}ms')
                
                if consistency_health.get('consistency_score'):
                    self.stdout.write(f'  一致性分数: {consistency_health["consistency_score"]}')
        
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'缓存健康检查失败: {e}'))
