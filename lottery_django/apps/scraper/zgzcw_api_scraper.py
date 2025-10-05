#!/usr/bin/env python
# -*- coding: utf-8 -*-

import sys
import os
import django
from datetime import datetime
from typing import Dict, List, Optional
import logging
import requests
import json
import re

# 设置Django环境
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'lottery_django.settings')
django.setup()

from apps.scraper.models import JczqMatch

# 设置日志
logger = logging.getLogger(__name__)

class ZgzcwApiScraper:
    """足彩网API爬虫"""
    
    def __init__(self):
        self.base_url = "https://cp.zgzcw.com"
        self.api_urls = {
            'jczq': "https://cp.zgzcw.com/lottery/jchtplayvsForJsp.action?lotteryId=47&type=jcmini",
            'api_data': "https://cp.zgzcw.com/api/lottery/jczq/data",
            'json_data': "https://cp.zgzcw.com/lottery/jczq/json"
        }
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'application/json, text/plain, */*',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
            'Referer': 'https://cp.zgzcw.com/',
        }
    
    def scrape_jczq_data(self) -> Dict:
        """爬取竞彩足球数据"""
        try:
            logger.info("开始使用API爬取足彩网竞彩足球数据")
            
            # 尝试多种API接口
            matches = []
            
            # 方法1: 尝试JSON API
            json_matches = self._try_json_api()
            if json_matches:
                matches.extend(json_matches)
                logger.info(f"JSON API解析到 {len(json_matches)} 场比赛")
            
            # 方法2: 尝试数据API
            if not matches:
                api_matches = self._try_data_api()
                if api_matches:
                    matches.extend(api_matches)
                    logger.info(f"数据API解析到 {len(api_matches)} 场比赛")
            
            # 方法3: 尝试页面数据提取
            if not matches:
                page_matches = self._try_page_data()
                if page_matches:
                    matches.extend(page_matches)
                    logger.info(f"页面数据解析到 {len(page_matches)} 场比赛")
            
            if not matches:
                return {'success': False, 'message': '未找到比赛数据'}
            
            logger.info(f"成功解析 {len(matches)} 场比赛数据")
            
            return {
                'success': True,
                'message': f'成功爬取 {len(matches)} 场比赛数据',
                'matches': matches,
                'total_matches': len(matches),
                'source': 'zgzcw_api'
            }
            
        except Exception as e:
            logger.error(f"爬取竞彩足球数据失败: {e}")
            return {'success': False, 'message': f'爬取失败: {str(e)}'}
    
    def _try_json_api(self) -> List[Dict]:
        """尝试JSON API"""
        try:
            response = requests.get(self.api_urls['json_data'], headers=self.headers, timeout=30)
            response.raise_for_status()
            
            # 尝试解析JSON
            try:
                data = response.json()
                return self._parse_json_data(data)
            except json.JSONDecodeError:
                # 如果不是JSON，尝试从文本中提取JSON
                return self._extract_json_from_text(response.text)
                
        except Exception as e:
            logger.error(f"JSON API失败: {e}")
            return []
    
    def _try_data_api(self) -> List[Dict]:
        """尝试数据API"""
        try:
            response = requests.get(self.api_urls['api_data'], headers=self.headers, timeout=30)
            response.raise_for_status()
            
            # 尝试解析数据
            try:
                data = response.json()
                return self._parse_api_data(data)
            except json.JSONDecodeError:
                return self._parse_text_data(response.text)
                
        except Exception as e:
            logger.error(f"数据API失败: {e}")
            return []
    
    def _try_page_data(self) -> List[Dict]:
        """尝试页面数据提取"""
        try:
            response = requests.get(self.api_urls['jczq'], headers=self.headers, timeout=30)
            response.raise_for_status()
            
            return self._parse_page_data(response.text)
                
        except Exception as e:
            logger.error(f"页面数据提取失败: {e}")
            return []
    
    def _parse_json_data(self, data: Dict) -> List[Dict]:
        """解析JSON数据"""
        matches = []
        
        try:
            # 根据实际API结构解析
            if isinstance(data, dict):
                if 'data' in data:
                    data = data['data']
                elif 'matches' in data:
                    data = data['matches']
                elif 'list' in data:
                    data = data['list']
            
            if isinstance(data, list):
                for item in data:
                    match_data = self._parse_match_item(item)
                    if match_data:
                        matches.append(match_data)
            
            return matches
            
        except Exception as e:
            logger.error(f"解析JSON数据失败: {e}")
            return []
    
    def _extract_json_from_text(self, text: str) -> List[Dict]:
        """从文本中提取JSON数据"""
        matches = []
        
        try:
            # 查找JSON数据
            json_patterns = [
                r'var\s+matchData\s*=\s*(\[.*?\]);',
                r'var\s+data\s*=\s*(\{.*?\});',
                r'window\.matchData\s*=\s*(\[.*?\]);',
                r'window\.data\s*=\s*(\{.*?\});',
            ]
            
            for pattern in json_patterns:
                json_matches = re.findall(pattern, text, re.DOTALL)
                for json_str in json_matches:
                    try:
                        data = json.loads(json_str)
                        parsed_matches = self._parse_json_data(data)
                        matches.extend(parsed_matches)
                    except json.JSONDecodeError:
                        continue
            
            return matches
            
        except Exception as e:
            logger.error(f"提取JSON数据失败: {e}")
            return []
    
    def _parse_api_data(self, data: Dict) -> List[Dict]:
        """解析API数据"""
        matches = []
        
        try:
            # 根据API结构解析
            if 'matches' in data:
                for item in data['matches']:
                    match_data = self._parse_match_item(item)
                    if match_data:
                        matches.append(match_data)
            
            return matches
            
        except Exception as e:
            logger.error(f"解析API数据失败: {e}")
            return []
    
    def _parse_text_data(self, text: str) -> List[Dict]:
        """解析文本数据"""
        matches = []
        
        try:
            # 查找比赛数据模式
            match_patterns = [
                r'周[一二三四五六日]\d{3}[^周]*?vs[^周]*?(?=周[一二三四五六日]\d{3}|$)',
                r'<tr[^>]*class="[^"]*beginBet[^"]*"[^>]*>.*?</tr>',
            ]
            
            for pattern in match_patterns:
                match_blocks = re.findall(pattern, text, re.IGNORECASE | re.DOTALL)
                for block in match_blocks:
                    match_data = self._parse_match_block(block)
                    if match_data:
                        matches.append(match_data)
            
            return matches
            
        except Exception as e:
            logger.error(f"解析文本数据失败: {e}")
            return []
    
    def _parse_page_data(self, html: str) -> List[Dict]:
        """解析页面数据"""
        matches = []
        
        try:
            # 查找比赛数据
            match_patterns = [
                r'<tr[^>]*class="[^"]*beginBet[^"]*"[^>]*>.*?</tr>',
                r'周[一二三四五六日]\d{3}[^周]*?vs[^周]*?(?=周[一二三四五六日]\d{3}|$)',
            ]
            
            for pattern in match_patterns:
                match_blocks = re.findall(pattern, html, re.IGNORECASE | re.DOTALL)
                for block in match_blocks:
                    match_data = self._parse_match_block(block)
                    if match_data:
                        matches.append(match_data)
            
            return matches
            
        except Exception as e:
            logger.error(f"解析页面数据失败: {e}")
            return []
    
    def _parse_match_item(self, item: Dict) -> Optional[Dict]:
        """解析比赛项目"""
        try:
            match_info = {}
            
            # 提取基本信息
            if 'matchNumber' in item:
                match_info['match_number'] = item['matchNumber']
            elif 'match_number' in item:
                match_info['match_number'] = item['match_number']
            
            if 'leagueName' in item:
                match_info['league_name'] = item['leagueName']
            elif 'league_name' in item:
                match_info['league_name'] = item['league_name']
            
            if 'homeTeam' in item:
                match_info['home_team'] = item['homeTeam']
            elif 'home_team' in item:
                match_info['home_team'] = item['home_team']
            
            if 'awayTeam' in item:
                match_info['away_team'] = item['awayTeam']
            elif 'away_team' in item:
                match_info['away_team'] = item['away_team']
            
            # 提取时间信息
            if 'matchTime' in item:
                time_str = item['matchTime']
                parsed_time = self._parse_time_string(time_str)
                if parsed_time:
                    match_info['match_time'] = parsed_time
                    match_info['match_date'] = parsed_time.date()
            
            # 提取赔率信息
            if 'odds' in item:
                odds_data = self._parse_odds_from_dict(item['odds'])
                if odds_data:
                    match_info.update(odds_data)
            
            # 设置默认值
            match_info['status'] = 'upcoming'
            
            return match_info if match_info.get('match_number') else None
            
        except Exception as e:
            logger.error(f"解析比赛项目失败: {e}")
            return None
    
    def _parse_match_block(self, block: str) -> Optional[Dict]:
        """解析比赛数据块"""
        try:
            match_info = {}
            
            # 提取比赛编号
            match_number_match = re.search(r'周[一二三四五六日]\d{3}', block)
            if match_number_match:
                match_info['match_number'] = match_number_match.group(0)
            
            # 提取队伍信息
            team_patterns = [
                r'([^0-9<>\s\[\]]+?)\s+vs\s+([^0-9<>\s\[\]]+)',
                r'([^0-9<>\s\[\]]+?)\s+VS\s+([^0-9<>\s\[\]]+)',
                r'([^0-9<>\s\[\]]+?)\s+对\s+([^0-9<>\s\[\]]+)',
            ]
            
            for pattern in team_patterns:
                team_match = re.search(pattern, block, re.IGNORECASE)
                if team_match:
                    home_team = self._clean_team_name(team_match.group(1))
                    away_team = self._clean_team_name(team_match.group(2))
                    
                    if home_team and away_team:
                        match_info['home_team'] = home_team
                        match_info['away_team'] = away_team
                        break
            
            # 提取联赛信息
            league_patterns = [
                r'(欧联杯|西甲|荷甲|意杯|美职|日职|法乙|英联赛杯|葡超|芬兰超级联赛)',
            ]
            
            for pattern in league_patterns:
                league_match = re.search(pattern, block)
                if league_match:
                    match_info['league_name'] = league_match.group(1)
                    break
            
            # 提取赔率信息
            odds_data = self._parse_odds_from_context(block)
            if odds_data:
                match_info.update(odds_data)
            
            # 设置默认值
            match_info['status'] = 'upcoming'
            match_info['match_time'] = datetime.now()
            match_info['match_date'] = datetime.now().date()
            
            return match_info if match_info.get('match_number') else None
            
        except Exception as e:
            logger.error(f"解析比赛数据块失败: {e}")
            return None
    
    def _parse_odds_from_dict(self, odds_dict: Dict) -> Optional[Dict]:
        """从字典中解析赔率"""
        try:
            odds_data = {}
            
            # 基本赔率
            if 'win' in odds_dict:
                odds_data['win_odds'] = float(odds_dict['win'])
            if 'draw' in odds_dict:
                odds_data['draw_odds'] = float(odds_dict['draw'])
            if 'lose' in odds_dict:
                odds_data['lose_odds'] = float(odds_dict['lose'])
            
            # 让球赔率
            if 'handicap' in odds_dict:
                handicap_odds = odds_dict['handicap']
                if 'win' in handicap_odds:
                    odds_data['handicap_win_odds'] = float(handicap_odds['win'])
                if 'draw' in handicap_odds:
                    odds_data['handicap_draw_odds'] = float(handicap_odds['draw'])
                if 'lose' in handicap_odds:
                    odds_data['handicap_lose_odds'] = float(handicap_odds['lose'])
            
            return odds_data if any(odds_data.values()) else None
            
        except Exception as e:
            logger.error(f"解析赔率字典失败: {e}")
            return None
    
    def _parse_odds_from_context(self, context: str) -> Optional[Dict]:
        """从上下文中解析赔率"""
        try:
            odds_data = {}
            
            # 查找赔率数字
            odds_numbers = re.findall(r'\d+\.\d+', context)
            
            if len(odds_numbers) >= 3:
                odds_data['win_odds'] = float(odds_numbers[0])
                odds_data['draw_odds'] = float(odds_numbers[1])
                odds_data['lose_odds'] = float(odds_numbers[2])
                
                if len(odds_numbers) >= 6:
                    odds_data['handicap_win_odds'] = float(odds_numbers[3])
                    odds_data['handicap_draw_odds'] = float(odds_numbers[4])
                    odds_data['handicap_lose_odds'] = float(odds_numbers[5])
            
            return odds_data if any(odds_data.values()) else None
            
        except Exception as e:
            logger.error(f"解析赔率上下文失败: {e}")
            return None
    
    def _parse_time_string(self, time_str: str) -> Optional[datetime]:
        """解析时间字符串"""
        try:
            # 处理各种时间格式
            time_patterns = [
                r'(\d{4}-\d{2}-\d{2})\s+(\d{2}:\d{2})',
                r'(\d{2}-\d{2})\s+(\d{2}:\d{2})',
                r'(\d{2}:\d{2})'
            ]
            
            for pattern in time_patterns:
                match = re.search(pattern, time_str)
                if match:
                    if len(match.groups()) == 2:
                        date_part, time_part = match.groups()
                        if len(date_part) == 4:  # YYYY-MM-DD
                            return datetime.strptime(f"{date_part} {time_part}", "%Y-%m-%d %H:%M")
                        else:  # MM-DD
                            current_year = datetime.now().year
                            return datetime.strptime(f"{current_year}-{date_part} {time_part}", "%Y-%m-%d %H:%M")
                    else:  # 只有时间
                        time_part = match.group(1)
                        today = datetime.now().date()
                        return datetime.strptime(f"{today} {time_part}", "%Y-%m-%d %H:%M")
            
            return None
            
        except Exception as e:
            logger.error(f"解析时间失败: {time_str}, 错误: {e}")
            return None
    
    def _clean_team_name(self, team_name: str) -> str:
        """清理队伍名称"""
        try:
            if not team_name:
                return team_name
            
            # 移除多余空格
            team_name = re.sub(r'\s+', ' ', team_name).strip()
            
            # 移除常见的无关词汇
            unwanted_words = ['VS', 'vs', '亚欧析', '推荐', '单关', '让球', '胜平负', '显示', '已结束', '比赛']
            for word in unwanted_words:
                team_name = team_name.replace(word, '').strip()
            
            # 移除括号内容
            team_name = re.sub(r'\[.*?\]', '', team_name)
            
            # 移除数字
            team_name = re.sub(r'\d+', '', team_name)
            
            return team_name.strip()
            
        except Exception as e:
            logger.error(f"清理队伍名称失败: {team_name}, 错误: {e}")
            return team_name

def main():
    """测试函数"""
    scraper = ZgzcwApiScraper()
    result = scraper.scrape_jczq_data()
    print(f"爬取结果: {result}")

if __name__ == "__main__":
    main()
