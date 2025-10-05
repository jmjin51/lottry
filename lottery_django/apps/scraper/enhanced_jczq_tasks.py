#!/usr/bin/env python
# -*- coding: utf-8 -*-

import sys
import os
import django
from datetime import datetime, timezone
import time
import logging

# 设置Django环境
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'lottery_django.settings')
django.setup()

from celery import shared_task
from apps.scraper.enhanced_jczq_scraper import EnhancedJczqScraper
from apps.scraper.models import ScrapingLog

logger = logging.getLogger(__name__)

@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def scrape_enhanced_jczq_data_task(self, date=None):
    """增强版竞彩足球数据爬取任务"""
    try:
        logger.info(f"开始执行增强版竞彩足球数据爬取任务，日期: {date}")
        
        # 创建爬虫实例
        scraper = EnhancedJczqScraper()
        
        # 执行爬取
        result = scraper.scrape_jczq_data(date)
        
        if result['success']:
            logger.info(f"增强版竞彩足球数据爬取成功: 发现{result['matches_found']}场比赛, 处理{result['matches_processed']}场")
            return {
                'success': True,
                'message': f'成功爬取{result["matches_processed"]}场比赛数据',
                'matches_found': result['matches_found'],
                'matches_processed': result['matches_processed'],
                'log_id': result['log_id']
            }
        else:
            logger.error(f"增强版竞彩足球数据爬取失败: {result['error']}")
            return {
                'success': False,
                'message': f'爬取失败: {result["error"]}',
                'error': result['error']
            }
            
    except Exception as e:
        logger.error(f"增强版竞彩足球数据爬取任务执行失败: {e}")
        
        # 重试机制
        if self.request.retries < self.max_retries:
            logger.info(f"任务重试 {self.request.retries + 1}/{self.max_retries}")
            raise self.retry(countdown=60 * (2 ** self.request.retries))
        else:
            logger.error(f"任务重试次数已达上限，放弃执行")
            return {
                'success': False,
                'message': f'任务执行失败: {str(e)}',
                'error': str(e)
            }

@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def scrape_enhanced_jczq_score_odds_task(self):
    """增强版竞彩足球比分赔率数据爬取任务"""
    try:
        logger.info("开始执行增强版竞彩足球比分赔率数据爬取任务")
        
        # 创建爬虫实例
        scraper = EnhancedJczqScraper()
        
        # 执行比分赔率数据爬取
        result = scraper.scrape_score_odds_data()
        
        if result['success']:
            logger.info(f"增强版竞彩足球比分赔率数据爬取成功: 处理{result['matches_processed']}场比赛")
            return {
                'success': True,
                'message': f'成功爬取{result["matches_processed"]}场比赛的比分赔率数据',
                'matches_processed': result['matches_processed']
            }
        else:
            logger.error(f"增强版竞彩足球比分赔率数据爬取失败: {result['error']}")
            return {
                'success': False,
                'message': f'比分赔率数据爬取失败: {result["error"]}',
                'error': result['error']
            }
            
    except Exception as e:
        logger.error(f"增强版竞彩足球比分赔率数据爬取任务执行失败: {e}")
        
        # 重试机制
        if self.request.retries < self.max_retries:
            logger.info(f"任务重试 {self.request.retries + 1}/{self.max_retries}")
            raise self.retry(countdown=60 * (2 ** self.request.retries))
        else:
            logger.error(f"任务重试次数已达上限，放弃执行")
            return {
                'success': False,
                'message': f'任务执行失败: {str(e)}',
                'error': str(e)
            }

@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def scrape_enhanced_jczq_complete_task(self, date=None):
    """增强版竞彩足球完整数据爬取任务（包含所有赔率类型）"""
    try:
        logger.info(f"开始执行增强版竞彩足球完整数据爬取任务，日期: {date}")
        
        # 创建爬虫实例
        scraper = EnhancedJczqScraper()
        
        # 执行完整数据爬取
        result = scraper.scrape_jczq_data(date)
        
        if result['success']:
            logger.info(f"增强版竞彩足球完整数据爬取成功: 发现{result['matches_found']}场比赛, 处理{result['matches_processed']}场")
            
            # 继续爬取比分赔率数据
            score_result = scraper.scrape_score_odds_data()
            
            if score_result['success']:
                logger.info(f"比分赔率数据爬取成功: 处理{score_result['matches_processed']}场比赛")
                return {
                    'success': True,
                    'message': f'成功爬取{result["matches_processed"]}场比赛的完整数据，包括比分赔率',
                    'matches_found': result['matches_found'],
                    'matches_processed': result['matches_processed'],
                    'score_odds_processed': score_result['matches_processed'],
                    'log_id': result['log_id']
                }
            else:
                logger.warning(f"比分赔率数据爬取失败: {score_result['error']}")
                return {
                    'success': True,
                    'message': f'成功爬取{result["matches_processed"]}场比赛的基本数据，但比分赔率爬取失败',
                    'matches_found': result['matches_found'],
                    'matches_processed': result['matches_processed'],
                    'score_odds_error': score_result['error'],
                    'log_id': result['log_id']
                }
        else:
            logger.error(f"增强版竞彩足球完整数据爬取失败: {result['error']}")
            return {
                'success': False,
                'message': f'完整数据爬取失败: {result["error"]}',
                'error': result['error']
            }
            
    except Exception as e:
        logger.error(f"增强版竞彩足球完整数据爬取任务执行失败: {e}")
        
        # 重试机制
        if self.request.retries < self.max_retries:
            logger.info(f"任务重试 {self.request.retries + 1}/{self.max_retries}")
            raise self.retry(countdown=60 * (2 ** self.request.retries))
        else:
            logger.error(f"任务重试次数已达上限，放弃执行")
            return {
                'success': False,
                'message': f'任务执行失败: {str(e)}',
                'error': str(e)
            }

def main():
    """主函数"""
    print("🚀 增强版竞彩足球爬虫任务")
    print("=" * 60)
    
    # 测试基本数据爬取
    print("1️⃣ 测试基本数据爬取...")
    result1 = scrape_enhanced_jczq_data_task.delay()
    print(f"基本数据爬取任务ID: {result1.id}")
    
    # 测试比分赔率数据爬取
    print("\n2️⃣ 测试比分赔率数据爬取...")
    result2 = scrape_enhanced_jczq_score_odds_task.delay()
    print(f"比分赔率数据爬取任务ID: {result2.id}")
    
    # 测试完整数据爬取
    print("\n3️⃣ 测试完整数据爬取...")
    result3 = scrape_enhanced_jczq_complete_task.delay()
    print(f"完整数据爬取任务ID: {result3.id}")
    
    print("\n🎯 增强版竞彩足球爬虫任务创建完成！")

if __name__ == "__main__":
    main()
