from celery import shared_task
from django.utils import timezone
from datetime import timedelta
import logging

from .services import SportteryScraper, MockScraper, Lottery500Scraper, FootballLotteryScraper
from .models import ScrapingLog, LotteryMatch, OddsRecord, LotteryResult, FootballLotteryMatch, FootballOddsRecord, FootballLotteryResult, Rx9Selection

logger = logging.getLogger('lottery_django.scraper')


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def scrape_odds_data_task(self, scraper_type='real'):
    """
    爬取赔率数据任务
    
    Args:
        scraper_type: 爬虫类型 ('real' 或 'mock')
    """
    try:
        logger.info(f"开始执行赔率数据爬取任务: {scraper_type}")
        
        # 选择爬虫类型
        if scraper_type == 'mock':
            scraper = MockScraper()
        else:
            scraper = SportteryScraper()
        
        # 执行爬取
        result = scraper.scrape_odds_data()
        
        if result['success']:
            logger.info(f"赔率数据爬取任务完成: 发现{result['matches_found']}场比赛, 创建{result['odds_created']}条记录")
            return {
                'success': True,
                'message': '爬取任务完成',
                'matches_found': result['matches_found'],
                'odds_created': result['odds_created'],
                'log_id': result['log_id']
            }
        else:
            logger.error(f"赔率数据爬取任务失败: {result.get('error', '未知错误')}")
            raise Exception(result.get('error', '爬取失败'))
            
    except Exception as e:
        logger.error(f"赔率数据爬取任务异常: {e}")
        
        # 重试机制
        if self.request.retries < self.max_retries:
            logger.info(f"任务重试 {self.request.retries + 1}/{self.max_retries}")
            raise self.retry(countdown=60 * (self.request.retries + 1))
        else:
            logger.error(f"任务重试次数已达上限，任务失败")
            return {
                'success': False,
                'message': f'爬取任务失败: {str(e)}',
                'error': str(e)
            }


@shared_task(bind=True, max_retries=2, default_retry_delay=30)
def analyze_odds_trends_task(self, match_id=None):
    """
    分析赔率趋势任务
    
    Args:
        match_id: 指定比赛ID，如果为None则分析所有比赛
    """
    try:
        logger.info(f"开始执行赔率趋势分析任务: {match_id or '所有比赛'}")
        
        scraper = SportteryScraper()
        scraper.analyze_odds_trends(match_id)
        
        logger.info("赔率趋势分析任务完成")
        return {
            'success': True,
            'message': '赔率趋势分析完成',
            'match_id': match_id
        }
        
    except Exception as e:
        logger.error(f"赔率趋势分析任务异常: {e}")
        
        # 重试机制
        if self.request.retries < self.max_retries:
            logger.info(f"任务重试 {self.request.retries + 1}/{self.max_retries}")
            raise self.retry(countdown=30 * (self.request.retries + 1))
        else:
            logger.error(f"任务重试次数已达上限，任务失败")
            return {
                'success': False,
                'message': f'赔率趋势分析失败: {str(e)}',
                'error': str(e)
            }


@shared_task(bind=True, max_retries=2, default_retry_delay=30)
def cleanup_old_data_task(self, days_to_keep=30):
    """
    清理旧数据任务
    
    Args:
        days_to_keep: 保留天数
    """
    try:
        logger.info(f"开始执行数据清理任务: 保留{days_to_keep}天数据")
        
        cutoff_date = timezone.now() - timedelta(days=days_to_keep)
        
        # 清理旧的赔率记录
        old_odds = OddsRecord.objects.filter(recorded_at__lt=cutoff_date)
        odds_count = old_odds.count()
        old_odds.delete()
        
        # 清理旧的爬取日志
        old_logs = ScrapingLog.objects.filter(started_at__lt=cutoff_date)
        logs_count = old_logs.count()
        old_logs.delete()
        
        # 清理已结束且无赔率记录的比赛
        finished_matches = LotteryMatch.objects.filter(
            status='finished',
            match_time__lt=cutoff_date,
            odds_records__isnull=True
        )
        matches_count = finished_matches.count()
        finished_matches.delete()
        
        logger.info(f"数据清理任务完成: 删除{odds_count}条赔率记录, {logs_count}条日志, {matches_count}场比赛")
        
        return {
            'success': True,
            'message': '数据清理完成',
            'odds_deleted': odds_count,
            'logs_deleted': logs_count,
            'matches_deleted': matches_count
        }
        
    except Exception as e:
        logger.error(f"数据清理任务异常: {e}")
        
        # 重试机制
        if self.request.retries < self.max_retries:
            logger.info(f"任务重试 {self.request.retries + 1}/{self.max_retries}")
            raise self.retry(countdown=30 * (self.request.retries + 1))
        else:
            logger.error(f"任务重试次数已达上限，任务失败")
            return {
                'success': False,
                'message': f'数据清理失败: {str(e)}',
                'error': str(e)
            }


@shared_task(bind=True, max_retries=2, default_retry_delay=30)
def update_match_status_task(self):
    """
    更新比赛状态任务
    """
    try:
        logger.info("开始执行比赛状态更新任务")
        
        now = timezone.now()
        updated_count = 0
        
        # 更新即将开始的比赛为进行中
        upcoming_to_live = LotteryMatch.objects.filter(
            status='upcoming',
            match_time__lte=now
        )
        count = upcoming_to_live.update(status='live')
        updated_count += count
        logger.info(f"更新{count}场比赛状态为进行中")
        
        # 更新进行中的比赛为已结束（假设比赛持续90分钟）
        live_to_finished = LotteryMatch.objects.filter(
            status='live',
            match_time__lte=now - timedelta(minutes=90)
        )
        count = live_to_finished.update(status='finished')
        updated_count += count
        logger.info(f"更新{count}场比赛状态为已结束")
        
        logger.info(f"比赛状态更新任务完成: 共更新{updated_count}场比赛")
        
        return {
            'success': True,
            'message': '比赛状态更新完成',
            'updated_count': updated_count
        }
        
    except Exception as e:
        logger.error(f"比赛状态更新任务异常: {e}")
        
        # 重试机制
        if self.request.retries < self.max_retries:
            logger.info(f"任务重试 {self.request.retries + 1}/{self.max_retries}")
            raise self.retry(countdown=30 * (self.request.retries + 1))
        else:
            logger.error(f"任务重试次数已达上限，任务失败")
            return {
                'success': False,
                'message': f'比赛状态更新失败: {str(e)}',
                'error': str(e)
            }


@shared_task(bind=True, max_retries=1, default_retry_delay=60)
def daily_scraping_task(self):
    """
    每日定时爬取任务
    """
    try:
        logger.info("开始执行每日定时爬取任务")
        
        # 执行真实爬取
        result = scrape_odds_data_task.delay('real')
        
        # 等待任务完成
        task_result = result.get(timeout=300)  # 5分钟超时
        
        if task_result['success']:
            logger.info("每日定时爬取任务完成")
            
            # 执行赔率分析
            analyze_odds_trends_task.delay()
            
            # 更新比赛状态
            update_match_status_task.delay()
            
            return {
                'success': True,
                'message': '每日定时爬取任务完成',
                'scraping_result': task_result
            }
        else:
            logger.error(f"每日定时爬取任务失败: {task_result.get('message', '未知错误')}")
            return {
                'success': False,
                'message': f'每日定时爬取任务失败: {task_result.get("message", "未知错误")}',
                'error': task_result.get('error')
            }
            
    except Exception as e:
        logger.error(f"每日定时爬取任务异常: {e}")
        
        # 重试机制
        if self.request.retries < self.max_retries:
            logger.info(f"任务重试 {self.request.retries + 1}/{self.max_retries}")
            raise self.retry(countdown=60 * (self.request.retries + 1))
        else:
            logger.error(f"任务重试次数已达上限，任务失败")
            return {
                'success': False,
                'message': f'每日定时爬取任务失败: {str(e)}',
                'error': str(e)
            }


@shared_task(bind=True, max_retries=1, default_retry_delay=60)
def weekly_cleanup_task(self):
    """
    每周数据清理任务
    """
    try:
        logger.info("开始执行每周数据清理任务")
        
        # 清理30天前的数据
        result = cleanup_old_data_task.delay(30)
        
        # 等待任务完成
        task_result = result.get(timeout=300)  # 5分钟超时
        
        if task_result['success']:
            logger.info("每周数据清理任务完成")
            return {
                'success': True,
                'message': '每周数据清理任务完成',
                'cleanup_result': task_result
            }
        else:
            logger.error(f"每周数据清理任务失败: {task_result.get('message', '未知错误')}")
            return {
                'success': False,
                'message': f'每周数据清理任务失败: {task_result.get("message", "未知错误")}',
                'error': task_result.get('error')
            }
            
    except Exception as e:
        logger.error(f"每周数据清理任务异常: {e}")
        
        # 重试机制
        if self.request.retries < self.max_retries:
            logger.info(f"任务重试 {self.request.retries + 1}/{self.max_retries}")
            raise self.retry(countdown=60 * (self.request.retries + 1))
        else:
            logger.error(f"任务重试次数已达上限，任务失败")
            return {
                'success': False,
                'message': f'每周数据清理任务失败: {str(e)}',
                'error': str(e)
            }


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def scrape_lottery_data_task(self, lottery_type='ssq', limit=50):
    """
    爬取彩票数据任务
    
    Args:
        lottery_type: 彩票类型 ('ssq', 'dlt', 'fc3d', 'pl3', 'pl5', 'qxc')
        limit: 爬取数量限制
    """
    try:
        logger.info(f"开始执行彩票数据爬取任务: {lottery_type}, 数量: {limit}")
        
        # 创建500.com爬虫实例
        scraper = Lottery500Scraper()
        
        # 执行爬取
        result = scraper.scrape_single_lottery(lottery_type, limit)
        
        if result['success']:
            data = result['data']
            logger.info(f"彩票数据爬取任务完成: {data['lottery_name']}, 找到{data['total_found']}条, 保存{data['saved_count']}条")
            return {
                'success': True,
                'message': f'彩票数据爬取任务完成: {data["lottery_name"]}',
                'lottery_type': lottery_type,
                'total_found': data['total_found'],
                'saved_count': data['saved_count'],
                'error_count': data['error_count']
            }
        else:
            logger.error(f"彩票数据爬取任务失败: {result.get('error', '未知错误')}")
            raise Exception(result.get('error', '爬取失败'))
            
    except Exception as e:
        logger.error(f"彩票数据爬取任务异常: {e}")
        
        # 重试机制
        if self.request.retries < self.max_retries:
            logger.info(f"任务重试 {self.request.retries + 1}/{self.max_retries}")
            raise self.retry(countdown=60 * (self.request.retries + 1))
        else:
            logger.error(f"任务重试次数已达上限，任务失败")
            return {
                'success': False,
                'message': f'彩票数据爬取任务失败: {str(e)}',
                'error': str(e)
            }


@shared_task(bind=True, max_retries=2, default_retry_delay=30)
def scrape_all_lottery_data_task(self, limit=50):
    """
    爬取所有彩票类型数据任务
    
    Args:
        limit: 每种彩票类型的爬取数量限制
    """
    try:
        logger.info(f"开始执行所有彩票数据爬取任务, 每种类型数量: {limit}")
        
        # 创建500.com爬虫实例
        scraper = Lottery500Scraper()
        
        # 执行爬取
        result = scraper.scrape_all_lottery_data(limit)
        
        if result['success']:
            data = result['data']
            logger.info(f"所有彩票数据爬取任务完成: 总共保存{data['total_saved']}条记录")
            return {
                'success': True,
                'message': '所有彩票数据爬取任务完成',
                'total_saved': data['total_saved'],
                'total_errors': data['total_errors'],
                'results': data['results']
            }
        else:
            logger.error(f"所有彩票数据爬取任务失败: {result.get('error', '未知错误')}")
            raise Exception(result.get('error', '爬取失败'))
            
    except Exception as e:
        logger.error(f"所有彩票数据爬取任务异常: {e}")
        
        # 重试机制
        if self.request.retries < self.max_retries:
            logger.info(f"任务重试 {self.request.retries + 1}/{self.max_retries}")
            raise self.retry(countdown=30 * (self.request.retries + 1))
        else:
            logger.error(f"任务重试次数已达上限，任务失败")
            return {
                'success': False,
                'message': f'所有彩票数据爬取任务失败: {str(e)}',
                'error': str(e)
            }


@shared_task(bind=True, max_retries=2, default_retry_delay=30)
def cleanup_old_lottery_data_task(self, days_to_keep=90):
    """
    清理旧彩票数据任务
    
    Args:
        days_to_keep: 保留天数
    """
    try:
        logger.info(f"开始执行彩票数据清理任务: 保留{days_to_keep}天数据")
        
        cutoff_date = timezone.now() - timedelta(days=days_to_keep)
        
        # 清理旧的彩票开奖结果
        old_results = LotteryResult.objects.filter(created_at__lt=cutoff_date)
        results_count = old_results.count()
        old_results.delete()
        
        # 清理旧的爬取日志
        old_logs = ScrapingLog.objects.filter(
            target_type__startswith='500.com',
            started_at__lt=cutoff_date
        )
        logs_count = old_logs.count()
        old_logs.delete()
        
        logger.info(f"彩票数据清理任务完成: 删除{results_count}条开奖结果, {logs_count}条日志")
        
        return {
            'success': True,
            'message': '彩票数据清理完成',
            'results_deleted': results_count,
            'logs_deleted': logs_count
        }
        
    except Exception as e:
        logger.error(f"彩票数据清理任务异常: {e}")
        
        # 重试机制
        if self.request.retries < self.max_retries:
            logger.info(f"任务重试 {self.request.retries + 1}/{self.max_retries}")
            raise self.retry(countdown=30 * (self.request.retries + 1))
        else:
            logger.error(f"任务重试次数已达上限，任务失败")
            return {
                'success': False,
                'message': f'彩票数据清理失败: {str(e)}',
                'error': str(e)
            }


@shared_task(bind=True, max_retries=1, default_retry_delay=60)
def daily_lottery_scraping_task(self):
    """
    每日定时彩票数据爬取任务
    """
    try:
        logger.info("开始执行每日定时彩票数据爬取任务")
        
        # 执行双色球爬取
        ssq_result = scrape_lottery_data_task.delay('ssq', 10)
        
        # 等待任务完成
        ssq_task_result = ssq_result.get(timeout=300)  # 5分钟超时
        
        if ssq_task_result['success']:
            logger.info("每日定时彩票数据爬取任务完成")
            
            return {
                'success': True,
                'message': '每日定时彩票数据爬取任务完成',
                'ssq_result': ssq_task_result
            }
        else:
            logger.error(f"每日定时彩票数据爬取任务失败: {ssq_task_result.get('message', '未知错误')}")
            return {
                'success': False,
                'message': f'每日定时彩票数据爬取任务失败: {ssq_task_result.get("message", "未知错误")}',
                'error': ssq_task_result.get('error')
            }
            
    except Exception as e:
        logger.error(f"每日定时彩票数据爬取任务异常: {e}")
        
        # 重试机制
        if self.request.retries < self.max_retries:
            logger.info(f"任务重试 {self.request.retries + 1}/{self.max_retries}")
            raise self.retry(countdown=60 * (self.request.retries + 1))
        else:
            logger.error(f"任务重试次数已达上限，任务失败")
            return {
                'success': False,
                'message': f'每日定时彩票数据爬取任务失败: {str(e)}',
                'error': str(e)
            }


@shared_task(bind=True, max_retries=2, default_retry_delay=30)
def cleanup_ssq_data_for_trend_chart_task(self, keep_count=30):
    """
    清理双色球数据任务，保留最新数据用于走势图显示
    
    Args:
        keep_count: 保留的数据条数，默认30条
    """
    try:
        logger.info(f"开始执行双色球数据清理任务: 保留最新 {keep_count} 条")
        
        # 创建500.com爬虫实例
        scraper = Lottery500Scraper()
        
        # 执行数据清理
        result = scraper.cleanup_ssq_data_for_trend_chart(keep_count)
        
        if result['success']:
            logger.info(f"双色球数据清理任务完成: {result['message']}")
            return {
                'success': True,
                'message': result['message'],
                'total_count': result['total_count'],
                'deleted_count': result['deleted_count'],
                'kept_count': result['kept_count'],
                'deleted_periods': result.get('deleted_periods', [])
            }
        else:
            logger.error(f"双色球数据清理任务失败: {result.get('message', '未知错误')}")
            raise Exception(result.get('message', '清理失败'))
            
    except Exception as e:
        logger.error(f"双色球数据清理任务异常: {e}")
        
        # 重试机制
        if self.request.retries < self.max_retries:
            logger.info(f"任务重试 {self.request.retries + 1}/{self.max_retries}")
            raise self.retry(countdown=30 * (self.request.retries + 1))
        else:
            logger.error(f"任务重试次数已达上限，任务失败")
            return {
                'success': False,
                'message': f'双色球数据清理任务失败: {str(e)}',
                'error': str(e)
            }


@shared_task(bind=True, max_retries=2, default_retry_delay=30)
def scrape_and_cleanup_ssq_task(self, limit=50, keep_count=30):
    """
    爬取双色球数据并清理旧数据任务
    
    Args:
        limit: 爬取数量限制
        keep_count: 保留的数据条数，默认30条
    """
    try:
        logger.info(f"开始执行双色球爬取和清理任务: 爬取 {limit} 条，保留 {keep_count} 条")
        
        # 创建500.com爬虫实例
        scraper = Lottery500Scraper()
        
        # 1. 执行爬取
        scrape_result = scraper.scrape_single_lottery('ssq', limit)
        
        if not scrape_result['success']:
            logger.error(f"双色球爬取失败: {scrape_result.get('message', '未知错误')}")
            raise Exception(f"爬取失败: {scrape_result.get('message', '未知错误')}")
        
        # 2. 执行数据清理
        cleanup_result = scraper.cleanup_ssq_data_for_trend_chart(keep_count)
        
        if not cleanup_result['success']:
            logger.error(f"双色球数据清理失败: {cleanup_result.get('message', '未知错误')}")
            raise Exception(f"清理失败: {cleanup_result.get('message', '未知错误')}")
        
        # 3. 返回综合结果
        scrape_data = scrape_result['data']
        logger.info(f"双色球爬取和清理任务完成: 爬取 {scrape_data['saved_count']} 条，清理后保留 {cleanup_result['kept_count']} 条")
        
        return {
            'success': True,
            'message': f'双色球爬取和清理任务完成: 爬取 {scrape_data["saved_count"]} 条，清理后保留 {cleanup_result["kept_count"]} 条',
            'scrape_result': {
                'total_found': scrape_data['total_found'],
                'saved_count': scrape_data['saved_count'],
                'error_count': scrape_data['error_count']
            },
            'cleanup_result': {
                'total_count': cleanup_result['total_count'],
                'deleted_count': cleanup_result['deleted_count'],
                'kept_count': cleanup_result['kept_count'],
                'deleted_periods': cleanup_result.get('deleted_periods', [])
            }
        }
        
    except Exception as e:
        logger.error(f"双色球爬取和清理任务异常: {e}")
        
        # 重试机制
        if self.request.retries < self.max_retries:
            logger.info(f"任务重试 {self.request.retries + 1}/{self.max_retries}")
            raise self.retry(countdown=30 * (self.request.retries + 1))
        else:
            logger.error(f"任务重试次数已达上限，任务失败")
            return {
                'success': False,
                'message': f'双色球爬取和清理任务失败: {str(e)}',
                'error': str(e)
            }


@shared_task(bind=True, max_retries=2, default_retry_delay=30)
def scrape_qlc_data_task(self, limit=50):
    """爬取七乐彩数据任务"""
    try:
        logger.info(f"开始爬取七乐彩数据，限制: {limit}条")
        
        scraper = Lottery500Scraper()
        result = scraper.scrape_single_lottery('qlc', limit)
        
        if result.get('success'):
            logger.info(f"七乐彩数据爬取成功: {result.get('message', '')}")
            return {
                'success': True,
                'message': f"七乐彩数据爬取成功: {result.get('message', '')}",
                'data_count': result.get('data_count', 0),
                'saved_count': result.get('saved_count', 0)
            }
        else:
            logger.error(f"七乐彩数据爬取失败: {result.get('message', '未知错误')}")
            return {
                'success': False,
                'message': f"七乐彩数据爬取失败: {result.get('message', '未知错误')}",
                'error': result.get('error')
            }
            
    except Exception as e:
        logger.error(f"七乐彩数据爬取任务异常: {str(e)}")
        return {
            'success': False,
            'message': f'七乐彩数据爬取任务异常: {str(e)}',
            'error': str(e)
        }


@shared_task(bind=True, max_retries=2, default_retry_delay=30)
def cleanup_qlc_data_for_trend_chart_task(self, keep_count=30):
    """清理七乐彩旧数据任务（保留最新30条用于走势图）"""
    try:
        logger.info(f"开始清理七乐彩旧数据，保留最新{keep_count}条")
        
        scraper = Lottery500Scraper()
        result = scraper.cleanup_qlc_data_for_trend_chart(keep_count)
        
        if result.get('success'):
            logger.info(f"七乐彩数据清理成功: {result.get('message', '')}")
            return {
                'success': True,
                'message': f"七乐彩数据清理成功: {result.get('message', '')}",
                'deleted_count': result.get('deleted_count', 0),
                'kept_count': result.get('kept_count', 0)
            }
        else:
            logger.error(f"七乐彩数据清理失败: {result.get('message', '未知错误')}")
            return {
                'success': False,
                'message': f"七乐彩数据清理失败: {result.get('message', '未知错误')}",
                'error': result.get('error')
            }
            
    except Exception as e:
        logger.error(f"七乐彩数据清理任务异常: {str(e)}")
        return {
            'success': False,
            'message': f'七乐彩数据清理任务异常: {str(e)}',
            'error': str(e)
        }


@shared_task(bind=True, max_retries=2, default_retry_delay=30)
def scrape_and_cleanup_qlc_task(self, limit=50, keep_count=30):
    """爬取七乐彩数据并清理旧数据任务"""
    try:
        logger.info(f"开始爬取七乐彩数据并清理，限制: {limit}条，保留: {keep_count}条")
        
        scraper = Lottery500Scraper()
        
        # 先爬取数据
        scrape_result = scraper.scrape_single_lottery('qlc', limit)
        
        if not scrape_result.get('success'):
            return {
                'success': False,
                'message': f"七乐彩数据爬取失败: {scrape_result.get('message', '未知错误')}",
                'error': scrape_result.get('error')
            }
        
        # 再清理旧数据
        cleanup_result = scraper.cleanup_qlc_data_for_trend_chart(keep_count)
        
        if cleanup_result.get('success'):
            logger.info("七乐彩数据爬取和清理任务完成")
            return {
                'success': True,
                'message': '七乐彩数据爬取和清理任务完成',
                'scrape_result': scrape_result,
                'cleanup_result': cleanup_result
            }
        else:
            logger.warning(f"七乐彩数据清理失败，但爬取成功: {cleanup_result.get('message', '')}")
            return {
                'success': True,
                'message': f"七乐彩数据爬取成功，但清理失败: {cleanup_result.get('message', '')}",
                'scrape_result': scrape_result,
                'cleanup_result': cleanup_result
            }
            
    except Exception as e:
        logger.error(f"七乐彩数据爬取和清理任务异常: {str(e)}")
        return {
            'success': False,
            'message': f'七乐彩数据爬取和清理任务异常: {str(e)}',
            'error': str(e)
        }


@shared_task(bind=True, max_retries=2, default_retry_delay=30)
def scrape_kl8_data_task(self, limit=50):
    """爬取快乐8数据任务"""
    try:
        logger.info(f"开始爬取快乐8数据，限制: {limit}条")
        
        scraper = Lottery500Scraper()
        result = scraper.scrape_single_lottery('kl8', limit)
        
        if result.get('success'):
            logger.info(f"快乐8数据爬取成功: {result.get('message', '')}")
            return {
                'success': True,
                'message': f"快乐8数据爬取成功: {result.get('message', '')}",
                'data_count': result.get('data_count', 0),
                'saved_count': result.get('saved_count', 0)
            }
        else:
            logger.error(f"快乐8数据爬取失败: {result.get('message', '未知错误')}")
            return {
                'success': False,
                'message': f"快乐8数据爬取失败: {result.get('message', '未知错误')}",
                'error': result.get('error')
            }
            
    except Exception as e:
        logger.error(f"快乐8数据爬取任务异常: {str(e)}")
        return {
            'success': False,
            'message': f'快乐8数据爬取任务异常: {str(e)}',
            'error': str(e)
        }


@shared_task(bind=True, max_retries=2, default_retry_delay=30)
def cleanup_kl8_data_for_trend_chart_task(self, keep_count=30):
    """清理快乐8旧数据任务（保留最新30条用于走势图）"""
    try:
        logger.info(f"开始清理快乐8旧数据，保留最新{keep_count}条")
        
        scraper = Lottery500Scraper()
        result = scraper.cleanup_kl8_data_for_trend_chart(keep_count)
        
        if result.get('success'):
            logger.info(f"快乐8数据清理成功: {result.get('message', '')}")
            return {
                'success': True,
                'message': f"快乐8数据清理成功: {result.get('message', '')}",
                'deleted_count': result.get('deleted_count', 0),
                'kept_count': result.get('kept_count', 0)
            }
        else:
            logger.error(f"快乐8数据清理失败: {result.get('message', '未知错误')}")
            return {
                'success': False,
                'message': f"快乐8数据清理失败: {result.get('message', '未知错误')}",
                'error': result.get('error')
            }
            
    except Exception as e:
        logger.error(f"快乐8数据清理任务异常: {str(e)}")
        return {
            'success': False,
            'message': f'快乐8数据清理任务异常: {str(e)}',
            'error': str(e)
        }


@shared_task(bind=True, max_retries=2, default_retry_delay=30)
def scrape_and_cleanup_kl8_task(self, limit=50, keep_count=30):
    """爬取快乐8数据并清理旧数据任务"""
    try:
        logger.info(f"开始爬取快乐8数据并清理，限制: {limit}条，保留: {keep_count}条")
        
        scraper = Lottery500Scraper()
        
        # 先爬取数据
        scrape_result = scraper.scrape_single_lottery('kl8', limit)
        
        if not scrape_result.get('success'):
            return {
                'success': False,
                'message': f"快乐8数据爬取失败: {scrape_result.get('message', '未知错误')}",
                'error': scrape_result.get('error')
            }
        
        # 再清理旧数据
        cleanup_result = scraper.cleanup_kl8_data_for_trend_chart(keep_count)
        
        if cleanup_result.get('success'):
            logger.info("快乐8数据爬取和清理任务完成")
            return {
                'success': True,
                'message': '快乐8数据爬取和清理任务完成',
                'scrape_result': scrape_result,
                'cleanup_result': cleanup_result
            }
        else:
            logger.warning(f"快乐8数据清理失败，但爬取成功: {cleanup_result.get('message', '')}")
            return {
                'success': True,
                'message': f"快乐8数据爬取成功，但清理失败: {cleanup_result.get('message', '')}",
                'scrape_result': scrape_result,
                'cleanup_result': cleanup_result
            }
            
    except Exception as e:
        logger.error(f"快乐8数据爬取和清理任务异常: {str(e)}")
        return {
            'success': False,
            'message': f'快乐8数据爬取和清理任务异常: {str(e)}',
            'error': str(e)
        }


@shared_task(bind=True, max_retries=2, default_retry_delay=30)
def scrape_fc3d_data_task(self, limit=50):
    """爬取福彩3D数据的Celery任务"""
    try:
        logger.info(f"开始执行福彩3D数据爬取任务，限制: {limit}")
        
        scraper = Lottery500Scraper()
        result = scraper.scrape_single_lottery('fc3d', limit)
        
        if result.get('success'):
            logger.info("福彩3D数据爬取任务完成")
            return {
                'success': True,
                'message': '福彩3D数据爬取任务完成',
                'data': result.get('data', {})
            }
        else:
            logger.error(f"福彩3D数据爬取任务失败: {result.get('message', '')}")
            return {
                'success': False,
                'message': f"福彩3D数据爬取任务失败: {result.get('message', '')}",
                'error': result.get('error')
            }
            
    except Exception as e:
        logger.error(f"福彩3D数据爬取任务异常: {str(e)}")
        return {
            'success': False,
            'message': f'福彩3D数据爬取任务异常: {str(e)}',
            'error': str(e)
        }


@shared_task(bind=True, max_retries=2, default_retry_delay=30)
def cleanup_fc3d_data_for_trend_chart_task(self, keep_count=30):
    """清理福彩3D数据，只保留最新30条用于趋势图"""
    try:
        logger.info(f"开始执行福彩3D数据清理任务，保留数量: {keep_count}")
        
        scraper = Lottery500Scraper()
        result = scraper._cleanup_old_lottery_data('fc3d', keep_count)
        
        if result.get('success'):
            logger.info("福彩3D数据清理任务完成")
            return {
                'success': True,
                'message': '福彩3D数据清理任务完成',
                'data': result.get('data', {})
            }
        else:
            logger.error(f"福彩3D数据清理任务失败: {result.get('message', '')}")
            return {
                'success': False,
                'message': f"福彩3D数据清理任务失败: {result.get('message', '')}",
                'error': result.get('error')
            }
            
    except Exception as e:
        logger.error(f"福彩3D数据清理任务异常: {str(e)}")
        return {
            'success': False,
            'message': f'福彩3D数据清理任务异常: {str(e)}',
            'error': str(e)
        }


@shared_task(bind=True, max_retries=2, default_retry_delay=30)
def scrape_and_cleanup_fc3d_task(self, limit=50, keep_count=30):
    """爬取福彩3D数据并清理旧数据的Celery任务"""
    try:
        logger.info(f"开始执行福彩3D数据爬取和清理任务，爬取限制: {limit}，保留数量: {keep_count}")
        
        scraper = Lottery500Scraper()
        
        # 先爬取数据
        scrape_result = scraper.scrape_single_lottery('fc3d', limit)
        
        if not scrape_result.get('success'):
            return {
                'success': False,
                'message': f"福彩3D数据爬取失败: {scrape_result.get('message', '未知错误')}",
                'error': scrape_result.get('error')
            }
        
        # 再清理旧数据
        cleanup_result = scraper._cleanup_old_lottery_data('fc3d', keep_count)
        
        if cleanup_result.get('success'):
            logger.info("福彩3D数据爬取和清理任务完成")
            return {
                'success': True,
                'message': '福彩3D数据爬取和清理任务完成',
                'scrape_result': scrape_result,
                'cleanup_result': cleanup_result
            }
        else:
            logger.warning(f"福彩3D数据清理失败，但爬取成功: {cleanup_result.get('message', '')}")
            return {
                'success': True,
                'message': f"福彩3D数据爬取成功，但清理失败: {cleanup_result.get('message', '')}",
                'scrape_result': scrape_result,
                'cleanup_result': cleanup_result
            }
            
    except Exception as e:
        logger.error(f"福彩3D数据爬取和清理任务异常: {str(e)}")
        return {
            'success': False,
            'message': f'福彩3D数据爬取和清理任务异常: {str(e)}',
            'error': str(e)
        }


@shared_task(bind=True, max_retries=2, default_retry_delay=30)
def scrape_dlt_data_task(self, limit=50):
    """爬取大乐透数据的Celery任务"""
    try:
        logger.info(f"开始执行大乐透数据爬取任务，限制: {limit}")
        
        scraper = Lottery500Scraper()
        result = scraper.scrape_single_lottery('dlt', limit)
        
        if result.get('success'):
            logger.info("大乐透数据爬取任务完成")
            return {
                'success': True,
                'message': '大乐透数据爬取任务完成',
                'data': result.get('data', {})
            }
        else:
            logger.error(f"大乐透数据爬取任务失败: {result.get('message', '')}")
            return {
                'success': False,
                'message': f"大乐透数据爬取任务失败: {result.get('message', '')}",
                'error': result.get('error')
            }
            
    except Exception as e:
        logger.error(f"大乐透数据爬取任务异常: {str(e)}")
        return {
            'success': False,
            'message': f'大乐透数据爬取任务异常: {str(e)}',
            'error': str(e)
        }


@shared_task(bind=True, max_retries=2, default_retry_delay=30)
def cleanup_dlt_data_for_trend_chart_task(self, keep_count=30):
    """清理大乐透数据，只保留最新30条用于趋势图"""
    try:
        logger.info(f"开始执行大乐透数据清理任务，保留数量: {keep_count}")
        
        scraper = Lottery500Scraper()
        result = scraper._cleanup_old_lottery_data('dlt', keep_count)
        
        if result.get('success'):
            logger.info("大乐透数据清理任务完成")
            return {
                'success': True,
                'message': '大乐透数据清理任务完成',
                'data': result.get('data', {})
            }
        else:
            logger.error(f"大乐透数据清理任务失败: {result.get('message', '')}")
            return {
                'success': False,
                'message': f"大乐透数据清理任务失败: {result.get('message', '')}",
                'error': result.get('error')
            }
            
    except Exception as e:
        logger.error(f"大乐透数据清理任务异常: {str(e)}")
        return {
            'success': False,
            'message': f'大乐透数据清理任务异常: {str(e)}',
            'error': str(e)
        }


@shared_task(bind=True, max_retries=2, default_retry_delay=30)
def scrape_and_cleanup_dlt_task(self, limit=50, keep_count=30):
    """爬取大乐透数据并清理旧数据的Celery任务"""
    try:
        logger.info(f"开始执行大乐透数据爬取和清理任务，爬取限制: {limit}，保留数量: {keep_count}")
        
        scraper = Lottery500Scraper()
        
        # 先爬取数据
        scrape_result = scraper.scrape_single_lottery('dlt', limit)
        
        if not scrape_result.get('success'):
            return {
                'success': False,
                'message': f"大乐透数据爬取失败: {scrape_result.get('message', '未知错误')}",
                'error': scrape_result.get('error')
            }
        
        # 再清理旧数据
        cleanup_result = scraper._cleanup_old_lottery_data('dlt', keep_count)
        
        if cleanup_result.get('success'):
            logger.info("大乐透数据爬取和清理任务完成")
            return {
                'success': True,
                'message': '大乐透数据爬取和清理任务完成',
                'scrape_result': scrape_result,
                'cleanup_result': cleanup_result
            }
        else:
            logger.warning(f"大乐透数据清理失败，但爬取成功: {cleanup_result.get('message', '')}")
            return {
                'success': True,
                'message': f"大乐透数据爬取成功，但清理失败: {cleanup_result.get('message', '')}",
                'scrape_result': scrape_result,
                'cleanup_result': cleanup_result
            }
            
    except Exception as e:
        logger.error(f"大乐透数据爬取和清理任务异常: {str(e)}")
        return {
            'success': False,
            'message': f'大乐透数据爬取和清理任务异常: {str(e)}',
            'error': str(e)
        }


@shared_task(bind=True, max_retries=2, default_retry_delay=30)
def scrape_pl3_data_task(self, limit=50):
    """爬取排列三数据的Celery任务"""
    try:
        logger.info(f"开始执行排列三数据爬取任务，限制: {limit}")
        
        scraper = Lottery500Scraper()
        result = scraper.scrape_single_lottery('pl3', limit)
        
        if result.get('success'):
            logger.info("排列三数据爬取任务完成")
            return {
                'success': True,
                'message': '排列三数据爬取任务完成',
                'data': result.get('data', {})
            }
        else:
            logger.error(f"排列三数据爬取任务失败: {result.get('message', '')}")
            return {
                'success': False,
                'message': f"排列三数据爬取任务失败: {result.get('message', '')}",
                'error': result.get('error')
            }
            
    except Exception as e:
        logger.error(f"排列三数据爬取任务异常: {str(e)}")
        return {
            'success': False,
            'message': f'排列三数据爬取任务异常: {str(e)}',
            'error': str(e)
        }


@shared_task(bind=True, max_retries=2, default_retry_delay=30)
def cleanup_pl3_data_for_trend_chart_task(self, keep_count=30):
    """清理排列三数据，只保留最新30条用于趋势图"""
    try:
        logger.info(f"开始执行排列三数据清理任务，保留数量: {keep_count}")
        
        scraper = Lottery500Scraper()
        result = scraper._cleanup_old_lottery_data('pl3', keep_count)
        
        if result.get('success'):
            logger.info("排列三数据清理任务完成")
            return {
                'success': True,
                'message': '排列三数据清理任务完成',
                'data': result.get('data', {})
            }
        else:
            logger.error(f"排列三数据清理任务失败: {result.get('message', '')}")
            return {
                'success': False,
                'message': f"排列三数据清理任务失败: {result.get('message', '')}",
                'error': result.get('error')
            }
            
    except Exception as e:
        logger.error(f"排列三数据清理任务异常: {str(e)}")
        return {
            'success': False,
            'message': f'排列三数据清理任务异常: {str(e)}',
            'error': str(e)
        }


@shared_task(bind=True, max_retries=2, default_retry_delay=30)
def scrape_and_cleanup_pl3_task(self, limit=50, keep_count=30):
    """爬取排列三数据并清理旧数据的Celery任务"""
    try:
        logger.info(f"开始执行排列三数据爬取和清理任务，爬取限制: {limit}，保留数量: {keep_count}")
        
        scraper = Lottery500Scraper()
        
        # 先爬取数据
        scrape_result = scraper.scrape_single_lottery('pl3', limit)
        
        if not scrape_result.get('success'):
            return {
                'success': False,
                'message': f"排列三数据爬取失败: {scrape_result.get('message', '未知错误')}",
                'error': scrape_result.get('error')
            }
        
        # 再清理旧数据
        cleanup_result = scraper._cleanup_old_lottery_data('pl3', keep_count)
        
        if cleanup_result.get('success'):
            logger.info("排列三数据爬取和清理任务完成")
            return {
                'success': True,
                'message': '排列三数据爬取和清理任务完成',
                'scrape_result': scrape_result,
                'cleanup_result': cleanup_result
            }
        else:
            logger.warning(f"排列三数据清理失败，但爬取成功: {cleanup_result.get('message', '')}")
            return {
                'success': True,
                'message': f"排列三数据爬取成功，但清理失败: {cleanup_result.get('message', '')}",
                'scrape_result': scrape_result,
                'cleanup_result': cleanup_result
            }
            
    except Exception as e:
        logger.error(f"排列三数据爬取和清理任务异常: {str(e)}")
        return {
            'success': False,
            'message': f'排列三数据爬取和清理任务异常: {str(e)}',
            'error': str(e)
        }


@shared_task(bind=True, max_retries=2, default_retry_delay=30)
def scrape_pl5_data_task(self, limit=50):
    """爬取排列五数据的Celery任务"""
    try:
        logger.info(f"开始执行排列五数据爬取任务，限制: {limit}")
        
        scraper = Lottery500Scraper()
        result = scraper.scrape_single_lottery('pl5', limit)
        
        if result.get('success'):
            logger.info("排列五数据爬取任务完成")
            return {
                'success': True,
                'message': '排列五数据爬取任务完成',
                'data': result.get('data', {})
            }
        else:
            logger.error(f"排列五数据爬取任务失败: {result.get('message', '')}")
            return {
                'success': False,
                'message': f"排列五数据爬取任务失败: {result.get('message', '')}",
                'error': result.get('error')
            }
            
    except Exception as e:
        logger.error(f"排列五数据爬取任务异常: {str(e)}")
        return {
            'success': False,
            'message': f'排列五数据爬取任务异常: {str(e)}',
            'error': str(e)
        }


@shared_task(bind=True, max_retries=2, default_retry_delay=30)
def cleanup_pl5_data_for_trend_chart_task(self, keep_count=30):
    """清理排列五数据，只保留最新30条用于趋势图"""
    try:
        logger.info(f"开始执行排列五数据清理任务，保留数量: {keep_count}")
        
        scraper = Lottery500Scraper()
        result = scraper._cleanup_old_lottery_data('pl5', keep_count)
        
        if result.get('success'):
            logger.info("排列五数据清理任务完成")
            return {
                'success': True,
                'message': '排列五数据清理任务完成',
                'data': result.get('data', {})
            }
        else:
            logger.error(f"排列五数据清理任务失败: {result.get('message', '')}")
            return {
                'success': False,
                'message': f"排列五数据清理任务失败: {result.get('message', '')}",
                'error': result.get('error')
            }
            
    except Exception as e:
        logger.error(f"排列五数据清理任务异常: {str(e)}")
        return {
            'success': False,
            'message': f'排列五数据清理任务异常: {str(e)}',
            'error': str(e)
        }


    @shared_task(bind=True, max_retries=2, default_retry_delay=30)
    def scrape_and_cleanup_pl5_task(self, limit=50, keep_count=30):
        """爬取排列五数据并清理旧数据的Celery任务"""
        try:
            logger.info(f"开始执行排列五数据爬取和清理任务，爬取限制: {limit}，保留数量: {keep_count}")
            
            scraper = Lottery500Scraper()
            
            # 先爬取数据
            scrape_result = scraper.scrape_single_lottery('pl5', limit)
            
            if not scrape_result.get('success'):
                return {
                    'success': False,
                    'message': f"排列五数据爬取失败: {scrape_result.get('message', '未知错误')}",
                    'error': scrape_result.get('error')
                }
            
            # 再清理旧数据
            cleanup_result = scraper._cleanup_old_lottery_data('pl5', keep_count)
            
            if cleanup_result.get('success'):
                logger.info("排列五数据爬取和清理任务完成")
                return {
                    'success': True,
                    'message': '排列五数据爬取和清理任务完成',
                    'scrape_result': scrape_result,
                    'cleanup_result': cleanup_result
                }
            else:
                logger.warning(f"排列五数据清理失败，但爬取成功: {cleanup_result.get('message', '')}")
                return {
                    'success': True,
                    'message': f"排列五数据爬取成功，但清理失败: {cleanup_result.get('message', '')}",
                    'scrape_result': scrape_result,
                    'cleanup_result': cleanup_result
                }
                
        except Exception as e:
            logger.error(f"排列五数据爬取和清理任务异常: {str(e)}")
            return {
                'success': False,
                'message': f'排列五数据爬取和清理任务异常: {str(e)}',
                'error': str(e)
            }

@shared_task(bind=True, max_retries=2, default_retry_delay=30)
def scrape_qxc_data_task(self, limit=50):
    """爬取七星彩数据的Celery任务"""
    try:
        logger.info(f"开始执行七星彩数据爬取任务，限制: {limit}")
        
        scraper = Lottery500Scraper()
        result = scraper.scrape_single_lottery('qxc', limit)
        
        if result.get('success'):
            logger.info("七星彩数据爬取任务完成")
            return {
                'success': True,
                'message': '七星彩数据爬取任务完成',
                'data': result.get('data', {})
            }
        else:
            logger.error(f"七星彩数据爬取任务失败: {result.get('message', '')}")
            return {
                'success': False,
                'message': f"七星彩数据爬取任务失败: {result.get('message', '')}",
                'error': result.get('error')
            }
            
    except Exception as e:
        logger.error(f"七星彩数据爬取任务异常: {str(e)}")
        return {
            'success': False,
            'message': f'七星彩数据爬取任务异常: {str(e)}',
            'error': str(e)
        }

@shared_task(bind=True, max_retries=2, default_retry_delay=30)
def cleanup_qxc_data_for_trend_chart_task(self, keep_count=30):
    """清理七星彩数据，只保留最新30条用于趋势图"""
    try:
        logger.info(f"开始执行七星彩数据清理任务，保留数量: {keep_count}")
        
        scraper = Lottery500Scraper()
        result = scraper._cleanup_old_lottery_data('qxc', keep_count)
        
        if result.get('success'):
            logger.info("七星彩数据清理任务完成")
            return {
                'success': True,
                'message': '七星彩数据清理任务完成',
                'data': result.get('data', {})
            }
        else:
            logger.error(f"七星彩数据清理任务失败: {result.get('message', '')}")
            return {
                'success': False,
                'message': f"七星彩数据清理任务失败: {result.get('message', '')}",
                'error': result.get('error')
            }
            
    except Exception as e:
        logger.error(f"七星彩数据清理任务异常: {str(e)}")
        return {
            'success': False,
            'message': f'七星彩数据清理任务异常: {str(e)}',
            'error': str(e)
        }

@shared_task(bind=True, max_retries=2, default_retry_delay=30)
def scrape_and_cleanup_qxc_task(self, limit=50, keep_count=30):
    """爬取七星彩数据并清理旧数据的Celery任务"""
    try:
        logger.info(f"开始执行七星彩数据爬取和清理任务，爬取限制: {limit}，保留数量: {keep_count}")
        
        scraper = Lottery500Scraper()
        
        # 先爬取数据
        scrape_result = scraper.scrape_single_lottery('qxc', limit)
        
        if not scrape_result.get('success'):
            return {
                'success': False,
                'message': f"七星彩数据爬取失败: {scrape_result.get('message', '未知错误')}",
                'error': scrape_result.get('error')
            }
        
        # 再清理旧数据
        cleanup_result = scraper._cleanup_old_lottery_data('qxc', keep_count)
        
        if cleanup_result.get('success'):
            logger.info("七星彩数据爬取和清理任务完成")
            return {
                'success': True,
                'message': '七星彩数据爬取和清理任务完成',
                'scrape_result': scrape_result,
                'cleanup_result': cleanup_result
            }
        else:
            logger.warning(f"七星彩数据清理失败，但爬取成功: {cleanup_result.get('message', '')}")
            return {
                'success': True,
                'message': f"七星彩数据爬取成功，但清理失败: {cleanup_result.get('message', '')}",
                'scrape_result': scrape_result,
                'cleanup_result': cleanup_result
            }
            
    except Exception as e:
        logger.error(f"七星彩数据爬取和清理任务异常: {str(e)}")
        return {
            'success': False,
            'message': f'七星彩数据爬取和清理任务异常: {str(e)}',
            'error': str(e)
        }


# ==================== 足彩相关任务 ====================

@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def scrape_football_lottery_task(self, lottery_type='sfc', expect_period=None):
    """
    爬取足彩数据任务
    
    Args:
        lottery_type: 足彩类型 ('sfc' 胜负彩, 'rx9' 任选九)
        expect_period: 期号，如果为None则爬取当前期
    """
    try:
        logger.info(f"开始执行足彩数据爬取任务: {lottery_type}, 期号: {expect_period}")
        
        # 参数验证
        if lottery_type not in ['sfc', 'rx9']:
            raise ValueError(f"不支持的足彩类型: {lottery_type}")
        
        # 创建足彩爬虫实例
        scraper = FootballLotteryScraper()
        
        # 执行爬取
        result = scraper.scrape_football_lottery_data(lottery_type, expect_period)
        
        if result['success']:
            if lottery_type == 'sfc':
                logger.info(f"胜负彩数据爬取任务完成: 发现{result['matches_found']}场比赛, 创建{result['odds_created']}条记录")
                return {
                    'success': True,
                    'message': '胜负彩数据爬取任务完成',
                    'lottery_type': lottery_type,
                    'expect_period': expect_period,
                    'matches_found': result['matches_found'],
                    'odds_created': result['odds_created'],
                    'log_id': result['log_id']
                }
            else:  # rx9
                logger.info(f"任选九数据爬取任务完成: 处理{result['selections_processed']}个选中场次")
                return {
                    'success': True,
                    'message': '任选九数据爬取任务完成',
                    'lottery_type': lottery_type,
                    'expect_period': expect_period,
                    'selections_processed': result['selections_processed'],
                    'log_id': result['log_id']
                }
        else:
            logger.error(f"足彩数据爬取任务失败: {result.get('error', '未知错误')}")
            raise Exception(result.get('error', '爬取失败'))
            
    except Exception as e:
        logger.error(f"足彩数据爬取任务异常: {e}")
        
        # 重试机制
        if self.request.retries < self.max_retries:
            logger.info(f"任务重试 {self.request.retries + 1}/{self.max_retries}")
            raise self.retry(countdown=60 * (self.request.retries + 1))
        else:
            logger.error(f"任务重试次数已达上限，任务失败")
            return {
                'success': False,
                'message': f'足彩数据爬取任务失败: {str(e)}',
                'error': str(e)
            }


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def scrape_sfc_data_task(self, expect_period=None):
    """
    爬取胜负彩数据任务
    
    Args:
        expect_period: 期号，如果为None则爬取当前期
    """
    try:
        logger.info(f"开始执行胜负彩数据爬取任务，期号: {expect_period}")
        
        # 创建足彩爬虫实例
        scraper = FootballLotteryScraper()
        
        # 执行爬取
        result = scraper.scrape_sfc_data(expect_period)
        
        if result['success']:
            logger.info(f"胜负彩数据爬取任务完成: 发现{result['matches_found']}场比赛, 创建{result['odds_created']}条记录")
            return {
                'success': True,
                'message': '胜负彩数据爬取任务完成',
                'expect_period': expect_period,
                'matches_found': result['matches_found'],
                'odds_created': result['odds_created'],
                'log_id': result['log_id']
            }
        else:
            logger.error(f"胜负彩数据爬取任务失败: {result.get('error', '未知错误')}")
            raise Exception(result.get('error', '爬取失败'))
            
    except Exception as e:
        logger.error(f"胜负彩数据爬取任务异常: {e}")
        
        # 重试机制
        if self.request.retries < self.max_retries:
            logger.info(f"任务重试 {self.request.retries + 1}/{self.max_retries}")
            raise self.retry(countdown=60 * (self.request.retries + 1))
        else:
            logger.error(f"任务重试次数已达上限，任务失败")
            return {
                'success': False,
                'message': f'胜负彩数据爬取任务失败: {str(e)}',
                'error': str(e)
            }


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def scrape_rx9_data_task(self, expect_period=None):
    """
    爬取任选九数据任务
    
    Args:
        expect_period: 期号，如果为None则爬取当前期
    """
    try:
        logger.info(f"开始执行任选九数据爬取任务，期号: {expect_period}")
        
        # 创建足彩爬虫实例
        scraper = FootballLotteryScraper()
        
        # 执行爬取
        result = scraper.scrape_rx9_data(expect_period)
        
        if result['success']:
            logger.info(f"任选九数据爬取任务完成: 处理{result['selections_processed']}个选中场次")
            return {
                'success': True,
                'message': '任选九数据爬取任务完成',
                'expect_period': expect_period,
                'selections_processed': result['selections_processed'],
                'log_id': result['log_id']
            }
        else:
            logger.error(f"任选九数据爬取任务失败: {result.get('error', '未知错误')}")
            raise Exception(result.get('error', '爬取失败'))
            
    except Exception as e:
        logger.error(f"任选九数据爬取任务异常: {e}")
        
        # 重试机制
        if self.request.retries < self.max_retries:
            logger.info(f"任务重试 {self.request.retries + 1}/{self.max_retries}")
            raise self.retry(countdown=60 * (self.request.retries + 1))
        else:
            logger.error(f"任务重试次数已达上限，任务失败")
            return {
                'success': False,
                'message': f'任选九数据爬取任务失败: {str(e)}',
                'error': str(e)
            }


@shared_task(bind=True, max_retries=2, default_retry_delay=30)
def cleanup_old_football_data_task(self, days_to_keep=30):
    """
    清理旧足彩数据任务
    
    Args:
        days_to_keep: 保留天数
    """
    try:
        logger.info(f"开始执行足彩数据清理任务: 保留{days_to_keep}天数据")
        
        cutoff_date = timezone.now() - timedelta(days=days_to_keep)
        
        # 清理旧的足彩比赛记录
        old_matches = FootballLotteryMatch.objects.filter(created_at__lt=cutoff_date)
        matches_count = old_matches.count()
        old_matches.delete()
        
        # 清理旧的足彩赔率记录
        old_odds = FootballOddsRecord.objects.filter(recorded_at__lt=cutoff_date)
        odds_count = old_odds.count()
        old_odds.delete()
        
        # 清理旧的足彩开奖结果
        old_results = FootballLotteryResult.objects.filter(created_at__lt=cutoff_date)
        results_count = old_results.count()
        old_results.delete()
        
        # 清理旧的任选九选中记录
        old_selections = Rx9Selection.objects.filter(selection_time__lt=cutoff_date)
        selections_count = old_selections.count()
        old_selections.delete()
        
        # 清理旧的爬取日志
        old_logs = ScrapingLog.objects.filter(
            target_type__in=['football_sfc', 'football_rx9'],
            started_at__lt=cutoff_date
        )
        logs_count = old_logs.count()
        old_logs.delete()
        
        logger.info(f"足彩数据清理任务完成: 删除{matches_count}场比赛, {odds_count}条赔率记录, {results_count}条开奖结果, {selections_count}条选中记录, {logs_count}条日志")
        
        return {
            'success': True,
            'message': '足彩数据清理完成',
            'matches_deleted': matches_count,
            'odds_deleted': odds_count,
            'results_deleted': results_count,
            'selections_deleted': selections_count,
            'logs_deleted': logs_count
        }
        
    except Exception as e:
        logger.error(f"足彩数据清理任务异常: {e}")
        
        # 重试机制
        if self.request.retries < self.max_retries:
            logger.info(f"任务重试 {self.request.retries + 1}/{self.max_retries}")
            raise self.retry(countdown=30 * (self.request.retries + 1))
        else:
            logger.error(f"任务重试次数已达上限，任务失败")
            return {
                'success': False,
                'message': f'足彩数据清理失败: {str(e)}',
                'error': str(e)
            }


@shared_task(bind=True, max_retries=2, default_retry_delay=30)
def update_football_match_status_task(self):
    """
    更新足彩比赛状态任务
    """
    try:
        logger.info("开始执行足彩比赛状态更新任务")
        
        now = timezone.now()
        updated_count = 0
        
        # 更新即将开始的比赛为进行中
        upcoming_to_live = FootballLotteryMatch.objects.filter(
            status='upcoming',
            match_time__lte=now
        )
        count = upcoming_to_live.update(status='live')
        updated_count += count
        logger.info(f"更新{count}场足彩比赛状态为进行中")
        
        # 更新进行中的比赛为已结束（假设比赛持续90分钟）
        live_to_finished = FootballLotteryMatch.objects.filter(
            status='live',
            match_time__lte=now - timedelta(minutes=90)
        )
        count = live_to_finished.update(status='finished')
        updated_count += count
        logger.info(f"更新{count}场足彩比赛状态为已结束")
        
        logger.info(f"足彩比赛状态更新任务完成: 共更新{updated_count}场比赛")
        
        return {
            'success': True,
            'message': '足彩比赛状态更新完成',
            'updated_count': updated_count
        }
        
    except Exception as e:
        logger.error(f"足彩比赛状态更新任务异常: {e}")
        
        # 重试机制
        if self.request.retries < self.max_retries:
            logger.info(f"任务重试 {self.request.retries + 1}/{self.max_retries}")
            raise self.retry(countdown=30 * (self.request.retries + 1))
        else:
            logger.error(f"任务重试次数已达上限，任务失败")
            return {
                'success': False,
                'message': f'足彩比赛状态更新失败: {str(e)}',
                'error': str(e)
            }


@shared_task(bind=True, max_retries=1, default_retry_delay=60)
def daily_football_scraping_task(self):
    """
    每日定时足彩数据爬取任务
    """
    try:
        logger.info("开始执行每日定时足彩数据爬取任务")
        
        # 执行胜负彩爬取
        sfc_result = scrape_sfc_data_task.delay()
        
        # 等待任务完成
        sfc_task_result = sfc_result.get(timeout=300)  # 5分钟超时
        
        if sfc_task_result['success']:
            logger.info("胜负彩数据爬取完成")
            
            # 执行任选九爬取
            rx9_result = scrape_rx9_data_task.delay()
            rx9_task_result = rx9_result.get(timeout=300)  # 5分钟超时
            
            if rx9_task_result['success']:
                logger.info("任选九数据爬取完成")
                
                # 更新比赛状态
                update_football_match_status_task.delay()
                
                return {
                    'success': True,
                    'message': '每日定时足彩数据爬取任务完成',
                    'sfc_result': sfc_task_result,
                    'rx9_result': rx9_task_result
                }
            else:
                logger.warning(f"任选九数据爬取失败，但胜负彩成功: {rx9_task_result.get('message', '')}")
                return {
                    'success': True,
                    'message': f"胜负彩数据爬取成功，但任选九失败: {rx9_task_result.get('message', '')}",
                    'sfc_result': sfc_task_result,
                    'rx9_result': rx9_task_result
                }
        else:
            logger.error(f"胜负彩数据爬取失败: {sfc_task_result.get('message', '未知错误')}")
            return {
                'success': False,
                'message': f'胜负彩数据爬取失败: {sfc_task_result.get("message", "未知错误")}',
                'error': sfc_task_result.get('error')
            }
            
    except Exception as e:
        logger.error(f"每日定时足彩数据爬取任务异常: {e}")
        
        # 重试机制
        if self.request.retries < self.max_retries:
            logger.info(f"任务重试 {self.request.retries + 1}/{self.max_retries}")
            raise self.retry(countdown=60 * (self.request.retries + 1))
        else:
            logger.error(f"任务重试次数已达上限，任务失败")
            return {
                'success': False,
                'message': f'每日定时足彩数据爬取任务失败: {str(e)}',
                'error': str(e)
            }


@shared_task(bind=True, max_retries=1, default_retry_delay=60)
def weekly_football_cleanup_task(self):
    """
    每周足彩数据清理任务
    """
    try:
        logger.info("开始执行每周足彩数据清理任务")
        
        # 清理30天前的数据
        result = cleanup_old_football_data_task.delay(30)
        
        # 等待任务完成
        task_result = result.get(timeout=300)  # 5分钟超时
        
        if task_result['success']:
            logger.info("每周足彩数据清理任务完成")
            return {
                'success': True,
                'message': '每周足彩数据清理任务完成',
                'cleanup_result': task_result
            }
        else:
            logger.error(f"每周足彩数据清理任务失败: {task_result.get('message', '未知错误')}")
            return {
                'success': False,
                'message': f'每周足彩数据清理任务失败: {task_result.get("message", "未知错误")}',
                'error': task_result.get('error')
            }
            
    except Exception as e:
        logger.error(f"每周足彩数据清理任务异常: {e}")
        
        # 重试机制
        if self.request.retries < self.max_retries:
            logger.info(f"任务重试 {self.request.retries + 1}/{self.max_retries}")
            raise self.retry(countdown=60 * (self.request.retries + 1))
        else:
            logger.error(f"任务重试次数已达上限，任务失败")
            return {
                'success': False,
                'message': f'每周足彩数据清理任务失败: {str(e)}',
                'error': str(e)
            }


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def scrape_jqc_data_task(self, expect_period=None):
    """
    爬取进球彩数据任务
    
    Args:
        expect_period: 期号，如果为None则爬取当前期
    """
    try:
        logger.info(f"开始执行进球彩数据爬取任务，期号: {expect_period}")
        
        # 创建足彩爬虫实例
        scraper = FootballLotteryScraper()
        
        # 执行爬取
        result = scraper.scrape_jqc_data(expect_period)
        
        if result['success']:
            logger.info(f"进球彩数据爬取任务完成: 处理{result['matches_processed']}场比赛")
            return {
                'success': True,
                'message': '进球彩数据爬取任务完成',
                'expect_period': expect_period,
                'matches_processed': result['matches_processed'],
                'log_id': result['log_id']
            }
        else:
            logger.error(f"进球彩数据爬取任务失败: {result.get('error', '未知错误')}")
            raise Exception(result.get('error', '爬取失败'))
            
    except Exception as e:
        logger.error(f"进球彩数据爬取任务执行失败: {e}")
        
        # 重试机制
        if self.request.retries < self.max_retries:
            logger.info(f"任务重试 {self.request.retries + 1}/{self.max_retries}")
            raise self.retry(countdown=60 * (self.request.retries + 1))
        else:
            logger.error(f"任务重试次数已达上限，任务失败")
            return {
                'success': False,
                'message': f'进球彩数据爬取任务失败: {str(e)}',
                'error': str(e)
            }


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def scrape_jqc_latest_15_periods_task(self):
    """
    爬取最新15期进球彩数据任务
    """
    try:
        logger.info("开始执行进球彩最新15期数据爬取任务")
        
        import requests
        from bs4 import BeautifulSoup
        import re
        import time
        
        # 创建足彩爬虫实例
        scraper = FootballLotteryScraper()
        
        # 获取可用期号列表
        url = "https://trade.500.com/jqc/"
        response = requests.get(url, timeout=15)
        soup = BeautifulSoup(response.content, 'html.parser')
        
        # 查找期号信息
        period_elements = soup.find_all(string=lambda text: text and '期' in text)
        
        periods = []
        for element in period_elements:
            text = element.strip()
            if '第' in text and '期' in text and len(text) < 20:
                period_match = re.search(r'第(\d+)期', text)
                if period_match:
                    period = period_match.group(1)
                    if period not in periods:
                        periods.append(period)
        
        # 按期号排序（降序）
        periods.sort(key=int, reverse=True)
        
        # 取最新的15期
        target_periods = periods[:15]
        
        logger.info(f"找到{len(periods)}个可用期号，将爬取最新{len(target_periods)}期")
        
        results = []
        success_count = 0
        skipped_count = 0
        failed_count = 0
        total_matches = 0
        
        for i, period in enumerate(target_periods, 1):
            logger.info(f"爬取第{period}期数据 ({i}/{len(target_periods)})")
            
            try:
                # 检查是否已存在
                from .models import JqcMatch
                existing_matches = JqcMatch.objects.filter(expect_period=period)
                if existing_matches.exists():
                    logger.info(f"第{period}期数据已存在，跳过")
                    skipped_count += 1
                    results.append({
                        'period': period,
                        'status': 'skipped',
                        'matches_count': existing_matches.count()
                    })
                    continue
                
                # 爬取数据
                result = scraper.scrape_jqc_data(expect_period=period)
                
                if result['success']:
                    logger.info(f"第{period}期爬取成功: {result['matches_processed']}场比赛")
                    success_count += 1
                    total_matches += result['matches_processed']
                    results.append({
                        'period': period,
                        'status': 'success',
                        'matches_processed': result['matches_processed']
                    })
                else:
                    logger.error(f"第{period}期爬取失败: {result.get('error', '未知错误')}")
                    failed_count += 1
                    results.append({
                        'period': period,
                        'status': 'failed',
                        'error': result.get('error', '未知错误')
                    })
                
                # 添加延迟，避免请求过于频繁
                if i < len(target_periods):
                    time.sleep(2)
                    
            except Exception as e:
                logger.error(f"第{period}期爬取异常: {e}")
                failed_count += 1
                results.append({
                    'period': period,
                    'status': 'error',
                    'error': str(e)
                })
        
        logger.info(f"进球彩最新15期数据爬取任务完成: 成功{success_count}期, 跳过{skipped_count}期, 失败{failed_count}期, 总处理{total_matches}场比赛")
        
        return {
            'success': True,
            'message': '进球彩最新15期数据爬取任务完成',
            'total_periods': len(target_periods),
            'success_count': success_count,
            'skipped_count': skipped_count,
            'failed_count': failed_count,
            'total_matches': total_matches,
            'results': results
        }
        
    except Exception as e:
        logger.error(f"进球彩最新15期数据爬取任务执行失败: {e}")
        
        # 重试机制
        if self.request.retries < self.max_retries:
            logger.info(f"任务重试 {self.request.retries + 1}/{self.max_retries}")
            raise self.retry(countdown=60 * (self.request.retries + 1))
        else:
            logger.error(f"任务重试次数已达上限，任务失败")
            return {
                'success': False,
                'message': f'进球彩最新15期数据爬取任务失败: {str(e)}',
                'error': str(e)
            }


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def scrape_bqc_data_task(self, expect_period=None):
    """
    爬取半全场数据任务
    
    Args:
        expect_period: 期号，如果为None则爬取当前期
    """
    try:
        logger.info(f"开始执行半全场数据爬取任务，期号: {expect_period}")
        
        # 创建足彩爬虫实例
        scraper = FootballLotteryScraper()
        
        # 执行爬取
        result = scraper.scrape_bqc_data(expect_period)
        
        if result['success']:
            logger.info(f"半全场数据爬取任务完成: 处理{result['matches_processed']}场比赛")
            return {
                'success': True,
                'message': '半全场数据爬取任务完成',
                'expect_period': expect_period,
                'matches_processed': result['matches_processed'],
                'log_id': result['log_id']
            }
        else:
            logger.error(f"半全场数据爬取任务失败: {result.get('error', '未知错误')}")
            raise Exception(result.get('error', '爬取失败'))
            
    except Exception as e:
        logger.error(f"半全场数据爬取任务执行失败: {e}")
        
        # 重试机制
        if self.request.retries < self.max_retries:
            logger.info(f"任务重试 {self.request.retries + 1}/{self.max_retries}")
            raise self.retry(countdown=60 * (self.request.retries + 1))
        else:
            logger.error(f"任务重试次数已达上限，任务失败")
            return {
                'success': False,
                'message': f'半全场数据爬取任务失败: {str(e)}',
                'error': str(e)
            }


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def scrape_bqc_latest_15_periods_task(self):
    """
    爬取最新15期半全场数据任务
    """
    try:
        logger.info("开始执行半全场最新15期数据爬取任务")
        
        import requests
        from bs4 import BeautifulSoup
        import re
        import time
        
        # 创建足彩爬虫实例
        scraper = FootballLotteryScraper()
        
        # 获取可用期号列表
        url = "https://trade.500.com/bqc/"
        response = requests.get(url, timeout=15)
        soup = BeautifulSoup(response.content, 'html.parser')
        
        # 查找期号信息
        period_elements = soup.find_all(string=lambda text: text and '期' in text)
        
        periods = []
        for element in period_elements:
            text = element.strip()
            if '第' in text and '期' in text and len(text) < 20:
                period_match = re.search(r'第(\d+)期', text)
                if period_match:
                    period = period_match.group(1)
                    if period not in periods:
                        periods.append(period)
        
        # 按期号排序（降序）
        periods.sort(key=int, reverse=True)
        
        # 取最新的15期
        target_periods = periods[:15]
        
        logger.info(f"找到{len(periods)}个可用期号，将爬取最新{len(target_periods)}期")
        
        results = []
        success_count = 0
        skipped_count = 0
        failed_count = 0
        total_matches = 0
        
        for i, period in enumerate(target_periods, 1):
            logger.info(f"爬取第{period}期数据 ({i}/{len(target_periods)})")
            
            try:
                # 检查是否已存在
                from .models import BqcMatch
                existing_matches = BqcMatch.objects.filter(expect_period=period)
                if existing_matches.exists():
                    logger.info(f"第{period}期数据已存在，跳过")
                    skipped_count += 1
                    results.append({
                        'period': period,
                        'status': 'skipped',
                        'matches_count': existing_matches.count()
                    })
                    continue
                
                # 爬取数据
                result = scraper.scrape_bqc_data(expect_period=period)
                
                if result['success']:
                    logger.info(f"第{period}期爬取成功: {result['matches_processed']}场比赛")
                    success_count += 1
                    total_matches += result['matches_processed']
                    results.append({
                        'period': period,
                        'status': 'success',
                        'matches_processed': result['matches_processed']
                    })
                else:
                    logger.error(f"第{period}期爬取失败: {result.get('error', '未知错误')}")
                    failed_count += 1
                    results.append({
                        'period': period,
                        'status': 'failed',
                        'error': result.get('error', '未知错误')
                    })
                
                # 添加延迟，避免请求过于频繁
                if i < len(target_periods):
                    time.sleep(2)
                    
            except Exception as e:
                logger.error(f"第{period}期爬取异常: {e}")
                failed_count += 1
                results.append({
                    'period': period,
                    'status': 'error',
                    'error': str(e)
                })
        
        logger.info(f"半全场最新15期数据爬取任务完成: 成功{success_count}期, 跳过{skipped_count}期, 失败{failed_count}期, 总处理{total_matches}场比赛")
        
        return {
            'success': True,
            'message': '半全场最新15期数据爬取任务完成',
            'total_periods': len(target_periods),
            'success_count': success_count,
            'skipped_count': skipped_count,
            'failed_count': failed_count,
            'total_matches': total_matches,
            'results': results
        }
        
    except Exception as e:
        logger.error(f"半全场最新15期数据爬取任务执行失败: {e}")
        
        # 重试机制
        if self.request.retries < self.max_retries:
            logger.info(f"任务重试 {self.request.retries + 1}/{self.max_retries}")
            raise self.retry(countdown=60 * (self.request.retries + 1))
        else:
            logger.error(f"任务重试次数已达上限，任务失败")
            return {
                'success': False,
                'message': f'半全场最新15期数据爬取任务失败: {str(e)}',
                'error': str(e)
            }
