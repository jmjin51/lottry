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
from apps.scraper.jclq_scraper import JclqScraper
from apps.scraper.models import ScrapingLog

logger = logging.getLogger(__name__)

@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def scrape_jclq_enhanced_task(self, date=None):
    """竞彩篮球数据爬取任务"""
    try:
        logger.info(f"开始执行竞彩篮球数据爬取任务，日期: {date}")
        
        # 创建爬虫实例
        scraper = JclqScraper()
        
        # 执行爬取
        result = scraper.scrape_jclq_data(date)
        
        if result['success']:
            logger.info(f"竞彩篮球数据爬取成功: 发现{result['matches_found']}场比赛, 处理{result['matches_processed']}场")
            return {
                'success': True,
                'message': f'成功爬取{result["matches_processed"]}场比赛的竞彩篮球数据',
                'matches_found': result['matches_found'],
                'matches_processed': result['matches_processed'],
                'log_id': result['log_id']
            }
        else:
            logger.error(f"竞彩篮球数据爬取失败: {result['error']}")
            return {
                'success': False,
                'message': f'爬取失败: {result["error"]}',
                'error': result['error']
            }
            
    except Exception as e:
        logger.error(f"竞彩篮球数据爬取任务执行失败: {e}")
        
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
def export_jclq_enhanced_task(self, output_file=None):
    """导出竞彩篮球数据任务"""
    try:
        logger.info("开始执行导出竞彩篮球数据任务")
        
        # 创建爬虫实例
        scraper = JclqScraper()
        
        # 执行导出
        result_file = scraper.export_jclq_data(output_file)
        
        if result_file:
            logger.info(f"竞彩篮球数据导出成功: {result_file}")
            return {
                'success': True,
                'message': f'成功导出竞彩篮球数据到: {result_file}',
                'output_file': result_file
            }
        else:
            logger.error("竞彩篮球数据导出失败")
            return {
                'success': False,
                'message': '导出失败',
                'error': '导出失败'
            }
            
    except Exception as e:
        logger.error(f"导出竞彩篮球数据任务执行失败: {e}")
        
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
def scrape_and_export_jclq_enhanced_task(self, date=None, output_file=None):
    """爬取并导出竞彩篮球数据任务"""
    try:
        logger.info(f"开始执行爬取并导出竞彩篮球数据任务，日期: {date}")
        
        # 创建爬虫实例
        scraper = JclqScraper()
        
        # 执行爬取
        scrape_result = scraper.scrape_jclq_data(date)
        
        if scrape_result['success']:
            logger.info(f"竞彩篮球数据爬取成功: 发现{scrape_result['matches_found']}场比赛, 处理{scrape_result['matches_processed']}场")
            
            # 执行导出
            export_result = scraper.export_jclq_data(output_file)
            
            if export_result:
                logger.info(f"竞彩篮球数据导出成功: {export_result}")
                return {
                    'success': True,
                    'message': f'成功爬取{scrape_result["matches_processed"]}场比赛的竞彩篮球数据并导出到: {export_result}',
                    'matches_found': scrape_result['matches_found'],
                    'matches_processed': scrape_result['matches_processed'],
                    'output_file': export_result,
                    'log_id': scrape_result['log_id']
                }
            else:
                logger.warning("竞彩篮球数据导出失败")
                return {
                    'success': True,
                    'message': f'成功爬取{scrape_result["matches_processed"]}场比赛的竞彩篮球数据，但导出失败',
                    'matches_found': scrape_result['matches_found'],
                    'matches_processed': scrape_result['matches_processed'],
                    'export_error': '导出失败',
                    'log_id': scrape_result['log_id']
                }
        else:
            logger.error(f"竞彩篮球数据爬取失败: {scrape_result['error']}")
            return {
                'success': False,
                'message': f'爬取失败: {scrape_result["error"]}',
                'error': scrape_result['error']
            }
            
    except Exception as e:
        logger.error(f"爬取并导出竞彩篮球数据任务执行失败: {e}")
        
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
def scrape_jclq_latest_7_days_enhanced_task(self):
    """爬取竞彩篮球最新7天数据任务"""
    try:
        logger.info("开始执行竞彩篮球最新7天数据爬取任务")
        
        import requests
        from bs4 import BeautifulSoup
        import re
        from datetime import datetime, timedelta
        
        # 创建爬虫实例
        scraper = JclqScraper()
        
        # 获取可用日期列表
        url = "https://trade.500.com/jclq/"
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
        failed_count = 0
        total_matches = 0
        
        for i, date in enumerate(target_dates):
            try:
                logger.info(f"爬取第{i+1}天数据: {date}")
                result = scraper.scrape_jclq_data(date)
                
                if result['success']:
                    success_count += 1
                    total_matches += result['matches_processed']
                    results.append({
                        'date': date,
                        'success': True,
                        'matches_processed': result['matches_processed']
                    })
                else:
                    failed_count += 1
                    results.append({
                        'date': date,
                        'success': False,
                        'error': result.get('error', '未知错误')
                    })
                
                # 避免请求过于频繁
                time.sleep(2)
                
            except Exception as e:
                logger.error(f"爬取日期{date}失败: {e}")
                failed_count += 1
                results.append({
                    'date': date,
                    'success': False,
                    'error': str(e)
                })
        
        logger.info(f"竞彩篮球最新7天数据爬取完成: 成功{success_count}天, 失败{failed_count}天, 总比赛{total_matches}场")
        
        return {
            'success': True,
            'message': f'成功爬取{success_count}天的竞彩篮球数据，共{total_matches}场比赛',
            'success_count': success_count,
            'failed_count': failed_count,
            'total_matches': total_matches,
            'results': results
        }
        
    except Exception as e:
        logger.error(f"竞彩篮球最新7天数据爬取任务执行失败: {e}")
        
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
    print("🏀 竞彩篮球爬虫任务")
    print("=" * 60)
    
    # 测试爬取任务
    print("1️⃣ 测试爬取任务...")
    result1 = scrape_jclq_enhanced_task.delay()
    print(f"爬取任务ID: {result1.id}")
    
    # 测试导出任务
    print("\n2️⃣ 测试导出任务...")
    result2 = export_jclq_enhanced_task.delay()
    print(f"导出任务ID: {result2.id}")
    
    # 测试爬取并导出任务
    print("\n3️⃣ 测试爬取并导出任务...")
    result3 = scrape_and_export_jclq_enhanced_task.delay()
    print(f"爬取并导出任务ID: {result3.id}")
    
    # 测试最新7天任务
    print("\n4️⃣ 测试最新7天任务...")
    result4 = scrape_jclq_latest_7_days_enhanced_task.delay()
    print(f"最新7天任务ID: {result4.id}")
    
    print("\n🎯 竞彩篮球爬虫任务创建完成！")

if __name__ == "__main__":
    main()
