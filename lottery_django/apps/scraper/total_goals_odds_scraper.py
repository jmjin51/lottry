#!/usr/bin/env python
# -*- coding: utf-8 -*-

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
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'lottery_django.settings')
django.setup()

from apps.scraper.models import JczqMatch, ScrapingLog
from django.db import transaction

logger = logging.getLogger(__name__)

class TotalGoalsOddsScraper:
    """进球数赔率爬虫"""
    
    def __init__(self):
        self.base_url = "https://trade.500.com"
        self.goals_odds_url = f"{self.base_url}/jczq/?playid=270&g=2"  # 进球数赔率页面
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
    
    def scrape_total_goals_odds(self, date=None):
        """爬取进球数赔率数据"""
        log_entry = ScrapingLog.objects.create(
            target_type='total_goals_odds',
            status='running',
            started_at=datetime.now()
        )

        try:
            logger.info(f"开始爬取进球数赔率数据，日期: {date}")

            # 构建URL
            url = self.goals_odds_url
            if date:
                url = f"{url}&date={date}"

            # 获取页面内容
            response = self._make_request(url)
            soup = BeautifulSoup(response.content, 'html.parser')

            # 解析进球数赔率数据
            matches_data = self._parse_total_goals_odds_page(soup)

            # 处理比赛数据
            processed_matches = 0
            for match_data in matches_data:
                try:
                    match = self._process_total_goals_odds_data(match_data)
                    if match:
                        processed_matches += 1
                except Exception as e:
                    logger.error(f"处理进球数赔率数据失败: {e}")
                    continue

            # 更新日志
            log_entry.matches_found = len(matches_data)
            log_entry.status = 'completed' if processed_matches > 0 else 'failed'
            log_entry.completed_at = datetime.now()
            log_entry.save()

            logger.info(f"进球数赔率爬取完成: 发现{len(matches_data)}场比赛, 处理{processed_matches}场")

            return {
                'success': True,
                'date': date,
                'matches_found': len(matches_data),
                'matches_processed': processed_matches,
                'log_id': log_entry.id
            }

        except Exception as e:
            logger.error(f"进球数赔率爬取失败: {e}")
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
    
    def _parse_total_goals_odds_page(self, soup):
        """解析进球数赔率页面"""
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
                    match_data = self._parse_total_goals_odds_row(row)
                    if match_data:
                        matches_data.append(match_data)

            logger.info(f"解析进球数赔率页面完成，找到{len(matches_data)}场比赛")

        except Exception as e:
            logger.error(f"解析进球数赔率页面失败: {e}")

        return matches_data
    
    def _parse_total_goals_odds_row(self, row):
        """解析进球数赔率数据行"""
        try:
            cells = row.find_all('td')
            if len(cells) < 7:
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
                'total_goals_odds': {}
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
            
            # 解析进球数赔率 - 从第4个单元格开始
            for i in range(4, min(len(cells), 20)):
                cell_text = cells[i].get_text(strip=True)
                
                # 查找进球数赔率模式
                if self._is_goals_odds_cell(cell_text):
                    # 使用优化的解析方法
                    goals_odds = self._parse_goals_odds_enhanced(cell_text)
                    if goals_odds:
                        match_data['total_goals_odds'] = goals_odds
                        break
            
            return match_data
            
        except Exception as e:
            logger.error(f"解析进球数赔率数据行失败: {e}")
            return None
    
    def _is_goals_odds_cell(self, cell_text):
        """判断是否是进球数赔率单元格"""
        try:
            # 进球数赔率特征：
            # 1. 包含数字和赔率
            # 2. 可能包含"0球"、"1球"、"2球"等关键词
            # 3. 包含多个赔率值
            # 4. 纯数字格式，如"23.007.704.403.504.106.2011.0014.00"
            
            if not cell_text or len(cell_text) < 10:
                return False
            
            # 检查是否包含进球数相关关键词
            goals_keywords = ['球', '0球', '1球', '2球', '3球', '4球', '5球', '6球', '7球']
            if any(keyword in cell_text for keyword in goals_keywords):
                return True
            
            # 检查是否包含多个赔率值（纯数字格式）
            odds_count = len(re.findall(r'\d+\.\d+', cell_text))
            if odds_count >= 4:  # 至少4个赔率值，可能是进球数赔率
                return True
            
            # 检查是否是纯数字格式，如"23.007.704.403.504.106.2011.0014.00"
            if re.match(r'^[\d\.]+$', cell_text) and len(cell_text) > 20:
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"判断进球数赔率单元格失败: {e}")
            return False
    
    def _parse_goals_odds_enhanced(self, cell_text):
        """优化的进球数赔率解析"""
        goals_odds = {}
        
        try:
            logger.info(f"解析进球数赔率文本: {cell_text[:100]}...")
            
            # 方法1: 处理标准格式 "0球 12.00 1球 8.50 2球 6.00"
            pattern1 = r'(\d+)球\s+(\d+\.\d+)'
            matches1 = re.findall(pattern1, cell_text)
            
            for goals, odds in matches1:
                try:
                    goals_key = f"{goals}球"
                    odds_value = float(odds)
                    
                    if self._is_valid_goals_odds(goals_key, odds_value):
                        goals_odds[goals_key] = odds_value
                        logger.info(f"标准格式找到: {goals_key} = {odds_value}")
                except ValueError:
                    continue
            
            # 方法2: 处理连续格式 "0球12.001球8.502球6.00"
            if not goals_odds:
                goals_odds = self._parse_continuous_goals_odds(cell_text)
            
            # 方法3: 处理纯数字格式 "23.007.704.403.504.106.2011.0014.00"
            if not goals_odds:
                goals_odds = self._parse_pure_numbers_goals_odds(cell_text)
            
            # 方法4: 处理混合格式
            if not goals_odds:
                goals_odds = self._parse_mixed_goals_odds(cell_text)
            
            return goals_odds
            
        except Exception as e:
            logger.error(f"解析进球数赔率失败: {e}")
            return {}
    
    def _parse_continuous_goals_odds(self, cell_text):
        """解析连续格式的进球数赔率"""
        goals_odds = {}
        
        try:
            # 处理连续格式如 "0球12.001球8.502球6.00"
            # 使用更精确的正则表达式
            pattern = r'(\d+)球(\d+\.\d+)'
            matches = re.findall(pattern, cell_text)
            
            for goals, odds in matches:
                try:
                    # 构建正确的进球数格式
                    goals_key = f"{goals}球"
                    odds_value = float(odds)
                    
                    # 验证进球数格式
                    if self._is_valid_goals_odds(goals_key, odds_value):
                        goals_odds[goals_key] = odds_value
                        logger.info(f"连续格式找到: {goals_key} = {odds_value}")
                except ValueError:
                    continue
            
            return goals_odds
            
        except Exception as e:
            logger.error(f"解析连续格式失败: {e}")
            return {}
    
    def _parse_mixed_goals_odds(self, cell_text):
        """解析混合格式的进球数赔率"""
        goals_odds = {}
        
        try:
            # 处理混合格式，包含"大球"、"小球"等
            # 先提取所有进球数和赔率对
            goals_pattern = r'(\d+)球'
            odds_pattern = r'(\d+\.\d+)'
            
            goals_list = re.findall(goals_pattern, cell_text)
            odds_list = re.findall(odds_pattern, cell_text)
            
            # 尝试匹配进球数和赔率
            for i, goals in enumerate(goals_list):
                if i < len(odds_list):
                    try:
                        goals_key = f"{goals}球"
                        odds_value = float(odds_list[i])
                        
                        if self._is_valid_goals_odds(goals_key, odds_value):
                            goals_odds[goals_key] = odds_value
                            logger.info(f"混合格式找到: {goals_key} = {odds_value}")
                    except ValueError:
                        continue
            
            # 处理特殊格式如"大球"、"小球"
            special_odds = self._parse_special_goals_odds(cell_text)
            goals_odds.update(special_odds)
            
            return goals_odds
            
        except Exception as e:
            logger.error(f"解析混合格式失败: {e}")
            return {}
    
    def _parse_pure_numbers_goals_odds(self, cell_text):
        """解析纯数字格式的进球数赔率"""
        goals_odds = {}
        
        try:
            # 处理纯数字格式如 "23.007.704.403.504.106.2011.0014.00"
            # 这种格式需要特殊处理，因为数字是连续排列的
            
            # 方法1: 尝试按标准格式解析（有空格分隔）
            if ' ' in cell_text:
                numbers = re.findall(r'\d+\.\d+', cell_text)
                if len(numbers) >= 8:
                    goals_labels = ['0球', '1球', '2球', '3球', '4球', '5球', '6球', '7+球']
                    for i, (label, num) in enumerate(zip(goals_labels, numbers)):
                        try:
                            odds_value = float(num)
                            if 1.0 <= odds_value <= 1000.0:
                                goals_odds[label] = odds_value
                                logger.info(f"标准格式找到: {label} = {odds_value}")
                        except ValueError:
                            continue
                    return goals_odds
            
            # 方法2: 处理连续格式 "23.007.704.403.504.106.2011.0014.00"
            # 需要手动分割连续的数字
            goals_odds = self._parse_continuous_goals_numbers(cell_text)
            if goals_odds:
                return goals_odds
            
            # 方法3: 回退到原来的方法
            numbers = re.findall(r'\d+\.\d+', cell_text)
            if len(numbers) >= 4:
                goals_labels = ['0球', '1球', '2球', '3球']
                for i, (label, num) in enumerate(zip(goals_labels, numbers)):
                    try:
                        odds_value = float(num)
                        if 1.0 <= odds_value <= 1000.0:
                            goals_odds[label] = odds_value
                            logger.info(f"回退格式找到: {label} = {odds_value}")
                    except ValueError:
                        continue
            
            return goals_odds
            
        except Exception as e:
            logger.error(f"解析纯数字格式失败: {e}")
            return {}
    
    def _parse_continuous_goals_numbers(self, cell_text):
        """解析连续格式的进球数赔率数字"""
        goals_odds = {}
        
        try:
            # 处理连续格式如 "23.007.704.403.504.106.2011.0014.00"
            # 需要按照固定模式分割：每个赔率都是X.XX格式
            
            # 使用更精确的正则表达式来分割连续的数字
            # 匹配模式：数字.数字数字.数字数字.数字数字.数字数字.数字数字.数字数字.数字数字.数字数字
            pattern = r'(\d+\.\d{2})(\d+\.\d{2})(\d+\.\d{2})(\d+\.\d{2})(\d+\.\d{2})(\d+\.\d{2})(\d+\.\d{2})(\d+\.\d{2})'
            match = re.search(pattern, cell_text)
            
            if match:
                numbers = match.groups()
                goals_labels = ['0球', '1球', '2球', '3球', '4球', '5球', '6球', '7+球']
                
                for i, (label, num) in enumerate(zip(goals_labels, numbers)):
                    try:
                        odds_value = float(num)
                        if 1.0 <= odds_value <= 1000.0:
                            goals_odds[label] = odds_value
                            logger.info(f"连续格式找到: {label} = {odds_value}")
                    except ValueError:
                        continue
            else:
                # 如果精确匹配失败，尝试更灵活的方法
                # 手动分割连续的数字
                goals_odds = self._manual_split_continuous_numbers(cell_text)
            
            return goals_odds
            
        except Exception as e:
            logger.error(f"解析连续格式失败: {e}")
            return {}
    
    def _manual_split_continuous_numbers(self, cell_text):
        """手动分割连续数字"""
        goals_odds = {}
        
        try:
            # 手动分割连续的数字
            # 例如: "23.007.704.403.504.106.2011.0014.00"
            # 应该分割为: 23.00, 7.70, 4.40, 3.50, 4.10, 6.20, 11.00, 14.00
            
            # 使用更智能的分割方法
            # 查找所有可能的数字模式
            numbers = []
            text = cell_text
            
            # 从右到左分割，因为最后两个数字是完整的
            while len(text) >= 5:  # 至少需要5个字符才能形成一个完整的数字
                # 尝试从末尾提取一个完整的数字
                if text.endswith('.00'):
                    # 处理以.00结尾的情况
                    if len(text) >= 6:
                        num = text[-6:]  # 取最后6个字符，如"14.00"
                        numbers.insert(0, num)
                        text = text[:-6]
                    else:
                        break
                elif '.' in text:
                    # 查找最后一个点号
                    last_dot = text.rfind('.')
                    if last_dot >= 2:  # 确保点号前至少有两个字符
                        num = text[last_dot-2:last_dot+3]  # 取点号前后各2个字符
                        if len(num) == 5 and num.count('.') == 1:
                            numbers.insert(0, num)
                            text = text[:last_dot-2]
                        else:
                            break
                    else:
                        break
                else:
                    break
            
            # 如果找到了8个数字，使用它们
            if len(numbers) >= 8:
                goals_labels = ['0球', '1球', '2球', '3球', '4球', '5球', '6球', '7+球']
                for i, (label, num) in enumerate(zip(goals_labels, numbers[:8])):
                    try:
                        odds_value = float(num)
                        if 1.0 <= odds_value <= 1000.0:
                            goals_odds[label] = odds_value
                            logger.info(f"手动分割找到: {label} = {odds_value}")
                    except ValueError:
                        continue
            
            return goals_odds
            
        except Exception as e:
            logger.error(f"手动分割连续数字失败: {e}")
            return {}
    
    def _parse_special_goals_odds(self, cell_text):
        """解析特殊进球数赔率"""
        special_odds = {}
        
        try:
            # 处理"大球"、"小球"等特殊赔率
            special_patterns = [
                (r'大球(\d+\.\d+)', '大球'),
                (r'小球(\d+\.\d+)', '小球'),
                (r'大(\d+\.\d+)', '大球'),
                (r'小(\d+\.\d+)', '小球')
            ]
            
            for pattern, key in special_patterns:
                matches = re.findall(pattern, cell_text)
                for odds in matches:
                    try:
                        odds_value = float(odds)
                        if 1.0 <= odds_value <= 1000.0:
                            special_odds[key] = odds_value
                            logger.info(f"特殊进球数赔率找到: {key} = {odds_value}")
                    except ValueError:
                        continue
            
            return special_odds
            
        except Exception as e:
            logger.error(f"解析特殊进球数赔率失败: {e}")
            return {}
    
    def _is_valid_goals_odds(self, goals_key, odds_value):
        """验证进球数赔率格式"""
        try:
            # 验证进球数格式
            if not goals_key.endswith('球'):
                return False
            
            # 提取进球数
            goals_str = goals_key[:-1]
            if not goals_str:
                return False
            
            # 处理"7+"的情况
            if goals_str == "7+":
                return True
                
            if not goals_str.isdigit():
                return False
                
            goals_num = int(goals_str)
            if not (0 <= goals_num <= 6):  # 只允许0-6，7+单独处理
                return False
            
            # 验证赔率范围
            if not (1.0 <= odds_value <= 1000.0):
                return False
            
            return True
            
        except ValueError:
            return False
    
    def _process_total_goals_odds_data(self, match_data):
        """处理进球数赔率数据"""
        try:
            from django.db import transaction
            
            with transaction.atomic():
                # 解析比赛时间
                match_time = self._parse_match_time(match_data['match_time'])
                
                # 查找现有比赛记录
                try:
                    match = JczqMatch.objects.get(
                        match_number=match_data['match_number'],
                        match_date=match_time.date() if match_time else datetime.now().date()
                    )
                    
                    # 更新进球数赔率
                    match.total_goals_odds = match_data.get('total_goals_odds', {})
                    match.save()
                    
                    logger.info(f"更新进球数赔率: {match.match_number} - {match.home_team} vs {match.away_team}")
                    return match
                    
                except JczqMatch.DoesNotExist:
                    # 如果比赛不存在，创建新记录
                    match = JczqMatch.objects.create(
                        match_number=match_data['match_number'],
                        league_name=match_data['league_name'],
                        home_team=match_data['home_team'],
                        away_team=match_data['away_team'],
                        match_time=match_time or datetime.now(),
                        match_date=match_time.date() if match_time else datetime.now().date(),
                        total_goals_odds=match_data.get('total_goals_odds', {}),
                        status='upcoming'
                    )
                    
                    logger.info(f"创建新比赛记录: {match.match_number} - {match.home_team} vs {match.away_team}")
                    return match
                
        except Exception as e:
            logger.error(f"处理进球数赔率数据失败: {e}")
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
    
    def export_goals_odds_data(self, output_file=None):
        """导出进球数赔率数据"""
        try:
            if not output_file:
                output_file = r"D:\total_goals_odds_data.txt"
            
            # 获取所有有进球数赔率的比赛
            matches = JczqMatch.objects.filter(
                total_goals_odds__isnull=False
            ).exclude(
                total_goals_odds={}
            ).order_by('-created_at')
            
            with open(output_file, 'w', encoding='utf-8') as f:
                f.write("竞彩足球进球数赔率数据\n")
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
                    
                    # 进球数赔率
                    if match.total_goals_odds:
                        f.write("进球数赔率:\n")
                        # 按进球数排序显示
                        def sort_key(item):
                            goals_str = item[0][:-1]
                            if goals_str == "7+":
                                return 7.5  # 7+排在7之后
                            elif goals_str.isdigit():
                                return int(goals_str)
                            else:
                                return 999
                        sorted_odds = sorted(match.total_goals_odds.items(), key=sort_key)
                        for goals, odds in sorted_odds:
                            f.write(f"  {goals}: {odds}\n")
                    else:
                        f.write("进球数赔率: 无数据\n")
                    
                    f.write("-" * 80 + "\n\n")
            
            logger.info(f"进球数赔率数据已导出到: {output_file}")
            return output_file
            
        except Exception as e:
            logger.error(f"导出进球数赔率数据失败: {e}")
            return None

def main():
    """主函数"""
    print("⚽ 进球数赔率爬虫")
    print("=" * 60)
    
    scraper = TotalGoalsOddsScraper()
    
    # 爬取进球数赔率数据
    print("1️⃣ 爬取进球数赔率数据...")
    result = scraper.scrape_total_goals_odds()
    
    if result['success']:
        print(f"✅ 进球数赔率数据爬取成功: 发现{result['matches_found']}场比赛, 处理{result['matches_processed']}场")
        
        # 导出数据
        print("\n2️⃣ 导出进球数赔率数据...")
        output_file = scraper.export_goals_odds_data()
        if output_file:
            print(f"✅ 数据已导出到: {output_file}")
        else:
            print("❌ 数据导出失败")
    else:
        print(f"❌ 进球数赔率数据爬取失败: {result['error']}")
    
    print("\n🎯 进球数赔率爬虫完成！")

if __name__ == "__main__":
    main()
