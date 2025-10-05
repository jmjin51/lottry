#!/usr/bin/env python
# -*- coding: utf-8 -*-

import logging
from datetime import datetime, timedelta
from celery import shared_task
from django.utils import timezone

from .zgzcw_services import ZgzcwJczqService

logger = logging.getLogger(__name__)

@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def scrape_zgzcw_jczq_data_task(self, date: str = None):
    """足彩网竞彩足球数据爬取任务"""
    try:
        logger.info(f"开始执行足彩网竞彩足球数据爬取任务，日期: {date}")
        
        service = ZgzcwJczqService()
        result = service.scrape_and_save_jczq_data(date)
        
        if result.get('success'):
            logger.info(f"足彩网数据爬取成功: {result.get('message')}")
            return {
                'success': True,
                'message': result.get('message'),
                'total_matches': result.get('total_matches', 0),
                'saved_matches': result.get('saved_matches', 0),
                'timestamp': datetime.now().isoformat()
            }
        else:
            logger.error(f"足彩网数据爬取失败: {result.get('message')}")
            raise Exception(result.get('message', '爬取失败'))
            
    except Exception as e:
        logger.error(f"足彩网数据爬取任务失败: {e}")
        
        # 重试机制
        if self.request.retries < self.max_retries:
            logger.info(f"任务重试 {self.request.retries + 1}/{self.max_retries}")
            raise self.retry(countdown=60 * (self.request.retries + 1))
        else:
            logger.error(f"任务重试次数已达上限，放弃执行")
            return {
                'success': False,
                'message': f'任务失败: {str(e)}',
                'timestamp': datetime.now().isoformat()
            }

@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def scrape_zgzcw_jczq_latest_7_days_task(self):
    """足彩网竞彩足球最近7天数据爬取任务"""
    try:
        logger.info("开始执行足彩网竞彩足球最近7天数据爬取任务")
        
        service = ZgzcwJczqService()
        total_saved = 0
        
        # 爬取最近7天的数据
        for i in range(7):
            target_date = (datetime.now() - timedelta(days=i)).strftime('%Y-%m-%d')
            logger.info(f"爬取日期: {target_date}")
            
            result = service.scrape_and_save_jczq_data(target_date)
            if result.get('success'):
                saved_count = result.get('saved_matches', 0)
                total_saved += saved_count
                logger.info(f"日期 {target_date} 保存了 {saved_count} 场比赛")
            else:
                logger.warning(f"日期 {target_date} 爬取失败: {result.get('message')}")
        
        logger.info(f"足彩网最近7天数据爬取完成，总共保存 {total_saved} 场比赛")
        return {
            'success': True,
            'message': f'成功爬取最近7天数据，保存 {total_saved} 场比赛',
            'total_saved': total_saved,
            'timestamp': datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"足彩网最近7天数据爬取任务失败: {e}")
        
        # 重试机制
        if self.request.retries < self.max_retries:
            logger.info(f"任务重试 {self.request.retries + 1}/{self.max_retries}")
            raise self.retry(countdown=60 * (self.request.retries + 1))
        else:
            logger.error(f"任务重试次数已达上限，放弃执行")
            return {
                'success': False,
                'message': f'任务失败: {str(e)}',
                'timestamp': datetime.now().isoformat()
            }

@shared_task
def cleanup_old_zgzcw_data_task(days: int = 30):
    """清理旧的足彩网数据任务"""
    try:
        logger.info(f"开始清理 {days} 天前的足彩网数据")
        
        from .models import JczqMatch
        
        cutoff_date = timezone.now() - timedelta(days=days)
        old_matches = JczqMatch.objects.filter(
            source='zgzcw',
            created_at__lt=cutoff_date
        )
        
        deleted_count = old_matches.count()
        old_matches.delete()
        
        logger.info(f"成功清理 {deleted_count} 条旧数据")
        return {
            'success': True,
            'message': f'成功清理 {deleted_count} 条旧数据',
            'deleted_count': deleted_count,
            'timestamp': datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"清理旧数据失败: {e}")
        return {
            'success': False,
            'message': f'清理失败: {str(e)}',
            'timestamp': datetime.now().isoformat()
        }

@shared_task
def get_zgzcw_statistics_task():
    """获取足彩网数据统计任务"""
    try:
        logger.info("开始获取足彩网数据统计")
        
        service = ZgzcwJczqService()
        stats = service.get_match_statistics()
        
        logger.info(f"足彩网数据统计: {stats}")
        return {
            'success': True,
            'statistics': stats,
            'timestamp': datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"获取统计信息失败: {e}")
        return {
            'success': False,
            'message': f'获取统计失败: {str(e)}',
            'timestamp': datetime.now().isoformat()
        }
