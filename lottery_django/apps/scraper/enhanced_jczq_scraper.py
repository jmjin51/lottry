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

class EnhancedJczqScraper:
    """增强的竞彩足球爬虫，包含优化的比分赔率解析"""
    
    def __init__(self):
        self.base_url = "https://trade.500.com"
        self.jczq_url = f"{self.base_url}/jczq/"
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
    
    def scrape_jczq_data(self, date=None):
        """爬取竞彩足球数据"""
        log_entry = ScrapingLog.objects.create(
            target_type='jczq_enhanced',
            status='running',
            started_at=timezone.now()
        )

        try:
            logger.info(f"开始爬取增强版竞彩足球数据，日期: {date}")

            # 构建URL
            url = self.jczq_url
            if date:
                url = f"{url}?date={date}"

            # 获取页面内容
            response = self._make_request(url)
            soup = BeautifulSoup(response.content, 'html.parser')

            # 解析比赛数据
            matches_data = self._parse_enhanced_jczq_page(soup, date)

            # 处理比赛数据
            processed_matches = 0
            for match_data in matches_data:
                try:
                    match = self._process_enhanced_jczq_match_data(match_data)
                    if match:
                        processed_matches += 1
                except Exception as e:
                    logger.error(f"处理增强版竞彩足球比赛数据失败: {e}")
                    continue

            # 更新日志
            log_entry.matches_found = len(matches_data)
            log_entry.status = 'completed' if processed_matches > 0 else 'failed'
            log_entry.completed_at = timezone.now()
            log_entry.save()

            logger.info(f"增强版竞彩足球爬取完成: 发现{len(matches_data)}场比赛, 处理{processed_matches}场")

            return {
                'success': True,
                'date': date,
                'matches_found': len(matches_data),
                'matches_processed': processed_matches,
                'log_id': log_entry.id
            }

        except Exception as e:
            logger.error(f"增强版竞彩足球爬取失败: {e}")
            log_entry.status = 'failed'
            log_entry.error_message = str(e)
            log_entry.completed_at = timezone.now()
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
    
    def _parse_enhanced_jczq_page(self, soup, date=None):
        """解析增强版竞彩足球页面"""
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
                    match_data = self._parse_enhanced_jczq_row(row)
                    if match_data:
                        matches_data.append(match_data)

            logger.info(f"解析增强版竞彩足球页面完成，找到{len(matches_data)}场比赛")

        except Exception as e:
            logger.error(f"解析增强版竞彩足球页面失败: {e}")

        return matches_data
    
    def _parse_enhanced_jczq_row(self, row):
        """解析增强版竞彩足球数据行"""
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
                'score_odds': {}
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
            
            # 优化的比分赔率解析 - 从第4个单元格开始
            for i in range(4, min(len(cells), 20)):
                cell_text = cells[i].get_text(strip=True)
                
                # 查找比分赔率模式
                if ':' in cell_text and re.search(r'\d+\.\d+', cell_text):
                    # 使用优化的解析方法
                    score_odds = self._parse_enhanced_score_odds(cell_text)
                    if score_odds:
                        match_data['score_odds'] = score_odds
                        break
            
            return match_data
            
        except Exception as e:
            logger.error(f"解析增强版竞彩足球数据行失败: {e}")
            return None
    
    def _parse_enhanced_score_odds(self, cell_text):
        """增强的比分赔率解析"""
        score_odds = {}
        
        try:
            logger.info(f"解析比分赔率文本: {cell_text[:100]}...")
            
            # 方法1: 处理标准格式 "1:0 10.50"
            pattern1 = r'(\d+):(\d+)\s+(\d+\.\d+)'
            matches1 = re.findall(pattern1, cell_text)
            
            for home, away, odds in matches1:
                try:
                    score = f"{home}:{away}"
                    odds_value = float(odds)
                    
                    if self._is_valid_score(score) and 1.0 <= odds_value <= 1000.0:
                        score_odds[score] = odds_value
                        logger.info(f"标准格式找到: {score} = {odds_value}")
                except ValueError:
                    continue
            
            # 方法2: 处理连续格式并修复比分格式
            if not score_odds:
                score_odds = self._parse_continuous_format_enhanced(cell_text)
            
            # 方法3: 处理混合格式
            if not score_odds:
                score_odds = self._parse_mixed_format_enhanced(cell_text)
            
            return score_odds
            
        except Exception as e:
            logger.error(f"解析增强版比分赔率失败: {e}")
            return {}
    
    def _parse_continuous_format_enhanced(self, cell_text):
        """解析连续格式并修复比分格式"""
        score_odds = {}
        
        try:
            # 处理连续格式如 "1:010.502:09.502:16.75"
            # 使用更精确的正则表达式
            pattern = r'(\d+):(\d+)(\d+\.\d+)'
            matches = re.findall(pattern, cell_text)
            
            for home, away, odds in matches:
                try:
                    # 修复比分格式
                    score = self._fix_score_format_enhanced(home, away)
                    odds_value = float(odds)
                    
                    # 验证比分格式
                    if self._is_valid_score(score) and 1.0 <= odds_value <= 1000.0:
                        score_odds[score] = odds_value
                        logger.info(f"连续格式找到: {score} = {odds_value}")
                except ValueError:
                    continue
            
            return score_odds
            
        except Exception as e:
            logger.error(f"解析连续格式失败: {e}")
            return {}
    
    def _parse_mixed_format_enhanced(self, cell_text):
        """解析混合格式并修复比分格式"""
        score_odds = {}
        
        try:
            # 处理混合格式，包含"胜其它"、"平其它"、"负其它"等
            # 先提取所有比分和赔率对
            score_pattern = r'(\d+:\d+)'
            odds_pattern = r'(\d+\.\d+)'
            
            scores = re.findall(score_pattern, cell_text)
            odds_list = re.findall(odds_pattern, cell_text)
            
            # 尝试匹配比分和赔率
            for i, score in enumerate(scores):
                if i < len(odds_list):
                    try:
                        # 修复比分格式
                        fixed_score = self._fix_score_string_enhanced(score)
                        odds_value = float(odds_list[i])
                        
                        if self._is_valid_score(fixed_score) and 1.0 <= odds_value <= 1000.0:
                            score_odds[fixed_score] = odds_value
                            logger.info(f"混合格式找到: {fixed_score} = {odds_value}")
                    except ValueError:
                        continue
            
            # 处理特殊格式如"胜其它"、"平其它"、"负其它"
            special_odds = self._parse_special_odds_enhanced(cell_text)
            score_odds.update(special_odds)
            
            return score_odds
            
        except Exception as e:
            logger.error(f"解析混合格式失败: {e}")
            return {}
    
    def _fix_score_format_enhanced(self, home, away):
        """修复比分格式"""
        try:
            # 处理如 "000", "003", "004" 等格式
            home_score = int(home)
            away_score = int(away)
            
            # 如果比分超过10，可能是格式错误，需要重新解析
            if home_score > 10 or away_score > 10:
                # 尝试从原始字符串中提取正确的比分
                return self._extract_correct_score_enhanced(home, away)
            
            return f"{home_score}:{away_score}"
            
        except ValueError:
            return f"{home}:{away}"
    
    def _fix_score_string_enhanced(self, score):
        """修复比分字符串"""
        try:
            if ':' not in score:
                return score
            
            parts = score.split(':')
            if len(parts) != 2:
                return score
            
            home = parts[0]
            away = parts[1]
            
            # 处理前导零
            home_score = int(home)
            away_score = int(away)
            
            return f"{home_score}:{away_score}"
            
        except ValueError:
            return score
    
    def _extract_correct_score_enhanced(self, home, away):
        """从错误格式中提取正确比分"""
        try:
            # 处理如 "000" -> "0", "003" -> "3", "004" -> "4"
            home_score = int(home)
            away_score = int(away)
            
            # 如果比分超过10，尝试从字符串中提取
            if home_score > 10:
                # 查找最后一个数字
                home_digits = re.findall(r'\d', home)
                if home_digits:
                    home_score = int(home_digits[-1])
            
            if away_score > 10:
                # 查找最后一个数字
                away_digits = re.findall(r'\d', away)
                if away_digits:
                    away_score = int(away_digits[-1])
            
            return f"{home_score}:{away_score}"
            
        except ValueError:
            return f"{home}:{away}"
    
    def _parse_special_odds_enhanced(self, cell_text):
        """解析特殊赔率"""
        special_odds = {}
        
        try:
            # 处理"胜其它"、"平其它"、"负其它"等特殊赔率
            special_patterns = [
                (r'胜其它(\d+\.\d+)', '胜其它'),
                (r'平其它(\d+\.\d+)', '平其它'),
                (r'负其它(\d+\.\d+)', '负其它')
            ]
            
            for pattern, key in special_patterns:
                matches = re.findall(pattern, cell_text)
                for odds in matches:
                    try:
                        odds_value = float(odds)
                        if 1.0 <= odds_value <= 1000.0:
                            special_odds[key] = odds_value
                            logger.info(f"特殊赔率找到: {key} = {odds_value}")
                    except ValueError:
                        continue
            
            return special_odds
            
        except Exception as e:
            logger.error(f"解析特殊赔率失败: {e}")
            return {}
    
    def _is_valid_score(self, score):
        """验证比分格式"""
        try:
            if ':' not in score:
                return False
            
            parts = score.split(':')
            if len(parts) != 2:
                return False
            
            home_score = int(parts[0])
            away_score = int(parts[1])
            
            # 允许0-10的比分
            if 0 <= home_score <= 10 and 0 <= away_score <= 10:
                return True
            
            return False
            
        except ValueError:
            return False
    
    def _process_enhanced_jczq_match_data(self, match_data):
        """处理增强版竞彩足球比赛数据"""
        try:
            from django.db import transaction
            
            with transaction.atomic():
                # 解析比赛时间
                match_time = self._parse_match_time(match_data['match_time'])
                
                # 创建或更新比赛记录
                match, created = JczqMatch.objects.get_or_create(
                    match_number=match_data['match_number'],
                    match_date=match_time.date() if match_time else datetime.now().date(),
                    defaults={
                        'league_name': match_data['league_name'],
                        'home_team': match_data['home_team'],
                        'away_team': match_data['away_team'],
                        'match_time': match_time or datetime.now(),
                        'score_odds': match_data.get('score_odds', {}),
                        'status': 'upcoming'
                    }
                )
                
                # 如果记录已存在，更新信息
                if not created:
                    match.league_name = match_data['league_name']
                    match.home_team = match_data['home_team']
                    match.away_team = match_data['away_team']
                    match.match_time = match_time or datetime.now()
                    match.score_odds = match_data.get('score_odds', {})
                    match.save()
                
                logger.info(f"处理增强版竞彩足球比赛数据: {match.match_number} - {match.home_team} vs {match.away_team}")
                return match
                
        except Exception as e:
            logger.error(f"处理增强版竞彩足球比赛数据失败: {e}")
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
    
    def scrape_score_odds_data(self):
        """专门爬取比分赔率数据"""
        try:
            logger.info("开始爬取比分赔率数据")
            
            # 访问比分赔率页面
            score_odds_url = f"{self.jczq_url}?playid=271&g=2"
            response = self._make_request(score_odds_url)
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # 解析比分赔率数据
            matches_data = self._parse_enhanced_jczq_page(soup)
            
            # 处理数据
            processed_matches = 0
            for match_data in matches_data:
                try:
                    match = self._process_enhanced_jczq_match_data(match_data)
                    if match:
                        processed_matches += 1
                except Exception as e:
                    logger.error(f"处理比分赔率数据失败: {e}")
                    continue
            
            logger.info(f"比分赔率数据爬取完成: 处理{processed_matches}场比赛")
            
            return {
                'success': True,
                'matches_processed': processed_matches
            }
            
        except Exception as e:
            logger.error(f"爬取比分赔率数据失败: {e}")
            return {
                'success': False,
                'error': str(e)
            }

def main():
    """主函数"""
    print("🚀 增强版竞彩足球爬虫")
    print("=" * 60)
    
    scraper = EnhancedJczqScraper()
    
    # 爬取竞彩足球数据
    print("1️⃣ 爬取增强版竞彩足球数据...")
    result = scraper.scrape_jczq_data()
    
    if result['success']:
        print(f"✅ 竞彩足球数据爬取成功: 发现{result['matches_found']}场比赛, 处理{result['matches_processed']}场")
        
        # 专门爬取比分赔率数据
        print("\n2️⃣ 爬取比分赔率数据...")
        score_result = scraper.scrape_score_odds_data()
        
        if score_result['success']:
            print(f"✅ 比分赔率数据爬取成功: 处理{score_result['matches_processed']}场比赛")
        else:
            print(f"❌ 比分赔率数据爬取失败: {score_result['error']}")
    else:
        print(f"❌ 竞彩足球数据爬取失败: {result['error']}")
    
    print("\n🎯 增强版竞彩足球爬虫完成！")

if __name__ == "__main__":
    main()
