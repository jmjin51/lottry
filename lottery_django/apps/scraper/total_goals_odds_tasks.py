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
from apps.scraper.total_goals_odds_scraper import TotalGoalsOddsScraper
from apps.scraper.models import ScrapingLog

logger = logging.getLogger(__name__)

@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def scrape_total_goals_odds_task(self, date=None):
    """进球数赔率数据爬取任务"""
    try:
        logger.info(f"开始执行进球数赔率数据爬取任务，日期: {date}")
        
        # 创建爬虫实例
        scraper = TotalGoalsOddsScraper()
        
        # 执行爬取
        result = scraper.scrape_total_goals_odds(date)
        
        if result['success']:
            logger.info(f"进球数赔率数据爬取成功: 发现{result['matches_found']}场比赛, 处理{result['matches_processed']}场")
            return {
                'success': True,
                'message': f'成功爬取{result["matches_processed"]}场比赛的进球数赔率数据',
                'matches_found': result['matches_found'],
                'matches_processed': result['matches_processed'],
                'log_id': result['log_id']
            }
        else:
            logger.error(f"进球数赔率数据爬取失败: {result['error']}")
            return {
                'success': False,
                'message': f'爬取失败: {result["error"]}',
                'error': result['error']
            }
            
    except Exception as e:
        logger.error(f"进球数赔率数据爬取任务执行失败: {e}")
        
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
def export_total_goals_odds_task(self, output_file=None):
    """导出进球数赔率数据任务"""
    try:
        logger.info("开始执行导出进球数赔率数据任务")
        
        # 创建爬虫实例
        scraper = TotalGoalsOddsScraper()
        
        # 执行导出
        result_file = scraper.export_goals_odds_data(output_file)
        
        if result_file:
            logger.info(f"进球数赔率数据导出成功: {result_file}")
            return {
                'success': True,
                'message': f'成功导出进球数赔率数据到: {result_file}',
                'output_file': result_file
            }
        else:
            logger.error("进球数赔率数据导出失败")
            return {
                'success': False,
                'message': '导出失败',
                'error': '导出失败'
            }
            
    except Exception as e:
        logger.error(f"导出进球数赔率数据任务执行失败: {e}")
        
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
def scrape_and_export_total_goals_odds_task(self, date=None, output_file=None):
    """爬取并导出进球数赔率数据任务"""
    try:
        logger.info(f"开始执行爬取并导出进球数赔率数据任务，日期: {date}")
        
        # 创建爬虫实例
        scraper = TotalGoalsOddsScraper()
        
        # 执行爬取
        scrape_result = scraper.scrape_total_goals_odds(date)
        
        if scrape_result['success']:
            logger.info(f"进球数赔率数据爬取成功: 发现{scrape_result['matches_found']}场比赛, 处理{scrape_result['matches_processed']}场")
            
            # 执行导出
            export_result = scraper.export_goals_odds_data(output_file)
            
            if export_result:
                logger.info(f"进球数赔率数据导出成功: {export_result}")
                return {
                    'success': True,
                    'message': f'成功爬取{scrape_result["matches_processed"]}场比赛的进球数赔率数据并导出到: {export_result}',
                    'matches_found': scrape_result['matches_found'],
                    'matches_processed': scrape_result['matches_processed'],
                    'output_file': export_result,
                    'log_id': scrape_result['log_id']
                }
            else:
                logger.warning("进球数赔率数据导出失败")
                return {
                    'success': True,
                    'message': f'成功爬取{scrape_result["matches_processed"]}场比赛的进球数赔率数据，但导出失败',
                    'matches_found': scrape_result['matches_found'],
                    'matches_processed': scrape_result['matches_processed'],
                    'export_error': '导出失败',
                    'log_id': scrape_result['log_id']
                }
        else:
            logger.error(f"进球数赔率数据爬取失败: {scrape_result['error']}")
            return {
                'success': False,
                'message': f'爬取失败: {scrape_result["error"]}',
                'error': scrape_result['error']
            }
            
    except Exception as e:
        logger.error(f"爬取并导出进球数赔率数据任务执行失败: {e}")
        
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
    print("⚽ 进球数赔率爬虫任务")
    print("=" * 60)
    
    # 测试爬取任务
    print("1️⃣ 测试爬取任务...")
    result1 = scrape_total_goals_odds_task.delay()
    print(f"爬取任务ID: {result1.id}")
    
    # 测试导出任务
    print("\n2️⃣ 测试导出任务...")
    result2 = export_total_goals_odds_task.delay()
    print(f"导出任务ID: {result2.id}")
    
    # 测试爬取并导出任务
    print("\n3️⃣ 测试爬取并导出任务...")
    result3 = scrape_and_export_total_goals_odds_task.delay()
    print(f"爬取并导出任务ID: {result3.id}")
    
    print("\n🎯 进球数赔率爬虫任务创建完成！")

if __name__ == "__main__":
    main()
