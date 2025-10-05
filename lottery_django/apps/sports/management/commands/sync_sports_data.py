"""
体育数据同步管理命令
"""
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone
from apps.sports.services import DataSyncService, RetryMechanism
from apps.sports.validators import MatchDataValidator, OddsDataValidator, DataQualityChecker
import logging

logger = logging.getLogger('lottery_django.sports')


class Command(BaseCommand):
    help = '同步体育数据（比赛、赔率等）'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--type',
            type=str,
            choices=['football', 'basketball', 'all'],
            default='all',
            help='同步数据类型'
        )
        parser.add_argument(
            '--data',
            type=str,
            choices=['matches', 'odds', 'all'],
            default='all',
            help='同步的数据类型'
        )
        parser.add_argument(
            '--page',
            type=int,
            default=1,
            help='页码'
        )
        parser.add_argument(
            '--per-page',
            type=int,
            default=100,
            help='每页数量'
        )
        parser.add_argument(
            '--validate',
            action='store_true',
            help='启用数据验证'
        )
        parser.add_argument(
            '--retry',
            type=int,
            default=3,
            help='重试次数'
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='试运行模式（不实际保存数据）'
        )
    
    def handle(self, *args, **options):
        """执行命令"""
        start_time = timezone.now()
        self.stdout.write(f'开始同步体育数据: {start_time}')
        
        # 获取参数
        sport_type = options['type']
        data_type = options['data']
        page = options['page']
        per_page = options['per_page']
        validate = options['validate']
        retry_count = options['retry']
        dry_run = options['dry_run']
        
        if dry_run:
            self.stdout.write(self.style.WARNING('试运行模式：不会实际保存数据'))
        
        # 创建同步服务
        sync_service = DataSyncService()
        retry_mechanism = RetryMechanism(max_retries=retry_count)
        
        # 设置参数
        params = {
            'page': page,
            'per_page': per_page
        }
        
        try:
            # 根据类型执行同步
            if sport_type == 'all':
                self._sync_all_sports(sync_service, retry_mechanism, data_type, params, validate, dry_run)
            elif sport_type == 'football':
                self._sync_football(sync_service, retry_mechanism, data_type, params, validate, dry_run)
            elif sport_type == 'basketball':
                self._sync_basketball(sync_service, retry_mechanism, data_type, params, validate, dry_run)
            
            # 显示统计信息
            self._show_sync_stats(sync_service)
            
            end_time = timezone.now()
            duration = end_time - start_time
            self.stdout.write(
                self.style.SUCCESS(f'数据同步完成，耗时: {duration.total_seconds():.2f}秒')
            )
            
        except Exception as e:
            logger.error(f'数据同步失败: {e}')
            raise CommandError(f'数据同步失败: {e}')
    
    def _sync_all_sports(self, sync_service, retry_mechanism, data_type, params, validate, dry_run):
        """同步所有运动类型的数据"""
        self.stdout.write('开始同步所有运动类型数据...')
        
        # 同步足球数据
        self._sync_football(sync_service, retry_mechanism, data_type, params, validate, dry_run)
        
        # 同步篮球数据
        self._sync_basketball(sync_service, retry_mechanism, data_type, params, validate, dry_run)
    
    def _sync_football(self, sync_service, retry_mechanism, data_type, params, validate, dry_run):
        """同步足球数据"""
        self.stdout.write('开始同步足球数据...')
        
        if data_type in ['matches', 'all']:
            self._sync_football_matches(sync_service, retry_mechanism, params, validate, dry_run)
        
        if data_type in ['odds', 'all']:
            self._sync_football_odds(sync_service, retry_mechanism, params, validate, dry_run)
    
    def _sync_basketball(self, sync_service, retry_mechanism, data_type, params, validate, dry_run):
        """同步篮球数据"""
        self.stdout.write('开始同步篮球数据...')
        
        if data_type in ['matches', 'all']:
            self._sync_basketball_matches(sync_service, retry_mechanism, params, validate, dry_run)
        
        if data_type in ['odds', 'all']:
            self._sync_basketball_odds(sync_service, retry_mechanism, params, validate, dry_run)
    
    def _sync_football_matches(self, sync_service, retry_mechanism, params, validate, dry_run):
        """同步足球比赛数据"""
        self.stdout.write('同步足球比赛数据...')
        
        def sync_matches():
            return sync_service.sync_football_matches(params)
        
        try:
            result = retry_mechanism.execute_with_retry(sync_matches)
            
            if result['success']:
                self.stdout.write(
                    self.style.SUCCESS(f'足球比赛同步成功: {result["message"]}')
                )
            else:
                self.stdout.write(
                    self.style.ERROR(f'足球比赛同步失败: {result["message"]}')
                )
                
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'足球比赛同步异常: {e}')
            )
    
    def _sync_football_odds(self, sync_service, retry_mechanism, params, validate, dry_run):
        """同步足球赔率数据"""
        self.stdout.write('同步足球赔率数据...')
        
        def sync_odds():
            return sync_service.sync_football_odds(params)
        
        try:
            result = retry_mechanism.execute_with_retry(sync_odds)
            
            if result['success']:
                self.stdout.write(
                    self.style.SUCCESS(f'足球赔率同步成功: {result["message"]}')
                )
            else:
                self.stdout.write(
                    self.style.ERROR(f'足球赔率同步失败: {result["message"]}')
                )
                
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'足球赔率同步异常: {e}')
            )
    
    def _sync_basketball_matches(self, sync_service, retry_mechanism, params, validate, dry_run):
        """同步篮球比赛数据"""
        self.stdout.write('同步篮球比赛数据...')
        
        def sync_matches():
            return sync_service.sync_basketball_matches(params)
        
        try:
            result = retry_mechanism.execute_with_retry(sync_matches)
            
            if result['success']:
                self.stdout.write(
                    self.style.SUCCESS(f'篮球比赛同步成功: {result["message"]}')
                )
            else:
                self.stdout.write(
                    self.style.ERROR(f'篮球比赛同步失败: {result["message"]}')
                )
                
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'篮球比赛同步异常: {e}')
            )
    
    def _sync_basketball_odds(self, sync_service, retry_mechanism, params, validate, dry_run):
        """同步篮球赔率数据"""
        self.stdout.write('同步篮球赔率数据...')
        
        def sync_odds():
            return sync_service.sync_basketball_odds(params)
        
        try:
            result = retry_mechanism.execute_with_retry(sync_odds)
            
            if result['success']:
                self.stdout.write(
                    self.style.SUCCESS(f'篮球赔率同步成功: {result["message"]}')
                )
            else:
                self.stdout.write(
                    self.style.ERROR(f'篮球赔率同步失败: {result["message"]}')
                )
                
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'篮球赔率同步异常: {e}')
            )
    
    def _show_sync_stats(self, sync_service):
        """显示同步统计信息"""
        stats = sync_service.get_sync_stats()
        
        self.stdout.write('\n=== 同步统计信息 ===')
        self.stdout.write(f'联赛创建: {stats["leagues_created"]}')
        self.stdout.write(f'联赛更新: {stats["leagues_updated"]}')
        self.stdout.write(f'球队创建: {stats["teams_created"]}')
        self.stdout.write(f'球队更新: {stats["teams_updated"]}')
        self.stdout.write(f'比赛创建: {stats["matches_created"]}')
        self.stdout.write(f'比赛更新: {stats["matches_updated"]}')
        self.stdout.write(f'赔率创建: {stats["odds_created"]}')
        self.stdout.write(f'赔率更新: {stats["odds_updated"]}')
        
        if stats['errors']:
            self.stdout.write('\n=== 错误信息 ===')
            for error in stats['errors']:
                self.stdout.write(self.style.ERROR(f'错误: {error}'))
        
        self.stdout.write('==================')
