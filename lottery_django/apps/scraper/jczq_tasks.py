#!/usr/bin/env python
"""
竞彩足球爬虫任务
"""

import logging
from celery import shared_task
from django.utils import timezone
from .services import FootballLotteryScraper

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def scrape_jczq_data_task(self, date=None):
    """
    爬取竞彩足球数据任务
    
    Args:
        date: 日期，格式为YYYY-MM-DD，如果为None则爬取当前日期
    """
    try:
        logger.info(f"开始执行竞彩足球数据爬取任务，日期: {date}")
        
        # 创建足彩爬虫实例
        scraper = FootballLotteryScraper()
        
        # 执行爬取
        result = scraper.scrape_jczq_data(date)
        
        if result['success']:
            logger.info(f"竞彩足球数据爬取任务完成: 处理{result['matches_processed']}场比赛")
            return {
                'success': True,
                'message': '竞彩足球数据爬取任务完成',
                'date': date,
                'matches_processed': result['matches_processed'],
                'log_id': result['log_id']
            }
        else:
            logger.error(f"竞彩足球数据爬取任务失败: {result.get('error', '未知错误')}")
            raise Exception(result.get('error', '爬取失败'))
            
    except Exception as e:
        logger.error(f"竞彩足球数据爬取任务执行失败: {e}")
        
        # 重试机制
        if self.request.retries < self.max_retries:
            logger.info(f"任务重试 {self.request.retries + 1}/{self.max_retries}")
            raise self.retry(countdown=60 * (self.request.retries + 1))
        else:
            logger.error(f"任务重试次数已达上限，任务失败")
            return {
                'success': False,
                'message': f'竞彩足球数据爬取任务失败: {str(e)}',
                'error': str(e)
            }


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def scrape_jczq_latest_7_days_task(self):
    """
    爬取竞彩足球最新7天数据任务
    """
    try:
        logger.info("开始执行竞彩足球最新7天数据爬取任务")
        
        import requests
        from bs4 import BeautifulSoup
        import re
        import time
        from datetime import datetime, timedelta
        
        # 创建足彩爬虫实例
        scraper = FootballLotteryScraper()
        
        # 获取可用日期列表
        url = "https://trade.500.com/jczq/"
        response = requests.get(url, timeout=15)
        soup = BeautifulSoup(response.content, 'html.parser')
        
        # 查找日期信息
        date_elements = soup.find_all(string=lambda text: text and re.match(r'\d{4}-\d{2}-\d{2}', text))
        
        dates = []
        for element in date_elements:
            text = element.strip()
            if re.match(r'\d{4}-\d{2}-\d{2}', text):
                if text not in dates:
                    dates.append(text)
        
        # 按日期排序（降序）
        dates.sort(reverse=True)
        
        # 取最新的7天
        target_dates = dates[:7]
        
        logger.info(f"找到{len(dates)}个可用日期，将爬取最新{len(target_dates)}天")
        
        results = []
        success_count = 0
        skipped_count = 0
        failed_count = 0
        total_matches = 0
        
        for i, date in enumerate(target_dates, 1):
            logger.info(f"爬取{date}数据 ({i}/{len(target_dates)})")
            
            try:
                # 检查是否已存在
                from .models import JczqMatch
                existing_matches = JczqMatch.objects.filter(match_date=date)
                if existing_matches.exists():
                    logger.info(f"{date}数据已存在，跳过")
                    skipped_count += 1
                    results.append({
                        'date': date,
                        'status': 'skipped',
                        'matches_count': existing_matches.count()
                    })
                    continue
                
                # 爬取数据
                result = scraper.scrape_jczq_data(date)
                
                if result['success']:
                    logger.info(f"{date}爬取成功: {result['matches_processed']}场比赛")
                    success_count += 1
                    total_matches += result['matches_processed']
                    results.append({
                        'date': date,
                        'status': 'success',
                        'matches_processed': result['matches_processed']
                    })
                else:
                    logger.error(f"{date}爬取失败: {result.get('error', '未知错误')}")
                    failed_count += 1
                    results.append({
                        'date': date,
                        'status': 'failed',
                        'error': result.get('error', '未知错误')
                    })
                
                # 添加延迟，避免请求过于频繁
                if i < len(target_dates):
                    time.sleep(2)
                    
            except Exception as e:
                logger.error(f"{date}爬取异常: {e}")
                failed_count += 1
                results.append({
                    'date': date,
                    'status': 'error',
                    'error': str(e)
                })
        
        logger.info(f"竞彩足球最新7天数据爬取任务完成: 成功{success_count}天, 跳过{skipped_count}天, 失败{failed_count}天, 总处理{total_matches}场比赛")
        
        return {
            'success': True,
            'message': '竞彩足球最新7天数据爬取任务完成',
            'total_days': len(target_dates),
            'success_count': success_count,
            'skipped_count': skipped_count,
            'failed_count': failed_count,
            'total_matches': total_matches,
            'results': results
        }
        
    except Exception as e:
        logger.error(f"竞彩足球最新7天数据爬取任务执行失败: {e}")
        
        # 重试机制
        if self.request.retries < self.max_retries:
            logger.info(f"任务重试 {self.request.retries + 1}/{self.max_retries}")
            raise self.retry(countdown=60 * (self.request.retries + 1))
        else:
            logger.error(f"任务重试次数已达上限，任务失败")
            return {
                'success': False,
                'message': f'竞彩足球最新7天数据爬取任务失败: {str(e)}',
                'error': str(e)
            }
