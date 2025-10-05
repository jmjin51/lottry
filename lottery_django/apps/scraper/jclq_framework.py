#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
竞彩篮球爬虫框架
为将来数据可用时做准备
"""

import sys
import os
import django
from datetime import datetime, timezone
import time
import requests
from bs4 import BeautifulSoup
import re
import json
import logging

# 设置Django环境
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'lottery_django.settings')
django.setup()

from apps.scraper.models import JclqMatch, ScrapingLog
from django.db import transaction

logger = logging.getLogger(__name__)

class JclqFramework:
    """竞彩篮球爬虫框架"""
    
    def __init__(self):
        self.base_url = "https://trade.500.com"
        self.jclq_url = f"{self.base_url}/jclq/"
        self.session = requests.Session()
        
        # 设置请求头
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
            'Sec-Fetch-Dest': 'document',
            'Sec-Fetch-Mode': 'navigate',
            'Sec-Fetch-Site': 'none',
            'Cache-Control': 'max-age=0'
        })
    
    def check_data_availability(self):
        """检查数据可用性"""
        try:
            logger.info("检查竞彩篮球数据可用性...")
            
            # 获取页面内容
            response = self._make_request(self.jclq_url)
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # 查找比赛表格
            tables = soup.find_all('table', class_='bet-tb')
            logger.info(f"找到{len(tables)}个bet-tb表格")
            
            # 检查是否有比赛数据
            matches_found = 0
            for table in tables:
                if table.get('id') == 'betTbThead':
                    continue
                    
                rows = table.find_all('tr')
                for row in rows:
                    cells = row.find_all('td')
                    if len(cells) >= 6:
                        match_number = cells[0].get_text(strip=True)
                        if match_number and match_number.startswith('周'):
                            matches_found += 1
            
            logger.info(f"检查完成，找到{matches_found}场比赛")
            
            return {
                'available': matches_found > 0,
                'matches_count': matches_found,
                'message': f"找到{matches_found}场比赛" if matches_found > 0 else "暂无比赛数据"
            }
            
        except Exception as e:
            logger.error(f"检查数据可用性失败: {e}")
            return {
                'available': False,
                'matches_count': 0,
                'message': f"检查失败: {e}"
            }
    
    def scrape_jclq_data(self, date=None):
        """爬取竞彩篮球数据"""
        log_entry = ScrapingLog.objects.create(
            target_type='jclq',
            status='running',
            started_at=datetime.now()
        )

        try:
            logger.info(f"开始爬取竞彩篮球数据，日期: {date}")

            # 构建URL
            url = self.jclq_url
            if date:
                url = f"{url}?date={date}"

            # 获取页面内容
            response = self._make_request(url)
            soup = BeautifulSoup(response.content, 'html.parser')

            # 解析比赛数据
            matches_data = self._parse_jclq_page(soup)

            # 处理比赛数据
            processed_matches = 0
            for match_data in matches_data:
                try:
                    match = self._process_jclq_match_data(match_data)
                    if match:
                        processed_matches += 1
                except Exception as e:
                    logger.error(f"处理竞彩篮球比赛数据失败: {e}")
                    continue

            # 更新日志
            log_entry.matches_found = len(matches_data)
            log_entry.status = 'completed' if processed_matches > 0 else 'failed'
            log_entry.completed_at = datetime.now()
            log_entry.save()

            logger.info(f"竞彩篮球爬取完成: 发现{len(matches_data)}场比赛, 处理{processed_matches}场")

            return {
                'success': True,
                'date': date,
                'matches_found': len(matches_data),
                'matches_processed': processed_matches,
                'log_id': log_entry.id
            }

        except Exception as e:
            logger.error(f"竞彩篮球爬取失败: {e}")
            log_entry.status = 'failed'
            log_entry.error_message = str(e)
            log_entry.completed_at = datetime.now()
            log_entry.save()

            return {
                'success': False,
                'error': str(e),
                'log_id': log_entry.id
            }
    
    def _make_request(self, url, timeout=30):
        """发送HTTP请求"""
        try:
            response = self.session.get(url, timeout=timeout)
            response.raise_for_status()
            return response
        except Exception as e:
            logger.error(f"请求失败: {e}")
            raise
    
    def _parse_jclq_page(self, soup):
        """解析竞彩篮球页面"""
        matches_data = []

        try:
            # 查找比赛表格
            tables = soup.find_all('table', class_='bet-tb')
            logger.info(f"找到{len(tables)}个bet-tb表格")
            
            for table in tables:
                if table.get('id') == 'betTbThead':
                    continue
                    
                rows = table.find_all('tr')
                logger.info(f"表格有{len(rows)}行数据")
                
                # 解析每一行
                for row in rows:
                    match_data = self._parse_jclq_match_row(row)
                    if match_data:
                        matches_data.append(match_data)

            logger.info(f"解析竞彩篮球页面完成，找到{len(matches_data)}场比赛")

        except Exception as e:
            logger.error(f"解析竞彩篮球页面失败: {e}")

        return matches_data
    
    def _parse_jclq_match_row(self, row):
        """解析竞彩篮球比赛数据行"""
        try:
            cells = row.find_all('td')
            if len(cells) < 6:
                return None
            
            # 只处理有效的比赛编号
            match_number = cells[0].get_text(strip=True)
            if not match_number or not match_number.startswith('周'):
                return None
            
            match_data = {
                'match_number': match_number,
                'league_name': cells[1].get_text(strip=True),
                'match_time': cells[2].get_text(strip=True),
                'teams': cells[3].get_text(strip=True),
                'home_team': '',
                'away_team': '',
                'handicap': '',
                'total_score': '',
                'win_odds': None,
                'lose_odds': None,
                'big_odds': None,
                'small_odds': None
            }
            
            # 解析主队和客队名称
            teams_text = cells[3].get_text(strip=True)
            if 'VS' in teams_text:
                parts = teams_text.split('VS')
                if len(parts) == 2:
                    home_team = parts[0].strip()
                    away_team = parts[1].strip()
                    
                    # 清理队伍名称中的括号内容
                    home_team = re.sub(r'\[.*?\]', '', home_team).strip()
                    away_team = re.sub(r'\[.*?\]', '', away_team).strip()
                    
                    match_data['home_team'] = home_team
                    match_data['away_team'] = away_team
            
            # 解析让分和总分
            if len(cells) > 4:
                handicap_text = cells[4].get_text(strip=True)
                if handicap_text and handicap_text != '---':
                    match_data['handicap'] = handicap_text
            
            # 解析赔率信息
            self._parse_jclq_odds(row, match_data)
            
            return match_data
            
        except Exception as e:
            logger.error(f"解析竞彩篮球比赛数据行失败: {e}")
            return None
    
    def _parse_jclq_odds(self, row, match_data):
        """解析竞彩篮球赔率"""
        try:
            cells = row.find_all('td')
            
            # 从第5个单元格开始查找赔率
            for i in range(5, min(len(cells), 15)):
                cell_text = cells[i].get_text(strip=True)
                
                # 查找胜平负赔率
                if self._is_basic_odds_cell(cell_text):
                    odds = self._parse_basic_odds(cell_text)
                    if odds:
                        match_data.update(odds)
                        break
            
            # 查找大小分赔率
            for i in range(6, min(len(cells), 15)):
                cell_text = cells[i].get_text(strip=True)
                
                if self._is_total_score_odds_cell(cell_text):
                    total_odds = self._parse_total_score_odds(cell_text)
                    if total_odds:
                        match_data.update(total_odds)
                        break
            
        except Exception as e:
            logger.error(f"解析竞彩篮球赔率失败: {e}")
    
    def _is_basic_odds_cell(self, cell_text):
        """判断是否是基本赔率单元格"""
        try:
            if not cell_text or len(cell_text) < 5:
                return False
            
            # 查找胜平负赔率模式
            odds_count = len(re.findall(r'\d+\.\d+', cell_text))
            if odds_count >= 2:  # 至少2个赔率值
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"判断基本赔率单元格失败: {e}")
            return False
    
    def _is_total_score_odds_cell(self, cell_text):
        """判断是否是大小分赔率单元格"""
        try:
            if not cell_text or len(cell_text) < 5:
                return False
            
            # 查找大小分相关关键词
            total_score_keywords = ['大', '小', '分', '总分']
            if any(keyword in cell_text for keyword in total_score_keywords):
                return True
            
            # 查找数字模式
            odds_count = len(re.findall(r'\d+\.\d+', cell_text))
            if odds_count >= 2:
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"判断大小分赔率单元格失败: {e}")
            return False
    
    def _parse_basic_odds(self, cell_text):
        """解析基本赔率（胜负）"""
        odds = {}
        
        try:
            # 提取所有数字
            numbers = re.findall(r'\d+\.\d+', cell_text)
            
            if len(numbers) >= 2:
                odds['win_odds'] = float(numbers[0])
                odds['lose_odds'] = float(numbers[1])
                logger.info(f"解析基本赔率: 胜{odds['win_odds']}, 负{odds['lose_odds']}")
            
            return odds
            
        except Exception as e:
            logger.error(f"解析基本赔率失败: {e}")
            return {}
    
    def _parse_total_score_odds(self, cell_text):
        """解析大小分赔率"""
        odds = {}
        
        try:
            # 提取所有数字
            numbers = re.findall(r'\d+\.\d+', cell_text)
            
            if len(numbers) >= 2:
                odds['big_odds'] = float(numbers[0])
                odds['small_odds'] = float(numbers[1])
                logger.info(f"解析大小分赔率: 大{odds['big_odds']}, 小{odds['small_odds']}")
            
            return odds
            
        except Exception as e:
            logger.error(f"解析大小分赔率失败: {e}")
            return {}
    
    def _process_jclq_match_data(self, match_data):
        """处理竞彩篮球比赛数据"""
        try:
            from django.db import transaction
            
            with transaction.atomic():
                # 解析比赛时间
                match_time = self._parse_match_time(match_data['match_time'])
                
                # 查找现有比赛记录
                try:
                    match = JclqMatch.objects.get(
                        match_number=match_data['match_number'],
                        match_date=match_time.date() if match_time else datetime.now().date()
                    )
                    
                    # 更新比赛信息
                    match.league_name = match_data['league_name']
                    match.home_team = match_data['home_team']
                    match.away_team = match_data['away_team']
                    match.match_time = match_time or datetime.now()
                    match.handicap = match_data.get('handicap', '')
                    match.total_score = match_data.get('total_score', '')
                    match.win_odds = match_data.get('win_odds')
                    match.lose_odds = match_data.get('lose_odds')
                    match.big_odds = match_data.get('big_odds')
                    match.small_odds = match_data.get('small_odds')
                    match.save()
                    
                    logger.info(f"更新竞彩篮球比赛: {match.match_number} - {match.home_team} vs {match.away_team}")
                    return match
                    
                except JclqMatch.DoesNotExist:
                    # 如果比赛不存在，创建新记录
                    match = JclqMatch.objects.create(
                        match_number=match_data['match_number'],
                        league_name=match_data['league_name'],
                        home_team=match_data['home_team'],
                        away_team=match_data['away_team'],
                        match_time=match_time or datetime.now(),
                        match_date=match_time.date() if match_time else datetime.now().date(),
                        handicap=match_data.get('handicap', ''),
                        total_score=match_data.get('total_score', ''),
                        win_odds=match_data.get('win_odds'),
                        lose_odds=match_data.get('lose_odds'),
                        big_odds=match_data.get('big_odds'),
                        small_odds=match_data.get('small_odds'),
                        status='upcoming'
                    )
                    
                    logger.info(f"创建新竞彩篮球比赛: {match.match_number} - {match.home_team} vs {match.away_team}")
                    return match
                
        except Exception as e:
            logger.error(f"处理竞彩篮球比赛数据失败: {e}")
            return None
    
    def _parse_match_time(self, time_text):
        """解析比赛时间"""
        try:
            # 格式如 "09-25 00:45"
            time_match = re.search(r'(\d{2}-\d{2})\s+(\d{2}:\d{2})', time_text)
            if time_match:
                month_day = time_match.group(1)
                time_str = time_match.group(2)
                
                # 假设是当前年份
                current_year = datetime.now().year
                full_time_str = f"{current_year}-{month_day} {time_str}"
                
                return datetime.strptime(full_time_str, "%Y-%m-%d %H:%M")
            
            return datetime.now()
            
        except Exception as e:
            logger.error(f"解析比赛时间失败: {e}")
            return datetime.now()
    
    def export_jclq_data(self, output_file=None):
        """导出竞彩篮球数据"""
        try:
            if not output_file:
                output_file = r"D:\jclq_framework_data.txt"
            
            # 获取所有竞彩篮球比赛
            matches = JclqMatch.objects.all().order_by('-created_at')
            
            with open(output_file, 'w', encoding='utf-8') as f:
                f.write("竞彩篮球框架数据\n")
                f.write("=" * 80 + "\n")
                f.write(f"导出时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write(f"总比赛数: {len(matches)}\n")
                f.write("=" * 80 + "\n\n")
                
                for i, match in enumerate(matches, 1):
                    f.write(f"【比赛 {i}】\n")
                    f.write(f"比赛编号: {match.match_number}\n")
                    f.write(f"联赛名称: {match.league_name}\n")
                    f.write(f"主队: {match.home_team}\n")
                    f.write(f"客队: {match.away_team}\n")
                    f.write(f"比赛时间: {match.match_time}\n")
                    f.write(f"让分: {match.handicap or '无'}\n")
                    f.write(f"预设总分: {match.total_score or '无'}\n")
                    f.write(f"胜赔率: {match.win_odds or '无'}\n")
                    f.write(f"负赔率: {match.lose_odds or '无'}\n")
                    f.write(f"大分赔率: {match.big_odds or '无'}\n")
                    f.write(f"小分赔率: {match.small_odds or '无'}\n")
                    f.write("-" * 80 + "\n\n")
            
            logger.info(f"竞彩篮球数据已导出到: {output_file}")
            return output_file
            
        except Exception as e:
            logger.error(f"导出竞彩篮球数据失败: {e}")
            return None

def main():
    """主函数"""
    print("🏀 竞彩篮球爬虫框架")
    print("=" * 60)
    
    framework = JclqFramework()
    
    # 检查数据可用性
    print("1️⃣ 检查数据可用性...")
    availability = framework.check_data_availability()
    
    if availability['available']:
        print(f"✅ 数据可用: {availability['message']}")
        
        # 爬取数据
        print("\n2️⃣ 爬取竞彩篮球数据...")
        result = framework.scrape_jclq_data()
        
        if result['success']:
            print(f"✅ 竞彩篮球数据爬取成功: 发现{result['matches_found']}场比赛, 处理{result['matches_processed']}场")
            
            # 导出数据
            print("\n3️⃣ 导出竞彩篮球数据...")
            output_file = framework.export_jclq_data()
            if output_file:
                print(f"✅ 数据已导出到: {output_file}")
            else:
                print("❌ 数据导出失败")
        else:
            print(f"❌ 竞彩篮球数据爬取失败: {result['error']}")
    else:
        print(f"ℹ️ 数据暂不可用: {availability['message']}")
        print("💡 框架已准备就绪，等官方数据发布后即可使用")
    
    print("\n🎯 竞彩篮球爬虫框架完成！")

if __name__ == "__main__":
    main()
